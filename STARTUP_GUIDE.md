# 应用启动指南

## ✅ 启动问题已修复!

**问题**: 配置未初始化导致启动失败  
**解决**: 在 `main.py` 中添加了 `initialize_config()` 调用  
**日期**: 2025-11-11

---

## 🚀 启动应用

### 方法 1: 直接启动 (推荐)
```bash
python main.py
```

### 方法 2: 使用虚拟环境
```bash
source venv/bin/activate
python main.py
```

### 方法 3: 后台运行
```bash
python main.py &
```

---

## 🧪 启动前测试

运行以下命令测试所有组件:
```bash
python test_startup.py
```

测试内容:
- ✅ 配置初始化
- ✅ 数据库初始化
- ✅ 服务初始化 (DeviceDiscoveryService + DeviceControlService)
- ✅ UI 组件初始化 (DeviceManager)

---

## 📝 修复详情

### 修改文件: `main.py`

**添加的代码**:
```python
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
```

### 初始化顺序:
1. **配置初始化** - `initialize_config()`
2. **日志初始化** - `get_logger(__name__)`
3. **Qt 应用** - `QApplication()`
4. **主窗口** - `MainWindow()`
   - DeviceManager (需要配置)
     - DeviceDiscoveryService (需要配置和数据库)
     - DeviceControlService (需要配置和数据库)

---

## 🎯 启动后功能

### 主窗口布局:
```
┌─────────────────────────────────────────────────┐
│  菜单栏: 文件 | 视图 | 设备 | 脚本 | 帮助      │
├──────────────┬──────────────────────────────────┤
│              │                                  │
│  设备管理器   │      设备屏幕墙 (待实现)          │
│              │                                  │
│ 🔍 发现设备   │                                  │
│ 🔗 连接      │                                  │
│ 🔌 断开      │                                  │
│ 🔄 刷新      │                                  │
│              │                                  │
│ [设备列表]    │                                  │
│              │                                  │
├──────────────┴──────────────────────────────────┤
│  日志面板                                       │
│  [实时日志输出]                                 │
└─────────────────────────────────────────────────┘
```

### 可用功能:
- ✅ **发现设备** - 扫描 USB 和 WiFi 设备
- ✅ **连接设备** - 建立 ADB 连接
- ✅ **断开设备** - 清理连接和会话
- ✅ **实时监控** - 心跳和状态更新
- ✅ **设备列表** - 显示所有已发现的设备
- ✅ **日志记录** - 所有操作记录到日志面板

### 快捷键:
- `Ctrl+N` - 扫描网络设备
- `Ctrl+R` - 刷新设备列表
- `Ctrl+D` - 连接选中设备
- `Ctrl+L` - 显示/隐藏日志面板
- `Ctrl+Q` - 退出应用

---

## 🔍 故障排查

### 问题 1: 配置文件未找到
```
Error: Configuration file not found: config/settings.json
```

**解决**: 确保 `config/settings.json` 文件存在
```bash
ls -la config/settings.json
```

### 问题 2: 数据库目录不存在
**自动处理**: 应用会自动创建 `data/` 目录

### 问题 3: ADB 未找到
**不影响启动**: ADB 路径为空时应用仍可启动,但无法发现设备

检查 ADB:
```bash
which adb
```

设置 ADB 路径 (在 `config/settings.json`):
```json
{
  "adb": {
    "path": "/usr/local/bin/adb"  // 或你的 ADB 路径
  }
}
```

### 问题 4: 虚拟环境未激活
```bash
# 激活虚拟环境
source venv/bin/activate

# 检查是否激活
which python  # 应该显示 venv/bin/python
```

---

## 📊 启动日志示例

正常启动日志:
```
INFO - Logging initialized (level: INFO)
INFO - Log file: /Users/xxx/smart-phone-group-control/logs/app.log
INFO - Configuration initialized successfully
INFO - Starting application...
INFO - Database initialized successfully
INFO - DeviceDiscoveryService initialized
INFO - DeviceControlService initialized
INFO - DeviceManager initialized
INFO - Main window initialized
```

---

## 🎉 下一步

启动成功后:

1. **测试设备发现**
   - 连接 Android 设备 (USB 或 WiFi)
   - 点击 "🔍 发现设备"
   - 查看设备列表

2. **测试设备连接**
   - 选择设备
   - 点击 "🔗 连接"
   - 观察状态变为 "已连接" (绿色)

3. **测试实时监控**
   - 查看心跳时间更新
   - 观察底部日志输出

4. **准备 User Story 2**
   - 开始实现设备屏幕墙显示
   - scrcpy 集成
   - 实时屏幕捕获

---

**生成时间**: 2025-11-11  
**修复作者**: GitHub Copilot  
**测试状态**: ✅ 所有组件测试通过
