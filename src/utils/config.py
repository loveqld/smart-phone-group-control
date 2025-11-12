"""Application configuration loader and manager.

This module provides typed access to application settings from JSON configuration
files with validation, defaults, and environment variable support.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


class ConfigError(Exception):
    """Configuration-related errors."""

    pass


class ConfigManager:
    """Manages application configuration loading and access."""

    _instance: Optional["ConfigManager"] = None
    _config: Dict[str, Any] = {}
    _config_path: Optional[Path] = None

    def __init__(self, config_path: Optional[Path] = None):
        """Initialize configuration manager.

        Args:
            config_path: Path to configuration JSON file. If None, uses default location.
        """
        if config_path is None:
            # Default to config/settings.json relative to project root
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "settings.json"

        self._config_path = config_path
        self._load_config()

    def _load_config(self) -> None:
        """Load configuration from JSON file with validation."""
        if self._config_path is None or not self._config_path.exists():
            raise ConfigError(f"Configuration file not found: {self._config_path}")

        try:
            with open(self._config_path, "r", encoding="utf-8") as f:
                # Use json.load to ignore comments (handles jsonc format)
                content = f.read()
                # Remove JSON comments (simple approach - handles // and /* */ style)
                lines = []
                for line in content.split("\n"):
                    # Remove line comments
                    if "//" in line:
                        line = line[: line.index("//")]
                    lines.append(line)
                cleaned = "\n".join(lines)

                self._config = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ConfigError(f"Invalid JSON in config file: {e}") from e
        except Exception as e:
            raise ConfigError(f"Failed to load config: {e}") from e

        self._validate_config()

    def _validate_config(self) -> None:
        """Validate required configuration sections and fields."""
        required_sections = [
            "application",
            "database",
            "devices",
            "scrcpy",
            "adb",
            "scripts",
            "ui",
            "performance",
            "network",
            "logging",
        ]

        for section in required_sections:
            if section not in self._config:
                raise ConfigError(f"Missing required config section: {section}")

    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value by dot-notation path.

        Args:
            key_path: Dot-separated path to config value (e.g., 'database.path')
            default: Default value if key not found

        Returns:
            Configuration value or default

        Example:
            >>> config = ConfigManager()
            >>> config.get('database.path')
            'data/devices.db'
        """
        keys = key_path.split(".")
        value = self._config

        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default

    def set(self, key_path: str, value: Any) -> None:
        """Set configuration value by dot-notation path.

        Args:
            key_path: Dot-separated path to config value
            value: Value to set

        Note:
            This only updates in-memory config, does not persist to file.
        """
        keys = key_path.split(".")
        config = self._config

        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]

        config[keys[-1]] = value

    def reload(self) -> None:
        """Reload configuration from file."""
        self._load_config()

    def save(self, path: Optional[Path] = None) -> None:
        """Save current configuration to file.

        Args:
            path: Optional path to save to. If None, uses original config path.
        """
        save_path = path or self._config_path
        if save_path is None:
            raise ConfigError("No config path specified for save")

        try:
            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            raise ConfigError(f"Failed to save config: {e}") from e

    # Typed property accessors for common config values

    @property
    def app_name(self) -> str:
        """Application name."""
        result = self.get("application.name", "Smart Phone Group Control")
        return str(result)

    @property
    def app_version(self) -> str:
        """Application version."""
        result = self.get("application.version", "0.1.0")
        return str(result)

    @property
    def theme(self) -> str:
        """UI theme."""
        result = self.get("application.theme", "system")
        return str(result)

    @property
    def database_path(self) -> Path:
        """Database file path."""
        db_path_str = str(self.get("database.path", "data/devices.db"))
        # Resolve relative to project root
        if not os.path.isabs(db_path_str):
            project_root = Path(__file__).parent.parent.parent
            return project_root / db_path_str
        return Path(db_path_str)

    @property
    def scrcpy_path(self) -> str:
        """Scrcpy executable path."""
        result = self.get("scrcpy.executable_path", "")
        return str(result)

    @property
    def adb_path(self) -> str:
        """ADB executable path."""
        result = self.get("adb.executable_path", "")
        return str(result)

    @property
    def scrcpy_auto_download(self) -> bool:
        """Whether to auto-download scrcpy."""
        result = self.get("scrcpy.auto_download", True)
        return bool(result)

    @property
    def bin_directory(self) -> Path:
        """Binary tools directory."""
        bin_dir_str = str(self.get("scrcpy.bin_directory", "bin"))
        if not os.path.isabs(bin_dir_str):
            project_root = Path(__file__).parent.parent.parent
            return project_root / bin_dir_str
        return Path(bin_dir_str)

    @property
    def log_level(self) -> str:
        """Logging level."""
        result = self.get("logging.level", "INFO")
        return str(result)

    @property
    def log_file_enabled(self) -> bool:
        """Whether file logging is enabled."""
        result = self.get("logging.file_enabled", True)
        return bool(result)

    @property
    def window_width(self) -> int:
        """Default window width."""
        result = self.get("ui.window.default_width", 1280)
        return int(result)

    @property
    def window_height(self) -> int:
        """Default window height."""
        result = self.get("ui.window.default_height", 800)
        return int(result)

    @property
    def scan_interval(self) -> int:
        """Device scan interval in seconds."""
        result = self.get("devices.discovery.scan_interval_seconds", 10)
        return int(result)

    @property
    def max_concurrent_connections(self) -> int:
        """Maximum concurrent device connections."""
        result = self.get("devices.connection.max_concurrent_connections", 20)
        return int(result)


# Singleton instance management
_config_instance: Optional[ConfigManager] = None


def initialize_config(config_path: Optional[Path] = None) -> ConfigManager:
    """Initialize global configuration manager.

    Args:
        config_path: Optional path to config file

    Returns:
        ConfigManager instance
    """
    global _config_instance
    _config_instance = ConfigManager(config_path)

    # Auto-detect and set tool paths if not configured
    _auto_detect_tools()

    return _config_instance


def _auto_detect_tools() -> None:
    """Auto-detect scrcpy and adb paths if not configured."""
    if _config_instance is None:
        return

    # Import here to avoid circular dependency
    from src.utils.scrcpy_adb import find_executable

    # Check and set scrcpy path
    scrcpy_path = _config_instance.scrcpy_path
    if not scrcpy_path or not Path(scrcpy_path).exists():
        found_scrcpy = find_executable("scrcpy")
        if found_scrcpy:
            _config_instance.set("scrcpy.executable_path", str(found_scrcpy))

    # Check and set adb path
    adb_path = _config_instance.adb_path
    if not adb_path or not Path(adb_path).exists():
        found_adb = find_executable("adb")
        if found_adb:
            _config_instance.set("adb.executable_path", str(found_adb))


def get_config() -> ConfigManager:
    """Get global configuration manager instance.

    Returns:
        ConfigManager instance

    Raises:
        ConfigError: If config not initialized
    """
    if _config_instance is None:
        raise ConfigError("Config not initialized. Call initialize_config() first.")
    return _config_instance


def get_config_value(key_path: str, default: Any = None) -> Any:
    """Convenience function to get config value.

    Args:
        key_path: Dot-separated path to config value
        default: Default value if key not found

    Returns:
        Configuration value or default
    """
    return get_config().get(key_path, default)
