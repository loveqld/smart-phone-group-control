"""
Test configuration loading and logging setup.
"""

import json
import logging.config
from pathlib import Path


def test_settings_loading():
    """Test loading settings.json"""
    settings_path = Path("config/settings.json")
    
    if not settings_path.exists():
        print(f"❌ Settings file not found: {settings_path}")
        return False
    
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            settings = json.load(f)
        
        print("✓ Settings loaded successfully")
        print(f"  - Database: {settings.get('database', {}).get('path')}")
        print(f"  - ADB path: {settings.get('adb', {}).get('executable_path')}")
        print(f"  - scrcpy path: {settings.get('scrcpy', {}).get('executable_path')}")
        print(f"  - Auto download: {settings.get('adb', {}).get('auto_download')}")
        return True
    
    except Exception as e:
        print(f"❌ Failed to load settings: {e}")
        return False


def test_logging_config():
    """Test logging configuration"""
    logging_conf = Path("config/logging.conf")
    
    if not logging_conf.exists():
        print(f"❌ Logging config not found: {logging_conf}")
        return False
    
    try:
        # Load logging config
        logging.config.fileConfig(logging_conf)
        
        # Test logging
        logger = logging.getLogger(__name__)
        logger.info("Test info message")
        logger.warning("Test warning message")
        logger.error("Test error message")
        
        print("✓ Logging configured successfully")
        
        # Check if log file was created
        log_file = Path("logs/app.log")
        if log_file.exists():
            print(f"✓ Log file created: {log_file}")
            print(f"  Size: {log_file.stat().st_size} bytes")
            return True
        else:
            print("ℹ Log file not created yet (needs write event)")
            return True
    
    except Exception as e:
        print(f"❌ Failed to configure logging: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Testing Configuration Loading")
    print("=" * 60)
    
    print("\n1. Testing settings.json...")
    settings_ok = test_settings_loading()
    
    print("\n2. Testing logging.conf...")
    logging_ok = test_logging_config()
    
    print("\n" + "=" * 60)
    if settings_ok and logging_ok:
        print("✓ All configuration tests passed!")
    else:
        print("❌ Some configuration tests failed")
    print("=" * 60)
