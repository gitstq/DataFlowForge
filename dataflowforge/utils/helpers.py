"""Utility helper functions for DataFlowForge."""

import hashlib
import json
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import Any, Optional

import yaml


def generate_id(prefix: str = "rec") -> str:
    """Generate a unique identifier.

    Args:
        prefix: A short prefix for the ID.

    Returns:
        A unique string ID combining the prefix and an MD5 hash of the current time.
    """
    raw = f"{prefix}-{time.time()}-{os.getpid()}"
    hash_hex = hashlib.md5(raw.encode()).hexdigest()[:12]
    return f"{prefix}_{hash_hex}"


def compute_hash(data: str) -> str:
    """Compute the MD5 hash of a string.

    Args:
        data: The input string to hash.

    Returns:
        The hexadecimal MD5 digest of the input string.
    """
    return hashlib.md5(data.encode("utf-8")).hexdigest()


def compute_file_hash(filepath: str) -> str:
    """Compute the MD5 hash of a file.

    Args:
        filepath: Path to the file.

    Returns:
        The hexadecimal MD5 digest of the file contents.
    """
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_directory(path: str) -> str:
    """Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path to create.

    Returns:
        The absolute path of the ensured directory.
    """
    abs_path = os.path.abspath(path)
    os.makedirs(abs_path, exist_ok=True)
    return abs_path


def load_yaml(filepath: str) -> dict[str, Any]:
    """Load a YAML file and return its contents as a dictionary.

    Args:
        filepath: Path to the YAML file.

    Returns:
        Parsed YAML content as a dictionary.

    Raises:
        FileNotFoundError: If the file does not exist.
        yaml.YAMLError: If the YAML is malformed.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML to contain a mapping, got {type(data).__name__}")
    return data


def save_yaml(data: dict[str, Any], filepath: str) -> None:
    """Save a dictionary to a YAML file.

    Args:
        data: Dictionary to save.
        filepath: Path to the output YAML file.
    """
    ensure_directory(os.path.dirname(filepath) or ".")
    with open(filepath, "w", encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


def load_json(filepath: str) -> Any:
    """Load a JSON file.

    Args:
        filepath: Path to the JSON file.

    Returns:
        Parsed JSON content.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data: Any, filepath: str) -> None:
    """Save data to a JSON file.

    Args:
        data: Data to serialize.
        filepath: Path to the output JSON file.
    """
    ensure_directory(os.path.dirname(filepath) or ".")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def flatten_dict(
    d: dict[str, Any],
    parent_key: str = "",
    sep: str = ".",
) -> dict[str, Any]:
    """Flatten a nested dictionary.

    Args:
        d: The dictionary to flatten.
        parent_key: Prefix for keys (used in recursion).
        sep: Separator between key levels.

    Returns:
        A flattened dictionary with dot-separated keys.
    """
    items: list[tuple[str, Any]] = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def format_duration(seconds: float) -> str:
    """Format a duration in seconds to a human-readable string.

    Args:
        seconds: Duration in seconds.

    Returns:
        A formatted string like '1h 23m 45s' or '5.23s'.
    """
    if seconds < 0.001:
        return "0s"
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    if seconds < 60:
        return f"{seconds:.2f}s"
    minutes = int(seconds // 60)
    secs = seconds % 60
    if minutes < 60:
        return f"{minutes}m {secs:.0f}s"
    hours = int(minutes // 60)
    mins = minutes % 60
    return f"{hours}h {mins}m {secs:.0f}s"


def format_bytes(num_bytes: int) -> str:
    """Format a byte count to a human-readable string.

    Args:
        num_bytes: Number of bytes.

    Returns:
        A formatted string like '1.23 MB'.
    """
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(num_bytes) < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} PB"


def normalize_text(text: str) -> str:
    """Normalize Unicode text to NFKC form.

    Args:
        text: Input text.

    Returns:
        Normalized text.
    """
    return unicodedata.normalize("NFKC", text)


def safe_filename(name: str) -> str:
    """Convert a string to a safe filename.

    Args:
        name: Input string.

    Returns:
        A filename-safe version of the input.
    """
    name = normalize_text(name)
    name = re.sub(r"[^\w\s-]", "", name).strip().lower()
    name = re.sub(r"[-\s]+", "-", name)
    return name[:200]
