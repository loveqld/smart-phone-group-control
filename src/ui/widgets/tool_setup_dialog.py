"""
Tool setup dialog for downloading scrcpy and adb.

Shows download progress and user consent prompts.
"""

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QProgressBar,
    QTextEdit,
)
from PySide6.QtCore import Signal, QThread
from typing import Optional


class DownloadThread(QThread):
    """Background thread for downloading tools."""

    progress = Signal(str, int, int, int)  # tool_name, percent, downloaded, total
    finished = Signal(bool, str)  # success, message

    def __init__(self, parent=None):
        super().__init__(parent)
        self.should_download = True

    def run(self):
        """Run the download process."""
        try:
            from src.utils.first_run import setup_missing_tools

            def progress_callback(tool_name, percent, downloaded, total):
                self.progress.emit(tool_name, percent, downloaded, total)

            scrcpy_path, adb_path = setup_missing_tools(progress_callback)

            if scrcpy_path and adb_path:
                self.finished.emit(True, "工具安装成功")
            else:
                self.finished.emit(False, "工具安装失败，请检查网络连接")

        except Exception as e:
            self.finished.emit(False, f"下载错误: {str(e)}")


class ToolSetupDialog(QDialog):
    """
    Dialog for setting up scrcpy and adb tools.

    Shows:
    - Missing tools information
    - Download progress
    - User consent prompt
    """

    def __init__(self, missing_tools: list, parent=None):
        super().__init__(parent)
        self.missing_tools = missing_tools
        self.download_thread: Optional[DownloadThread] = None

        self.setWindowTitle("工具设置")
        self.setMinimumWidth(500)
        self.setMinimumHeight(350)

        self._init_ui()

    def _init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout()

        # Title
        title = QLabel("需要下载必需的工具")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)

        # Missing tools info
        info_text = "以下工具未找到，需要自动下载:\n\n"

        # Show which tools are missing
        if "scrcpy" in self.missing_tools:
            info_text += "• scrcpy - 用于设备屏幕镜像\n"
        if "adb" in self.missing_tools:
            info_text += "• adb - 用于设备连接和控制\n"

        # Add explanation that scrcpy includes adb
        if "scrcpy" in self.missing_tools or "adb" in self.missing_tools:
            info_text += "\n注意: scrcpy 安装包已包含 adb 工具。"

        info_text += "\n这些工具将下载到应用程序的 bin 目录中。"

        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        # Progress section (initially hidden)
        self.progress_widget = QVBoxLayout()

        self.status_label = QLabel("准备下载...")
        self.progress_widget.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_widget.addWidget(self.progress_bar)

        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMaximumHeight(100)
        self.progress_widget.addWidget(self.detail_text)

        # Hide progress initially
        for i in range(self.progress_widget.count()):
            item = self.progress_widget.itemAt(i)
            if item.widget():
                item.widget().hide()

        layout.addLayout(self.progress_widget)

        layout.addStretch()

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)

        self.download_button = QPushButton("开始下载")
        self.download_button.setDefault(True)
        self.download_button.clicked.connect(self._start_download)
        button_layout.addWidget(self.download_button)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    def _start_download(self):
        """Start the download process."""
        # Show progress widgets
        for i in range(self.progress_widget.count()):
            item = self.progress_widget.itemAt(i)
            if item.widget():
                item.widget().show()

        # Disable download button
        self.download_button.setEnabled(False)
        self.cancel_button.setEnabled(False)

        # Start download thread
        self.download_thread = DownloadThread(self)
        self.download_thread.progress.connect(self._on_progress)
        self.download_thread.finished.connect(self._on_finished)
        self.download_thread.start()

    def _on_progress(self, tool_name: str, percent: int, downloaded: int, total: int):
        """Handle download progress updates."""
        self.status_label.setText(f"正在下载 {tool_name}...")
        self.progress_bar.setValue(percent)

        # Format sizes
        downloaded_mb = downloaded / (1024 * 1024)
        total_mb = total / (1024 * 1024)

        detail = f"{tool_name}: {downloaded_mb:.1f}MB / {total_mb:.1f}MB ({percent}%)"
        self.detail_text.append(detail)

    def _on_finished(self, success: bool, message: str):
        """Handle download completion."""
        if success:
            self.status_label.setText("✓ 下载完成")
            self.progress_bar.setValue(100)
            self.detail_text.append(f"\n{message}")

            # Close dialog after short delay
            from PySide6.QtCore import QTimer

            QTimer.singleShot(1000, self.accept)
        else:
            self.status_label.setText("✗ 下载失败")
            self.detail_text.append(f"\n错误: {message}")
            self.cancel_button.setEnabled(True)
            self.cancel_button.setText("关闭")

    def closeEvent(self, event):
        """Handle dialog close."""
        if self.download_thread and self.download_thread.isRunning():
            # Don't allow closing while downloading
            event.ignore()
        else:
            event.accept()
