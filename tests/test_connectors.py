"""Tests for connectors."""

import csv
import json
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataflowforge.connectors.file_connector import FileConnector
from dataflowforge.connectors.database_connector import DatabaseConnector
from dataflowforge.connectors.web_connector import WebConnector
from dataflowforge.connectors.api_connector import APIConnector


class TestFileConnector(unittest.TestCase):
    """Tests for the FileConnector class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_read_txt_files(self) -> None:
        """Test reading text files."""
        # Create test files
        with open(os.path.join(self.temp_dir, "doc1.txt"), "w") as f:
            f.write("Hello World")
        with open(os.path.join(self.temp_dir, "doc2.txt"), "w") as f:
            f.write("Second document")

        connector = FileConnector({"path": self.temp_dir, "format": "txt"})
        records = connector.read()

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["content"], "Hello World")
        self.assertEqual(records[1]["content"], "Second document")
        self.assertIn("filename", records[0])
        self.assertIn("id", records[0])

    def test_read_recursive(self) -> None:
        """Test recursive directory reading."""
        subdir = os.path.join(self.temp_dir, "subdir")
        os.makedirs(subdir)
        with open(os.path.join(self.temp_dir, "root.txt"), "w") as f:
            f.write("Root file")
        with open(os.path.join(subdir, "nested.txt"), "w") as f:
            f.write("Nested file")

        connector = FileConnector({"path": self.temp_dir, "format": "txt", "recursive": True})
        records = connector.read()

        self.assertEqual(len(records), 2)

    def test_read_non_recursive(self) -> None:
        """Test non-recursive directory reading."""
        subdir = os.path.join(self.temp_dir, "subdir")
        os.makedirs(subdir)
        with open(os.path.join(self.temp_dir, "root.txt"), "w") as f:
            f.write("Root file")
        with open(os.path.join(subdir, "nested.txt"), "w") as f:
            f.write("Nested file")

        connector = FileConnector({"path": self.temp_dir, "format": "txt", "recursive": False})
        records = connector.read()

        self.assertEqual(len(records), 1)

    def test_read_csv(self) -> None:
        """Test reading CSV files."""
        csv_path = os.path.join(self.temp_dir, "data.csv")
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["name", "age", "city"])
            writer.writeheader()
            writer.writerow({"name": "Alice", "age": "30", "city": "NYC"})
            writer.writerow({"name": "Bob", "age": "25", "city": "LA"})

        connector = FileConnector({"path": csv_path, "format": "csv"})
        records = connector.read()

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["name"], "Alice")
        self.assertEqual(records[1]["age"], "25")

    def test_read_json(self) -> None:
        """Test reading JSON files."""
        json_path = os.path.join(self.temp_dir, "data.json")
        data = [{"name": "Alice", "score": 95}, {"name": "Bob", "score": 87}]
        with open(json_path, "w") as f:
            json.dump(data, f)

        connector = FileConnector({"path": json_path, "format": "json"})
        records = connector.read()

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["name"], "Alice")

    def test_read_jsonl(self) -> None:
        """Test reading JSONL files."""
        jsonl_path = os.path.join(self.temp_dir, "data.jsonl")
        with open(jsonl_path, "w") as f:
            f.write('{"name": "Alice", "score": 95}\n')
            f.write('{"name": "Bob", "score": 87}\n')

        connector = FileConnector({"path": jsonl_path, "format": "jsonl"})
        records = connector.read()

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["name"], "Alice")

    def test_write_json(self) -> None:
        """Test writing JSON files."""
        output_path = os.path.join(self.temp_dir, "output.json")
        data = [{"name": "Alice"}, {"name": "Bob"}]

        connector = FileConnector({"path": output_path, "format": "json"})
        count = connector.write(data)

        self.assertEqual(count, 2)
        self.assertTrue(os.path.exists(output_path))

        with open(output_path, "r") as f:
            loaded = json.load(f)
        self.assertEqual(len(loaded), 2)

    def test_write_jsonl(self) -> None:
        """Test writing JSONL files."""
        output_path = os.path.join(self.temp_dir, "output.jsonl")
        data = [{"name": "Alice"}, {"name": "Bob"}]

        connector = FileConnector({"path": output_path, "format": "jsonl"})
        count = connector.write(data)

        self.assertEqual(count, 2)

        with open(output_path, "r") as f:
            lines = f.readlines()
        self.assertEqual(len(lines), 2)

    def test_write_csv(self) -> None:
        """Test writing CSV files."""
        output_path = os.path.join(self.temp_dir, "output.csv")
        data = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]

        connector = FileConnector({"path": output_path, "format": "csv"})
        count = connector.write(data)

        self.assertEqual(count, 2)
        self.assertTrue(os.path.exists(output_path))

    def test_read_nonexistent_path(self) -> None:
        """Test reading from a nonexistent path raises an error."""
        connector = FileConnector({"path": "/nonexistent/path", "format": "txt"})
        with self.assertRaises(FileNotFoundError):
            connector.read()

    def test_get_metadata(self) -> None:
        """Test that metadata is populated after read."""
        with open(os.path.join(self.temp_dir, "doc.txt"), "w") as f:
            f.write("Test content")

        connector = FileConnector({"path": self.temp_dir, "format": "txt"})
        connector.read()
        meta = connector.get_metadata()

        self.assertEqual(meta["source"], "file")
        self.assertEqual(meta["record_count"], 1)
        self.assertIn("path", meta)


class TestDatabaseConnector(unittest.TestCase):
    """Tests for the DatabaseConnector class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")

    def tearDown(self) -> None:
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_write_and_read(self) -> None:
        """Test writing and reading from SQLite."""
        data = [
            {"name": "Alice", "age": "30", "city": "NYC"},
            {"name": "Bob", "age": "25", "city": "LA"},
        ]

        # Write
        connector = DatabaseConnector({
            "path": self.db_path,
            "table": "users",
            "create_table": True,
        })
        count = connector.write(data)
        connector.close()

        self.assertEqual(count, 2)

        # Read
        connector = DatabaseConnector({
            "path": self.db_path,
            "table": "users",
        })
        records = connector.read()
        connector.close()

        self.assertEqual(len(records), 2)

    def test_write_empty_data(self) -> None:
        """Test writing empty data."""
        connector = DatabaseConnector({
            "path": self.db_path,
            "table": "empty",
        })
        count = connector.write([])
        connector.close()

        self.assertEqual(count, 0)

    def test_in_memory_database(self) -> None:
        """Test using an in-memory database."""
        data = [{"key": "value"}]

        connector = DatabaseConnector({
            "path": ":memory:",
            "table": "test",
        })
        connector.write(data)
        records = connector.read()
        connector.close()

        self.assertEqual(len(records), 1)


class TestWebConnector(unittest.TestCase):
    """Tests for the WebConnector class."""

    def test_web_connector_requires_url(self) -> None:
        """Test that the web connector requires a URL."""
        connector = WebConnector({})
        with self.assertRaises(ValueError) as ctx:
            connector.read()
        self.assertIn("No URL", str(ctx.exception))

    def test_web_connector_write_not_supported(self) -> None:
        """Test that write raises NotImplementedError."""
        connector = WebConnector({"url": "http://example.com"})
        with self.assertRaises(NotImplementedError):
            connector.write([{"content": "test"}])


class TestAPIConnector(unittest.TestCase):
    """Tests for the APIConnector class."""

    def test_api_connector_requires_url(self) -> None:
        """Test that the API connector requires a URL."""
        connector = APIConnector({})
        with self.assertRaises(ValueError) as ctx:
            connector.read()
        self.assertIn("No URL", str(ctx.exception))

    def test_api_connector_write_requires_post(self) -> None:
        """Test that write requires POST method."""
        connector = APIConnector({"url": "http://example.com", "method": "GET"})
        with self.assertRaises(NotImplementedError):
            connector.write([{"data": "test"}])


if __name__ == "__main__":
    unittest.main()
