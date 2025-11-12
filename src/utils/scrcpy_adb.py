"""
scrcpy and ADB auto-detection and platform-specific download logic.

This module provides utilities to:
1. Detect if scrcpy and adb are available in PATH or project bin/
2. Download platform-specific binaries if not found
3. Set executable permissions after download
"""

import os
import shutil
import subprocess
import ssl
import sys
import tarfile
import urllib.request
from pathlib import Path
from typing import Optional, Tuple

# Platform detection - use sys and os to avoid conflicts with src.utils.platform
if sys.platform.startswith("darwin"):
    SYSTEM = "darwin"
elif sys.platform.startswith("win"):
    SYSTEM = "windows"
elif sys.platform.startswith("linux"):
    SYSTEM = "linux"
else:
    SYSTEM = sys.platform

# Get machine architecture using os.uname() on Unix or alternative on Windows
if hasattr(os, "uname"):
    MACHINE = os.uname().machine.lower()
else:
    # Windows fallback
    import platform as _pm

    MACHINE = _pm.machine().lower() if hasattr(_pm, "machine") else "x86_64"
    del _pm


# Download URLs (official releases)
# Note: scrcpy package includes both scrcpy and adb, no need to download separately
def get_scrcpy_download_url() -> Optional[str]:
    """
    Get the appropriate scrcpy download URL for the current platform.

    Returns:
        Download URL or None if platform not supported
    """
    if SYSTEM == "darwin":
        # Detect ARM64 (Apple Silicon) vs x86_64 (Intel)
        if MACHINE in ("arm64", "aarch64"):
            return (
                "https://github.com/Genymobile/scrcpy/releases/download/"
                "v3.3.3/scrcpy-macos-aarch64-v3.3.3.tar.gz"
            )
        else:  # x86_64
            return (
                "https://github.com/Genymobile/scrcpy/releases/download/"
                "v3.3.3/scrcpy-macos-x86_64-v3.3.3.tar.gz"
            )
    elif SYSTEM == "windows":
        return (
            "https://github.com/Genymobile/scrcpy/releases/download/"
            "v3.3.3/scrcpy-win64-v3.3.3.zip"
        )
    elif SYSTEM == "linux":
        return (
            "https://github.com/Genymobile/scrcpy/releases/download/"
            "v3.3.3/scrcpy-linux-x86_64-v3.3.3.tar.gz"
        )
    return None


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent.parent


def get_bin_dir() -> Path:
    """Get the bin directory path."""
    bin_dir = get_project_root() / "bin"
    bin_dir.mkdir(exist_ok=True)
    return bin_dir


def find_executable(name: str) -> Optional[Path]:
    """
    Find executable in PATH or project bin/.

    Args:
        name: Executable name (e.g., 'scrcpy', 'adb')

    Returns:
        Path to executable if found, None otherwise
    """
    # Check system PATH
    system_exe = shutil.which(name)
    if system_exe:
        return Path(system_exe)

    # Check project bin/
    bin_dir = get_bin_dir()

    # Platform-specific executable names
    if SYSTEM == "windows":
        exe_name = f"{name}.exe"
    else:
        exe_name = name

    # Check directly in bin/
    project_exe = bin_dir / exe_name
    if project_exe.exists() and project_exe.is_file():
        return project_exe

    # Check in scrcpy directories (scrcpy package includes adb)
    for item in bin_dir.iterdir():
        if item.is_dir() and "scrcpy" in item.name.lower():
            exe_path = item / exe_name
            if exe_path.exists():
                return exe_path

    # For backward compatibility: check platform-tools subdirectory
    if name == "adb":
        platform_tools_exe = bin_dir / "platform-tools" / exe_name
        if platform_tools_exe.exists():
            return platform_tools_exe

    return None


def check_executable_version(exe_path: Path, name: str) -> Optional[str]:
    """
    Check executable version.

    Args:
        exe_path: Path to executable
        name: Executable name for version command

    Returns:
        Version string if available, None otherwise
    """
    try:
        if name == "scrcpy":
            result = subprocess.run(
                [str(exe_path), "--version"], capture_output=True, text=True, timeout=5
            )
        elif name == "adb":
            result = subprocess.run(
                [str(exe_path), "version"], capture_output=True, text=True, timeout=5
            )
        else:
            return None

        if result.returncode == 0:
            return result.stdout.strip()

    except (subprocess.SubprocessError, FileNotFoundError):
        pass

    return None


