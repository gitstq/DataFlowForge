"""Logging setup for DataFlowForge."""

import logging
import sys
from typing import Optional

# Module-level cache for loggers
_loggers: dict[str, logging.Logger] = {}


def setup_logger(
    name: str = "dataflowforge",
    level: str = "INFO",
    log_file: Optional[str] = None,
    fmt: Optional[str] = None,
) -> logging.Logger:
    """Set up and return a configured logger.

    Args:
        name: Logger name (typically the package name).
        level: Logging level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_file: Optional path to a log file. If provided, logs are written
                  to both the console and the file.
        fmt: Optional custom format string. If None, a default format is used.

    Returns:
        A configured logging.Logger instance.
    """
    if fmt is None:
        fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Avoid adding duplicate handlers
    if logger.handlers:
        return logger

    formatter = logging.Formatter(fmt, datefmt="%Y-%m-%d %H:%M:%S")

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper(), logging.INFO))
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    _loggers[name] = logger
    return logger


def get_logger(name: str = "dataflowforge") -> logging.Logger:
    """Get an existing logger or create a new one with default settings.

    Args:
        name: Logger name.

    Returns:
        A logging.Logger instance.
    """
    if name in _loggers:
        return _loggers[name]
    return setup_logger(name)
