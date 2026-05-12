"""SQLite database connector for DataFlowForge.

Supports reading from and writing to SQLite database tables.
"""

import sqlite3
from typing import Any, Optional

from dataflowforge.connectors.base import BaseConnector
from dataflowforge.utils.helpers import ensure_directory, generate_id
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class DatabaseConnector(BaseConnector):
    """Connector for reading from and writing to SQLite databases.

    Attributes:
        config: Connector configuration dictionary.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the database connector.

        Args:
            config: Configuration dictionary with keys:
                - path (str): Path to the SQLite database file.
                - table (str): Table name to read from or write to.
                - query (str, optional): Custom SQL query for reading.
                - create_table (bool): Whether to create the table if it does not exist (default: True).
        """
        super().__init__(config)
        self.db_path = config.get("path", ":memory:")
        self.table = config.get("table", "data")
        self.query = config.get("query")
        self.create_table = config.get("create_table", True)
        self._connection: Optional[sqlite3.Connection] = None

    def _get_connection(self) -> sqlite3.Connection:
        """Get or create a database connection.

        Returns:
            An open SQLite connection.
        """
        if self._connection is None:
            if self.db_path != ":memory:":
                ensure_directory(str(self.db_path).rsplit("/", 1)[0] if "/" in self.db_path else ".")
            self._connection = sqlite3.connect(self.db_path)
            self._connection.row_factory = sqlite3.Row
        return self._connection

    def read(self) -> list[dict[str, Any]]:
        """Read data from a SQLite table or custom query.

        Returns:
            A list of dictionaries, one per row.

        Raises:
            sqlite3.Error: If the query fails.
        """
        conn = self._get_connection()
        try:
            if self.query:
                sql = self.query
            else:
                sql = f"SELECT * FROM {self.table}"

            cursor = conn.execute(sql)
            columns = [description[0] for description in cursor.description]
            records = []
            for row in cursor.fetchall():
                record = dict(zip(columns, row))
                if "id" not in record:
                    record["id"] = generate_id("db")
                records.append(record)

            self._metadata = {
                "source": "database",
                "path": self.db_path,
                "table": self.table,
                "query": sql,
                "record_count": len(records),
            }
            logger.info(f"Read {len(records)} records from database table '{self.table}'")
            return records
        except sqlite3.Error as e:
            logger.error(f"Database read error: {e}")
            raise

    def write(self, data: list[dict[str, Any]]) -> int:
        """Write data to a SQLite table.

        If the table does not exist and create_table is True, it will be
        created automatically based on the data schema.

        Args:
            data: A list of dictionaries to write.

        Returns:
            The number of records written.

        Raises:
            ValueError: If the data is empty.
            sqlite3.Error: If the write fails.
        """
        if not data:
            logger.warning("No data to write to database")
            return 0

        conn = self._get_connection()
        try:
            # Determine columns from the first record
            columns = list(data[0].keys())

            if self.create_table:
                self._create_table_if_not_exists(conn, columns)

            # Insert records
            placeholders = ", ".join(["?"] * len(columns))
            col_names = ", ".join(columns)
            sql = f"INSERT INTO {self.table} ({col_names}) VALUES ({placeholders})"

            count = 0
            for record in data:
                values = [record.get(col) for col in columns]
                conn.execute(sql, values)
                count += 1

            conn.commit()

            self._metadata = {
                "sink": "database",
                "path": self.db_path,
                "table": self.table,
                "record_count": count,
            }
            logger.info(f"Wrote {count} records to database table '{self.table}'")
            return count
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"Database write error: {e}")
            raise

    def _create_table_if_not_exists(self, conn: sqlite3.Connection, columns: list[str]) -> None:
        """Create the target table if it does not exist.

        Args:
            conn: SQLite connection.
            columns: List of column names.
        """
        # Use TEXT type for all columns for simplicity
        col_defs = ", ".join(f'"{col}" TEXT' for col in columns)
        sql = f'CREATE TABLE IF NOT EXISTS "{self.table}" ({col_defs})'
        conn.execute(sql)
        conn.commit()
        logger.debug(f"Ensured table '{self.table}' exists")

    def close(self) -> None:
        """Close the database connection."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None
