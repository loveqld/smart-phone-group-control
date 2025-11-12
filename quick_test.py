#!/usr/bin/env python3
"""
Quick test suite for Phase 1 implementation.
Run this to verify all core functionality.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))


def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    try:
        from src.utils import scrcpy_adb, first_run
        from src.ui import main_window
        from src.ui.widgets import tool_setup_dialog
        print("  ✓ All modules importable")
        return True
    except ImportError as e:
        print(f"  ✗ Import failed: {e}")
        return False


def test_platform_detection():
    """Test platform detection."""
    print("Testing platform detection...")
    try:
        from src.utils.scrcpy_adb import SYSTEM, MACHINE
        print(f"  ✓ Platform: {SYSTEM} ({MACHINE})")
        return True
    except Exception as e:
        print(f"  ✗ Platform detection failed: {e}")
        return False


def test_tool_detection():
    """Test tool detection."""
    print("Testing tool detection...")
    try:
        from src.utils.first_run import check_tools, get_tool_info
        
        scrcpy_found, adb_found = check_tools()
        print(f"  scrcpy: {'✓ Found' if scrcpy_found else '✗ Not found'}")
        print(f"  adb: {'✓ Found' if adb_found else '✗ Not found'}")
        
        info = get_tool_info()
        if scrcpy_found and info["scrcpy"]["version"]:
            print(f"    Version: {info['scrcpy']['version']}")
        if adb_found and info["adb"]["version"]:
            print(f"    Version: {info['adb']['version']}")
        
        return True
    except Exception as e:
        print(f"  ✗ Tool detection failed: {e}")
        return False


def test_config_files():
    """Test configuration files exist and are valid."""
    print("Testing configuration files...")
    
    config_files = [
        "config/logging.conf",
        "config/settings.json",
        "requirements.txt",
        "pyproject.toml",
        ".flake8",
        ".gitignore",
    ]
    
    all_ok = True
    for file_path in config_files:
        path = Path(file_path)
        if path.exists():
            print(f"  ✓ {file_path}")
        else:
            print(f"  ✗ {file_path} missing")
            all_ok = False
    
    return all_ok


def test_directory_structure():
    """Test directory structure."""
    print("Testing directory structure...")
    
    required_dirs = [
        "src/models",
        "src/services",
        "src/ui/widgets",
        "src/utils",
        "tests/unit",
        "tests/integration",
        "tests/ui",
        "config",
        "bin",
        "logs",
    ]
    
    all_ok = True
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.is_dir():
            print(f"  ✓ {dir_path}/")
        else:
            print(f"  ✗ {dir_path}/ missing")
            all_ok = False
    
    return all_ok


def run_all_tests():
    """Run all tests."""
    print("=" * 60)
    print("Phase 1 Quick Test Suite")
    print("=" * 60)
    print()
    
    tests = [
        ("Imports", test_imports),
        ("Platform Detection", test_platform_detection),
        ("Tool Detection", test_tool_detection),
        ("Configuration Files", test_config_files),
        ("Directory Structure", test_directory_structure),
    ]
    
    results = []
    for name, test_func in tests:
        print(f"\n{name}")
        print("-" * 60)
        result = test_func()
        results.append((name, result))
        print()
    
    # Summary
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    print()
    print(f"Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Phase 1 is ready.")
        return 0
    else:
        print(f"\n❌ {total - passed} test(s) failed.")
        return 1


if __name__ == "__main__":
    sys.exit(run_all_tests())
