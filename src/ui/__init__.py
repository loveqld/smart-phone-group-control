"""PySide6 GUI components and application lifecycle management.

This module provides the Qt application initialization, event handling,
and lifecycle management for the desktop application.
"""

import sys
from pathlib import Path
from typing import Optional, TYPE_CHECKING

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QTimer

from src.utils.config import initialize_config, get_config
from src.utils.logging import LoggerManager, get_logger
from src.utils.exceptions import AppError

if TYPE_CHECKING:
    from src.ui.main_window import MainWindow


logger = get_logger(__name__)


class Application:
    """Main application class managing Qt lifecycle and initialization."""

    def __init__(self, argv: Optional[list[str]] = None):
        """Initialize application.

        Args:
            argv: Command line arguments (default: sys.argv)
        """
        self.argv = argv or sys.argv
        self.qt_app: Optional[QApplication] = None
        self.main_window: Optional["MainWindow"] = None
        self._initialized = False

    def initialize(self) -> None:
        """Initialize application components.

        Sets up:
        - Configuration
        - Logging
        - Qt application
        - Database
        """
        if self._initialized:
            return

        try:
            # 1. Initialize configuration
            logger.info("Initializing configuration...")
            initialize_config()
            config = get_config()

            # 2. Initialize logging with config settings
            logger.info("Initializing logging system...")
            LoggerManager.initialize(
                log_level=config.log_level,
                file_enabled=config.log_file_enabled,
            )

            # 3. Create Qt application
            logger.info("Creating Qt application...")
            self.qt_app = QApplication(self.argv)
            self.qt_app.setApplicationName(config.app_name)
            self.qt_app.setApplicationVersion(config.app_version)

            # Set application style
            self._setup_application_style()

            # 4. Initialize database
            logger.info("Initializing database...")
            from src.services.database import initialize_database

            db_path = config.database_path
            initialize_database(str(db_path))

            self._initialized = True
            logger.info("Application initialization complete")

        except Exception as e:
            logger.error(f"Application initialization failed: {e}")
            raise AppError("Failed to initialize application") from e

    def _setup_application_style(self) -> None:
        """Setup application style and theme."""
        if self.qt_app is None:
            return

        config = get_config()
        theme = config.theme

        # Apply dark theme stylesheet
        if theme in ("dark", "system"):
            self._apply_dark_theme()

    def _apply_dark_theme(self) -> None:
        """Apply dark theme stylesheet."""
        if self.qt_app is None:
            return

        dark_stylesheet = """
        QMainWindow {
            background-color: #1e1e1e;
        }
        QMenuBar {
            background-color: #2d2d30;
            color: #cccccc;
            border-bottom: 1px solid #3e3e42;
        }
        QMenuBar::item:selected {
            background-color: #3e3e42;
        }
        QMenu {
            background-color: #252526;
            color: #cccccc;
            border: 1px solid #3e3e42;
        }
        QMenu::item:selected {
            background-color: #094771;
        }
        """

        self.qt_app.setStyleSheet(dark_stylesheet)

    def create_main_window(self):
        """Create and show main window.

        Returns:
            MainWindow instance
        """
        if not self._initialized:
            self.initialize()

        logger.info("Creating main window...")
        from src.ui.main_window import MainWindow

        self.main_window = MainWindow()
        return self.main_window

    def run(self) -> int:
        """Run application event loop.

        Returns:
            Exit code (0 for success)
        """
        if not self._initialized:
            self.initialize()

        if self.main_window is None:
            self.create_main_window()

        # Show main window
        if self.main_window is not None:
            self.main_window.show()

        logger.info("Starting Qt event loop...")

        # Run event loop
        if self.qt_app is None:
            raise AppError("Qt application not initialized")

        exit_code = self.qt_app.exec()

        logger.info(f"Application exited with code {exit_code}")
        return exit_code

    def shutdown(self) -> None:
        """Clean shutdown of application."""
        logger.info("Shutting down application...")

        # Close database connections
        try:
            from src.services.database import get_database_service

            db_service = get_database_service()
            db_service.close()
            logger.info("Database connections closed")
        except Exception as e:
            logger.warning(f"Error closing database: {e}")

        # Additional cleanup can be added here

        logger.info("Shutdown complete")


def create_application(argv: Optional[list[str]] = None) -> Application:
    """Create application instance.

    Args:
        argv: Command line arguments (default: sys.argv)

    Returns:
        Application instance
    """
    return Application(argv)


def run_application(argv: Optional[list[str]] = None) -> int:
    """Create and run application.

    This is the main entry point for the application.

    Args:
        argv: Command line arguments (default: sys.argv)

    Returns:
        Exit code (0 for success)
    """
    app = create_application(argv)

    try:
        return app.run()
    except Exception as e:
        logger.exception(f"Application crashed: {e}")
        return 1
    finally:
        app.shutdown()


# Export public API
__all__ = [
    "Application",
    "create_application",
    "run_application",
]
