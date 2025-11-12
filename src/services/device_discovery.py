"""
DeviceDiscoveryService - handles device discovery and connection management.

Implements device discovery via ADB for Android devices, supporting both
USB and WiFi connections.
"""

import asyncio
import logging
import secrets
from typing import Dict, List, Optional
from datetime import datetime

from src.models.device import Device, DeviceType, ConnectionStatus
from src.models.connection_session import ConnectionSession, ConnectionMethod
from src.services.database import DatabaseService
from src.utils.network import (
    get_adb_devices,
    get_local_ip,
    connect_adb_device,
    disconnect_adb_device,
)
from src.utils.config import get_config
from src.utils.exceptions import DeviceConnectionError

logger = logging.getLogger(__name__)


class DiscoveredDevice:
    """Represents a discovered device with metadata."""

    def __init__(
        self,
        ip_address: str,
        mac_address: str,
        device_type: DeviceType,
        name: str,
        os_version: str,
        screen_resolution: str,
        capabilities: Optional[Dict] = None,
    ):
        self.ip_address = ip_address
        self.mac_address = mac_address
        self.device_type = device_type
        self.name = name
        self.os_version = os_version
        self.screen_resolution = screen_resolution
        self.capabilities = capabilities or {}


class ConnectionResult:
    """Result of device connection attempt."""

    def __init__(
        self,
        success: bool,
        device_id: Optional[str] = None,
        session_token: Optional[str] = None,
        error_message: Optional[str] = None,
        connection_method: str = "WIFI",
    ):
        self.success = success
        self.device_id = device_id
        self.session_token = session_token
        self.error_message = error_message
        self.connection_method = connection_method

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "device_id": self.device_id,
            "session_token": self.session_token,
            "error_message": self.error_message,
            "connection_method": self.connection_method,
        }


