"""
Device Manager UI - device discovery and connection interface.

Provides UI for discovering Android devices, managing connections,
and displaying connection status.
"""

import asyncio
from typing import Optional, List, Dict
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QHeaderView,
    QLabel,
    QMessageBox,
    QFrame,
    QProgressBar,
)
from PySide6.QtCore import Qt, Signal, QTimer, Slot
from PySide6.QtGui import QColor, QBrush

from src.services.device_discovery import DeviceDiscoveryService
from src.services.device_control import DeviceControlService
from src.models.device import ConnectionStatus
from src.utils.logging import get_logger

logger = get_logger(__name__)


class DeviceStatusIndicator(QLabel):
    """Visual indicator for device connection status."""

    def __init__(self, status: ConnectionStatus, parent=None):
        super().__init__(parent)
        self.update_status(status)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumWidth(100)

    def update_status(self, status: ConnectionStatus):
        """Update indicator appearance based on status."""
        status_colors = {
            ConnectionStatus.CONNECTED: ("#4CAF50", "白色"),
            ConnectionStatus.CONNECTING: ("#FFC107", "黑色"),
            ConnectionStatus.DISCONNECTED: ("#9E9E9E", "白色"),
            ConnectionStatus.ERROR: ("#F44336", "白色"),
        }

        status_text = {
            ConnectionStatus.CONNECTED: "已连接",
            ConnectionStatus.CONNECTING: "连接中",
            ConnectionStatus.DISCONNECTED: "未连接",
            ConnectionStatus.ERROR: "错误",
        }

        bg_color, text_color = status_colors.get(status, ("#9E9E9E", "白色"))
        text = status_text.get(status, "未知")

        self.setText(text)
        self.setStyleSheet(
            f"""
            QLabel {{
                background-color: {bg_color};
                color: {text_color};
                padding: 5px 10px;
                border-radius: 4px;
                font-weight: bold;
            }}
            """
        )


