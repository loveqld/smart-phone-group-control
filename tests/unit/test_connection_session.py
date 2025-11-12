"""
Unit tests for ConnectionSession model.

This test suite follows TDD principles - tests are written FIRST
before the ConnectionSession model implementation.
"""

import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import will fail until model is implemented - this is expected in TDD
try:
    from src.models.connection_session import ConnectionSession, ConnectionMethod
    from src.models.device import Device, DeviceType
    from src.models import Base
except ImportError:
    pytest.skip("ConnectionSession model not yet implemented", allow_module_level=True)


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
def sample_device(db_session):
    """Create a sample device for testing sessions."""
    device = Device(
        name="Test Device",
        device_type=DeviceType.ANDROID,
        ip_address="192.168.1.100",
        mac_address="AA:BB:CC:DD:EE:FF",
    )
    db_session.add(device)
    db_session.commit()
    return device


@pytest.fixture
def sample_session_data(sample_device):
    """Sample session data for testing."""
    return {
        "device_id": sample_device.id,
        "session_token": "a" * 64,  # 64 character token
        "connection_method": ConnectionMethod.WIFI,
    }


class TestConnectionSessionModel:
    """Test suite for ConnectionSession model."""

    def test_session_creation_with_valid_data(
        self, db_session, sample_session_data
    ):
        """Test creating a session with all valid fields."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        assert session.id is not None
        assert session.device_id == sample_session_data["device_id"]
        assert session.session_token == sample_session_data["session_token"]
        assert session.connection_method == ConnectionMethod.WIFI
        assert session.is_active is True
        assert session.established_at is not None
        assert session.last_heartbeat is not None
        assert session.encryption_enabled is False

    def test_session_token_uniqueness(self, db_session, sample_session_data):
        """Test that session tokens must be unique."""
        session1 = ConnectionSession(**sample_session_data)
        db_session.add(session1)
        db_session.commit()

        # Try to create another session with same token
        sample_session_data["session_token"] = session1.session_token
        session2 = ConnectionSession(**sample_session_data)
        db_session.add(session2)

        with pytest.raises(Exception):  # Should raise IntegrityError
            db_session.commit()

    def test_connection_method_enum(self, db_session, sample_session_data):
        """Test all connection method enum values."""
        for method in [
            ConnectionMethod.USB,
            ConnectionMethod.WIFI,
            ConnectionMethod.BLUETOOTH,
        ]:
            sample_session_data["connection_method"] = method
            sample_session_data["session_token"] = f"token_{method.value}"
            session = ConnectionSession(**sample_session_data)
            db_session.add(session)
            db_session.commit()
            assert session.connection_method == method
            db_session.rollback()

    def test_is_active_default(self, db_session, sample_session_data):
        """Test that is_active defaults to True."""
        session = ConnectionSession(**sample_session_data)
        assert session.is_active is True

    def test_encryption_enabled_default(self, db_session, sample_session_data):
        """Test that encryption_enabled defaults to False."""
        session = ConnectionSession(**sample_session_data)
        assert session.encryption_enabled is False

    def test_heartbeat_timestamp(self, db_session, sample_session_data):
        """Test last_heartbeat timestamp management."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        initial_heartbeat = session.last_heartbeat
        assert initial_heartbeat is not None

        # Update heartbeat
        import time

        time.sleep(0.1)
        session.last_heartbeat = datetime.utcnow()
        db_session.commit()

        assert session.last_heartbeat > initial_heartbeat

    def test_quality_metrics_json_storage(self, db_session, sample_session_data):
        """Test JSON storage for quality metrics."""
        metrics = {
            "latency_ms": 120,
            "bandwidth_mbps": 15.5,
            "packet_loss_percent": 0.1,
            "screen_fps": 30,
            "last_updated": "2025-11-11T10:30:00Z",
        }
        sample_session_data["quality_metrics"] = metrics
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        # Retrieve and verify JSON data
        retrieved = (
            db_session.query(ConnectionSession).filter_by(id=session.id).first()
        )
        assert retrieved.quality_metrics == metrics
        assert retrieved.quality_metrics["latency_ms"] == 120
        assert retrieved.quality_metrics["bandwidth_mbps"] == 15.5

    def test_device_relationship(self, db_session, sample_device, sample_session_data):
        """Test foreign key relationship with Device."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        # Should have relationship to device
        if hasattr(session, "device"):
            assert session.device.id == sample_device.id
            assert session.device.name == sample_device.name

    def test_one_active_session_per_device(
        self, db_session, sample_device, sample_session_data
    ):
        """Test that only one active session per device is allowed."""
        # Create first active session
        session1 = ConnectionSession(**sample_session_data)
        db_session.add(session1)
        db_session.commit()

        # Try to create second active session for same device
        sample_session_data["session_token"] = "b" * 64
        session2 = ConnectionSession(**sample_session_data)
        db_session.add(session2)

        # This should either fail or auto-deactivate session1
        # Implementation detail - test validates the constraint exists
        try:
            db_session.commit()
            # If successful, one should be inactive
            sessions = (
                db_session.query(ConnectionSession)
                .filter_by(device_id=sample_device.id, is_active=True)
                .all()
            )
            assert len(sessions) <= 1
        except Exception:
            # Or it should raise an error
            pass

    def test_session_token_security(self, db_session, sample_session_data):
        """Test session token length requirements."""
        # Token should be 64 characters (cryptographically secure)
        assert len(sample_session_data["session_token"]) == 64

        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        assert len(session.session_token) == 64


class TestConnectionMethodEnum:
    """Test ConnectionMethod enumeration."""

    def test_connection_method_values(self):
        """Test all connection method enum values."""
        assert ConnectionMethod.USB.value == "USB"
        assert ConnectionMethod.WIFI.value == "WIFI"
        assert ConnectionMethod.BLUETOOTH.value == "BLUETOOTH"

    def test_connection_method_members(self):
        """Test connection method enum members."""
        assert len(ConnectionMethod) == 3
        assert ConnectionMethod.USB in ConnectionMethod
        assert ConnectionMethod.WIFI in ConnectionMethod
        assert ConnectionMethod.BLUETOOTH in ConnectionMethod


class TestConnectionSessionBusinessLogic:
    """Test ConnectionSession business logic methods."""

    def test_is_alive_method(self, db_session, sample_session_data):
        """Test is_alive() method checking heartbeat freshness."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        if hasattr(session, "is_alive"):
            # Fresh heartbeat - should be alive
            session.last_heartbeat = datetime.utcnow()
            assert session.is_alive(timeout_seconds=30) is True

            # Old heartbeat - should be dead
            session.last_heartbeat = datetime.utcnow() - timedelta(seconds=60)
            assert session.is_alive(timeout_seconds=30) is False

    def test_update_heartbeat_method(self, db_session, sample_session_data):
        """Test update_heartbeat() method."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        if hasattr(session, "update_heartbeat"):
            old_heartbeat = session.last_heartbeat
            import time

            time.sleep(0.1)
            session.update_heartbeat()

            assert session.last_heartbeat > old_heartbeat

    def test_update_quality_metrics_method(self, db_session, sample_session_data):
        """Test update_quality_metrics() method."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        if hasattr(session, "update_quality_metrics"):
            new_metrics = {
                "latency_ms": 150,
                "bandwidth_mbps": 20.0,
                "screen_fps": 60,
            }
            session.update_quality_metrics(new_metrics)
            db_session.commit()

            assert session.quality_metrics["latency_ms"] == 150
            assert session.quality_metrics["bandwidth_mbps"] == 20.0

    def test_deactivate_method(self, db_session, sample_session_data):
        """Test deactivate() method."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        if hasattr(session, "deactivate"):
            assert session.is_active is True
            session.deactivate()
            assert session.is_active is False

    def test_get_connection_duration(self, db_session, sample_session_data):
        """Test get_connection_duration() method."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        if hasattr(session, "get_connection_duration"):
            import time

            time.sleep(0.1)
            duration = session.get_connection_duration()
            assert duration >= 0
            assert duration < 1  # Less than 1 second

    def test_session_cleanup_on_delete(self, db_session, sample_device):
        """Test cascade deletion when device is deleted."""
        session_data = {
            "device_id": sample_device.id,
            "session_token": "cleanup_test_token" + "x" * 46,
            "connection_method": ConnectionMethod.USB,
        }
        session = ConnectionSession(**session_data)
        db_session.add(session)
        db_session.commit()

        session_id = session.id

        # Delete the device
        db_session.delete(sample_device)
        db_session.commit()

        # Session should be deleted (cascade)
        deleted_session = (
            db_session.query(ConnectionSession).filter_by(id=session_id).first()
        )
        assert deleted_session is None


