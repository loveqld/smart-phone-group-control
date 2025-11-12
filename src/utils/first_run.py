"""
First-run checks and tool setup.

This module handles:
1. Checking if scrcpy/adb are available
2. Auto-downloading scrcpy (which includes adb)
3. Setting up executable permissions

Note: scrcpy package includes adb, so downloading scrcpy provides both tools.
"""

from pathlib import Path
from typing import Tuple, Optional

from src.utils.scrcpy_adb import find_executable, download_scrcpy, check_executable_version


def check_tools() -> Tuple[bool, bool]:
    """
    Check if scrcpy and adb are available.

    Returns:
        Tuple of (scrcpy_found, adb_found)
    """
    scrcpy_path = find_executable("scrcpy")
    adb_path = find_executable("adb")

    return scrcpy_path is not None, adb_path is not None


def setup_missing_tools(download_callback=None) -> Tuple[Optional[Path], Optional[Path]]:
    """
    Setup missing tools by downloading scrcpy (which includes adb).

    Args:
        download_callback: Optional callback(tool_name, progress, downloaded, total)

    Returns:
        Tuple of (scrcpy_path, adb_path)
    """
    scrcpy_found, adb_found = check_tools()

    scrcpy_path = find_executable("scrcpy") if scrcpy_found else None
    adb_path = find_executable("adb") if adb_found else None

    # Download scrcpy if either tool is missing
    # (scrcpy package includes adb, so one download provides both)
    if not scrcpy_found or not adb_found:

        def scrcpy_progress(percent, downloaded, total):
            if download_callback:
                download_callback("scrcpy", percent, downloaded, total)

        scrcpy_path = download_scrcpy(scrcpy_progress)

        # After downloading scrcpy, re-check for adb (it's included in the package)
        if scrcpy_path:
            adb_path = find_executable("adb")

    return scrcpy_path, adb_path


def get_tool_info() -> dict:
    """
    Get information about available tools.

    Returns:
        Dict with tool information
    """
    scrcpy_path = find_executable("scrcpy")
    adb_path = find_executable("adb")

    info = {
        "scrcpy": {
            "found": scrcpy_path is not None,
            "path": str(scrcpy_path) if scrcpy_path else None,
            "version": check_executable_version(scrcpy_path, "scrcpy") if scrcpy_path else None,
        },
        "adb": {
            "found": adb_path is not None,
            "path": str(adb_path) if adb_path else None,
            "version": check_executable_version(adb_path, "adb") if adb_path else None,
        },
    }

    return info


if __name__ == "__main__":
    # CLI testing
    print("Checking tools...")
    info = get_tool_info()

    for tool, data in info.items():
        print(f"\n{tool.upper()}:")
        print(f"  Found: {data['found']}")
        if data["found"]:
            print(f"  Path: {data['path']}")
            print(f"  Version: {data['version']}")
