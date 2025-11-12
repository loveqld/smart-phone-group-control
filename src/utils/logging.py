"""Application logging infrastructure.

This module provides structured logging with file rotation, console output,
and performance tracking capabilities.
"""

import logging
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


class LoggerManager:
    """Manages application logging configuration and loggers."""

    _initialized = False
    _log_file: Optional[Path] = None
    _log_level: int = logging.INFO

    @classmethod
    def initialize(
        cls,
        log_file: Optional[Path] = None,
        log_level: str = "INFO",
        max_file_size_mb: int = 10,
        max_backup_count: int = 5,
        console_enabled: bool = True,
        file_enabled: bool = True,
    ) -> None:
        """Initialize logging system.

        Args:
            log_file: Path to log file (None for default location)
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            max_file_size_mb: Maximum log file size in MB before rotation
            max_backup_count: Number of backup log files to keep
            console_enabled: Enable console logging
            file_enabled: Enable file logging
        """
        if cls._initialized:
            return

        # Convert log level string to logging constant
        cls._log_level = getattr(logging, log_level.upper(), logging.INFO)

        # Set default log file if not provided
        if log_file is None:
            # Use project root logs directory
            project_root = Path(__file__).parent.parent.parent
            log_dir = project_root / "logs"
            log_dir.mkdir(exist_ok=True)
            log_file = log_dir / "app.log"

        cls._log_file = log_file

        # Create formatters
        detailed_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        simple_formatter = logging.Formatter(
            "%(levelname)s - %(message)s",
        )

        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(cls._log_level)

        # Remove existing handlers
        root_logger.handlers.clear()

        # Add file handler
        if file_enabled and log_file:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=max_file_size_mb * 1024 * 1024,
                backupCount=max_backup_count,
                encoding="utf-8",
            )
            file_handler.setLevel(cls._log_level)
            file_handler.setFormatter(detailed_formatter)
            root_logger.addHandler(file_handler)

        # Add console handler
        if console_enabled:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(cls._log_level)
            console_handler.setFormatter(simple_formatter)
            root_logger.addHandler(console_handler)

        cls._initialized = True

        # Log initialization
        logger = cls.get_logger("logging")
        logger.info(f"Logging initialized (level: {log_level})")
        if file_enabled and log_file:
            logger.info(f"Log file: {log_file}")

    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """Get logger instance for a module.

        Args:
            name: Logger name (typically __name__)

        Returns:
            Logger instance
        """
        if not cls._initialized:
            cls.initialize()

        return logging.getLogger(name)

    @classmethod
    def set_level(cls, level: str) -> None:
        """Change logging level at runtime.

        Args:
            level: New logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        cls._log_level = getattr(logging, level.upper(), logging.INFO)
        logging.getLogger().setLevel(cls._log_level)

        for handler in logging.getLogger().handlers:
            handler.setLevel(cls._log_level)

        logger = cls.get_logger("logging")
        logger.info(f"Log level changed to {level}")

    @classmethod
    def get_log_file(cls) -> Optional[Path]:
        """Get current log file path.

        Returns:
            Path to log file or None
        """
        return cls._log_file


def get_logger(name: str) -> logging.Logger:
    """Convenience function to get logger.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Logger instance
    """
    return LoggerManager.get_logger(name)


class PerformanceLogger:
    """Context manager for logging performance metrics."""

    def __init__(self, operation: str, logger: Optional[logging.Logger] = None):
        """Initialize performance logger.

        Args:
            operation: Name of operation being measured
            logger: Logger to use (if None, creates one)
        """
        self.operation = operation
        self.logger = logger or get_logger("performance")
        self.start_time: Optional[datetime] = None

    def __enter__(self) -> "PerformanceLogger":
        """Start timing."""
        self.start_time = datetime.now()
        self.logger.debug(f"Started: {self.operation}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):  # noqa: ANN001
        """Stop timing and log duration."""
        if self.start_time is None:
            return

        duration = (datetime.now() - self.start_time).total_seconds()

        if exc_type is not None:
            self.logger.warning(
                f"Failed: {self.operation} (duration: {duration:.3f}s, "
                f"error: {exc_type.__name__})"
            )
        else:
            self.logger.info(f"Completed: {self.operation} (duration: {duration:.3f}s)")


def log_performance(operation: str) -> PerformanceLogger:
    """Create performance logger context manager.

    Args:
        operation: Name of operation to measure

    Returns:
        PerformanceLogger context manager

    Example:
        >>> with log_performance("database query"):
        ...     # Your code here
        ...     pass
    """
    return PerformanceLogger(operation)


def log_exception(
    logger: logging.Logger,
    exc: Exception,
    message: str = "Exception occurred",
    include_traceback: bool = True,
) -> None:
    """Log exception with details.

    Args:
        logger: Logger to use
        exc: Exception to log
        message: Additional message
        include_traceback: Include full traceback
    """
    if include_traceback:
        logger.exception(f"{message}: {exc}")
    else:
        logger.error(f"{message}: {exc}")


# Module-specific loggers for common use

# Database operations
db_logger = get_logger("database")

# Device operations
device_logger = get_logger("device")

# Network operations
network_logger = get_logger("network")

# Script execution
script_logger = get_logger("script")

# UI events
ui_logger = get_logger("ui")

# Application lifecycle
app_logger = get_logger("app")
