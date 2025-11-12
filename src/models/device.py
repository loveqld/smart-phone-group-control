"""
Device model - represents a mobile device that can be connected and controlled.

Implements the Device entity from data-model.md with Android-specific focus.
"""

import enum
from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy import JSON, CheckConstraint, Enum, String, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models import Base, TimestampMixin


class DeviceType(enum.Enum):
    """Device platform type enumeration."""

    ANDROID = "ANDROID"
    IOS = "IOS"
    HARMONYOS = "HARMONYOS"


class ConnectionStatus(enum.Enum):
    """Device connection status enumeration."""

    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    ERROR = "ERROR"


class Device(Base, TimestampMixin):
    """
    Device model representing a mobile device.

    Attributes:
        id: Unique identifier (UUID)
        name: User-friendly device name (must be unique)
        device_type: Platform type (Android/iOS/HarmonyOS)
        ip_address: Current network IP address
        mac_address: Physical MAC address for identification
        screen_resolution: Device screen resolution (e.g., "1920x1080")
        os_version: Operating system version
        connection_status: Current connection state
        last_seen: Last successful communication timestamp
        connection_config: Device-specific connection settings (JSON)
    """

    __tablename__ = "devices"

    # Primary key
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Basic device information
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    device_type: Mapped[DeviceType] = mapped_column(Enum(DeviceType), nullable=False)

    # Network information
    ip_address: Mapped[Optional[str]] = mapped_column(String(15), nullable=True)

    mac_address: Mapped[Optional[str]] = mapped_column(String(17), nullable=True)

    # Device specifications
    screen_resolution: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    os_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Connection state
    connection_status: Mapped[ConnectionStatus] = mapped_column(
        Enum(ConnectionStatus),
        nullable=False,
        default=ConnectionStatus.DISCONNECTED,
        server_default="DISCONNECTED",
    )

    last_seen: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    def __init__(self, **kwargs):
        """Initialize Device with default values."""
        if "connection_status" not in kwargs:
            kwargs["connection_status"] = ConnectionStatus.DISCONNECTED
        super().__init__(**kwargs)

    # Configuration (JSON)
    connection_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=None)

    # Relationships (will be added when other models are implemented)
    # groups = relationship("Group", secondary="device_groups", back_populates="devices")
    # sessions = relationship("ConnectionSession", back_populates="device", cascade="all, delete-orphan")

    # Table constraints
    __table_args__ = (
        CheckConstraint(
            "connection_status IN ('DISCONNECTED', 'CONNECTING', 'CONNECTED', 'ERROR')",
            name="check_connection_status",
        ),
        CheckConstraint(
            "device_type IN ('ANDROID', 'IOS', 'HARMONYOS')",
            name="check_device_type",
        ),
    )

    def __repr__(self) -> str:
        """String representation of Device."""
        device_type_val = self.device_type.value if self.device_type else "UNKNOWN"
        status_val = self.connection_status.value if self.connection_status else "UNKNOWN"
        return (
            f"<Device(id={self.id}, name={self.name}, "
            f"type={device_type_val}, status={status_val})>"
        )

    @property
    def is_online(self) -> bool:
        """Check if device is currently online (connected)."""
        return self.connection_status == ConnectionStatus.CONNECTED

    def can_connect(self) -> bool:
        """Check if device can be connected (not already connected or connecting)."""
        return self.connection_status in [
            ConnectionStatus.DISCONNECTED,
            ConnectionStatus.ERROR,
        ]

    def update_heartbeat(self) -> None:
        """Update last_seen timestamp to current time."""
        self.last_seen = datetime.utcnow()

    def to_dict(self) -> dict:
        """Convert device to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name,
            "device_type": self.device_type.value,
            "ip_address": self.ip_address,
            "mac_address": self.mac_address,
            "screen_resolution": self.screen_resolution,
            "os_version": self.os_version,
            "connection_status": self.connection_status.value,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "connection_config": self.connection_config,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


# Event listener to update `updated_at` on changes
@event.listens_for(Device, "before_update")
def receive_before_update(mapper, connection, target):
    """Update the updated_at timestamp before update."""
    target.updated_at = datetime.utcnow()
