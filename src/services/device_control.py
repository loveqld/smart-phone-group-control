"""
DeviceControlService - manages device connections and session lifecycle.

Handles connection state management, heartbeat updates, quality metrics
tracking, and session lifecycle for connected devices.
"""

import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta

from src.models.device import Device, ConnectionStatus
from src.models.connection_session import ConnectionSession
from src.services.database import DatabaseService
from src.utils.config import get_config
from src.utils.exceptions import DeviceConnectionError

logger = logging.getLogger(__name__)


class DeviceControlService:
    """
    Service for controlling connected devices.

    Manages connection lifecycle, heartbeat monitoring, quality metrics,
    and session state for active device connections.
    """

    def __init__(self):
        """Initialize DeviceControlService."""
        config = get_config()
        database_url = f"sqlite:///{config.database_path}"
        self.db_service = DatabaseService(database_url)
        self.db_service.initialize()

        # Heartbeat configuration
        self._heartbeat_interval = 5  # seconds
        self._heartbeat_timeout = 30  # seconds

        # Quality metrics configuration
        self._metrics_update_interval = 10  # seconds

        # Active monitoring tasks
        self._monitoring_tasks: Dict[str, asyncio.Task] = {}

        logger.info("DeviceControlService initialized")

    async def start_monitoring(self, device_id: str) -> bool:
        """
        Start monitoring a connected device.

        Begins heartbeat updates and quality metrics tracking for the device.

        Args:
            device_id: ID of device to monitor

        Returns:
            True if monitoring started successfully, False otherwise
        """
        try:
            # Check if device exists and is connected
            with self.db_service.get_session() as session:
                device = session.query(Device).filter_by(id=device_id).first()
                if not device:
                    logger.error(f"Device {device_id} not found")
                    return False

                if device.connection_status != ConnectionStatus.CONNECTED:
                    logger.error(f"Device {device_id} is not connected")
                    return False

                # Get active session
                active_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                if not active_session:
                    logger.error(f"No active session for device {device_id}")
                    return False

            # Stop existing monitoring if any
            await self.stop_monitoring(device_id)

            # Start monitoring task
            task = asyncio.create_task(self._monitor_device(device_id))
            self._monitoring_tasks[device_id] = task

            logger.info(f"Started monitoring device {device_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to start monitoring for device {device_id}: {e}")
            return False

    async def stop_monitoring(self, device_id: str) -> bool:
        """
        Stop monitoring a device.

        Stops heartbeat updates and quality metrics tracking.

        Args:
            device_id: ID of device to stop monitoring

        Returns:
            True if monitoring stopped successfully, False otherwise
        """
        try:
            if device_id in self._monitoring_tasks:
                task = self._monitoring_tasks[device_id]
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

                del self._monitoring_tasks[device_id]
                logger.info(f"Stopped monitoring device {device_id}")

            return True

        except Exception as e:
            logger.error(f"Failed to stop monitoring for device {device_id}: {e}")
            return False

    async def _monitor_device(self, device_id: str):
        """
        Monitor device connection and update heartbeat/metrics.

        Args:
            device_id: ID of device to monitor
        """
        logger.info(f"Monitoring device {device_id}")
        heartbeat_counter = 0

        try:
            while True:
                # Update heartbeat
                await self._update_heartbeat(device_id)
                heartbeat_counter += 1

                # Update quality metrics periodically
                if heartbeat_counter * self._heartbeat_interval >= self._metrics_update_interval:
                    await self._update_quality_metrics(device_id)
                    heartbeat_counter = 0

                # Check if session is still alive
                is_alive = await self._check_session_alive(device_id)
                if not is_alive:
                    logger.warning(f"Session for device {device_id} is no longer alive")
                    await self._handle_session_timeout(device_id)
                    break

                # Wait before next heartbeat
                await asyncio.sleep(self._heartbeat_interval)

        except asyncio.CancelledError:
            logger.info(f"Monitoring cancelled for device {device_id}")
            raise
        except Exception as e:
            logger.error(f"Error monitoring device {device_id}: {e}")

    async def _update_heartbeat(self, device_id: str):
        """
        Update heartbeat timestamp for device session.

        Args:
            device_id: ID of device
        """
        try:
            with self.db_service.get_session() as session:
                # Update device heartbeat
                device = session.query(Device).filter_by(id=device_id).first()
                if device:
                    device.update_heartbeat()

                # Update session heartbeat
                active_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                if active_session:
                    active_session.update_heartbeat()

                session.commit()

        except Exception as e:
            logger.error(f"Failed to update heartbeat for device {device_id}: {e}")

    async def _update_quality_metrics(self, device_id: str):
        """
        Update connection quality metrics for device.

        Args:
            device_id: ID of device
        """
        try:
            # In a real implementation, these would be measured values
            # For now, we'll use placeholder metrics
            metrics = {
                "latency_ms": 50,  # Would measure actual latency
                "bandwidth_mbps": 10.0,  # Would measure actual bandwidth
                "packet_loss_percent": 0.0,  # Would measure packet loss
                "screen_fps": 30,  # Would get from screen capture service
                "last_updated": datetime.utcnow().isoformat(),
            }

            with self.db_service.get_session() as session:
                active_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                if active_session:
                    active_session.update_quality_metrics(metrics)
                    session.commit()
                    logger.debug(f"Updated quality metrics for device {device_id}")

        except Exception as e:
            logger.error(f"Failed to update quality metrics for device {device_id}: {e}")

    async def _check_session_alive(self, device_id: str) -> bool:
        """
        Check if device session is still alive.

        Args:
            device_id: ID of device

        Returns:
            True if session is alive, False otherwise
        """
        try:
            with self.db_service.get_session() as session:
                active_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                if not active_session:
                    return False

                return active_session.is_alive(timeout_seconds=self._heartbeat_timeout)

        except Exception as e:
            logger.error(f"Failed to check session alive for device {device_id}: {e}")
            return False

    async def _handle_session_timeout(self, device_id: str):
        """
        Handle session timeout by deactivating session and updating device status.

        Args:
            device_id: ID of device with timed out session
        """
        try:
            with self.db_service.get_session() as session:
                # Deactivate session
                active_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                if active_session:
                    active_session.deactivate()

                # Update device status
                device = session.query(Device).filter_by(id=device_id).first()
                if device:
                    device.connection_status = ConnectionStatus.ERROR

                session.commit()

            logger.warning(f"Session timeout handled for device {device_id}")

        except Exception as e:
            logger.error(f"Failed to handle session timeout for device {device_id}: {e}")

    async def get_active_sessions(self) -> List[ConnectionSession]:
        """
        Get all active connection sessions.

        Returns:
            List of active ConnectionSession objects
        """
        try:
            with self.db_service.get_session() as session:
                active_sessions = session.query(ConnectionSession).filter_by(is_active=True).all()

                # Detach from session to avoid lazy loading issues
                session.expunge_all()

                return active_sessions

        except Exception as e:
            logger.error(f"Failed to get active sessions: {e}")
            return []

    async def get_session_info(self, device_id: str) -> Optional[Dict]:
        """
        Get detailed session information for a device.

        Args:
            device_id: ID of device

        Returns:
            Dictionary with session information or None if not found
        """
        try:
            with self.db_service.get_session() as session:
                active_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                if not active_session:
                    return None

                return active_session.to_dict()

        except Exception as e:
            logger.error(f"Failed to get session info for device {device_id}: {e}")
            return None

    async def update_session_quality(self, device_id: str, quality_metrics: Dict) -> bool:
        """
        Update quality metrics for a device session.

        Args:
            device_id: ID of device
            quality_metrics: Dictionary of quality metrics to update

        Returns:
            True if updated successfully, False otherwise
        """
        try:
            with self.db_service.get_session() as session:
                active_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                if not active_session:
                    logger.error(f"No active session for device {device_id}")
                    return False

                active_session.update_quality_metrics(quality_metrics)
                session.commit()

                logger.info(f"Updated quality metrics for device {device_id}")
                return True

        except Exception as e:
            logger.error(f"Failed to update session quality for device {device_id}: {e}")
            return False

    async def deactivate_session(self, device_id: str) -> bool:
        """
        Deactivate session for a device.

        Args:
            device_id: ID of device

        Returns:
            True if deactivated successfully, False otherwise
        """
        try:
            # Stop monitoring first
            await self.stop_monitoring(device_id)

            with self.db_service.get_session() as session:
                active_session = (
                    session.query(ConnectionSession)
                    .filter_by(device_id=device_id, is_active=True)
                    .first()
                )

                if not active_session:
                    logger.warning(f"No active session to deactivate for device {device_id}")
                    return False

                active_session.deactivate()

                # Update device status
                device = session.query(Device).filter_by(id=device_id).first()
                if device:
                    device.connection_status = ConnectionStatus.DISCONNECTED

                session.commit()

                logger.info(f"Deactivated session for device {device_id}")
                return True

        except Exception as e:
            logger.error(f"Failed to deactivate session for device {device_id}: {e}")
            return False

    async def cleanup_inactive_sessions(self, max_age_hours: int = 24) -> int:
        """
        Clean up old inactive sessions.

        Args:
            max_age_hours: Maximum age of inactive sessions to keep

        Returns:
            Number of sessions cleaned up
        """
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)

            with self.db_service.get_session() as session:
                # Find old inactive sessions
                old_sessions = (
                    session.query(ConnectionSession)
                    .filter(
                        ConnectionSession.is_active == False,
                        ConnectionSession.last_heartbeat < cutoff_time,
                    )
                    .all()
                )

                count = len(old_sessions)

                # Delete old sessions
                for old_session in old_sessions:
                    session.delete(old_session)

                session.commit()

                logger.info(f"Cleaned up {count} inactive sessions")
                return count

        except Exception as e:
            logger.error(f"Failed to cleanup inactive sessions: {e}")
            return 0

    async def get_connection_stats(self) -> Dict:
        """
        Get overall connection statistics.

        Returns:
            Dictionary with connection statistics
        """
        try:
            with self.db_service.get_session() as session:
                total_sessions = session.query(ConnectionSession).count()
                active_sessions = session.query(ConnectionSession).filter_by(is_active=True).count()

                connected_devices = (
                    session.query(Device)
                    .filter_by(connection_status=ConnectionStatus.CONNECTED)
                    .count()
                )

                return {
                    "total_sessions": total_sessions,
                    "active_sessions": active_sessions,
                    "connected_devices": connected_devices,
                    "monitoring_tasks": len(self._monitoring_tasks),
                }

        except Exception as e:
            logger.error(f"Failed to get connection stats: {e}")
            return {
                "total_sessions": 0,
                "active_sessions": 0,
                "connected_devices": 0,
                "monitoring_tasks": 0,
            }

    async def shutdown(self):
        """Shutdown the control service and cleanup resources."""
        try:
            # Stop all monitoring tasks
            device_ids = list(self._monitoring_tasks.keys())
            for device_id in device_ids:
                await self.stop_monitoring(device_id)

            logger.info("DeviceControlService shutdown complete")

        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
