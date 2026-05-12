"""Tests for the pipeline engine."""

import os
import sys
import tempfile
import unittest

# Ensure the package is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataflowforge.engine.pipeline import PipelineEngine, PipelineResult
from dataflowforge.engine.scheduler import TaskScheduler
from dataflowforge.utils.helpers import save_yaml


class TestScheduler(unittest.TestCase):
    """Tests for the TaskScheduler class."""

    def test_add_step_and_resolve(self) -> None:
        """Test adding steps and resolving execution order."""
        scheduler = TaskScheduler()
        scheduler.add_step("source1", {"step_type": "source"})
        scheduler.add_step("transform1", {"step_type": "transform"})
        scheduler.add_step("sink1", {"step_type": "sink"})

        scheduler.add_dependency("transform1", "source1")
        scheduler.add_dependency("sink1", "transform1")

        order = scheduler.resolve()
        self.assertEqual(order, ["source1", "transform1", "sink1"])

    def test_parallel_steps(self) -> None:
        """Test that independent steps can be identified."""
        scheduler = TaskScheduler()
        scheduler.add_step("source1", {"step_type": "source"})
        scheduler.add_step("transform1", {"step_type": "transform"})
        scheduler.add_step("transform2", {"step_type": "transform"})

        scheduler.add_dependency("transform1", "source1")
        scheduler.add_dependency("transform2", "source1")

        order = scheduler.resolve()
        self.assertEqual(order[0], "source1")
        # Both transforms should come after source
        self.assertIn("transform1", order)
        self.assertIn("transform2", order)

    def test_circular_dependency_detection(self) -> None:
        """Test that circular dependencies are detected."""
        scheduler = TaskScheduler()
        scheduler.add_step("a", {"step_type": "transform"})
        scheduler.add_step("b", {"step_type": "transform"})

        scheduler.add_dependency("a", "b")
        scheduler.add_dependency("b", "a")

        with self.assertRaises(ValueError) as ctx:
            scheduler.resolve()
        self.assertIn("Circular dependency", str(ctx.exception))

    def test_get_parallel_groups(self) -> None:
        """Test parallel group computation."""
        scheduler = TaskScheduler()
        scheduler.add_step("src", {"step_type": "source"})
        scheduler.add_step("t1", {"step_type": "transform"})
        scheduler.add_step("t2", {"step_type": "transform"})
        scheduler.add_step("sink", {"step_type": "sink"})

        scheduler.add_dependency("t1", "src")
        scheduler.add_dependency("t2", "src")
        scheduler.add_dependency("sink", "t1")
        scheduler.add_dependency("sink", "t2")

        groups = scheduler.get_parallel_groups()
        self.assertEqual(len(groups), 3)  # src | t1,t2 | sink
        self.assertEqual(groups[0], ["src"])
        self.assertEqual(sorted(groups[1]), ["t1", "t2"])
        self.assertEqual(groups[2], ["sink"])