class DeviceDiscoveryService:
    """
    Service for discovering and connecting to devices.

    Handles device discovery via ADB, connection establishment,
    and connection status management.
    """

    def __init__(self, db_service: Optional[DatabaseService] = None):
        """
        Initialize device discovery service.

        Args:
            db_service: Database service instance for persistence
        """
        if db_service is None:
            # Create default database service
            config = get_config()
            db_url = f"sqlite:///{config.database_path}"
            db_service = DatabaseService(database_url=db_url)
            db_service.initialize()

        self.db_service = db_service
        self._connected_devices: Dict[str, Device] = {}
        self._active_sessions: Dict[str, ConnectionSession] = {}

        # Get ADB path from config
        config = get_config()
        self._adb_path = config.adb_path

    async def discover_devices(self, timeout_seconds: int = 10) -> List[Dict[str, str]]:
        """
        Discover devices on local network.

        Args:
            timeout_seconds: Maximum time to wait for discovery

        Returns:
            List of discovered device information dictionaries
        """
        try:
            # Use asyncio to run discovery with timeout
            devices = await asyncio.wait_for(self._scan_adb_devices(), timeout=timeout_seconds)
            return devices
        except asyncio.TimeoutError:
            logger.warning(f"Device discovery timed out after {timeout_seconds}s")
            return []
        except Exception as e:
            logger.error(f"Device discovery failed: {e}")
            raise DeviceConnectionError(f"Discovery failed: {e}")

    async def _scan_adb_devices(self) -> List[Dict[str, str]]:
        """
        Scan for ADB devices (USB and WiFi).

        Returns:
            List of discovered device dictionaries
        """
        discovered = []

        try:
            # Get ADB devices
            adb_devices = get_adb_devices(self._adb_path)

            for device_info in adb_devices:
                # Extract device information - device_info is a tuple (serial, status)
                device_dict = await self._extract_device_info(device_info)
                if device_dict:
                    discovered.append(device_dict)

            logger.info(f"Discovered {len(discovered)} device(s)")
            return discovered

        except Exception as e:
            logger.error(f"ADB scan failed: {e}")
            return []

    async def _extract_device_info(self, device_info: tuple[str, str]) -> Optional[Dict]:
        """
        Extract detailed device information.

        Args:
            device_info: Tuple of (serial, status) from ADB

        Returns:
            Complete device information dictionary
        """
        try:
            serial, status = device_info
            device_id = serial

            # Determine connection method
            connection_method = "USB"
            if ":" in serial:  # Network device (IP:port)
                connection_method = "WIFI"

            # Get device properties via ADB
            device_name = await self._get_device_property(device_id, "ro.product.model")
            os_version = await self._get_device_property(device_id, "ro.build.version.release")
            resolution = await self._get_screen_resolution(device_id)

            # Build device dictionary
            device_dict = {
                "serial": serial,
                "device_id": device_id,
                "device_type": DeviceType.ANDROID,
                "name": device_name or serial,
                "os_version": f"Android {os_version}" if os_version else "Android",
                "screen_resolution": resolution or "Unknown",
                "ip_address": serial.split(":")[0] if ":" in serial else get_local_ip(),
                "mac_address": await self._get_mac_address(device_id),
                "connection_method": connection_method,
            }

            return device_dict

        except Exception as e:
            logger.warning(f"Failed to extract device info: {e}")
            return None

    async def _get_device_property(self, device_id: str, property_name: str) -> Optional[str]:
        """Get device property via ADB."""
        try:
            import subprocess

            result = subprocess.run(
                [self._adb_path, "-s", device_id, "shell", "getprop", property_name],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0:
                return result.stdout.strip()
            return None
        except Exception:
            return None

    async def _get_screen_resolution(self, device_id: str) -> Optional[str]:
        """Get device screen resolution."""
        try:
            import subprocess

            result = subprocess.run(
                [self._adb_path, "-s", device_id, "shell", "wm", "size"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0:
                # Parse output like "Physical size: 1080x2400"
                import re

                match = re.search(r"(\d+)x(\d+)", result.stdout)
                if match:
                    return f"{match.group(1)}x{match.group(2)}"
            return None
        except Exception:
            return None

    async def _get_mac_address(self, device_id: str) -> Optional[str]:
        """Get device MAC address."""
        try:
            import subprocess

            result = subprocess.run(
                [
                    self._adb_path,
                    "-s",
                    device_id,
                    "shell",
                    "cat /sys/class/net/wlan0/address",
                ],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0:
                mac = result.stdout.strip()
                if mac and len(mac) == 17:  # Valid MAC format
                    return mac.upper()
            return None
        except Exception:
            return None

    async def connect_device(self, device_info: Dict) -> Dict:
        """
        Establish connection to a device.

        Args:
            device_info: Device information dictionary

        Returns:
            Connection result dictionary
        """
        try:
            # Check if device already connected
            device_id = device_info.get("device_id") or device_info.get("serial")
            if device_id in self._connected_devices:
                logger.info(f"Device {device_id} already connected")
                existing_device = self._connected_devices[device_id]
                existing_session = self._active_sessions.get(device_id)

                return {
                    "success": True,
                    "device_id": existing_device.id,
                    "session_token": (existing_session.session_token if existing_session else None),
                    "error_message": None,
                    "connection_method": device_info.get("connection_method", "WIFI"),
                }

            # Create or retrieve device from database
            device = await self._create_or_update_device(device_info)

            # Establish connection
            success = await self._establish_connection(device, device_info)

            if success:
                # Create session
                session = await self._create_session(device, device_info)

                # Store in cache
                if device.id is not None:
                    self._connected_devices[device.id] = device
                    self._active_sessions[device.id] = session

                # Update device status
                device.connection_status = ConnectionStatus.CONNECTED
                device.update_heartbeat()

                with self.db_service.get_session() as db_session:
                    db_session.merge(device)
                    db_session.commit()

                logger.info(f"Successfully connected to device {device.name}")

                return {
                    "success": True,
                    "device_id": device.id,
                    "session_token": session.session_token,
                    "error_message": None,
                    "connection_method": device_info.get("connection_method", "WIFI"),
                }
            else:
                device.connection_status = ConnectionStatus.ERROR
                with self.db_service.get_session() as db_session:
                    db_session.merge(device)
                    db_session.commit()

                error_msg = f"Failed to establish connection to {device.name}"
                logger.error(error_msg)

                return {
                    "success": False,
                    "device_id": device.id,
                    "session_token": None,
                    "error_message": error_msg,
                    "connection_method": device_info.get("connection_method", "WIFI"),
                }

        except Exception as e:
            logger.error(f"Connection failed: {e}")
            raise DeviceConnectionError(f"Connection failed: {e}")

    async def _create_or_update_device(self, device_info: Dict) -> Device:
        """Create or update device in database."""
        # Check if device exists by serial/MAC
        mac = device_info.get("mac_address")
        serial = device_info.get("serial")

        with self.db_service.get_session() as session:
            existing_device = None
            if mac:
                existing_device = session.query(Device).filter_by(mac_address=mac).first()
            elif serial:
                existing_device = session.query(Device).filter_by(name=serial).first()

            if existing_device:
                # Update existing device
                existing_device.ip_address = device_info.get("ip_address")
                existing_device.os_version = device_info.get("os_version")
                existing_device.screen_resolution = device_info.get("screen_resolution")
                existing_device.connection_status = ConnectionStatus.CONNECTING
                session.commit()
                session.refresh(existing_device)
                return existing_device
            else:
                # Create new device
                device = Device(
                    name=device_info.get("name", serial),
                    device_type=device_info.get("device_type", DeviceType.ANDROID),
                    ip_address=device_info.get("ip_address"),
                    mac_address=mac,
                    screen_resolution=device_info.get("screen_resolution"),
                    os_version=device_info.get("os_version"),
                    connection_status=ConnectionStatus.CONNECTING,
                )
                session.add(device)
                session.commit()
                session.refresh(device)
                return device

    async def _establish_connection(self, device: Device, device_info: Dict) -> bool:
        """Establish ADB connection to device."""
        try:
            connection_method = device_info.get("connection_method", "WIFI")

            if connection_method == "WIFI":
                # Network connection - ensure ADB is connected
                ip = device_info.get("ip_address")
                if ip and ":" in device_info.get("serial", ""):
                    # Already connected via WiFi
                    return True
                elif ip:
                    # Try to connect
                    return connect_adb_device(self._adb_path, ip, 5555)
            else:
                # USB connection - already connected
                return True

            return False
        except Exception as e:
            logger.error(f"Failed to establish connection: {e}")
            return False

    async def _create_session(self, device: Device, device_info: Dict) -> ConnectionSession:
        """Create connection session."""
        # Generate secure session token
        session_token = secrets.token_hex(32)  # 64 character hex string

        # Determine connection method
        method_str = device_info.get("connection_method", "WIFI")
        connection_method = ConnectionMethod.USB if method_str == "USB" else ConnectionMethod.WIFI

        # Create session
        conn_session = ConnectionSession(
            device_id=device.id,
            session_token=session_token,
            connection_method=connection_method,
            is_active=True,
            encryption_enabled=False,
        )

        with self.db_service.get_session() as db_session:
            db_session.add(conn_session)
            db_session.commit()
            db_session.refresh(conn_session)

        return conn_session

    async def disconnect_device(self, device_id: str) -> bool:
        """
        Disconnect from device.

        Args:
            device_id: Device UUID

        Returns:
            True if disconnection successful
        """
        try:
            with self.db_service.get_session() as session:
                # Find device
                device = session.query(Device).filter_by(id=device_id).first()

                if not device:
                    logger.warning(f"Device {device_id} not found")
                    return False

                # Find active session
                conn_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                # Close ADB connection if network device
                if device.ip_address and ":" in str(device.ip_address):
                    disconnect_adb_device(self._adb_path, device.ip_address)

                # Update device status
                device.connection_status = ConnectionStatus.DISCONNECTED

                # Deactivate session
                if conn_session:
                    conn_session.deactivate()

                session.commit()

            # Remove from cache
            serial = None
            for key, cached_device in list(self._connected_devices.items()):
                if cached_device.id == device_id:
                    serial = key
                    break

            if serial:
                self._connected_devices.pop(serial, None)
                self._active_sessions.pop(serial, None)

            logger.info(f"Disconnected from device")
            return True

        except Exception as e:
            logger.error(f"Failed to disconnect device: {e}")
            return False

    def get_connection_status(self, device_id: str) -> ConnectionStatus:
        """
        Get current connection status of device.

        Args:
            device_id: Device UUID

        Returns:
            Connection status
        """
        try:
            with self.db_service.get_session() as session:
                device = session.query(Device).filter_by(id=device_id).first()

                if device:
                    return device.connection_status
                else:
                    return ConnectionStatus.DISCONNECTED

        except Exception:
            return ConnectionStatus.ERROR

    def get_connected_devices(self) -> List[Device]:
        """Get list of all connected devices."""
        return list(self._connected_devices.values())

    def filter_devices(
        self, devices: List[Dict], device_type: Optional[DeviceType] = None
    ) -> List[Dict]:
        """Filter devices by type."""
        if device_type is None:
            return devices

        return [d for d in devices if d.get("device_type") == device_type]

    def check_adb_available(self) -> bool:
        """Check if ADB is available."""
        return self._adb_path is not None and len(self._adb_path) > 0
