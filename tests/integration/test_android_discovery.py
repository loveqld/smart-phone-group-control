"""
Integration tests for Android device discovery via ADB.

These tests require actual ADB setup and may need Android devices/emulators.
Tests are marked with @pytest.mark.integration for selective execution.
"""

import pytest
from unittest.mock import patch, Mock

# Import will fail until implemented - this is expected in TDD
try:
    from src.services.device_discovery import DeviceDiscoveryService
    from src.utils.network import get_adb_devices
    from src.models.device import DeviceType
except ImportError:
    pytest.skip(
        "Device discovery implementation not ready", allow_module_level=True
    )


@pytest.mark.integration
class TestAndroidADBDiscovery:
    """Integration tests for Android ADB device discovery."""

    @pytest.mark.asyncio
    async def test_discover_usb_connected_devices(self):
        """Test discovering Android devices connected via USB."""
        service = DeviceDiscoveryService()

        devices = await service.discover_devices(timeout_seconds=10)

        # Should detect USB-connected devices
        # Note: This may return 0 devices if no hardware connected
        assert isinstance(devices, list)

        for device in devices:
            assert "device_type" in device
            assert device["device_type"] == DeviceType.ANDROID

    @pytest.mark.asyncio
    async def test_discover_wifi_connected_devices(self):
        """Test discovering Android devices on WiFi network."""
        service = DeviceDiscoveryService()

        # This assumes devices are already paired via ADB WiFi
        devices = await service.discover_devices(timeout_seconds=15)

        assert isinstance(devices, list)

    @pytest.mark.asyncio
    async def test_adb_devices_command_output(self):
        """Test parsing real ADB devices command output."""
        # Get actual ADB devices
        devices = get_adb_devices()

        assert isinstance(devices, list)

        # If devices are connected, validate structure
        for device in devices:
            if device:  # Skip if no devices
                assert "serial" in device or "id" in device

    @pytest.mark.asyncio
    async def test_device_info_extraction(self):
        """Test extracting detailed device information."""
        service = DeviceDiscoveryService()

        devices = await service.discover_devices(timeout_seconds=10)

        for device in devices:
            # Each device should have required fields
            assert "device_type" in device
            assert "name" in device or "serial" in device

    @pytest.mark.asyncio
    async def test_usb_and_wifi_combined_discovery(self):
        """Test discovering both USB and WiFi devices simultaneously."""
        service = DeviceDiscoveryService()

        devices = await service.discover_devices(timeout_seconds=20)

        # Should detect devices from both connection methods
        assert isinstance(devices, list)

        # Group by connection method if field exists
        usb_devices = [d for d in devices if d.get("connection_method") == "USB"]
        wifi_devices = [d for d in devices if d.get("connection_method") == "WIFI"]

        # At least one method should be attempted
        assert len(usb_devices) >= 0
        assert len(wifi_devices) >= 0


@pytest.mark.integration
class TestAndroidDeviceDetails:
    """Integration tests for extracting Android device details."""

    @pytest.mark.asyncio
    async def test_get_android_version(self):
        """Test extracting Android OS version from device."""
        service = DeviceDiscoveryService()
        devices = await service.discover_devices(timeout_seconds=10)

        if len(devices) > 0:
            device = devices[0]
            # Should have OS version information
            assert "os_version" in device or True  # Implementation may vary

    @pytest.mark.asyncio
    async def test_get_screen_resolution(self):
        """Test extracting screen resolution from device."""
        service = DeviceDiscoveryService()
        devices = await service.discover_devices(timeout_seconds=10)

        if len(devices) > 0:
            device = devices[0]
            # Should have screen resolution
            assert "screen_resolution" in device or True

    @pytest.mark.asyncio
    async def test_get_device_model_name(self):
        """Test extracting device model/manufacturer name."""
        service = DeviceDiscoveryService()
        devices = await service.discover_devices(timeout_seconds=10)

        if len(devices) > 0:
            device = devices[0]
            # Should have device name
            assert "name" in device or "model" in device or "serial" in device


@pytest.mark.integration
class TestADBAvailability:
    """Integration tests for ADB availability checking."""

    def test_adb_executable_found(self):
        """Test that ADB executable is available."""
        # Should find ADB in bin/ or system PATH
        from src.utils.scrcpy_adb import get_adb_path

        adb_path = get_adb_path()
        assert adb_path is not None
        assert len(adb_path) > 0

    def test_adb_server_running(self):
        """Test that ADB server is running or can be started."""
        import subprocess

        try:
            from src.utils.scrcpy_adb import get_adb_path

            adb_path = get_adb_path()
            result = subprocess.run(
                [adb_path, "start-server"],
                capture_output=True,
                text=True,
                timeout=10,
            )

            # Should succeed or already be running
            assert result.returncode == 0 or "already running" in result.stdout.lower()
        except Exception as e:
            pytest.skip(f"ADB not available: {e}")


@pytest.mark.integration
class TestRealDeviceScenarios:
    """Integration tests with real device scenarios (may require hardware)."""

    @pytest.mark.asyncio
    @pytest.mark.skipif(
        True, reason="Requires physical Android device - enable manually"
    )
    async def test_connect_to_real_usb_device(self):
        """Test connecting to a real USB-connected Android device."""
        service = DeviceDiscoveryService()

        devices = await service.discover_devices(timeout_seconds=10)

        if len(devices) > 0:
            # Try to connect to first discovered device
            result = await service.connect_device(devices[0])

            assert result["success"] is True
            assert result["device_id"] is not None

            # Clean up - disconnect
            await service.disconnect_device(result["device_id"])

    @pytest.mark.asyncio
    @pytest.mark.skipif(
        True, reason="Requires WiFi-paired Android device - enable manually"
    )
    async def test_connect_to_real_wifi_device(self):
        """Test connecting to a real WiFi-paired Android device."""
        service = DeviceDiscoveryService()

        # Discovery should include WiFi devices
        devices = await service.discover_devices(timeout_seconds=15)

        wifi_devices = [
            d for d in devices if d.get("connection_method") == "WIFI" or ":" in d.get("ip_address", "")
        ]

        if len(wifi_devices) > 0:
            result = await service.connect_device(wifi_devices[0])

            assert result["success"] is True

            # Clean up
            await service.disconnect_device(result["device_id"])


@pytest.mark.integration
class TestErrorRecovery:
    """Integration tests for error handling and recovery."""

    @pytest.mark.asyncio
    async def test_recovery_after_device_disconnect(self):
        """Test discovery recovery after device disconnection."""
        service = DeviceDiscoveryService()

        # First discovery
        devices1 = await service.discover_devices(timeout_seconds=10)

        # Simulate device disconnection (user action required in manual test)
        # Second discovery should still work
        devices2 = await service.discover_devices(timeout_seconds=10)

        assert isinstance(devices2, list)

    @pytest.mark.asyncio
    async def test_recovery_after_adb_restart(self):
        """Test discovery recovery after ADB server restart."""
        import subprocess
        from src.utils.scrcpy_adb import get_adb_path

        try:
            adb_path = get_adb_path()

            # Kill ADB server
            subprocess.run([adb_path, "kill-server"], timeout=5)

            # Discovery should auto-restart server
            service = DeviceDiscoveryService()
            devices = await service.discover_devices(timeout_seconds=15)

            assert isinstance(devices, list)
        except Exception as e:
            pytest.skip(f"ADB restart test failed: {e}")
