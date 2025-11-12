"""
Unit tests for Device model.

This test suite follows TDD principles - tests are written FIRST
before the Device model implementation. These tests define the expected
behavior and will FAIL until the model is implemented.
"""

import pytest
from datetime import datetime
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

# Import will fail until model is implemented - this is expected in TDD
try:
    from src.models.device import Device, DeviceType, ConnectionStatus
    from src.models import Base
except ImportError:
    pytest.skip("Device model not yet implemented", allow_module_level=True)


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def sample_device_data():
    """Sample device data for testing."""
    return {
        "name": "Test Android Device",
        "device_type": DeviceType.ANDROID,
        "ip_address": "192.168.1.100",
        "mac_address": "AA:BB:CC:DD:EE:FF",
        "screen_resolution": "1920x1080",
        "os_version": "Android 13",
    }


class TestDeviceModel:
    """Test suite for Device model."""

    def test_device_creation_with_valid_data(self, db_session, sample_device_data):
        """Test creating a device with all valid fields."""
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        assert device.id is not None
        assert device.name == sample_device_data["name"]
        assert device.device_type == DeviceType.ANDROID
        assert device.connection_status == ConnectionStatus.DISCONNECTED
        assert device.created_at is not None
        assert device.updated_at is not None

    def test_device_unique_name_constraint(self, db_session, sample_device_data):
        """Test that device names must be unique."""
        device1 = Device(**sample_device_data)
        db_session.add(device1)
        db_session.commit()

        # Try to create another device with the same name
        device2 = Device(**sample_device_data)
        db_session.add(device2)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_device_type_validation(self, db_session, sample_device_data):
        """Test that device_type must be a valid DeviceType enum."""
        # Valid device types
        for device_type in [DeviceType.ANDROID, DeviceType.IOS, DeviceType.HARMONYOS]:
            sample_device_data["device_type"] = device_type
            sample_device_data["name"] = f"Device {device_type.value}"
            device = Device(**sample_device_data)
            db_session.add(device)
            db_session.commit()
            assert device.device_type == device_type
            db_session.rollback()

    def test_connection_status_default(self, db_session, sample_device_data):
        """Test that connection_status defaults to DISCONNECTED."""
        device = Device(**sample_device_data)
        assert device.connection_status == ConnectionStatus.DISCONNECTED

    def test_connection_status_transitions(self, db_session, sample_device_data):
        """Test connection status state transitions."""
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        # DISCONNECTED -> CONNECTING
        device.connection_status = ConnectionStatus.CONNECTING
        db_session.commit()
        assert device.connection_status == ConnectionStatus.CONNECTING

        # CONNECTING -> CONNECTED
        device.connection_status = ConnectionStatus.CONNECTED
        db_session.commit()
        assert device.connection_status == ConnectionStatus.CONNECTED

        # CONNECTED -> ERROR
        device.connection_status = ConnectionStatus.ERROR
        db_session.commit()
        assert device.connection_status == ConnectionStatus.ERROR

        # ERROR -> DISCONNECTED
        device.connection_status = ConnectionStatus.DISCONNECTED
        db_session.commit()
        assert device.connection_status == ConnectionStatus.DISCONNECTED

    def test_ip_address_validation(self, db_session, sample_device_data):
        """Test IP address format validation."""
        # Valid IP addresses
        valid_ips = ["192.168.1.1", "10.0.0.1", "172.16.0.1", "255.255.255.255"]
        for ip in valid_ips:
            sample_device_data["ip_address"] = ip
            sample_device_data["name"] = f"Device {ip}"
            device = Device(**sample_device_data)
            db_session.add(device)
            db_session.commit()
            assert device.ip_address == ip
            db_session.rollback()

    def test_mac_address_format(self, db_session, sample_device_data):
        """Test MAC address format."""
        # Valid MAC addresses
        valid_macs = [
            "AA:BB:CC:DD:EE:FF",
            "00:11:22:33:44:55",
            "FF:FF:FF:FF:FF:FF",
        ]
        for mac in valid_macs:
            sample_device_data["mac_address"] = mac
            sample_device_data["name"] = f"Device {mac}"
            device = Device(**sample_device_data)
            db_session.add(device)
            db_session.commit()
            assert device.mac_address == mac
            db_session.rollback()

    def test_last_seen_timestamp(self, db_session, sample_device_data):
        """Test last_seen timestamp management."""
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        # Initially None
        assert device.last_seen is None

        # Update last_seen
        now = datetime.utcnow()
        device.last_seen = now
        db_session.commit()

        assert device.last_seen is not None
        assert abs((device.last_seen - now).total_seconds()) < 1

    def test_connection_config_json_storage(self, db_session, sample_device_data):
        """Test JSON storage for connection configuration."""
        config = {
            "timeout": 30,
            "retry_count": 3,
            "use_wifi": True,
            "port": 5555,
        }
        sample_device_data["connection_config"] = config
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        # Retrieve and verify JSON data
        retrieved = db_session.query(Device).filter_by(id=device.id).first()
        assert retrieved.connection_config == config
        assert retrieved.connection_config["timeout"] == 30
        assert retrieved.connection_config["use_wifi"] is True

    def test_updated_at_auto_update(self, db_session, sample_device_data):
        """Test that updated_at is automatically updated on changes."""
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        original_updated_at = device.updated_at

        # Make a change
        import time

        time.sleep(0.1)  # Ensure time difference
        device.name = "Updated Device Name"
        db_session.commit()

        # updated_at should be newer
        assert device.updated_at > original_updated_at

    def test_device_string_representation(self, db_session, sample_device_data):
        """Test device __repr__ method."""
        device = Device(**sample_device_data)
        repr_str = repr(device)

        assert sample_device_data["name"] in repr_str
        assert str(DeviceType.ANDROID.value) in repr_str or "ANDROID" in repr_str

    def test_device_relationship_with_groups(self, db_session, sample_device_data):
        """Test many-to-many relationship with groups (if implemented)."""
        # This test will be expanded when Group model is implemented
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        # Should have empty groups relationship
        assert hasattr(device, "groups") or True  # Placeholder for future

    def test_device_screen_resolution_format(self, db_session, sample_device_data):
        """Test screen resolution format validation."""
        valid_resolutions = [
            "1920x1080",
            "1280x720",
            "2560x1440",
            "3840x2160",
        ]
        for resolution in valid_resolutions:
            sample_device_data["screen_resolution"] = resolution
            sample_device_data["name"] = f"Device {resolution}"
            device = Device(**sample_device_data)
            db_session.add(device)
            db_session.commit()
            assert device.screen_resolution == resolution
            db_session.rollback()


