#!/usr/bin/env python3
"""
Smart Phone Group Control - Main Application Entry Point

This is the entry point for the Smart Phone Group Control desktop application.
It initializes the PySide6 application, checks for required dependencies (scrcpy/adb),
and launches the main window.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))


def main() -> int:
    """
    Main application entry point.

    Returns:
        int: Exit code (0 for success, non-zero for failure)
    """
    try:
        from PySide6.QtWidgets import QApplication
        from src.ui.main_window import MainWindow
        from src.utils.config import initialize_config
        from src.utils.logging import get_logger

        # Initialize configuration first
        try:
            initialize_config()
            logger = get_logger(__name__)
            logger.info("Configuration initialized successfully")
        except Exception as e:
            print(f"Error: Failed to initialize configuration: {e}", file=sys.stderr)
            print("Make sure config/settings.json exists and is valid", file=sys.stderr)
            return 1

        # Create Qt application
        app = QApplication(sys.argv)
        app.setApplicationName("Smart Phone Group Control")
        app.setOrganizationName("Smart Phone Group Control Team")
        app.setApplicationVersion("0.1.0")

        logger.info("Starting application...")

        # Create and show main window
        window = MainWindow()
        window.show()

        # Run event loop
        return app.exec()

    except ImportError as e:
        print(f"Error: Required dependencies not installed: {e}", file=sys.stderr)
        print("Please run: pip install -r requirements.txt", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error starting application: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
