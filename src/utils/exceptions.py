"""Custom exception classes for application error handling.

This module defines a hierarchy of custom exceptions for different error categories,
enabling precise error handling and better debugging throughout the application.
"""


class AppError(Exception):
    """Base exception class for all application errors."""

    def __init__(self, message: str, details: str | None = None):
        """Initialize application error.

        Args:
            message: Human-readable error message
            details: Additional error details (optional)
        """
        self.message = message
        self.details = details
        super().__init__(message)

    def __str__(self) -> str:
        """String representation of error."""
        if self.details:
            return f"{self.message}: {self.details}"
        return self.message


# Database Errors


class DatabaseError(AppError):
    """Base class for database-related errors."""

    pass


class DatabaseConnectionError(DatabaseError):
    """Error connecting to database."""

    pass


class DatabaseQueryError(DatabaseError):
    """Error executing database query."""

    pass


class DatabaseMigrationError(DatabaseError):
    """Error during database migration."""

    pass


class RecordNotFoundError(DatabaseError):
    """Requested database record not found."""

    pass


class DuplicateRecordError(DatabaseError):
    """Attempt to create duplicate record."""

    pass


# Configuration Errors


class ConfigError(AppError):
    """Base class for configuration-related errors."""

    pass


class ConfigFileNotFoundError(ConfigError):
    """Configuration file not found."""

    pass


class ConfigValidationError(ConfigError):
    """Configuration validation failed."""

    pass


class ConfigParseError(ConfigError):
    """Error parsing configuration file."""

    pass


# Device Errors


class DeviceError(AppError):
    """Base class for device-related errors."""

    pass


class DeviceNotFoundError(DeviceError):
    """Device not found or not connected."""

    pass


class DeviceConnectionError(DeviceError):
    """Error connecting to device."""

    pass


class DeviceCommandError(DeviceError):
    """Error executing command on device."""

    pass


class DeviceAuthorizationError(DeviceError):
    """Device not authorized for connection."""

    pass


class DeviceOfflineError(DeviceError):
    """Device is offline or unreachable."""

    pass


# ADB/Scrcpy Errors


class ToolError(AppError):
    """Base class for external tool errors."""

    pass


class ADBError(ToolError):
    """Error related to ADB operations."""

    pass


class ADBNotFoundError(ADBError):
    """ADB executable not found."""

    pass


class ADBCommandError(ADBError):
    """Error executing ADB command."""

    pass


class ScrcpyError(ToolError):
    """Error related to Scrcpy operations."""

    pass


class ScrcpyNotFoundError(ScrcpyError):
    """Scrcpy executable not found."""

    pass


class ScrcpyStartError(ScrcpyError):
    """Error starting Scrcpy session."""

    pass


class ToolDownloadError(ToolError):
    """Error downloading external tool."""

    pass


# Network Errors


class NetworkError(AppError):
    """Base class for network-related errors."""

    pass


class NetworkScanError(NetworkError):
    """Error scanning network for devices."""

    pass


class ConnectionTimeoutError(NetworkError):
    """Network connection timeout."""

    pass


class InvalidIPAddressError(NetworkError):
    """Invalid IP address format."""

    pass


class PortNotOpenError(NetworkError):
    """Network port is not open."""

    pass


# Script Errors


class ScriptError(AppError):
    """Base class for script-related errors."""

    pass


class ScriptNotFoundError(ScriptError):
    """Script file not found."""

    pass


class ScriptExecutionError(ScriptError):
    """Error executing script."""

    pass


class ScriptTimeoutError(ScriptError):
    """Script execution timeout."""

    pass


class ScriptSyntaxError(ScriptError):
    """Script has syntax errors."""

    pass


# UI Errors


class UIError(AppError):
    """Base class for UI-related errors."""

    pass


class WindowCreationError(UIError):
    """Error creating UI window."""

    pass


class WidgetError(UIError):
    """Error with UI widget."""

    pass


class LayoutError(UIError):
    """Error with UI layout."""

    pass


# File System Errors


class FileSystemError(AppError):
    """Base class for file system errors."""

    pass


class FileNotFoundError(FileSystemError):
    """File not found."""

    pass


class DirectoryNotFoundError(FileSystemError):
    """Directory not found."""

    pass


class FilePermissionError(FileSystemError):
    """File permission denied."""

    pass


class DiskSpaceError(FileSystemError):
    """Insufficient disk space."""

    pass


# Validation Errors


class ValidationError(AppError):
    """Base class for validation errors."""

    pass


class InvalidParameterError(ValidationError):
    """Invalid parameter value."""

    pass


class MissingParameterError(ValidationError):
    """Required parameter missing."""

    pass


class InvalidFormatError(ValidationError):
    """Invalid data format."""

    pass


# Performance Errors


class PerformanceError(AppError):
    """Base class for performance-related errors."""

    pass


class MemoryLimitError(PerformanceError):
    """Memory limit exceeded."""

    pass


class ResourceExhaustedError(PerformanceError):
    """System resource exhausted."""

    pass


# Helper Functions


def format_exception(exc: Exception, include_traceback: bool = False) -> str:
    """Format exception for logging or display.

    Args:
        exc: Exception to format
        include_traceback: Whether to include traceback (default: False)

    Returns:
        Formatted exception string
    """
    if isinstance(exc, AppError):
        msg = str(exc)
    else:
        msg = f"{type(exc).__name__}: {str(exc)}"

    if include_traceback:
        import traceback

        tb = "".join(traceback.format_tb(exc.__traceback__))
        msg = f"{msg}\n\nTraceback:\n{tb}"

    return msg


def is_critical_error(exc: Exception) -> bool:
    """Check if exception is critical and requires application shutdown.

    Args:
        exc: Exception to check

    Returns:
        True if critical error, False otherwise
    """
    critical_errors = (
        DatabaseConnectionError,
        ConfigFileNotFoundError,
        MemoryLimitError,
        ResourceExhaustedError,
    )
    return isinstance(exc, critical_errors)
