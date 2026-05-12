"""Configuration management for DataFlowForge."""

import os
from pathlib import Path
from typing import Any, Optional

import yaml


_DEFAULT_CONFIG = {
    "state_dir": ".dataflowforge",
    "log_level": "INFO",
    "log_file": None,
    "dashboard_host": "localhost",
    "dashboard_port": 8765,
    "default_chunk_size": 500,
    "default_overlap": 50,
    "quality_strict": False,
    "incremental_enabled": True,
}


class Config:
    """Manages DataFlowForge configuration.

    Configuration is loaded from (in order of priority):
    1. Environment variables (DATAFLOWFORGE_ prefix)
    2. .dataflowforge/config.yaml in the current directory
    3. Default values

    Attributes:
        state_dir: Directory for storing pipeline state.
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR).
        log_file: Optional path to a log file.
        dashboard_host: Host for the web dashboard.
        dashboard_port: Port for the web dashboard.
        default_chunk_size: Default text chunk size.
        default_overlap: Default text chunk overlap.
        quality_strict: Whether to fail on quality violations.
        incremental_enabled: Whether incremental processing is enabled by default.
    """

    def __init__(self, config_path: Optional[str] = None) -> None:
        """Initialize configuration.

        Args:
            config_path: Optional path to a YAML configuration file.
        """
        self._values: dict[str, Any] = dict(_DEFAULT_CONFIG)
        self._load_config_file(config_path)
        self._load_env_vars()

    def _load_config_file(self, config_path: Optional[str] = None) -> None:
        """Load configuration from a YAML file.

        Args:
            config_path: Path to the configuration file. If None, looks for
                         .dataflowforge/config.yaml in the current directory.
        """
        if config_path is None:
            config_path = os.path.join(".dataflowforge", "config.yaml")

        path = Path(config_path)
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    file_config = yaml.safe_load(f)
                if isinstance(file_config, dict):
                    self._values.update(file_config)
            except (yaml.YAMLError, OSError) as e:
                # Silently ignore config file errors; defaults will be used
                pass

    def _load_env_vars(self) -> None:
        """Load configuration from environment variables.

        Environment variables use the prefix DATAFLOWFORGE_ and are
        converted from SCREAMING_SNAKE_CASE to snake_case.
        """
        prefix = "DATAFLOWFORGE_"
        for key, value in os.environ.items():
            if key.startswith(prefix):
                config_key = key[len(prefix):].lower()
                self._values[config_key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value.

        Args:
            key: Configuration key.
            default: Default value if key is not found.

        Returns:
            The configuration value.
        """
        return self._values.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a configuration value.

        Args:
            key: Configuration key.
            value: Configuration value.
        """
        self._values[key] = value

    @property
    def state_dir(self) -> str:
        """Get the state directory path."""
        return str(self._values.get("state_dir", ".dataflowforge"))

    @property
    def log_level(self) -> str:
        """Get the log level."""
        return str(self._values.get("log_level", "INFO"))

    @property
    def log_file(self) -> Optional[str]:
        """Get the log file path."""
        val = self._values.get("log_file")
        return str(val) if val else None

    @property
    def dashboard_host(self) -> str:
        """Get the dashboard host."""
        return str(self._values.get("dashboard_host", "localhost"))

    @property
    def dashboard_port(self) -> int:
        """Get the dashboard port."""
        return int(self._values.get("dashboard_port", 8765))

    @property
    def default_chunk_size(self) -> int:
        """Get the default chunk size."""
        return int(self._values.get("default_chunk_size", 500))

    @property
    def default_overlap(self) -> int:
        """Get the default overlap."""
        return int(self._values.get("default_overlap", 50))

    @property
    def quality_strict(self) -> bool:
        """Get whether strict quality mode is enabled."""
        val = self._values.get("quality_strict", False)
        if isinstance(val, str):
            return val.lower() in ("true", "1", "yes")
        return bool(val)

    @property
    def incremental_enabled(self) -> bool:
        """Get whether incremental processing is enabled."""
        val = self._values.get("incremental_enabled", True)
        if isinstance(val, str):
            return val.lower() in ("true", "1", "yes")
        return bool(val)

    def to_dict(self) -> dict[str, Any]:
        """Return configuration as a dictionary.

        Returns:
            A copy of the configuration dictionary.
        """
        return dict(self._values)
