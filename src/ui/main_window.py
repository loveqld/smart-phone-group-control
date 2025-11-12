"""
Main application window.

Displays device list, device wall, and log panel with complete layout and menu system.
"""

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QMessageBox,
    QTextEdit,
    QLabel,
    QScrollArea,
    QFrame,
    QStatusBar,
    QProgressBar,
)
from PySide6.QtCore import Qt, Signal, QTimer, QThread, Slot
from PySide6.QtGui import QAction

from src.ui.device_manager import DeviceManager
from src.utils.first_run import check_tools, get_tool_info
from src.utils.logging import get_logger

logger = get_logger(__name__)


class StatusUpdateWorker(QThread):
    """Background worker for status bar updates to avoid UI blocking."""

    # Signals for thread-safe UI updates
    status_ready = Signal(dict)  # Emits status dict when ready

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = True

    def run(self):
        """Execute status checks in background thread."""
        if not self._running:
            return

        status_data: dict[str, bool | str | int | float | None] = {}

        # Database status
        try:
            from src.services.database import get_database_service

            status_data["db_ok"] = get_database_service().check_connection()
        except Exception:
            status_data["db_ok"] = False

        # Network (local IP)
        try:
            from src.utils.network import get_local_ip

            status_data["ip"] = get_local_ip() or "-"
        except Exception:
            status_data["ip"] = "-"

        # ADB devices count
        try:
            info = get_tool_info()
            if info.get("adb", {}).get("found"):
                from src.utils.network import get_adb_devices

                adb_path = info["adb"].get("path") or info["adb"].get("executable") or "adb"
                devices = get_adb_devices(adb_path)
                status_data["adb_count"] = len(devices)
            else:
                status_data["adb_count"] = None
        except Exception:
            status_data["adb_count"] = None

        # System resources
        try:
            import psutil

            status_data["memory_percent"] = psutil.virtual_memory().percent
            status_data["cpu_percent"] = psutil.cpu_percent(interval=0.1)
        except Exception:
            status_data["memory_percent"] = None
            status_data["cpu_percent"] = None

        # Emit results
        if self._running:
            self.status_ready.emit(status_data)

    def stop(self):
        """Stop the worker thread."""
        self._running = False


class DeviceWallWidget(QScrollArea):
    """Center area displaying device screen tiles in a grid."""

    def __init__(self):
        super().__init__()
        self.setStyleSheet("background-color: #1e1e1e;")
        self.setWidgetResizable(True)
        self._init_ui()

    def _init_ui(self):
        """Initialize device wall UI."""
        # Container widget for tiles
        container = QWidget()
        layout = QVBoxLayout()
        container.setLayout(layout)

        # Placeholder
        placeholder = QLabel("设备屏幕墙区域\n\n连接设备后将显示设备屏幕")
        placeholder.setStyleSheet("font-size: 16px; color: #888; padding: 50px;")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(placeholder)

        self.setWidget(container)


class LogPanel(QFrame):
    """Bottom panel for application logs."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(150)
        self.setMaximumHeight(400)
        self.setStyleSheet("background-color: #252526;")
        self._init_ui()

    def _init_ui(self):
        """Initialize log panel UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header with title and controls
        header = QWidget()
        header.setStyleSheet("background-color: #2d2d30; padding: 5px;")
        header_layout = QHBoxLayout()
        header.setLayout(header_layout)

        title = QLabel("日志")
        title.setStyleSheet("color: white; font-weight: bold;")
        header_layout.addWidget(title)
        header_layout.addStretch()

        layout.addWidget(header)

        # Log text area
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet(
            "background-color: #1e1e1e; color: #cccccc; "
            "border: none; font-family: monospace; font-size: 11px;"
        )
        layout.addWidget(self.log_text)

    def append_log(self, message: str, level: str = "INFO"):
        """Append log message to panel.

        Args:
            message: Log message to append
            level: Log level (DEBUG, INFO, WARNING, ERROR)
        """
        color_map = {
            "DEBUG": "#888888",
            "INFO": "#cccccc",
            "WARNING": "#ffaa00",
            "ERROR": "#ff4444",
            "CRITICAL": "#ff0000",
        }
        color = color_map.get(level, "#cccccc")

        from datetime import datetime

        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted = (
            f'<span style="color: #888888;">[{timestamp}]</span> '
            f'<span style="color: {color};">[{level}]</span> '
            f'<span style="color: #cccccc;">{message}</span>'
        )

        self.log_text.append(formatted)

    def clear_logs(self):
        """Clear all logs."""
        self.log_text.clear()