def download_file(url: str, dest_path: Path, progress_callback=None) -> bool:
    """
    Download file from URL.

    Args:
        url: Download URL
        dest_path: Destination file path
        progress_callback: Optional callback for progress updates

    Returns:
        True if download successful, False otherwise
    """
    try:
        # Create SSL context that doesn't verify certificates (for corporate/proxy environments)
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

        def report_hook(block_num, block_size, total_size):
            if progress_callback and total_size > 0:
                downloaded = block_num * block_size
                percent = min(100, (downloaded / total_size) * 100)
                progress_callback(percent, downloaded, total_size)

        # Use custom SSL context for download
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context))
        urllib.request.install_opener(opener)

        urllib.request.urlretrieve(
            url, dest_path, reporthook=report_hook if progress_callback else None
        )
        return True

    except Exception as e:
        print(f"Error downloading {url}: {e}", file=sys.stderr)
        return False


def extract_archive(archive_path: Path, dest_dir: Path) -> bool:
    """
    Extract archive file.

    Args:
        archive_path: Path to archive file
        dest_dir: Destination directory

    Returns:
        True if extraction successful, False otherwise
    """
    try:
        if archive_path.suffix == ".zip":
            import zipfile  # noqa: F811

            with zipfile.ZipFile(archive_path, "r") as zip_ref:
                zip_ref.extractall(dest_dir)
        elif archive_path.suffix == ".gz":
            with tarfile.open(archive_path, "r:gz") as tar_ref:
                tar_ref.extractall(dest_dir)
        else:
            return False

        return True

    except Exception as e:
        print(f"Error extracting {archive_path}: {e}", file=sys.stderr)
        return False


def set_executable_permissions(file_path: Path) -> bool:
    """
    Set executable permissions on file (Unix-like systems).

    Args:
        file_path: Path to file

    Returns:
        True if successful, False otherwise
    """
    if SYSTEM == "windows":
        return True  # Windows doesn't use Unix permissions

    try:
        os.chmod(file_path, 0o755)
        return True
    except Exception as e:
        print(f"Error setting permissions on {file_path}: {e}", file=sys.stderr)
        return False


def download_scrcpy(progress_callback=None) -> Optional[Path]:
    """
    Download scrcpy for current platform (includes adb).

    Args:
        progress_callback: Optional callback for progress updates

    Returns:
        Path to scrcpy executable if successful, None otherwise
    """
    url = get_scrcpy_download_url()
    if not url:
        print(f"scrcpy download not supported for platform: {SYSTEM}", file=sys.stderr)
        return None

    bin_dir = get_bin_dir()

    # Download archive
    archive_name = url.split("/")[-1]
    archive_path = bin_dir / archive_name

    if not download_file(url, archive_path, progress_callback):
        return None

    # Extract
    if not extract_archive(archive_path, bin_dir):
        archive_path.unlink()
        return None

    # Find executable in extracted directory
    exe_name = "scrcpy.exe" if SYSTEM == "windows" else "scrcpy"

    # Look for scrcpy in extracted directory
    for item in bin_dir.iterdir():
        if item.is_dir() and "scrcpy" in item.name.lower():
            exe_path = item / exe_name
            if exe_path.exists():
                # Set permissions for scrcpy
                set_executable_permissions(exe_path)

                # Also set permissions for adb if it exists in the same directory
                adb_name = "adb.exe" if SYSTEM == "windows" else "adb"
                adb_path = item / adb_name
                if adb_path.exists():
                    set_executable_permissions(adb_path)

                archive_path.unlink()  # Clean up archive
                return exe_path

    archive_path.unlink()  # Clean up archive
    return None


def check_and_setup_tools() -> Tuple[Optional[Path], Optional[Path]]:
    """
    Check for scrcpy and adb.

    Note: scrcpy package includes adb, so both are available after downloading scrcpy.

    Returns:
        Tuple of (scrcpy_path, adb_path), either can be None if not found
    """
    scrcpy_path = find_executable("scrcpy")
    adb_path = find_executable("adb")

    return scrcpy_path, adb_path


if __name__ == "__main__":
    # CLI for testing
    print(f"Platform: {SYSTEM} ({MACHINE})")
    print(f"Project root: {get_project_root()}")
    print(f"Bin directory: {get_bin_dir()}")
    print()

    scrcpy = find_executable("scrcpy")
    print(f"scrcpy: {scrcpy}")
    if scrcpy:
        version = check_executable_version(scrcpy, "scrcpy")
        print(f"  Version: {version}")

    adb = find_executable("adb")
    print(f"adb: {adb}")
    if adb:
        version = check_executable_version(adb, "adb")
        print(f"  Version: {version}")
