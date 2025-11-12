# 状态栏功能说明

## 概述
主窗口底部的状态栏提供实时系统状态监控和操作进度反馈。

## 状态栏组件

### 1. 消息区域（左侧，动态宽度）
- 显示当前操作状态或提示信息
- 默认显示"就绪"
- 操作执行时显示相应提示（如"刷新设备列表..."、"扫描网络设备…"等）

### 2. 进度条（操作执行时显示）
- 忙碌状态时显示不确定性进度动画
- 宽度：140px
- 默认隐藏，仅在执行耗时操作时显示

### 3. 系统资源指示器（右侧，永久显示）

#### 内存使用率
- 格式：`内存: XX.X%`
- 显示当前系统内存使用百分比
- 使用 `psutil.virtual_memory().percent` 获取
- 更新频率：每 30 秒

#### CPU 使用率
- 格式：`CPU: XX.X%`
- 显示当前系统 CPU 使用百分比
- 使用 `psutil.cpu_percent(interval=0.1)` 获取
- 更新频率：每 30 秒

#### 数据库状态
- 格式：`DB: OK` 或 `DB: ERR`
- 显示数据库连接状态
- OK：数据库连接正常
- ERR：数据库连接失败或未初始化

#### 网络 IP 地址
- 格式：`IP: XXX.XXX.XXX.XXX` 或 `IP: -`
- 显示本机当前 IP 地址
- 使用 `get_local_ip()` 获取
- `-` 表示无法获取 IP 地址

#### ADB 设备数量
- 格式：`ADB: N` 或 `ADB: -`
- 显示当前连接的 ADB 设备数量
- N：已连接设备数量（0-99+）
- `-`：ADB 未找到或查询失败

## 技术实现

### 非阻塞更新
所有状态栏指示器的更新都通过后台线程执行，避免阻塞主 UI 线程：

```python
class StatusUpdateWorker(QThread):
    """后台工作线程，用于状态栏更新"""
    status_ready = Signal(dict)  # 线程安全的信号
```

### 更新流程
1. 主线程调用 `update_status_bar()`
2. 创建 `StatusUpdateWorker` 线程
3. 后台线程执行所有状态检查（DB、网络、ADB、内存、CPU）
4. 通过信号将结果发送回主线程
5. 主线程在 `_apply_status_update()` 中更新 UI

### 自动刷新
- 使用 `QTimer` 每 30 秒自动刷新一次状态栏
- 定时器在 `_init_ui()` 中初始化并启动

## API 方法

### set_status_message(message: str, timeout_ms: int | None = None)
设置状态栏消息文本。

**参数**:
- `message`: 要显示的消息文本
- `timeout_ms`: 可选，消息显示超时时间（毫秒），超时后恢复"就绪"

**示例**:
```python
self.set_status_message("正在保存配置...", timeout_ms=3000)  # 3秒后恢复
```

### set_busy(message: str = "正在处理…")
进入忙碌状态，显示进度条和提示消息。

**参数**:
- `message`: 忙碌时显示的提示消息

**示例**:
```python
self.set_busy("扫描网络设备…")
```

### clear_busy()
退出忙碌状态，隐藏进度条并恢复"就绪"状态。

**示例**:
```python
self.clear_busy()
```

### update_status_bar()
手动触发状态栏刷新（非阻塞）。

通常由定时器自动调用，也可在需要时手动调用。

**示例**:
```python
self.update_status_bar()  # 立即刷新状态栏
```

## 使用示例

### 示例 1：执行耗时操作
```python
def _on_scan_network(self):
    """扫描网络设备"""
    self.set_busy("扫描网络设备…")
    
    # 执行扫描操作...
    # （实际实现中应使用后台线程）
    
    # 完成后清除忙碌状态
    QTimer.singleShot(1500, self.clear_busy)
```

### 示例 2：操作完成后刷新状态
```python
def _on_refresh_devices(self):
    """刷新设备列表"""
    self.set_busy("刷新设备列表...")
    
    def _finish_refresh() -> None:
        self.clear_busy()
        self.update_status_bar()  # 刷新 ADB 设备数
    
    QTimer.singleShot(800, _finish_refresh)
```

### 示例 3：临时消息提示
```python
def _on_save_config(self):
    """保存配置"""
    # ... 保存逻辑 ...
    
    # 显示成功消息，3秒后自动消失
    self.set_status_message("配置已保存", timeout_ms=3000)
```

## 性能考虑

1. **后台线程执行**：所有状态检查在后台线程执行，不阻塞 UI
2. **合理刷新频率**：30 秒自动刷新，避免频繁查询系统资源
3. **异常处理**：所有状态检查都有异常捕获，失败时显示默认值（`-` 或 `ERR`）
4. **资源释放**：Worker 线程完成后自动删除（`deleteLater()`）

## 依赖项

- **psutil** (≥5.9.0)：用于系统资源监控（内存、CPU）
- **PySide6**：Qt 框架，提供 QThread、QTimer 等组件
- **自定义工具**：
  - `src.services.database.get_database_service()`
  - `src.utils.network.get_local_ip()`
  - `src.utils.network.get_adb_devices()`
  - `src.utils.first_run.get_tool_info()`

## 未来扩展建议

1. **可配置刷新间隔**：允许用户在设置中调整状态栏刷新频率
2. **颜色警告**：内存/CPU 超过阈值时变色提示（如红色）
3. **点击交互**：点击指示器显示详细信息弹窗
4. **历史图表**：记录并显示资源使用历史曲线
5. **更多指标**：磁盘使用率、网络流量、电池状态等