class MainWindow(QMainWindow):
    """
    Main application window.

    Layout:
    - Menu bar with File, View, Devices, Scripts, Help menus
    - Left panel: Device list and groups
    - Center: Device wall (grid of device tiles)
    - Bottom: Log panel
    """

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Smart Phone Group Control")
        self.setMinimumSize(1200, 800)

        # Initialize UI components first
        self._init_ui()
        self._create_menu_bar()

        # Check for required tools on first run
        self._check_required_tools()

        logger.info("Main window initialized")

    def _init_ui(self):
        """Initialize the user interface."""
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        central.setLayout(layout)

        # Main horizontal splitter (left panel | center area)
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left panel - Device Manager (replaces old device list placeholder)
        self.device_manager = DeviceManager()
        self.device_manager.device_connected.connect(self._on_device_connected)
        self.device_manager.device_disconnected.connect(self._on_device_disconnected)
        self.device_manager.status_message.connect(self._on_device_manager_status)
        self.device_manager.progress_changed.connect(self._on_progress_changed)
        main_splitter.addWidget(self.device_manager)

        # Center area - device wall
        self.device_wall = DeviceWallWidget()
        main_splitter.addWidget(self.device_wall)

        # Set splitter sizes (left: 30%, center: 70%)
        main_splitter.setSizes([360, 840])

        # Vertical splitter for main content and log panel
        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter.addWidget(main_splitter)

        # Bottom log panel
        self.log_panel = LogPanel()
        vertical_splitter.addWidget(self.log_panel)

        # Set vertical splitter sizes (main: 70%, log: 30%)
        vertical_splitter.setSizes([560, 240])

        layout.addWidget(vertical_splitter)

        # Initial log message
        self.log_panel.append_log("应用程序启动", "INFO")

        # Status bar
        self._init_status_bar()
        self.update_status_bar()

        # Periodic status refresh (every 30s)
        self._status_timer = QTimer(self)
        self._status_timer.setInterval(30_000)
        self._status_timer.timeout.connect(self.update_status_bar)
        self._status_timer.start()

    def _create_menu_bar(self):
        """Create application menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("文件(&F)")

        file_menu.addSeparator()

        settings_action = QAction("设置(&S)", self)
        settings_action.setShortcut("Ctrl+,")
        settings_action.triggered.connect(self._on_settings)
        file_menu.addAction(settings_action)

        file_menu.addSeparator()

        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("视图(&V)")

        toggle_log_action = QAction("显示/隐藏日志面板(&L)", self)
        toggle_log_action.setShortcut("Ctrl+L")
        toggle_log_action.triggered.connect(self._on_toggle_log_panel)
        view_menu.addAction(toggle_log_action)

        clear_log_action = QAction("清空日志(&C)", self)
        clear_log_action.triggered.connect(self.log_panel.clear_logs)
        view_menu.addAction(clear_log_action)

        # Devices menu
        devices_menu = menubar.addMenu("设备(&D)")

        refresh_action = QAction("刷新设备列表(&R)", self)
        refresh_action.setShortcut("Ctrl+R")
        refresh_action.triggered.connect(self._on_refresh_devices)
        devices_menu.addAction(refresh_action)

        scan_action = QAction("扫描网络设备(&S)", self)
        scan_action.setShortcut("Ctrl+N")
        scan_action.triggered.connect(self._on_scan_network)
        devices_menu.addAction(scan_action)

        connect_action = QAction("连接设备(&C)", self)
        connect_action.setShortcut("Ctrl+D")
        connect_action.triggered.connect(self._on_connect_device)
        devices_menu.addAction(connect_action)

        devices_menu.addSeparator()

        group_action = QAction("创建分组(&G)", self)
        group_action.triggered.connect(self._on_create_group)
        devices_menu.addAction(group_action)

        # Scripts menu
        scripts_menu = menubar.addMenu("脚本(&S)")

        new_script_action = QAction("新建脚本(&N)", self)
        new_script_action.setShortcut("Ctrl+Shift+N")
        new_script_action.triggered.connect(self._on_new_script)
        scripts_menu.addAction(new_script_action)

        run_script_action = QAction("运行脚本(&R)", self)
        run_script_action.setShortcut("F5")
        run_script_action.triggered.connect(self._on_run_script)
        scripts_menu.addAction(run_script_action)

        # Help menu
        help_menu = menubar.addMenu("帮助(&H)")

        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)

        check_updates_action = QAction("检查更新(&U)", self)
        check_updates_action.triggered.connect(self._on_check_updates)
        help_menu.addAction(check_updates_action)

    # Menu action handlers (stubs for now, will be implemented later)

    @Slot(str)
    def _on_device_connected(self, device_id: str):
        """Handle device connected event."""
        self.log_panel.append_log(f"设备已连接: {device_id}", "INFO")
        self.update_status_bar()

    @Slot(str)
    def _on_device_disconnected(self, device_id: str):
        """Handle device disconnected event."""
        self.log_panel.append_log(f"设备已断开: {device_id}", "INFO")
        self.update_status_bar()

    @Slot(str)
    def _on_device_manager_status(self, message: str):
        """Handle status message from device manager."""
        self._status_message.setText(message)

    @Slot(bool)
    def _on_progress_changed(self, busy: bool):
        """Handle progress state change from device manager."""
        self._status_progress.setVisible(busy)

    def _on_refresh_devices(self):
        """Refresh device list."""
        self.log_panel.append_log("刷新设备列表...", "INFO")
        # Trigger DeviceManager refresh (sync version)
        self.device_manager._refresh_device_list_sync()

    def _on_settings(self):
        """Open settings dialog."""
        self.log_panel.append_log("打开设置对话框（待实现）", "INFO")

    def _on_toggle_log_panel(self):
        """Toggle log panel visibility."""
        visible = self.log_panel.isVisible()
        self.log_panel.setVisible(not visible)

    def _on_scan_network(self):
        """Scan network for devices."""
        self.log_panel.append_log("扫描网络设备...", "INFO")
        # Trigger DeviceManager discovery (will use QTimer internally)
        self.device_manager._on_discover_clicked()

    def _on_connect_device(self):
        """Connect to selected device."""
        if self.device_manager.selected_device_id:
            self.log_panel.append_log("连接设备...", "INFO")
            # Trigger DeviceManager connection (will use QTimer internally)
            self.device_manager._on_connect_clicked()
        else:
            self.log_panel.append_log("请先选择设备", "WARNING")

    def _on_create_group(self):
        """Create device group."""
        self.log_panel.append_log("创建设备分组（待实现）", "INFO")

    def _on_new_script(self):
        """Create new script."""
        self.log_panel.append_log("新建脚本（待实现）", "INFO")

    def _on_run_script(self):
        """Run script."""
        self.log_panel.append_log("运行脚本（待实现）", "INFO")
        self.set_busy("运行脚本…")
        QTimer.singleShot(1000, self.clear_busy)

    def _on_about(self):
        """Show about dialog."""
        try:
            from src.utils.config import get_config

            config = get_config()
            app_name = config.app_name
            app_version = config.app_version
        except Exception:
            # Fallback if config not initialized
            app_name = "Smart Phone Group Control"
            app_version = "0.1.0"

        QMessageBox.about(
            self,
            "关于",
            f"<h3>{app_name}</h3>"
            f"<p>版本: {app_version}</p>"
            f"<p>智能手机群控工具</p>"
            f"<p>支持 Android 设备的批量管理和自动化操作</p>",
        )

    def _on_check_updates(self):
        """Check for updates."""
        self.log_panel.append_log("检查更新（待实现）", "INFO")

    # ----------------------
    # Status bar management
    # ----------------------

    def _init_status_bar(self) -> None:
        """Initialize bottom status bar with system indicators."""
        status_bar = QStatusBar(self)
        status_bar.setStyleSheet("background-color: #2d2d30; color: #cccccc;")
        self.setStatusBar(status_bar)

        # Message area
        self._status_message = QLabel("就绪")
        self._status_message.setStyleSheet("padding: 2px 6px;")
        status_bar.addWidget(self._status_message, 1)

        # Progress (hidden by default)
        self._status_progress = QProgressBar()
        self._status_progress.setFixedWidth(140)
        self._status_progress.setRange(0, 0)  # busy/indeterminate
        self._status_progress.setVisible(False)
        status_bar.addPermanentWidget(self._status_progress)

        # System resource indicators
        self._status_memory = QLabel("内存: -")
        self._status_cpu = QLabel("CPU: -")

        # Indicators
        self._status_db = QLabel("DB: -")
        self._status_net = QLabel("IP: -")
        self._status_adb = QLabel("ADB: -")

        for w in (
            self._status_memory,
            self._status_cpu,
            self._status_db,
            self._status_net,
            self._status_adb,
        ):
            w.setStyleSheet("padding: 0 8px;")
            status_bar.addPermanentWidget(w)

    def set_status_message(self, message: str, timeout_ms: int | None = None) -> None:
        """Set status text (optionally clear after timeout)."""
        self._status_message.setText(message)
        if timeout_ms is not None:
            QTimer.singleShot(timeout_ms, lambda: self._status_message.setText("就绪"))

    def set_busy(self, message: str = "正在处理…") -> None:
        """Enter busy state with indeterminate progress."""
        self._status_progress.setVisible(True)
        self.set_status_message(message)

    def clear_busy(self) -> None:
        """Exit busy state."""
        self._status_progress.setVisible(False)
        self.set_status_message("就绪")

    def update_status_bar(self) -> None:
        """Refresh DB, network and ADB indicators (non-blocking)."""
        # Start background worker thread
        worker = StatusUpdateWorker(self)
        worker.status_ready.connect(self._apply_status_update)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _apply_status_update(self, status_data: dict) -> None:
        """Apply status updates from background thread (runs in main thread)."""
        # Database status
        db_ok = status_data.get("db_ok", False)
        self._status_db.setText(f"DB: {'OK' if db_ok else 'ERR'}")

        # Network IP
        ip = status_data.get("ip", "-")
        self._status_net.setText(f"IP: {ip}")

        # ADB devices count
        adb_count = status_data.get("adb_count")
        if adb_count is not None:
            self._status_adb.setText(f"ADB: {adb_count}")
        else:
            self._status_adb.setText("ADB: -")

        # Memory usage
        memory_percent = status_data.get("memory_percent")
        if memory_percent is not None:
            self._status_memory.setText(f"内存: {memory_percent:.1f}%")
        else:
            self._status_memory.setText("内存: -")

        # CPU usage
        cpu_percent = status_data.get("cpu_percent")
        if cpu_percent is not None:
            self._status_cpu.setText(f"CPU: {cpu_percent:.1f}%")
        else:
            self._status_cpu.setText("CPU: -")

    def _check_required_tools(self):
        """
        Check if required tools (scrcpy, adb) are available.
        Prompt user to download if missing.
        """
        scrcpy_found, adb_found = check_tools()

        if not scrcpy_found or not adb_found:
            missing_tools = []
            if not scrcpy_found:
                missing_tools.append("scrcpy")
            if not adb_found:
                missing_tools.append("adb")

            # Show setup dialog
            self._show_tool_setup_dialog(missing_tools)

    def _show_tool_setup_dialog(self, missing_tools: list):
        """
        Show dialog for setting up missing tools.

        Args:
            missing_tools: List of missing tool names
        """
        from src.ui.widgets.tool_setup_dialog import ToolSetupDialog

        dialog = ToolSetupDialog(missing_tools, self)
        result = dialog.exec()

        if result == ToolSetupDialog.DialogCode.Rejected:
            # User cancelled, show warning
            reply = QMessageBox.warning(
                self,
                "缺少必需工具",
                "应用程序需要 scrcpy 和 adb 才能正常工作。\n\n"
                "没有这些工具，部分功能将无法使用。\n\n"
                "是否继续启动？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if reply == QMessageBox.StandardButton.No:
                # Exit application
                import sys

                sys.exit(0)
        else:
            # Tools setup successful, verify
            info = get_tool_info()

            if info["scrcpy"]["found"] and info["adb"]["found"]:
                QMessageBox.information(
                    self,
                    "设置完成",
                    f"工具已成功安装:\n\n"
                    f"scrcpy {info['scrcpy']['version']}\n"
                    f"adb {info['adb']['version']}",
                )
            else:
                # Something went wrong
                QMessageBox.warning(
                    self, "设置未完成", "部分工具未能成功安装，部分功能可能无法使用。"
                )
