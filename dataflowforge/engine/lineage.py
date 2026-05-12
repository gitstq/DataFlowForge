"""Data lineage tracking for DataFlowForge.

Tracks which output records came from which input records,
storing the lineage graph in SQLite for querying.
"""

import sqlite3
from typing import Any, Optional

from dataflowforge.utils.helpers import ensure_directory, generate_id
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class LineageTracker:
    """Track data lineage across pipeline steps.

    Records the relationship between input and output records at each
    pipeline step, enabling users to trace any output record back to
    its original source.

    Attributes:
        db_path: Path to the SQLite lineage database.
    """

    def __init__(self, state_dir: str = ".dataflowforge") -> None:
        """Initialize the lineage tracker.

        Args:
            state_dir: Directory for storing the lineage database.
        """
        self.db_path = f"{state_dir}/lineage.db"
        self._connection: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the lineage database and create tables."""
        ensure_directory(self.state_dir if hasattr(self, 'state_dir') else '.dataflowforge')
        self._connection = sqlite3.connect(self.db_path)
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS lineage (
                id TEXT PRIMARY KEY,
                pipeline_name TEXT,
                step_id TEXT,
                input_record_id TEXT,
                output_record_id TEXT,
                input_data TEXT,
                output_data TEXT,
                transform_type TEXT,
                timestamp REAL NOT NULL
            )
        """)
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS records (
                record_id TEXT PRIMARY KEY,
                pipeline_name TEXT,
                step_id TEXT,
                data TEXT,
                source_type TEXT,
                source_path TEXT,
                timestamp REAL NOT NULL
            )
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_lineage_output ON lineage(output_record_id)
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_lineage_input ON lineage(input_record_id)
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_records_pipeline ON records(pipeline_name)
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

    def record_lineage(
        self,
        pipeline_name: str,
        step_id: str,
        input_records: list[dict[str, Any]],
        output_records: list[dict[str, Any]],
        transform_type: str = "",
    ) -> None:
        """Record lineage between input and output records.

        For each output record, finds the most likely input record(s)
        it was derived from and records the relationship.

        Args:
            pipeline_name: Name of the pipeline.
            step_id: ID of the pipeline step.
            input_records: Input records before transformation.
            output_records: Output records after transformation.
            transform_type: Type of transform applied.
        """
        import json
        import time

        conn = self.get_connection()
        timestamp = time.time()

        for output_record in output_records:
            output_id = output_record.get("id", generate_id("rec"))

            # Find the source record
            source_id = output_record.get("source_id", "")
            if not source_id:
                # Try to match by looking at the input record that was chunked/transformed
                source_id = input_records[0].get("id", "") if input_records else ""

            lineage_id = generate_id("lin")
            conn.execute(
                """
                INSERT OR REPLACE INTO lineage
                (id, pipeline_name, step_id, input_record_id, output_record_id,
                 input_data, output_data, transform_type, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lineage_id,
                    pipeline_name,
                    step_id,
                    source_id,
                    output_id,
                    json.dumps(input_records[0], ensure_ascii=False, default=str) if input_records else "{}",
                    json.dumps(output_record, ensure_ascii=False, default=str),
                    transform_type,
                    timestamp,
                ),
            )

        conn.commit()

    def record_source(
        self,
        pipeline_name: str,
        step_id: str,
        record: dict[str, Any],
        source_type: str = "",
        source_path: str = "",
    ) -> None:
        """Record the original source of a record.

        Args:
            pipeline_name: Name of the pipeline.
            step_id: ID of the pipeline step.
            record: The source record.
            source_type: Type of source ('file', 'database', 'web', 'api').
            source_path: Path or URL of the source.
        """
        import json
        import time

        conn = self.get_connection()
        record_id = record.get("id", generate_id("rec"))

        conn.execute(
            """
            INSERT OR REPLACE INTO records
            (record_id, pipeline_name, step_id, data, source_type, source_path, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                pipeline_name,
                step_id,
                json.dumps(record, ensure_ascii=False, default=str),
                source_type,
                source_path,
                time.time(),
            ),
        )
        conn.commit()

    def get_source(self, record_id: str) -> Optional[dict[str, Any]]:
        """Trace a record back to its original source.

        Follows the lineage chain from the given record ID back to
        the original source record.

        Args:
            record_id: ID of the record to trace.

        Returns:
            A dictionary with source information, or None if not found.
        """
        import json

        conn = self.get_connection()

        # First, check if this is a source record
        cursor = conn.execute(
            "SELECT * FROM records WHERE record_id = ?",
            (record_id,),
        )
        row = cursor.fetchone()
        if row:
            columns = [desc[0] for desc in cursor.description]
            result = dict(zip(columns, row))
            result["data"] = json.loads(result["data"])
            return result

        # Otherwise, follow lineage back
        cursor = conn.execute(
            "SELECT input_record_id, pipeline_name, step_id, transform_type FROM lineage WHERE output_record_id = ?",
            (record_id,),
        )
        lineage_row = cursor.fetchone()

        if lineage_row is None:
            return None

        input_id = lineage_row[0]

        # Recursively trace back
        source = self.get_source(input_id)
        if source is None:
            # The input record might be a source record
            cursor = conn.execute(
                "SELECT * FROM records WHERE record_id = ?",
                (input_id,),
            )
            source_row = cursor.fetchone()
            if source_row:
                columns = [desc[0] for desc in cursor.description]
                source = dict(zip(columns, source_row))
                source["data"] = json.loads(source["data"])

        return {
            "record_id": record_id,
            "input_record_id": input_id,
            "pipeline_name": lineage_row[1],
            "step_id": lineage_row[2],
            "transform_type": lineage_row[3],
            "source": source,
        }

    def get_lineage_graph(self, pipeline_name: str = "") -> dict[str, Any]:
        """Get the complete lineage graph for a pipeline.

        Args:
            pipeline_name: Name of the pipeline. If empty, returns all.

        Returns:
            A dictionary representing the lineage graph with nodes and edges.
        """
        conn = self.get_connection()

        if pipeline_name:
            cursor = conn.execute(
                "SELECT input_record_id, output_record_id, step_id, transform_type FROM lineage WHERE pipeline_name = ?",
                (pipeline_name,),
            )
        else:
            cursor = conn.execute(
                "SELECT input_record_id, output_record_id, step_id, transform_type FROM lineage"
            )

        edges = []
        nodes: set[str] = set()
        for row in cursor.fetchall():
            input_id, output_id, step_id, transform_type = row
            edges.append({
                "from": input_id,
                "to": output_id,
                "step": step_id,
                "transform": transform_type,
            })
            nodes.add(input_id)
            nodes.add(output_id)

        return {
            "nodes": sorted(nodes),
            "edges": edges,
            "node_count": len(nodes),
            "edge_count": len(edges),
        }

    def get_step_lineage(self, pipeline_name: str, step_id: str) -> list[dict[str, Any]]:
        """Get lineage information for a specific pipeline step.

        Args:
            pipeline_name: Name of the pipeline.
            step_id: ID of the step.

        Returns:
            A list of lineage records for the step.
        """
        import json

        conn = self.get_connection()
        cursor = conn.execute(
            """
            SELECT input_record_id, output_record_id, transform_type, timestamp
            FROM lineage
            WHERE pipeline_name = ? AND step_id = ?
            ORDER BY timestamp
            """,
            (pipeline_name, step_id),
        )

        results = []
        for row in cursor.fetchall():
            results.append({
                "input_record_id": row[0],
                "output_record_id": row[1],
                "transform_type": row[2],
                "timestamp": row[3],
            })
        return results

    def clear(self, pipeline_name: str = "") -> int:
        """Clear lineage data.

        Args:
            pipeline_name: Name of the pipeline. If empty, clears all.

        Returns:
            The number of records deleted.
        """
        conn = self.get_connection()
        if pipeline_name:
            cursor = conn.execute("DELETE FROM lineage WHERE pipeline_name = ?", (pipeline_name,))
            conn.execute("DELETE FROM records WHERE pipeline_name = ?", (pipeline_name,))
        else:
            cursor = conn.execute("DELETE FROM lineage")
            conn.execute("DELETE FROM records")
        conn.commit()
        return cursor.rowcount

    def close(self) -> None:
        """Close the database connection."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def __enter__(self) -> "LineageTracker":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.close()
