#!/usr/bin/env python3
"""
测试应用启动流程

检查所有必要的组件是否能正确初始化
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))


def test_config():
    """测试配置初始化"""
    print("🔧 测试配置初始化...")
    try:
        from src.utils.config import initialize_config, get_config
        
        config = initialize_config()
        print(f"  ✅ 配置文件: {config._config_path}")
        print(f"  ✅ 数据库路径: {config.database_path}")
        print(f"  ✅ ADB 路径: {config.adb_path or '(未设置)'}")
        
        # 测试 get_config()
        config2 = get_config()
        assert config is config2, "get_config() 应该返回同一个实例"
        print("  ✅ get_config() 工作正常")
        
        return True
    except Exception as e:
        print(f"  ❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_database():
    """测试数据库初始化"""
    print("\n💾 测试数据库初始化...")
    try:
        from src.services.database import DatabaseService
        from src.utils.config import get_config
        
        config = get_config()
        db_url = f"sqlite:///{config.database_path}"
        
        db = DatabaseService(db_url)
        db.initialize()
        
        print(f"  ✅ 数据库初始化成功")
        print(f"  ✅ 数据库 URL: {db_url}")
        
        return True
    except Exception as e:
        print(f"  ❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_services():
    """测试服务初始化"""
    print("\n🔌 测试服务初始化...")
    try:
        from src.services.device_discovery import DeviceDiscoveryService
        from src.services.device_control import DeviceControlService
        
        print("  测试 DeviceDiscoveryService...")
        discovery = DeviceDiscoveryService()
        print(f"    ✅ DeviceDiscoveryService 初始化成功")
        
        print("  测试 DeviceControlService...")
        control = DeviceControlService()
        print(f"    ✅ DeviceControlService 初始化成功")
        
        return True
    except Exception as e:
        print(f"  ❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ui():
    """测试 UI 初始化 (不显示窗口)"""
    print("\n🎨 测试 UI 组件初始化...")
    try:
        from PySide6.QtWidgets import QApplication
        from src.ui.device_manager import DeviceManager
        
        # 创建 QApplication (UI 必需)
        app = QApplication.instance() or QApplication(sys.argv)
        
        print("  测试 DeviceManager...")
        device_manager = DeviceManager()
        print(f"    ✅ DeviceManager 初始化成功")
        print(f"    ✅ 设备列表: {len(device_manager.devices)} 个设备")
        
        return True
    except Exception as e:
        print(f"  ❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("Smart Phone Group Control - 启动测试")
    print("=" * 60)
    
    results = []
    
    # 测试 1: 配置
    results.append(("配置", test_config()))
    
    # 测试 2: 数据库
    results.append(("数据库", test_database()))
    
    # 测试 3: 服务
    results.append(("服务", test_services()))
    
    # 测试 4: UI
    results.append(("UI", test_ui()))
    
    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name:10} {status}")
    
    print(f"\n总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有测试通过! 应用可以正常启动。")
        print("\n运行以下命令启动应用:")
        print("  python main.py")
        return 0
    else:
        print(f"\n⚠️  {total - passed} 个测试失败,请检查错误信息。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
