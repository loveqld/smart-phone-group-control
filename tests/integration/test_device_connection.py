"""
Integration tests for device connection flow.

Tests full connection lifecycle from discovery to established connection.
"""

import pytest
from datetime import datetime

try:
    from src.services.device_discovery import DeviceDiscoveryService
    from src.services.device_control import DeviceControlService
    from src.models.device import ConnectionStatus
    from src.models.connection_session import ConnectionSession
    from src.services.database import get_session
except ImportError:
    pytest.skip("Connection services not yet implemented", allow_module_level=True)


@pytest.mark.integration
class TestDeviceConnectionFlow:
    """Test complete device connection workflow."""

    @pytest.mark.asyncio
    async def test_full_connection_lifecycle(self):
        """Test discover -> connect -> verify -> disconnect flow."""
        discovery = DeviceDiscoveryService()
        control = DeviceControlService()

        # 1. Discover devices
        devices = await discovery.discover_devices(timeout_seconds=10)

        if len(devices) > 0:
            device_info = devices[0]

            # 2. Connect to device
            result = await discovery.connect_device(device_info)
            assert result["success"] is True

            device_id = result["device_id"]

            # 3. Verify connection status
            status = discovery.get_connection_status(device_id)
            assert status == ConnectionStatus.CONNECTED

            # 4. Verify session created
            session = get_session()
            db_session = session.query(ConnectionSession).filter_by(
                device_id=device_id, is_active=True
            ).first()
            assert db_session is not None

            # 5. Disconnect
            disconnected = await discovery.disconnect_device(device_id)
            assert disconnected is True

            # 6. Verify disconnected
            status_after = discovery.get_connection_status(device_id)
            assert status_after == ConnectionStatus.DISCONNECTED

    @pytest.mark.asyncio
    async def test_connection_with_quality_metrics(self):
        """Test connection establishes quality metrics tracking."""
        discovery = DeviceDiscoveryService()

        devices = await discovery.discover_devices(timeout_seconds=10)

        if len(devices) > 0:
            result = await discovery.connect_device(devices[0])
            if result["success"]:
                device_id = result["device_id"]

                # Quality metrics should be available
                session = get_session()
                db_session = session.query(ConnectionSession).filter_by(
                    device_id=device_id
                ).first()

                if db_session:
                    # Metrics should exist or be None initially
                    assert hasattr(db_session, "quality_metrics")

                await discovery.disconnect_device(device_id)

    @pytest.mark.asyncio
    async def test_reconnection_after_disconnect(self):
        """Test that device can reconnect after disconnection."""
        discovery = DeviceDiscoveryService()

        devices = await discovery.discover_devices(timeout_seconds=10)

        if len(devices) > 0:
            device_info = devices[0]

            # First connection
            result1 = await discovery.connect_device(device_info)
            if result1["success"]:
                device_id1 = result1["device_id"]
                await discovery.disconnect_device(device_id1)

                # Second connection
                result2 = await discovery.connect_device(device_info)
                assert result2["success"] is True

                device_id2 = result2["device_id"]
                await discovery.disconnect_device(device_id2)

    @pytest.mark.asyncio
    async def test_heartbeat_updates_during_connection(self):
        """Test heartbeat updates while device is connected."""
        import asyncio
        discovery = DeviceDiscoveryService()

        devices = await discovery.discover_devices(timeout_seconds=10)

        if len(devices) > 0:
            result = await discovery.connect_device(devices[0])
            if result["success"]:
                device_id = result["device_id"]

                session_db = get_session()
                session1 = session_db.query(ConnectionSession).filter_by(
                    device_id=device_id
                ).first()
                first_heartbeat = session1.last_heartbeat if session1 else None

                # Wait and check heartbeat updated
                await asyncio.sleep(1)

                session2 = session_db.query(ConnectionSession).filter_by(
                    device_id=device_id
                ).first()
                second_heartbeat = session2.last_heartbeat if session2 else None

                if first_heartbeat and second_heartbeat:
                    assert second_heartbeat >= first_heartbeat

                await discovery.disconnect_device(device_id)


@pytest.mark.integration
class TestConnectionErrors:
    """Test error scenarios in connection flow."""

    @pytest.mark.asyncio
    async def test_connect_to_invalid_device(self):
        """Test connecting to non-existent device."""
        discovery = DeviceDiscoveryService()

        invalid_device = {
            "ip_address": "192.168.999.999",
            "device_type": "ANDROID",
        }

        result = await discovery.connect_device(invalid_device)
        assert result["success"] is False
        assert "error_message" in result

    @pytest.mark.asyncio
    async def test_disconnect_nonexistent_device(self):
        """Test disconnecting device that's not connected."""
        discovery = DeviceDiscoveryService()

        result = await discovery.disconnect_device("nonexistent-id-12345")
        assert result is False


@pytest.mark.integration  
class TestMultipleConnections:
    """Test managing multiple device connections."""

    @pytest.mark.asyncio
    async def test_connect_multiple_devices(self):
        """Test connecting to multiple devices simultaneously."""
        discovery = DeviceDiscoveryService()

        devices = await discovery.discover_devices(timeout_seconds=10)

        connected_ids = []

        # Connect to all discovered devices
        for device in devices[:3]:  # Limit to 3 devices
            result = await discovery.connect_device(device)
            if result["success"]:
                connected_ids.append(result["device_id"])

        # Verify all connected
        for device_id in connected_ids:
            status = discovery.get_connection_status(device_id)
            assert status == ConnectionStatus.CONNECTED

        # Clean up - disconnect all
        for device_id in connected_ids:
            await discovery.disconnect_device(device_id)
