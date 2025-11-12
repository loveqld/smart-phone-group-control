"""Screen capture service using scrcpy (Phase 4 - initial stub).

This service will manage starting/stopping per-device screen capture sessions
and provide access to the latest frame for UI display.

TDD Strategy:
- Initial stub created with minimal API signatures.
- Unit and integration tests will fail until methods are implemented.

Future Implementation Notes:
- Use scrcpy server via subprocess with --output-format=fmpeg / raw stream
- Parse incoming video frames (e.g., using FFmpeg / av library) -> QImage
- Maintain per-device frame cache and timing metadata for performance tests
- Provide adaptive quality management (bitrate / resolution / FPS)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, List, Tuple
import time
import subprocess
import os

from src.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class _CaptureSession:
    device_id: str
    started_at: float
    process: Optional[object] = None  # Placeholder for subprocess.Popen
    last_frame: Optional[bytes] = None
    frame_timestamp: Optional[float] = None
    active: bool = False


class ScreenCaptureService:
    """Manage screen capture sessions for connected devices (stub)."""

    def __init__(self):
        self._sessions: Dict[str, _CaptureSession] = {}

    # --------------------
    # Public API (to be used by tests and UI layer)
    # --------------------

    def start_capture(
        self,
        device_id: str,
        *,
        display: bool = True,
        width: Optional[int] = None,
        bitrate_mbps: Optional[int] = None,
        max_fps: Optional[int] = None,
        extra_args: Optional[List[str]] = None,
    ) -> bool:
        """Start screen capture for a device by launching scrcpy.

        Args:
            device_id: ADB serial (e.g., '127.0.0.1:5555')
            display: If True, let scrcpy create its own window. If False, try headless.
            width: Optional max video width (pixels)
            bitrate_mbps: Optional bitrate in Mbps
            max_fps: Optional maximum FPS
            extra_args: Additional scrcpy args

        Returns:
            True if process started successfully; False otherwise.
        """
        # Already active
        sess = self._sessions.get(device_id)
        if sess and sess.active and sess.process is not None and sess.process.poll() is None:
            logger.info(f"Screen capture already active for {device_id}")
            return True

        # Build command
        try:
            cmd = self.build_scrcpy_command(
                device_id,
                width=width,
                bitrate=bitrate_mbps,
                max_fps=max_fps,
            )
        except Exception as e:
            logger.error(f"Failed to build scrcpy command: {e}")
            return False

        # Prefer headless if requested. Note: flag name varies by scrcpy version; do not add unknown flags.
        # We keep default (display=True) to ensure compatibility; when display=False, we try '--no-window'.
        if not display:
            # Try to run without opening a window if the installed version supports it.
            # If the flag is unsupported, scrcpy will fail; callers can fallback to display=True.
            cmd = cmd + ["--no-window"]

        if extra_args:
            cmd = cmd + list(extra_args)

        # Launch process
        try:
            logger.info("Launching scrcpy: %s", " ".join(cmd))
            # Detach stdio unless headless stream parsing is implemented
            stdout = subprocess.DEVNULL
            stderr = subprocess.PIPE  # keep stderr for diagnostics
            # On macOS, ensure PATH includes project bin for adb if scrcpy expects it
            env = os.environ.copy()
            # Start
            proc = subprocess.Popen(cmd, stdout=stdout, stderr=stderr, env=env)

            # Create or update session
            session = _CaptureSession(
                device_id=device_id,
                started_at=time.time(),
                process=proc,
                last_frame=None,
                frame_timestamp=None,
                active=True,
            )
            self._sessions[device_id] = session
            return True
        except FileNotFoundError:
            logger.error("scrcpy executable not found. Verify installation and config.scrcpy_path")
            return False
        except Exception as e:
            logger.error(f"Failed to start scrcpy for {device_id}: {e}")
            return False

    def stop_capture(self, device_id: str) -> None:
        """Stop screen capture for a device (terminate scrcpy)."""
        session = self._sessions.get(device_id)
        if not session:
            return
        session.active = False
        proc = session.process
        session.process = None
        if proc is None:
            return
        try:
            # Graceful terminate
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
        except Exception as e:
            logger.warning(f"Error stopping scrcpy for {device_id}: {e}")

    def is_capturing(self, device_id: str) -> bool:
        """Return whether capture session is active."""
        session = self._sessions.get(device_id)
        return bool(session and session.active)

    def get_latest_frame(self, device_id: str) -> Optional[bytes]:
        """Return latest raw frame bytes (stub returns None)."""
        session = self._sessions.get(device_id)
        if not session:
            return None
        return session.last_frame  # None for now

    def build_scrcpy_command(
        self, device_id: str, width: Optional[int] = None, bitrate: Optional[int] = None, max_fps: Optional[int] = None
    ) -> List[str]:
        """Build scrcpy command line for this device (stub).

        Raises:
            ValueError: if required scrcpy executable not found in config.
        """
        from src.utils.config import get_config

        cfg = get_config()
        exe = cfg.scrcpy_path
        if not exe:
            raise ValueError("scrcpy executable path not configured yet")

        cmd = [exe, "--serial", device_id, "--stay-awake", "--no-control", "--no-audio"]
        if width:
            cmd += ["--max-size", str(width)]
        if bitrate:
            cmd += ["--bit-rate", f"{bitrate}M"]
        if max_fps:
            cmd += ["--max-fps", str(max_fps)]
        return cmd

    # --------------------
    # Future private helpers (stream parsing, process management) will go here.
    # --------------------

__all__ = ["ScreenCaptureService"]