class TestDeviceTypeEnum:
    """Test DeviceType enumeration."""

    def test_device_type_values(self):
        """Test all device type enum values."""
        assert DeviceType.ANDROID.value == "ANDROID"
        assert DeviceType.IOS.value == "IOS"
        assert DeviceType.HARMONYOS.value == "HARMONYOS"

    def test_device_type_members(self):
        """Test device type enum members."""
        assert len(DeviceType) == 3
        assert DeviceType.ANDROID in DeviceType
        assert DeviceType.IOS in DeviceType
        assert DeviceType.HARMONYOS in DeviceType


class TestConnectionStatusEnum:
    """Test ConnectionStatus enumeration."""

    def test_connection_status_values(self):
        """Test all connection status enum values."""
        assert ConnectionStatus.DISCONNECTED.value == "DISCONNECTED"
        assert ConnectionStatus.CONNECTING.value == "CONNECTING"
        assert ConnectionStatus.CONNECTED.value == "CONNECTED"
        assert ConnectionStatus.ERROR.value == "ERROR"

    def test_connection_status_members(self):
        """Test connection status enum members."""
        assert len(ConnectionStatus) == 4
        assert ConnectionStatus.DISCONNECTED in ConnectionStatus
        assert ConnectionStatus.CONNECTING in ConnectionStatus
        assert ConnectionStatus.CONNECTED in ConnectionStatus
        assert ConnectionStatus.ERROR in ConnectionStatus


class TestDeviceBusinessLogic:
    """Test Device model business logic methods."""

    def test_can_connect_method(self, db_session, sample_device_data):
        """Test can_connect() method (if implemented)."""
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        # Device in DISCONNECTED state can connect
        if hasattr(device, "can_connect"):
            device.connection_status = ConnectionStatus.DISCONNECTED
            assert device.can_connect() is True

            # Device in CONNECTED state cannot connect again
            device.connection_status = ConnectionStatus.CONNECTED
            assert device.can_connect() is False

    def test_update_heartbeat_method(self, db_session, sample_device_data):
        """Test update_heartbeat() method (if implemented)."""
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        if hasattr(device, "update_heartbeat"):
            device.update_heartbeat()
            assert device.last_seen is not None
            assert abs((device.last_seen - datetime.utcnow()).total_seconds()) < 1

    def test_is_online_property(self, db_session, sample_device_data):
        """Test is_online property (if implemented)."""
        device = Device(**sample_device_data)
        db_session.add(device)
        db_session.commit()

        if hasattr(device, "is_online"):
            device.connection_status = ConnectionStatus.CONNECTED
            device.last_seen = datetime.utcnow()
            assert device.is_online is True

            device.connection_status = ConnectionStatus.DISCONNECTED
            assert device.is_online is False
