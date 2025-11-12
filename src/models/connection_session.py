"""
ConnectionSession model - manages active connections to devices.

Implements the ConnectionSession entity from data-model.md.
"""

import enum
from datetime import datetime, timedelta
from typing import Optional
import uuid

from sqlalchemy import JSON, CheckConstraint, Enum, ForeignKey, String, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models import Base, TimestampMixin


class ConnectionMethod(enum.Enum):
    """Connection method enumeration."""

    USB = "USB"
    WIFI = "WIFI"
    BLUETOOTH = "BLUETOOTH"


class ConnectionSession(Base, TimestampMixin):
    """
    ConnectionSession model representing an active device connection.

    Attributes:
        id: Unique session identifier (UUID)
        device_id: Reference to connected device
        session_token: Secure session identifier (64 chars)
        connection_method: How device is connected (USB/WIFI/BLUETOOTH)
        established_at: When connection was established
        last_heartbeat: Last successful communication timestamp
        is_active: Whether session is currently active
        quality_metrics: Connection performance data (JSON)
        encryption_enabled: Whether connection uses encryption
    """

    __tablename__ = "connection_sessions"

    # Primary key
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Foreign key to device
    device_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False
    )

    # Session security
    session_token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)

    # Connection details
    connection_method: Mapped[ConnectionMethod] = mapped_column(
        Enum(ConnectionMethod), nullable=False
    )

    # Timestamps
    established_at: Mapped[datetime] = mapped_column(nullable=False, default=datetime.utcnow)

    last_heartbeat: Mapped[datetime] = mapped_column(nullable=False, default=datetime.utcnow)

    # Session state
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)

    encryption_enabled: Mapped[bool] = mapped_column(nullable=False, default=False)

    # Quality metrics (JSON)
    quality_metrics: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=None)

    # Relationship to device (will be enabled when Device model is fully integrated)
    # device = relationship("Device", back_populates="sessions")

    # Table constraints
    __table_args__ = (
        CheckConstraint(
            "connection_method IN ('USB', 'WIFI', 'BLUETOOTH')",
            name="check_connection_method",
        ),
    )

    def __init__(self, **kwargs):
        """Initialize ConnectionSession with default values."""
        if "established_at" not in kwargs:
            kwargs["established_at"] = datetime.utcnow()
        if "last_heartbeat" not in kwargs:
            kwargs["last_heartbeat"] = datetime.utcnow()
        if "is_active" not in kwargs:
            kwargs["is_active"] = True
        if "encryption_enabled" not in kwargs:
            kwargs["encryption_enabled"] = False
        super().__init__(**kwargs)

    def __repr__(self) -> str:
        """String representation of ConnectionSession."""
        method_val = self.connection_method.value if self.connection_method else "UNKNOWN"
        return (
            f"<ConnectionSession(id={self.id}, device_id={self.device_id}, "
            f"method={method_val}, active={self.is_active})>"
        )

    def is_alive(self, timeout_seconds: int = 30) -> bool:
        """
        Check if session is alive based on heartbeat freshness.

        Args:
            timeout_seconds: Maximum seconds since last heartbeat

        Returns:
            True if heartbeat is fresh, False otherwise
        """
        if not self.is_active:
            return False

        time_since_heartbeat = datetime.utcnow() - self.last_heartbeat
        return time_since_heartbeat.total_seconds() < timeout_seconds

    def update_heartbeat(self) -> None:
        """Update last_heartbeat timestamp to current time."""
        self.last_heartbeat = datetime.utcnow()

    def update_quality_metrics(self, metrics: dict) -> None:
        """
        Update connection quality metrics.

        Args:
            metrics: Dictionary containing quality metrics
        """
        if self.quality_metrics is None:
            self.quality_metrics = {}

        self.quality_metrics.update(metrics)
        self.quality_metrics["last_updated"] = datetime.utcnow().isoformat()

    def deactivate(self) -> None:
        """Deactivate this session."""
        self.is_active = False

    def get_connection_duration(self) -> float:
        """
        Get connection duration in seconds.

        Returns:
            Duration in seconds since connection was established
        """
        duration = datetime.utcnow() - self.established_at
        return duration.total_seconds()

    def to_dict(self) -> dict:
        """Convert session to dictionary representation."""
        return {
            "id": self.id,
            "device_id": self.device_id,
            "session_token": self.session_token,
            "connection_method": self.connection_method.value,
            "established_at": self.established_at.isoformat(),
            "last_heartbeat": self.last_heartbeat.isoformat(),
            "is_active": self.is_active,
            "encryption_enabled": self.encryption_enabled,
            "quality_metrics": self.quality_metrics,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


# Event listener to update `updated_at` on changes
@event.listens_for(ConnectionSession, "before_update")
def receive_before_update(mapper, connection, target):
    """Update the updated_at timestamp before update."""
    target.updated_at = datetime.utcnow()