class DeviceManager(QWidget):
    """
    Device Manager widget for device discovery and connection management.

    Provides UI for:
    - Discovering devices on the network
    - Viewing device list with connection status
    - Connecting/disconnecting devices
    - Monitoring device connections
    """

    # Signals
    device_connected = Signal(str)  # Emits device ID when connected
    device_disconnected = Signal(str)  # Emits device ID when disconnected
    status_message = Signal(str)  # Emits status messages to be shown in main window status bar
    progress_changed = Signal(bool)  # Emits True to show progress, False to hide

    def __init__(self, parent=None):
        super().__init__(parent)

        # Services
        self.discovery_service = DeviceDiscoveryService()
        self.control_service = DeviceControlService()

        # Device data
        self.devices: List[Dict] = []
        self.selected_device_id: Optional[str] = None

        # UI setup
        self._setup_ui()

        # Auto-refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self._auto_refresh_devices)
        self.refresh_timer.start(10000)  # Refresh every 10 seconds

        # Auto-discover devices on startup (delayed to allow UI to render)
        QTimer.singleShot(500, self._initial_device_scan)

        logger.info("DeviceManager initialized")

    def _setup_ui(self):
        """Setup the user interface."""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Title
        title_label = QLabel("设备管理器")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title_label)

        # Control buttons
        button_layout = QHBoxLayout()

        self.discover_button = QPushButton("🔍 发现设备")
        self.discover_button.clicked.connect(self._on_discover_clicked)
        button_layout.addWidget(self.discover_button)

        self.connect_button = QPushButton("🔗 连接")
        self.connect_button.clicked.connect(self._on_connect_clicked)
        self.connect_button.setEnabled(False)
        button_layout.addWidget(self.connect_button)

        self.disconnect_button = QPushButton("🔌 断开")
        self.disconnect_button.clicked.connect(self._on_disconnect_clicked)
        self.disconnect_button.setEnabled(False)
        button_layout.addWidget(self.disconnect_button)

        self.refresh_button = QPushButton("🔄 刷新")
        self.refresh_button.clicked.connect(self._on_refresh_clicked)
        button_layout.addWidget(self.refresh_button)

        button_layout.addStretch()
        layout.addLayout(button_layout)

        # Device tree widget
        self.device_tree = QTreeWidget()
        self.device_tree.setHeaderLabels(["设备", "IP 地址", "状态"])

        # Tree styling
        header = self.device_tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)

        self.device_tree.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
        self.device_tree.itemSelectionChanged.connect(self._on_device_selected)
        self.device_tree.setExpandsOnDoubleClick(True)
        self.device_tree.setAnimated(True)

        layout.addWidget(self.device_tree)

        self.setLayout(layout)

    @Slot()
    def _on_discover_clicked(self):
        """Handle discover button click."""
        self._set_busy(True, "正在发现设备...")
        # Use QTimer to run async code in next event loop iteration
        QTimer.singleShot(100, self._run_discover)

    def _run_discover(self):
        """Run device discovery in background."""
        try:
            import asyncio

            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self._discover_devices())
            finally:
                loop.close()
        except Exception as e:
            logger.error(f"Discovery failed: {e}")
            from PySide6.QtWidgets import QMessageBox

            QMessageBox.critical(self, "错误", f"设备发现失败: {str(e)}")
        finally:
            self._set_busy(False)

    @Slot()
    def _on_connect_clicked(self):
        """Handle connect button click."""
        if self.selected_device_id:
            self._set_busy(True, "正在连接设备...")
            QTimer.singleShot(100, self._run_connect)

    def _run_connect(self):
        """Run device connection in background."""
        if not self.selected_device_id:
            self._set_busy(False)
            return

        try:
            import asyncio

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self._connect_device(self.selected_device_id))
            finally:
                loop.close()
        except Exception as e:
            logger.error(f"Connection failed: {e}")
        finally:
            self._set_busy(False)

    @Slot()
    def _on_disconnect_clicked(self):
        """Handle disconnect button click."""
        if self.selected_device_id:
            self._set_busy(True, "正在断开设备...")
            QTimer.singleShot(100, self._run_disconnect)

    def _run_disconnect(self):
        """Run device disconnection in background."""
        if not self.selected_device_id:
            self._set_busy(False)
            return

        try:
            import asyncio

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self._disconnect_device(self.selected_device_id))
            finally:
                loop.close()
        except Exception as e:
            logger.error(f"Disconnection failed: {e}")
        finally:
            self._set_busy(False)

    @Slot()
    def _on_refresh_clicked(self):
        """Handle refresh button click."""
        self._refresh_device_list_sync()

    @Slot()
    def _on_device_selected(self):
        """Handle device selection in tree."""
        selected_items = self.device_tree.selectedItems()
        if selected_items:
            item = selected_items[0]
            # Get device ID from item data (stored in UserRole)
            device_id = item.data(0, Qt.ItemDataRole.UserRole)

            # Only handle leaf nodes (actual devices, not groups)
            if device_id:
                self.selected_device_id = device_id

                # Find device in list to check status
                device_status = None
                for device in self.devices:
                    if device.get("id") == device_id:
                        device_status = device.get("connection_status")
                        break

                # Update button states based on device status
                if device_status:
                    self.connect_button.setEnabled(device_status == ConnectionStatus.DISCONNECTED)
                    self.disconnect_button.setEnabled(device_status == ConnectionStatus.CONNECTED)
            else:
                # Group node selected, disable buttons
                self.selected_device_id = None
                self.connect_button.setEnabled(False)
                self.disconnect_button.setEnabled(False)

    async def _discover_devices(self):
        """Discover devices on the network."""
        try:
            self._set_busy(True, "正在发现设备...")
            logger.info("Starting device discovery")

            # Discover devices (timeout 10 seconds)
            discovered = await self.discovery_service.discover_devices(timeout_seconds=10)

            logger.info(f"Discovered {len(discovered)} devices")
            self.status_message.emit(f"发现 {len(discovered)} 个设备")

            # Refresh device list
            await self._refresh_device_list()

        except Exception as e:
            logger.error(f"Device discovery failed: {e}")
            QMessageBox.critical(self, "错误", f"设备发现失败: {str(e)}")
        finally:
            self._set_busy(False)

    async def _connect_device(self, device_id: str):
        """
        Connect to a device.

        Args:
            device_id: ID of device to connect
        """
        try:
            self._set_busy(True, "正在连接设备...")
            logger.info(f"Connecting to device {device_id}")

            # Find device info
            device_info = None
            for device in self.devices:
                if device.get("id") == device_id:
                    device_info = device
                    break

            if not device_info:
                raise ValueError("设备未找到")

            # Connect via discovery service
            result = await self.discovery_service.connect_device(device_info)

            if result.get("success"):
                logger.info(f"Connected to device {device_id}")
                self.status_message.emit(f"已连接到 {device_info.get('name', '设备')}")

                # Start monitoring
                await self.control_service.start_monitoring(device_id)

                # Emit signal
                self.device_connected.emit(device_id)

                # Refresh device list
                await self._refresh_device_list()
            else:
                error_msg = result.get("error_message", "未知错误")
                raise Exception(error_msg)

        except Exception as e:
            logger.error(f"Device connection failed: {e}")
            QMessageBox.critical(self, "错误", f"设备连接失败: {str(e)}")
        finally:
            self._set_busy(False)

    async def _disconnect_device(self, device_id: str):
        """
        Disconnect from a device.

        Args:
            device_id: ID of device to disconnect
        """
        try:
            self._set_busy(True, "正在断开设备...")
            logger.info(f"Disconnecting device {device_id}")

            # Deactivate session
            await self.control_service.deactivate_session(device_id)

            # Disconnect via discovery service
            result = await self.discovery_service.disconnect_device(device_id)

            if result:
                logger.info(f"Disconnected device {device_id}")
                self.status_message.emit("设备已断开")

                # Emit signal
                self.device_disconnected.emit(device_id)

                # Refresh device list
                await self._refresh_device_list()
            else:
                raise Exception("断开连接失败")

        except Exception as e:
            logger.error(f"Device disconnection failed: {e}")
            QMessageBox.critical(self, "错误", f"设备断开失败: {str(e)}")
        finally:
            self._set_busy(False)

    async def _refresh_device_list(self):
        """Refresh the device list display (async version)."""
        try:
            # Get all devices from database (not just connected ones)
            from src.models.device import Device

            all_devices = []
            with self.discovery_service.db_service.get_session() as session:
                all_devices = session.query(Device).all()

            # Update device list
            self.devices = [
                {
                    "id": device.id,
                    "name": device.name,
                    "ip_address": device.ip_address,
                    "mac_address": device.mac_address,
                    "os_version": device.os_version,
                    "connection_status": device.connection_status,
                    "last_seen": device.last_seen,
                }
                for device in all_devices
            ]

            # Update tree
            self._update_device_tree()

        except Exception as e:
            logger.error(f"Failed to refresh device list: {e}")

    def _refresh_device_list_sync(self):
        """Refresh the device list display (sync version for Qt slots)."""
        try:
            # Get all devices from database (not just connected ones)
            from src.models.device import Device

            all_devices = []
            with self.discovery_service.db_service.get_session() as session:
                all_devices = session.query(Device).all()

            # Update device list
            self.devices = [
                {
                    "id": device.id,
                    "name": device.name,
                    "ip_address": device.ip_address,
                    "mac_address": device.mac_address,
                    "os_version": device.os_version,
                    "connection_status": device.connection_status,
                    "last_seen": device.last_seen,
                }
                for device in all_devices
            ]

            # Update tree
            self._update_device_tree()

        except Exception as e:
            logger.error(f"Failed to refresh device list: {e}")

    @Slot()
    def _auto_refresh_devices(self):
        """Auto-refresh device list periodically."""
        self._refresh_device_list_sync()

    def _initial_device_scan(self):
        """Perform initial device scan on startup."""
        logger.info("Performing initial device scan...")
        self.status_message.emit("正在扫描设备...")
        # Trigger device discovery
        QTimer.singleShot(100, self._run_discover)

    def _update_device_tree(self):
        """Update device tree with current devices organized by groups."""
        self.device_tree.clear()

        # Create root node: "全部手机 (总数)"
        total_count = len(self.devices)
        root_item = QTreeWidgetItem(self.device_tree)
        root_item.setText(0, f"全部手机 ({total_count})")
        root_item.setExpanded(True)  # Expand by default

        # Group devices by their group (for now, we'll use a default group)
        # In future, this will be based on actual device groups from database
        grouped_devices: Dict[str, List[Dict]] = {"未分组": []}

        for device in self.devices:
            # TODO: Get actual group from device data when groups are implemented
            group_name = device.get("group", "未分组")
            if group_name not in grouped_devices:
                grouped_devices[group_name] = []
            grouped_devices[group_name].append(device)

        # Create group nodes
        for group_name, devices in grouped_devices.items():
            group_item = QTreeWidgetItem(root_item)
            group_item.setText(0, f"{group_name} ({len(devices)})")
            group_item.setExpanded(True)  # Expand by default

            # Add device nodes under each group
            for device in devices:
                device_item = QTreeWidgetItem(group_item)

                # Column 0: Device name with icon based on status
                status = device.get("connection_status", ConnectionStatus.DISCONNECTED)
                status_icon = self._get_status_icon(status)
                device_name = device.get("name", "未知设备")
                device_item.setText(0, f"{status_icon} {device_name}")

                # Column 1: IP address
                ip_address = device.get("ip_address", "-")
                device_item.setText(1, ip_address)

                # Column 2: Status text
                status_text = self._get_status_text(status)
                device_item.setText(2, status_text)

                # Set text color based on status
                status_color = self._get_status_color(status)
                device_item.setForeground(2, QBrush(status_color))

                # Store device ID in item data for later retrieval
                device_item.setData(0, Qt.ItemDataRole.UserRole, device.get("id"))

    def _get_status_icon(self, status: ConnectionStatus) -> str:
        """Get emoji icon for connection status."""
        icons = {
            ConnectionStatus.CONNECTED: "🟢",
            ConnectionStatus.CONNECTING: "🟡",
            ConnectionStatus.DISCONNECTED: "⚪",
            ConnectionStatus.ERROR: "🔴",
        }
        return icons.get(status, "⚪")

    def _get_status_text(self, status: ConnectionStatus) -> str:
        """Get text description for connection status."""
        status_texts = {
            ConnectionStatus.CONNECTED: "已连接",
            ConnectionStatus.CONNECTING: "连接中",
            ConnectionStatus.DISCONNECTED: "未连接",
            ConnectionStatus.ERROR: "错误",
        }
        return status_texts.get(status, "未知")

    def _get_status_color(self, status: ConnectionStatus) -> QColor:
        """Get color for connection status."""
        colors = {
            ConnectionStatus.CONNECTED: QColor("#4CAF50"),  # Green
            ConnectionStatus.CONNECTING: QColor("#FFC107"),  # Amber
            ConnectionStatus.DISCONNECTED: QColor("#9E9E9E"),  # Gray
            ConnectionStatus.ERROR: QColor("#F44336"),  # Red
        }
        return colors.get(status, QColor("#9E9E9E"))

    def _set_busy(self, busy: bool, message: str = ""):
        """
        Set UI busy state.

        Args:
            busy: True to show busy state, False to clear
            message: Status message to display
        """
        self.discover_button.setEnabled(not busy)
        self.connect_button.setEnabled(not busy and self.selected_device_id is not None)
        self.disconnect_button.setEnabled(not busy and self.selected_device_id is not None)
        self.refresh_button.setEnabled(not busy)

        # Emit progress signal to main window
        self.progress_changed.emit(busy)

        if message:
            self.status_message.emit(message)

    async def cleanup(self):
        """Cleanup resources on widget destruction."""
        try:
            # Stop refresh timer
            self.refresh_timer.stop()

            # Shutdown control service
            await self.control_service.shutdown()

            logger.info("DeviceManager cleanup complete")

        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
