"""File system connector for DataFlowForge.

Supports reading and writing CSV, JSON, JSONL, TXT, and Markdown files.
Supports recursive directory scanning.
"""

import csv
import json
import os
from pathlib import Path
from typing import Any, Optional

from dataflowforge.connectors.base import BaseConnector
from dataflowforge.utils.helpers import ensure_directory, generate_id
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)

# Supported file formats
SUPPORTED_READ_FORMATS = {"csv", "json", "jsonl", "txt", "md", "markdown"}
SUPPORTED_WRITE_FORMATS = {"csv", "json", "jsonl", "txt", "md", "markdown"}


class FileConnector(BaseConnector):
    """Connector for reading from and writing to the local file system.

    Supports the following formats:
    - CSV: Each row becomes a record. First row is the header.
    - JSON: File must contain a list of objects.
    - JSONL: Each line is a JSON object.
    - TXT/MD: Each file becomes a single record with 'content' and 'filename' fields.

    Attributes:
        config: Connector configuration dictionary.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the file connector.

        Args:
            config: Configuration dictionary with keys:
                - path (str): File or directory path.
                - format (str): File format (csv, json, jsonl, txt, md).
                - recursive (bool): Whether to scan directories recursively (default: False).
                - encoding (str): File encoding (default: utf-8).
                - delimiter (str): CSV delimiter (default: ',').
        """
        super().__init__(config)
        self.path = config.get("path", ".")
        self.fmt = config.get("format", "json").lower()
        self.recursive = config.get("recursive", False)
        self.encoding = config.get("encoding", "utf-8")
        self.delimiter = config.get("delimiter", ",")

    def read(self) -> list[dict[str, Any]]:
        """Read data from the file system.

        If the path is a directory, all matching files are read.
        If the path is a single file, only that file is read.

        Returns:
            A list of dictionaries representing the records.

        Raises:
            FileNotFoundError: If the path does not exist.
            ValueError: If the format is not supported.
        """
        path = Path(self.path)
        if not path.exists():
            raise FileNotFoundError(f"Path not found: {self.path}")

        records: list[dict[str, Any]] = []

        if path.is_dir():
            records = self._read_directory(path)
        else:
            records = self._read_file(path)

        self._metadata = {
            "source": "file",
            "path": str(path),
            "format": self.fmt,
            "record_count": len(records),
        }
        logger.info(f"Read {len(records)} records from {self.path}")
        return records

    def _read_directory(self, dir_path: Path) -> list[dict[str, Any]]:
        """Read all matching files from a directory.

        Args:
            dir_path: Path to the directory.

        Returns:
            A list of all records from all matching files.
        """
        records: list[dict[str, Any]] = []
        extensions = self._get_extensions()

        if self.recursive:
            files = sorted(
                p
                for p in dir_path.rglob("*")
                if p.is_file() and p.suffix.lower().lstrip(".") in extensions
            )
        else:
            files = sorted(
                p
                for p in dir_path.iterdir()
                if p.is_file() and p.suffix.lower().lstrip(".") in extensions
            )

        for filepath in files:
            try:
                file_records = self._read_file(filepath)
                records.extend(file_records)
            except Exception as e:
                logger.warning(f"Failed to read {filepath}: {e}")

        return records

    def _read_file(self, filepath: Path) -> list[dict[str, Any]]:
        """Read a single file.

        Args:
            filepath: Path to the file.

        Returns:
            A list of records from the file.
        """
        suffix = filepath.suffix.lower().lstrip(".")
        # Determine format from file extension if not explicitly set
        if suffix in ("md", "markdown"):
            fmt = "md"
        elif suffix in SUPPORTED_READ_FORMATS:
            fmt = suffix
        else:
            fmt = self.fmt

        if fmt in ("txt", "md"):
            return self._read_text_file(filepath, fmt)
        elif fmt == "csv":
            return self._read_csv_file(filepath)
        elif fmt == "json":
            return self._read_json_file(filepath)
        elif fmt == "jsonl":
            return self._read_jsonl_file(filepath)
        else:
            raise ValueError(f"Unsupported read format: {fmt}")

    def _read_text_file(self, filepath: Path, fmt: str) -> list[dict[str, Any]]:
        """Read a text or markdown file as a single record.

        Args:
            filepath: Path to the text file.
            fmt: The format type ('txt' or 'md').

        Returns:
            A list with a single record containing 'content' and 'filename'.
        """
        with open(filepath, "r", encoding=self.encoding) as f:
            content = f.read()
        return [
            {
                "id": generate_id("file"),
                "content": content,
                "filename": filepath.name,
                "filepath": str(filepath.absolute()),
                "format": fmt,
                "size": len(content),
            }
        ]

    def _read_csv_file(self, filepath: Path) -> list[dict[str, Any]]:
        """Read a CSV file.

        Args:
            filepath: Path to the CSV file.

        Returns:
            A list of dictionaries, one per row.
        """
        records: list[dict[str, Any]] = []
        with open(filepath, "r", encoding=self.encoding, newline="") as f:
            reader = csv.DictReader(f, delimiter=self.delimiter)
            for row in reader:
                row["id"] = generate_id("csv")
                row["_source_file"] = filepath.name
                records.append(row)
        return records

    def _read_json_file(self, filepath: Path) -> list[dict[str, Any]]:
        """Read a JSON file containing a list of objects.

        Args:
            filepath: Path to the JSON file.

        Returns:
            A list of dictionaries from the JSON array.
        """
        with open(filepath, "r", encoding=self.encoding) as f:
            data = json.load(f)
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and "id" not in item:
                    item["id"] = generate_id("json")
            return data
        elif isinstance(data, dict):
            data["id"] = generate_id("json")
            return [data]
        else:
            return [{"id": generate_id("json"), "value": data}]

    def _read_jsonl_file(self, filepath: Path) -> list[dict[str, Any]]:
        """Read a JSONL file (one JSON object per line).

        Args:
            filepath: Path to the JSONL file.

        Returns:
            A list of dictionaries, one per line.
        """
        records: list[dict[str, Any]] = []
        with open(filepath, "r", encoding=self.encoding) as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    if isinstance(record, dict) and "id" not in record:
                        record["id"] = generate_id("jsonl")
                    records.append(record)
                except json.JSONDecodeError as e:
                    logger.warning(f"Skipping invalid JSON at line {line_num} in {filepath}: {e}")
        return records

    def write(self, data: list[dict[str, Any]]) -> int:
        """Write data to the file system.

        Args:
            data: A list of dictionaries to write.

        Returns:
            The number of records written.

        Raises:
            ValueError: If the format is not supported.
        """
        path = Path(self.path)
        ensure_directory(str(path.parent))

        if self.fmt == "csv":
            count = self._write_csv_file(path, data)
        elif self.fmt == "json":
            count = self._write_json_file(path, data)
        elif self.fmt == "jsonl":
            count = self._write_jsonl_file(path, data)
        elif self.fmt in ("txt", "md"):
            count = self._write_text_file(path, data)
        else:
            raise ValueError(f"Unsupported write format: {self.fmt}")

        self._metadata = {
            "sink": "file",
            "path": str(path),
            "format": self.fmt,
            "record_count": count,
        }
        logger.info(f"Wrote {count} records to {self.path}")
        return count

    def _write_csv_file(self, filepath: Path, data: list[dict[str, Any]]) -> int:
        """Write data to a CSV file.

        Args:
            filepath: Path to the output file.
            data: Records to write.

        Returns:
            Number of records written.
        """
        if not data:
            logger.warning("No data to write to CSV")
            return 0

        # Collect all field names
        fieldnames: list[str] = []
        for record in data:
            for key in record.keys():
                if key not in fieldnames:
                    fieldnames.append(key)

        with open(filepath, "w", encoding=self.encoding, newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=self.delimiter)
            writer.writeheader()
            for record in data:
                # Convert non-string values to strings for CSV
                row = {k: str(v) if not isinstance(v, str) else v for k, v in record.items()}
                writer.writerow(row)
        return len(data)

    def _write_json_file(self, filepath: Path, data: list[dict[str, Any]]) -> int:
        """Write data to a JSON file.

        Args:
            filepath: Path to the output file.
            data: Records to write.

        Returns:
            Number of records written.
        """
        with open(filepath, "w", encoding=self.encoding) as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return len(data)

    def _write_jsonl_file(self, filepath: Path, data: list[dict[str, Any]]) -> int:
        """Write data to a JSONL file.

        Args:
            filepath: Path to the output file.
            data: Records to write.

        Returns:
            Number of records written.
        """
        with open(filepath, "w", encoding=self.encoding) as f:
            for record in data:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return len(data)

    def _write_text_file(self, filepath: Path, data: list[dict[str, Any]]) -> int:
        """Write data to a text or markdown file.

        Each record's 'content' field is written as a paragraph.

        Args:
            filepath: Path to the output file.
            data: Records to write.

        Returns:
            Number of records written.
        """
        with open(filepath, "w", encoding=self.encoding) as f:
            for i, record in enumerate(data):
                content = record.get("content", str(record))
                if i > 0:
                    f.write("\n\n---\n\n")
                f.write(content)
        return len(data)

    def _get_extensions(self) -> set[str]:
        """Get file extensions for the configured format.

        Returns:
            A set of file extensions (without dots).
        """
        format_extensions = {
            "csv": {"csv"},
            "json": {"json"},
            "jsonl": {"jsonl"},
            "txt": {"txt"},
            "md": {"md", "markdown"},
            "markdown": {"md", "markdown"},
        }
        return format_extensions.get(self.fmt, {self.fmt})