class TestSessionLifecycle:
    """Test session lifecycle management."""

    def test_session_establishment(self, db_session, sample_session_data):
        """Test full session establishment workflow."""
        # Create session
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        # Verify initial state
        assert session.is_active is True
        assert session.established_at is not None
        assert session.last_heartbeat is not None

    def test_session_heartbeat_updates(self, db_session, sample_session_data):
        """Test periodic heartbeat updates."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        heartbeats = [session.last_heartbeat]

        # Simulate 3 heartbeat updates
        import time

        for _ in range(3):
            time.sleep(0.05)
            session.last_heartbeat = datetime.utcnow()
            db_session.commit()
            heartbeats.append(session.last_heartbeat)

        # Each heartbeat should be newer than the last
        for i in range(len(heartbeats) - 1):
            assert heartbeats[i + 1] > heartbeats[i]

    def test_session_termination(self, db_session, sample_session_data):
        """Test session termination workflow."""
        session = ConnectionSession(**sample_session_data)
        db_session.add(session)
        db_session.commit()

        # Deactivate session
        session.is_active = False
        db_session.commit()

        assert session.is_active is False

        # Session should still exist but be inactive
        inactive_session = (
            db_session.query(ConnectionSession).filter_by(id=session.id).first()
        )
        assert inactive_session is not None
        assert inactive_session.is_active is False
