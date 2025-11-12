"""Network utilities for device discovery and communication.

This module provides network scanning, device enumeration, and ADB device discovery
functionality for finding Android devices on the local network.
"""

import re
import socket
import subprocess
from typing import List, Optional, Tuple


class NetworkDevice:
    """Represents a discovered network device."""

    def __init__(
        self,
        ip_address: str,
        hostname: Optional[str] = None,
        mac_address: Optional[str] = None,
        port: int = 5555,
    ):
        """Initialize network device.

        Args:
            ip_address: Device IP address
            hostname: Device hostname (optional)
            mac_address: Device MAC address (optional)
            port: ADB port (default: 5555)
        """
        self.ip_address = ip_address
        self.hostname = hostname
        self.mac_address = mac_address
        self.port = port

    def __str__(self) -> str:
        """String representation."""
        parts = [self.ip_address]
        if self.hostname:
            parts.append(f"({self.hostname})")
        return " ".join(parts)

    def __repr__(self) -> str:
        """Debug representation."""
        return (
            f"NetworkDevice(ip={self.ip_address}, "
            f"hostname={self.hostname}, "
            f"mac={self.mac_address}, "
            f"port={self.port})"
        )

    @property
    def adb_address(self) -> str:
        """Get ADB connection address.

        Returns:
            Address in format 'ip:port'
        """
        return f"{self.ip_address}:{self.port}"


def get_local_ip() -> Optional[str]:
    """Get local machine's IP address.

    Returns:
        Local IP address or None if unable to determine
    """
    try:
        # Create a socket to determine local IP
        # This doesn't actually connect, just determines routing
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip: str = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        return None


def get_network_prefix() -> Optional[str]:
    """Get network prefix (first 3 octets) from local IP.

    Returns:
        Network prefix (e.g., '192.168.1') or None
    """
    local_ip = get_local_ip()
    if local_ip:
        parts = local_ip.split(".")
        if len(parts) >= 3:
            return ".".join(parts[:3])
    return None


def is_port_open(host: str, port: int, timeout: float = 1.0) -> bool:
    """Check if a port is open on a host.

    Args:
        host: Host IP address or hostname
        port: Port number to check
        timeout: Connection timeout in seconds

    Returns:
        True if port is open, False otherwise
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception:
        return False


def scan_network_for_devices(
    network_prefix: Optional[str] = None,
    port: int = 5555,
    timeout: float = 0.5,
    max_hosts: int = 254,
) -> List[NetworkDevice]:
    """Scan network for devices with open ADB port.

    Args:
        network_prefix: Network prefix to scan (e.g., '192.168.1')
                       If None, auto-detects from local IP
        port: Port to scan for (default: 5555 for ADB)
        timeout: Connection timeout per host in seconds
        max_hosts: Maximum number of hosts to scan

    Returns:
        List of discovered NetworkDevice objects
    """
    if network_prefix is None:
        network_prefix = get_network_prefix()
        if network_prefix is None:
            return []

    devices: List[NetworkDevice] = []

    for i in range(1, min(max_hosts + 1, 255)):
        ip = f"{network_prefix}.{i}"
        if is_port_open(ip, port, timeout):
            # Try to get hostname
            hostname = None
            try:
                hostname = socket.gethostbyaddr(ip)[0]
            except Exception:
                pass

            device = NetworkDevice(ip_address=ip, hostname=hostname, port=port)
            devices.append(device)

    return devices


def get_adb_devices(adb_path: str) -> List[Tuple[str, str]]:
    """Get list of connected ADB devices.

    Args:
        adb_path: Path to ADB executable

    Returns:
        List of tuples (device_id, device_status)
        Example: [('192.168.1.100:5555', 'device'), ('emulator-5554', 'device')]
    """
    try:
        result = subprocess.run(
            [adb_path, "devices"],
            capture_output=True,
            text=True,
            timeout=5,
        )

        if result.returncode != 0:
            return []

        devices: List[Tuple[str, str]] = []
        lines = result.stdout.strip().split("\n")

        # Skip the first line ("List of devices attached")
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue

            parts = line.split()
            if len(parts) >= 2:
                device_id = parts[0]
                status = parts[1]
                devices.append((device_id, status))

        return devices
    except Exception:
        return []


def parse_adb_device_id(device_id: str) -> Tuple[Optional[str], Optional[int]]:
    """Parse ADB device ID to extract IP and port.

    Args:
        device_id: ADB device identifier (e.g., '192.168.1.100:5555' or 'emulator-5554')

    Returns:
        Tuple of (ip_address, port) or (None, None) if not a network device
    """
    # Pattern for IP:port format
    pattern = r"^(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}):(\d+)$"
    match = re.match(pattern, device_id)

    if match:
        ip = match.group(1)
        port = int(match.group(2))
        return (ip, port)

    return (None, None)


def connect_adb_device(adb_path: str, ip_address: str, port: int = 5555) -> bool:
    """Connect to ADB device over network.

    Args:
        adb_path: Path to ADB executable
        ip_address: Device IP address
        port: ADB port (default: 5555)

    Returns:
        True if connection successful, False otherwise
    """
    try:
        address = f"{ip_address}:{port}"
        result = subprocess.run(
            [adb_path, "connect", address],
            capture_output=True,
            text=True,
            timeout=10,
        )

        # Check if connection was successful
        if result.returncode == 0:
            output = result.stdout.lower()
            return "connected" in output or "already connected" in output

        return False
    except Exception:
        return False


def disconnect_adb_device(adb_path: str, ip_address: str, port: int = 5555) -> bool:
    """Disconnect from ADB device.

    Args:
        adb_path: Path to ADB executable
        ip_address: Device IP address
        port: ADB port (default: 5555)

    Returns:
        True if disconnection successful, False otherwise
    """
    try:
        address = f"{ip_address}:{port}"
        result = subprocess.run(
            [adb_path, "disconnect", address],
            capture_output=True,
            text=True,
            timeout=10,
        )

        return result.returncode == 0
    except Exception:
        return False


def validate_ip_address(ip: str) -> bool:
    """Validate IP address format.

    Args:
        ip: IP address string to validate

    Returns:
        True if valid IPv4 address, False otherwise
    """
    pattern = r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$"
    match = re.match(pattern, ip)

    if not match:
        return False

    # Check each octet is in valid range (0-255)
    for i in range(1, 5):
        octet = int(match.group(i))
        if octet < 0 or octet > 255:
            return False

    return True


def validate_port(port: int) -> bool:
    """Validate port number.

    Args:
        port: Port number to validate

    Returns:
        True if valid port (1-65535), False otherwise
    """
    return 1 <= port <= 65535