class TestPipelineLoading(unittest.TestCase):
    """Tests for pipeline YAML loading and validation."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.state_dir = os.path.join(self.temp_dir, ".dataflowforge")

    def tearDown(self) -> None:
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_load_valid_pipeline(self) -> None:
        """Test loading a valid pipeline YAML."""
        pipeline_def = {
            "name": "test-pipeline",
            "version": "1.0",
            "sources": [
                {"id": "src", "type": "file", "config": {"path": self.temp_dir, "format": "txt"}}
            ],
            "transforms": [
                {"id": "clean", "type": "text_clean", "input": "src", "config": {}}
            ],
            "sinks": [
                {"id": "out", "type": "file", "input": "clean", "config": {"path": os.path.join(self.temp_dir, "out.json"), "format": "json"}}
            ],
        }
        yaml_path = os.path.join(self.temp_dir, "pipeline.yaml")
        save_yaml(pipeline_def, yaml_path)

        engine = PipelineEngine(config_path=yaml_path, state_dir=self.state_dir)
        loaded = engine.load()
        self.assertEqual(loaded["name"], "test-pipeline")
        engine.close()

    def test_validate_valid_pipeline(self) -> None:
        """Test validating a valid pipeline."""
        pipeline_def = {
            "name": "test-pipeline",
            "sources": [
                {"id": "src", "type": "file", "config": {"path": self.temp_dir, "format": "txt"}}
            ],
            "sinks": [
                {"id": "out", "type": "file", "input": "src", "config": {"path": os.path.join(self.temp_dir, "out.json"), "format": "json"}}
            ],
        }
        yaml_path = os.path.join(self.temp_dir, "pipeline.yaml")
        save_yaml(pipeline_def, yaml_path)

        engine = PipelineEngine(config_path=yaml_path, state_dir=self.state_dir)
        errors = engine.validate()
        self.assertEqual(len(errors), 0)
        engine.close()

    def test_validate_missing_name(self) -> None:
        """Test that a pipeline without a name fails validation."""
        pipeline_def = {
            "sources": [{"id": "src", "type": "file", "config": {"path": ".", "format": "txt"}}],
        }
        yaml_path = os.path.join(self.temp_dir, "pipeline.yaml")
        save_yaml(pipeline_def, yaml_path)

        engine = PipelineEngine(config_path=yaml_path, state_dir=self.state_dir)
        errors = engine.validate()
        self.assertTrue(any("name" in e.lower() for e in errors))
        engine.close()

    def test_validate_unknown_connector_type(self) -> None:
        """Test that an unknown connector type fails validation."""
        pipeline_def = {
            "name": "test",
            "sources": [{"id": "src", "type": "unknown_type", "config": {}}],
        }
        yaml_path = os.path.join(self.temp_dir, "pipeline.yaml")
        save_yaml(pipeline_def, yaml_path)

        engine = PipelineEngine(config_path=yaml_path, state_dir=self.state_dir)
        errors = engine.validate()
        self.assertTrue(any("unknown_type" in e for e in errors))
        engine.close()

    def test_validate_unknown_transform_type(self) -> None:
        """Test that an unknown transform type fails validation."""
        pipeline_def = {
            "name": "test",
            "sources": [{"id": "src", "type": "file", "config": {"path": ".", "format": "txt"}}],
            "transforms": [{"id": "t1", "type": "unknown_transform", "input": "src", "config": {}}],
        }
        yaml_path = os.path.join(self.temp_dir, "pipeline.yaml")
        save_yaml(pipeline_def, yaml_path)

        engine = PipelineEngine(config_path=yaml_path, state_dir=self.state_dir)
        errors = engine.validate()
        self.assertTrue(any("unknown_transform" in e for e in errors))
        engine.close()


class TestPipelineExecution(unittest.TestCase):
    """Tests for pipeline execution."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.state_dir = os.path.join(self.temp_dir, ".dataflowforge")

        # Create test input files
        self.input_dir = os.path.join(self.temp_dir, "input")
        os.makedirs(self.input_dir)
        with open(os.path.join(self.input_dir, "doc1.txt"), "w") as f:
            f.write("Hello World\nThis is a test document.\nIt has multiple lines.")
        with open(os.path.join(self.input_dir, "doc2.txt"), "w") as f:
            f.write("Second document\nWith different content.")

    def tearDown(self) -> None:
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_simple_pipeline_run(self) -> None:
        """Test running a simple file-to-file pipeline."""
        output_path = os.path.join(self.temp_dir, "output.json")
        pipeline_def = {
            "name": "simple-test",
            "sources": [
                {"id": "src", "type": "file", "config": {"path": self.input_dir, "format": "txt"}}
            ],
            "sinks": [
                {"id": "out", "type": "file", "input": "src", "config": {"path": output_path, "format": "json"}}
            ],
        }
        yaml_path = os.path.join(self.temp_dir, "pipeline.yaml")
        save_yaml(pipeline_def, yaml_path)

        engine = PipelineEngine(config_path=yaml_path, state_dir=self.state_dir)
        result = engine.run()

        self.assertEqual(result.status, "success")
        self.assertEqual(result.records_output, 2)
        self.assertTrue(os.path.exists(output_path))
        engine.close()

    def test_pipeline_with_transforms(self) -> None:
        """Test running a pipeline with text transforms."""
        output_path = os.path.join(self.temp_dir, "output.jsonl")
        pipeline_def = {
            "name": "transform-test",
            "sources": [
                {"id": "src", "type": "file", "config": {"path": self.input_dir, "format": "txt"}}
            ],
            "transforms": [
                {"id": "clean", "type": "text_clean", "input": "src", "config": {"strip_whitespace": True, "remove_empty": True}},
                {"id": "chunk", "type": "text_chunk", "input": "clean", "config": {"chunk_size": 50, "overlap": 10}},
            ],
            "sinks": [
                {"id": "out", "type": "file", "input": "chunk", "config": {"path": output_path, "format": "jsonl"}}
            ],
        }
        yaml_path = os.path.join(self.temp_dir, "pipeline.yaml")
        save_yaml(pipeline_def, yaml_path)

        engine = PipelineEngine(config_path=yaml_path, state_dir=self.state_dir)
        result = engine.run()

        self.assertEqual(result.status, "success")
        self.assertGreater(result.records_output, 0)
        self.assertTrue(os.path.exists(output_path))
        engine.close()

    def test_pipeline_with_quality_checks(self) -> None:
        """Test running a pipeline with quality checks."""
        output_path = os.path.join(self.temp_dir, "output.json")
        pipeline_def = {
            "name": "quality-test",
            "sources": [
                {"id": "src", "type": "file", "config": {"path": self.input_dir, "format": "txt"}}
            ],
            "sinks": [
                {"id": "out", "type": "file", "input": "src", "config": {"path": output_path, "format": "json"}}
            ],
            "quality": {
                "rules": [
                    {"type": "not_empty", "field": "content"},
                    {"type": "min_length", "field": "content", "value": 5},
                ]
            },
        }
        yaml_path = os.path.join(self.temp_dir, "pipeline.yaml")
        save_yaml(pipeline_def, yaml_path)

        engine = PipelineEngine(config_path=yaml_path, state_dir=self.state_dir)
        result = engine.run()

        self.assertEqual(result.status, "success")
        self.assertIn("pass_count", result.quality_results)
        engine.close()

    def test_pipeline_result_to_dict(self) -> None:
        """Test converting PipelineResult to dictionary."""
        result = PipelineResult(
            pipeline_name="test",
            status="success",
            records_output=10,
            steps_completed=3,
            steps_total=3,
            duration=1.5,
        )
        d = result.to_dict()
        self.assertEqual(d["pipeline_name"], "test")
        self.assertEqual(d["status"], "success")
        self.assertEqual(d["records_output"], 10)


if __name__ == "__main__":
    unittest.main()
