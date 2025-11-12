"""
Data models and database entities.

This package contains all SQLAlchemy ORM models for the application.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    Base class for all ORM models.

    Provides common fields and functionality for all database entities.
    """

    pass


class TimestampMixin:
    """
    Mixin class that adds created_at and updated_at timestamp fields.

    Automatically manages timestamps for entity creation and updates.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteMixin:
    """
    Mixin class that adds soft delete functionality.

    Entities are marked as deleted rather than physically removed from database.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    @property
    def is_deleted(self) -> bool:
        """Check if entity is soft deleted."""
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Mark entity as deleted."""
        self.deleted_at = datetime.now()

    def restore(self) -> None:
        """Restore soft deleted entity."""
        self.deleted_at = None


def to_dict(obj: Any) -> dict:
    """
    Convert SQLAlchemy model instance to dictionary.

    Args:
        obj: Model instance

    Returns:
        Dictionary representation of the model
    """
    if obj is None:
        return {}

    result = {}
    for column in obj.__table__.columns:
        value = getattr(obj, column.name)
        if isinstance(value, datetime):
            result[column.name] = value.isoformat()
        else:
            result[column.name] = value
    return result


__all__ = ["Base", "TimestampMixin", "SoftDeleteMixin", "to_dict"]
