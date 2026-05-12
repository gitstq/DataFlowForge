"""Incremental processing with change detection and state tracking.

Uses SQLite to track file hashes and modification times so that
only changed or new files are processed on subsequent pipeline runs.
"""

import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Optional

from dataflowforge.utils.helpers import compute_file_hash, ensure_directory
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class IncrementalProcessor:
    """Track and manage incremental processing state.

    Stores file processing state in a SQLite database located at
    .dataflowforge/state.db. On each run, it compares current file
    hashes against stored hashes to determine which files have changed.

    Attributes:
        state_dir: Directory for storing state database.
        db_path: Path to the SQLite state database.
    """

    def __init__(self, state_dir: str = ".dataflowforge") -> None:
        """Initialize the incremental processor.

        Args:
            state_dir: Directory for storing the state database.
        """
        self.state_dir = state_dir
        self.db_path = os.path.join(state_dir, "state.db")
        self._connection: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the state database and create tables if needed."""
        ensure_directory(self.state_dir)
        self._connection = sqlite3.connect(self.db_path)
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS file_state (
                file_path TEXT PRIMARY KEY,
                file_hash TEXT NOT NULL,
                mtime REAL NOT NULL,
                size INTEGER NOT NULL,
                pipeline_name TEXT,
                last_processed REAL NOT NULL,
                status TEXT DEFAULT 'processed'
            )
        """)
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pipeline_name TEXT NOT NULL,
                start_time REAL NOT NULL,
                end_time REAL,
                status TEXT DEFAULT 'running',
                records_processed INTEGER DEFAULT 0,
                files_changed INTEGER DEFAULT 0,
                files_skipped INTEGER DEFAULT 0
            )
        """)
        self._connection.commit()

    def get_connection(self) -> sqlite3.Connection:
        """Get the SQLite connection.

        Returns:
            The SQLite connection object.
        """
        if self._connection is None:
            self._connection = sqlite3.connect(self.db_path)
        return self._connection

    def check_file(self, filepath: str, pipeline_name: str = "") -> dict[str, Any]:
        """Check if a file has changed since the last processing.

        Args:
            filepath: Path to the file.
            pipeline_name: Name of the pipeline.

        Returns:
            A dictionary with:
                - changed (bool): Whether the file has changed.
                - hash (str): Current file hash.
                - previous_hash (str|None): Previous file hash, if any.
                - reason (str): Why the file is considered changed or unchanged.
        """
        path = Path(filepath)
        if not path.exists():
            return {
                "changed": False,
                "hash": "",
                "previous_hash": None,
                "reason": "file_not_found",
            }

        current_hash = compute_file_hash(filepath)
        mtime = path.stat().st_mtime
        size = path.stat().st_size

        conn = self.get_connection()
        cursor = conn.execute(
            "SELECT file_hash, mtime FROM file_state WHERE file_path = ? AND pipeline_name = ?",
            (filepath, pipeline_name),
        )
        row = cursor.fetchone()

        if row is None:
            return {
                "changed": True,
                "hash": current_hash,
                "previous_hash": None,
                "reason": "new_file",
            }

        stored_hash, stored_mtime = row

        if stored_hash != current_hash:
            return {
                "changed": True,
                "hash": current_hash,
                "previous_hash": stored_hash,
                "reason": "hash_changed",
            }

        if abs(mtime - stored_mtime) > 1.0:
            return {
                "changed": True,
                "hash": current_hash,
                "previous_hash": stored_hash,
                "reason": "mtime_changed",
            }

        return {
            "changed": False,
            "hash": current_hash,
            "previous_hash": stored_hash,
            "reason": "unchanged",
        }

    def update_file_state(
        self,
        filepath: str,
        pipeline_name: str = "",
        status: str = "processed",
    ) -> None:
        """Update the stored state for a file after processing.

        Args:
            filepath: Path to the file.
            pipeline_name: Name of the pipeline.
            status: Processing status ('processed', 'error', 'skipped').
        """
        path = Path(filepath)
        if not path.exists():
            return

        file_hash = compute_file_hash(filepath)
        mtime = path.stat().st_mtime
        size = path.stat().st_size
        now = time.time()

        conn = self.get_connection()
        conn.execute(
            """
            INSERT OR REPLACE INTO file_state (file_path, file_hash, mtime, size, pipeline_name, last_processed, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (filepath, file_hash, mtime, size, pipeline_name, now, status),
        )
        conn.commit()

    def get_changed_files(
        self,
        filepaths: list[str],
        pipeline_name: str = "",
    ) -> tuple[list[str], list[str]]:
        """Determine which files have changed.

        Args:
            filepaths: List of file paths to check.
            pipeline_name: Name of the pipeline.

        Returns:
            A tuple of (changed_files, unchanged_files).
        """
        changed: list[str] = []
        unchanged: list[str] = []

        for filepath in filepaths:
            result = self.check_file(filepath, pipeline_name)
            if result["changed"]:
                changed.append(filepath)
            else:
                unchanged.append(filepath)

        return changed, unchanged

    def start_pipeline_run(self, pipeline_name: str) -> int:
        """Record the start of a pipeline run.

        Args:
            pipeline_name: Name of the pipeline.

        Returns:
            The run ID.
        """
        conn = self.get_connection()
        cursor = conn.execute(
            "INSERT INTO pipeline_runs (pipeline_name, start_time, status) VALUES (?, ?, 'running')",
            (pipeline_name, time.time()),
        )
        conn.commit()
        return cursor.lastrowid  # type: ignore[return-value]

    def end_pipeline_run(
        self,
        run_id: int,
        status: str = "completed",
        records_processed: int = 0,
        files_changed: int = 0,
        files_skipped: int = 0,
    ) -> None:
        """Record the end of a pipeline run.

        Args:
            run_id: The run ID returned by start_pipeline_run.
            status: Final status ('completed', 'error', 'partial').
            records_processed: Number of records processed.
            files_changed: Number of files that were changed.
            files_skipped: Number of files that were skipped.
        """
        conn = self.get_connection()
        conn.execute(
            """
            UPDATE pipeline_runs
            SET end_time = ?, status = ?, records_processed = ?, files_changed = ?, files_skipped = ?
            WHERE id = ?
            """,
            (time.time(), status, records_processed, files_changed, files_skipped, run_id),
        )
        conn.commit()

    def get_pipeline_history(self, pipeline_name: str = "", limit: int = 10) -> list[dict[str, Any]]:
        """Get the run history for a pipeline.

        Args:
            pipeline_name: Name of the pipeline. If empty, returns all pipelines.
            limit: Maximum number of runs to return.

        Returns:
            A list of run history dictionaries.
        """
        conn = self.get_connection()
        if pipeline_name:
            cursor = conn.execute(
                """
                SELECT id, pipeline_name, start_time, end_time, status,
                       records_processed, files_changed, files_skipped
                FROM pipeline_runs
                WHERE pipeline_name = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (pipeline_name, limit),
            )
        else:
            cursor = conn.execute(
                """
                SELECT id, pipeline_name, start_time, end_time, status,
                       records_processed, files_changed, files_skipped
                FROM pipeline_runs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            )

        columns = [
            "id", "pipeline_name", "start_time", "end_time", "status",
            "records_processed", "files_changed", "files_skipped",
        ]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def clear_state(self, pipeline_name: str = "") -> int:
        """Clear stored state for a pipeline or all pipelines.

        Args:
            pipeline_name: Name of the pipeline. If empty, clears all state.

        Returns:
            The number of records deleted.
        """
        conn = self.get_connection()
        if pipeline_name:
            cursor = conn.execute(
                "DELETE FROM file_state WHERE pipeline_name = ?",
                (pipeline_name,),
            )
        else:
            cursor = conn.execute("DELETE FROM file_state")
        conn.commit()
        return cursor.rowcount

    def close(self) -> None:
        """Close the database connection."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def __enter__(self) -> "IncrementalProcessor":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.close()
