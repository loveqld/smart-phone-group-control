"""Cross-platform compatibility utilities.

This module provides platform detection, path handling, and OS-specific utilities
to ensure the application works correctly on macOS, Windows, and Linux.
"""

import os
import platform
import sys
from enum import Enum
from pathlib import Path
from typing import Optional


class Platform(Enum):
    """Supported operating system platforms."""

    MACOS = "darwin"
    WINDOWS = "win32"
    LINUX = "linux"
    UNKNOWN = "unknown"


def get_platform() -> Platform:
    """Detect current operating system platform.

    Returns:
        Platform enum value for current OS
    """
    system = sys.platform.lower()

    if system == "darwin":
        return Platform.MACOS
    elif system == "win32" or system == "cygwin":
        return Platform.WINDOWS
    elif system.startswith("linux"):
        return Platform.LINUX
    else:
        return Platform.UNKNOWN


def is_macos() -> bool:
    """Check if running on macOS."""
    return get_platform() == Platform.MACOS


def is_windows() -> bool:
    """Check if running on Windows."""
    return get_platform() == Platform.WINDOWS


def is_linux() -> bool:
    """Check if running on Linux."""
    return get_platform() == Platform.LINUX


def get_platform_name() -> str:
    """Get human-readable platform name.

    Returns:
        Platform name string (e.g., 'macOS', 'Windows', 'Linux')
    """
    plat = get_platform()
    if plat == Platform.MACOS:
        return "macOS"
    elif plat == Platform.WINDOWS:
        return "Windows"
    elif plat == Platform.LINUX:
        return "Linux"
    else:
        return "Unknown"


def get_architecture() -> str:
    """Get system architecture.

    Returns:
        Architecture string (e.g., 'x86_64', 'arm64', 'aarch64')
    """
    return platform.machine().lower()


def is_arm64() -> bool:
    """Check if running on ARM64/AArch64 architecture."""
    arch = get_architecture()
    return arch in ("arm64", "aarch64")


def is_x86_64() -> bool:
    """Check if running on x86_64/AMD64 architecture."""
    arch = get_architecture()
    return arch in ("x86_64", "amd64")


def get_home_directory() -> Path:
    """Get user home directory in a cross-platform way.

    Returns:
        Path to user home directory
    """
    return Path.home()


def get_app_data_directory(app_name: str = "smart-phone-group-control") -> Path:
    """Get application data directory following platform conventions.

    Args:
        app_name: Application name for directory

    Returns:
        Path to app data directory

    Platform locations:
        - macOS: ~/Library/Application Support/<app_name>
        - Windows: %APPDATA%/<app_name>
        - Linux: ~/.config/<app_name>
    """
    plat = get_platform()

    if plat == Platform.MACOS:
        base = get_home_directory() / "Library" / "Application Support"
    elif plat == Platform.WINDOWS:
        base = Path(os.getenv("APPDATA", str(get_home_directory() / "AppData" / "Roaming")))
    else:  # Linux and others
        base = Path(os.getenv("XDG_CONFIG_HOME", str(get_home_directory() / ".config")))

    app_dir = base / app_name
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir


def get_cache_directory(app_name: str = "smart-phone-group-control") -> Path:
    """Get application cache directory following platform conventions.

    Args:
        app_name: Application name for directory

    Returns:
        Path to cache directory

    Platform locations:
        - macOS: ~/Library/Caches/<app_name>
        - Windows: %LOCALAPPDATA%/<app_name>/Cache
        - Linux: ~/.cache/<app_name>
    """
    plat = get_platform()

    if plat == Platform.MACOS:
        base = get_home_directory() / "Library" / "Caches"
    elif plat == Platform.WINDOWS:
        base = (
            Path(os.getenv("LOCALAPPDATA", str(get_home_directory() / "AppData" / "Local")))
            / app_name
        )
        return base / "Cache"
    else:  # Linux and others
        base = Path(os.getenv("XDG_CACHE_HOME", str(get_home_directory() / ".cache")))

    cache_dir = base / app_name
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def get_executable_extension() -> str:
    """Get executable file extension for current platform.

    Returns:
        Extension string with dot (e.g., '.exe' on Windows, '' on Unix)
    """
    return ".exe" if is_windows() else ""


def normalize_path(path: str | Path) -> Path:
    """Normalize path for current platform.

    Handles:
        - Converting backslashes to forward slashes on Windows
        - Expanding ~ to home directory
        - Resolving relative paths
        - Normalizing path separators

    Args:
        path: Path to normalize

    Returns:
        Normalized Path object
    """
    path_obj = Path(path).expanduser().resolve()
    return path_obj


def make_executable(file_path: Path) -> bool:
    """Make a file executable on Unix-like systems.

    On Windows, this is a no-op as executability is determined by extension.

    Args:
        file_path: Path to file to make executable

    Returns:
        True if successful, False otherwise
    """
    if is_windows():
        return True  # No-op on Windows

    try:
        import stat

        current_permissions = file_path.stat().st_mode
        file_path.chmod(current_permissions | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return True
    except Exception:
        return False


def get_path_separator() -> str:
    """Get path separator for current platform.

    Returns:
        Path separator character (';' on Windows, ':' on Unix)
    """
    return ";" if is_windows() else ":"


def join_paths_env(*paths: Path | str) -> str:
    """Join multiple paths for PATH environment variable.

    Args:
        *paths: Paths to join

    Returns:
        Joined path string with platform-appropriate separator
    """
    separator = get_path_separator()
    return separator.join(str(p) for p in paths)


def find_executable_in_path(name: str) -> Optional[Path]:
    """Find executable in system PATH.

    Args:
        name: Executable name (with or without extension)

    Returns:
        Path to executable if found, None otherwise
    """
    # Add platform-specific extension if needed
    if is_windows() and not name.endswith(".exe"):
        name = name + ".exe"

    # Search in PATH
    path_env = os.getenv("PATH", "")
    for path_str in path_env.split(get_path_separator()):
        if not path_str:
            continue

        path = Path(path_str) / name
        if path.exists() and path.is_file():
            return path

    return None


def get_python_executable() -> Path:
    """Get path to current Python interpreter.

    Returns:
        Path to Python executable
    """
    return Path(sys.executable)


def get_shell_command_prefix() -> list[str]:
    """Get command prefix for running shell commands.

    Returns:
        List of command parts to prefix shell commands

    Examples:
        - Windows: ['cmd', '/c']
        - Unix: ['sh', '-c']
    """
    if is_windows():
        return ["cmd", "/c"]
    else:
        return ["sh", "-c"]


def get_open_command() -> str:
    """Get command to open files/URLs with default application.

    Returns:
        Command name ('open' on macOS, 'start' on Windows, 'xdg-open' on Linux)
    """
    plat = get_platform()
    if plat == Platform.MACOS:
        return "open"
    elif plat == Platform.WINDOWS:
        return "start"
    else:  # Linux
        return "xdg-open"
