"""Tests for incremental processing."""

import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataflowforge.engine.incremental import IncrementalProcessor


class TestIncrementalProcessor(unittest.TestCase):
    """Tests for the IncrementalProcessor class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.state_dir = os.path.join(self.temp_dir, ".dataflowforge")
        self.processor = IncrementalProcessor(self.state_dir)

    def tearDown(self) -> None:
        """Clean up test fixtures."""
        self.processor.close()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_new_file_is_changed(self) -> None:
        """Test that a new file is detected as changed."""
        # Create a test file
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("Test content")

        result = self.processor.check_file(test_file, "test-pipeline")
        self.assertTrue(result["changed"])
        self.assertEqual(result["reason"], "new_file")

    def test_unchanged_file(self) -> None:
        """Test that an unchanged file is not flagged."""
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("Test content")

        # First check - should be new
        result1 = self.processor.check_file(test_file, "test-pipeline")
        self.assertTrue(result1["changed"])

        # Update state
        self.processor.update_file_state(test_file, "test-pipeline")

        # Second check - should be unchanged
        result2 = self.processor.check_file(test_file, "test-pipeline")
        self.assertFalse(result2["changed"])
        self.assertEqual(result2["reason"], "unchanged")

    def test_modified_file_is_changed(self) -> None:
        """Test that a modified file is detected as changed."""
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("Original content")

        # Record initial state
        self.processor.update_file_state(test_file, "test-pipeline")

        # Modify the file
        time.sleep(0.1)  # Ensure mtime changes
        with open(test_file, "w") as f:
            f.write("Modified content")

        result = self.processor.check_file(test_file, "test-pipeline")
        self.assertTrue(result["changed"])
        self.assertIn(result["reason"], ("hash_changed", "mtime_changed"))

    def test_nonexistent_file(self) -> None:
        """Test checking a nonexistent file."""
        result = self.processor.check_file("/nonexistent/file.txt", "test-pipeline")
        self.assertFalse(result["changed"])
        self.assertEqual(result["reason"], "file_not_found")

    def test_get_changed_files(self) -> None:
        """Test getting changed and unchanged files."""
        # Create test files
        file1 = os.path.join(self.temp_dir, "file1.txt")
        file2 = os.path.join(self.temp_dir, "file2.txt")
        with open(file1, "w") as f:
            f.write("Content 1")
        with open(file2, "w") as f:
            f.write("Content 2")

        # Record state for file1
        self.processor.update_file_state(file1, "test-pipeline")

        changed, unchanged = self.processor.get_changed_files([file1, file2], "test-pipeline")
        self.assertEqual(len(changed), 1)
        self.assertEqual(len(unchanged), 1)
        self.assertIn(file2, changed)
        self.assertIn(file1, unchanged)

    def test_pipeline_run_tracking(self) -> None:
        """Test pipeline run start/end tracking."""
        run_id = self.processor.start_pipeline_run("test-pipeline")
        self.assertIsNotNone(run_id)
        self.assertGreater(run_id, 0)

        self.processor.end_pipeline_run(
            run_id,
            status="completed",
            records_processed=100,
            files_changed=5,
            files_skipped=3,
        )

        history = self.processor.get_pipeline_history("test-pipeline")
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "completed")
        self.assertEqual(history[0]["records_processed"], 100)

    def test_pipeline_history(self) -> None:
        """Test getting pipeline run history."""
        # Create multiple runs
        for i in range(3):
            run_id = self.processor.start_pipeline_run("test-pipeline")
            self.processor.end_pipeline_run(run_id, status="completed", records_processed=i * 10)

        history = self.processor.get_pipeline_history("test-pipeline", limit=2)
        self.assertEqual(len(history), 2)

        all_history = self.processor.get_pipeline_history("test-pipeline")
        self.assertEqual(len(all_history), 3)

    def test_clear_state(self) -> None:
        """Test clearing state."""
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("Test")
        self.processor.update_file_state(test_file, "test-pipeline")

        deleted = self.processor.clear_state("test-pipeline")
        self.assertGreater(deleted, 0)

        # After clearing, file should be detected as new
        result = self.processor.check_file(test_file, "test-pipeline")
        self.assertTrue(result["changed"])
        self.assertEqual(result["reason"], "new_file")

    def test_multiple_pipelines(self) -> None:
        """Test that state is tracked per pipeline."""
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("Test content")

        # Record state for pipeline A
        self.processor.update_file_state(test_file, "pipeline-a")

        # File should be new for pipeline B
        result_b = self.processor.check_file(test_file, "pipeline-b")
        self.assertTrue(result_b["changed"])

        # File should be unchanged for pipeline A
        result_a = self.processor.check_file(test_file, "pipeline-a")
        self.assertFalse(result_a["changed"])


if __name__ == "__main__":
    unittest.main()
