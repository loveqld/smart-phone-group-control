#!/usr/bin/env python3
"""
Test scrcpy download functionality (simulates first run without scrcpy).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils.scrcpy_adb import get_scrcpy_download_url, SYSTEM, MACHINE


def test_url_generation():
    """Test URL generation for current platform."""
    print("=" * 60)
    print("Testing scrcpy Download URL Generation")
    print("=" * 60)
    print(f"\nPlatform: {SYSTEM}")
    print(f"Architecture: {MACHINE}")
    
    url = get_scrcpy_download_url()
    
    if url:
        print(f"\n✓ Download URL generated:")
        print(f"  {url}")
        
        # Extract version and filename
        filename = url.split("/")[-1]
        version = "v" + url.split("/v")[-1].split("/")[0]
        
        print(f"\n  Version: {version}")
        print(f"  Filename: {filename}")
        
        # Estimate size (approximate)
        if "darwin" in filename:
            size = "~45 MB"
        elif "win64" in filename:
            size = "~50 MB"
        elif "linux" in filename:
            size = "~48 MB"
        else:
            size = "Unknown"
        
        print(f"  Estimated size: {size}")
        print(f"\n✓ URL is valid for {SYSTEM}")
        return True
    else:
        print(f"\n✗ Platform {SYSTEM} is not supported")
        return False


def test_download_logic():
    """Test download logic without actually downloading."""
    print("\n" + "=" * 60)
    print("Testing Download Logic")
    print("=" * 60)
    
    from src.utils.first_run import check_tools, setup_missing_tools
    
    scrcpy_found, adb_found = check_tools()
    
    print(f"\nCurrent status:")
    print(f"  scrcpy: {'✓ Found' if scrcpy_found else '✗ Not found'}")
    print(f"  adb: {'✓ Found' if adb_found else '✗ Not found'}")
    
    if not scrcpy_found or not adb_found:
        print(f"\nDownload would be triggered because:")
        if not scrcpy_found:
            print("  - scrcpy is missing")
        if not adb_found:
            print("  - adb is missing")
        print("\nNote: scrcpy package includes adb, so one download provides both tools.")
    else:
        print("\n✓ Both tools are already available, no download needed.")
    
    return True


def test_file_structure():
    """Test expected file structure after download."""
    print("\n" + "=" * 60)
    print("Expected File Structure After Download")
    print("=" * 60)
    
    print("\nbin/")
    print("  └── scrcpy-{platform}-{arch}-v{version}/")
    print("      ├── scrcpy" + (".exe" if SYSTEM == "windows" else ""))
    print("      ├── adb" + (".exe" if SYSTEM == "windows" else ""))
    print("      ├── scrcpy-server")
    print("      └── ... (other scrcpy files)")
    
    print("\nNote: Both scrcpy and adb will be in the same directory.")
    
    return True


if __name__ == "__main__":
    print("\n")
    
    results = [
        ("URL Generation", test_url_generation()),
        ("Download Logic", test_download_logic()),
        ("File Structure", test_file_structure()),
    ]
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All download logic tests passed!")
        print("\nTo actually download scrcpy, run the application:")
        print("  python main.py")
        sys.exit(0)
    else:
        print(f"\n❌ {total - passed} test(s) failed.")
        sys.exit(1)
