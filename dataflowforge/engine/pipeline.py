"""Pipeline engine for DataFlowForge.

Loads pipeline definitions from YAML, orchestrates data flow between
sources, transforms, and sinks, and manages the overall pipeline lifecycle.
"""

import os
import time
from typing import Any, Optional

from dataflowforge.connectors import get_connector
from dataflowforge.engine.incremental import IncrementalProcessor
from dataflowforge.engine.lineage import LineageTracker
from dataflowforge.engine.scheduler import TaskScheduler
from dataflowforge.quality.checker import QualityChecker
from dataflowforge.transforms import get_transform
from dataflowforge.utils.helpers import load_yaml
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class PipelineResult:
    """Result of a pipeline execution.

    Attributes:
        pipeline_name: Name of the pipeline.
        status: Execution status ('success', 'error', 'quality_failure').
        records_output: Number of records produced by the pipeline.
        steps_completed: Number of pipeline steps completed.
        steps_total: Total number of pipeline steps.
        duration: Execution duration in seconds.
        quality_results: Quality check results, if applicable.
        error: Error message, if the pipeline failed.
        step_results: Per-step results with input/output counts.
    """

    def __init__(
        self,
        pipeline_name: str,
        status: str = "success",
        records_output: int = 0,
        steps_completed: int = 0,
        steps_total: int = 0,
        duration: float = 0.0,
        quality_results: Optional[dict[str, Any]] = None,
        error: str = "",
    ) -> None:
        """Initialize the pipeline result.

        Args:
            pipeline_name: Name of the pipeline.
            status: Execution status.
            records_output: Number of output records.
            steps_completed: Number of completed steps.
            steps_total: Total number of steps.
            duration: Duration in seconds.
            quality_results: Quality check results.
            error: Error message if failed.
        """
        self.pipeline_name = pipeline_name
        self.status = status
        self.records_output = records_output
        self.steps_completed = steps_completed
        self.steps_total = steps_total
        self.duration = duration
        self.quality_results = quality_results or {}
        self.error = error
        self.step_results: list[dict[str, Any]] = []

    def to_dict(self) -> dict[str, Any]:
        """Convert the result to a dictionary.

        Returns:
            A dictionary representation of the result.
        """
        return {
            "pipeline_name": self.pipeline_name,
            "status": self.status,
            "records_output": self.records_output,
            "steps_completed": self.steps_completed,
            "steps_total": self.steps_total,
            "duration": self.duration,
            "quality_results": self.quality_results,
            "error": self.error,
            "step_results": self.step_results,
        }


class PipelineEngine:
    """Main pipeline orchestration engine.

    Loads a pipeline definition from YAML, resolves execution order,
    and orchestrates data flow between sources, transforms, and sinks.

    Attributes:
        config_path: Path to the pipeline YAML file.
        pipeline_def: Parsed pipeline definition.
        state_dir: Directory for storing state.
    """

    def __init__(
        self,
        config_path: str,
        state_dir: str = ".dataflowforge",
        force: bool = False,
        strict: bool = False,
    ) -> None:
        """Initialize the pipeline engine.

        Args:
            config_path: Path to the pipeline YAML definition file.
            state_dir: Directory for storing pipeline state.
            force: Whether to force full reprocessing (bypass incremental).
            strict: Whether to fail on quality check violations.
        """
        self.config_path = config_path
        self.state_dir = state_dir
        self.force = force
        self.strict = strict
        self.pipeline_def: dict[str, Any] = {}
        self.scheduler = TaskScheduler()
        self.incremental = IncrementalProcessor(state_dir)
        self.lineage = LineageTracker(state_dir)
        self._data_store: dict[str, list[dict[str, Any]]] = {}

    def load(self) -> dict[str, Any]:
        """Load and validate the pipeline definition from YAML.

        Returns:
            The parsed pipeline definition.

        Raises:
            FileNotFoundError: If the YAML file does not exist.
            ValueError: If the pipeline definition is invalid.
        """
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Pipeline file not found: {self.config_path}")

        self.pipeline_def = load_yaml(self.config_path)

        # Validate required fields
        if "name" not in self.pipeline_def:
            raise ValueError("Pipeline definition must have a 'name' field")

        if "sources" not in self.pipeline_def and "sinks" not in self.pipeline_def:
            raise ValueError("Pipeline must have at least 'sources' or 'sinks'")

        logger.info(f"Loaded pipeline: {self.pipeline_def['name']} v{self.pipeline_def.get('version', '1.0')}")
        return self.pipeline_def

    def validate(self) -> list[str]:
        """Validate the pipeline definition without executing it.

        Returns:
            A list of validation error messages. Empty if valid.
        """
        errors: list[str] = []

        try:
            self.load()
        except (FileNotFoundError, ValueError) as e:
            return [str(e)]

        # Validate sources
        for source in self.pipeline_def.get("sources", []):
            if "id" not in source:
                errors.append("Source missing 'id' field")
            if "type" not in source:
                errors.append(f"Source '{source.get('id', '?')}' missing 'type' field")
            else:
                try:
                    get_connector(source["type"])
                except ValueError as e:
                    errors.append(str(e))

        # Validate transforms
        for transform in self.pipeline_def.get("transforms", []):
            if "id" not in transform:
                errors.append("Transform missing 'id' field")
            if "type" not in transform:
                errors.append(f"Transform '{transform.get('id', '?')}' missing 'type' field")
            else:
                try:
                    get_transform(transform["type"])
                except ValueError as e:
                    errors.append(str(e))

        # Validate sinks
        for sink in self.pipeline_def.get("sinks", []):
            if "id" not in sink:
                errors.append("Sink missing 'id' field")
            if "type" not in sink:
                errors.append(f"Sink '{sink.get('id', '?')}' missing 'type' field")
            else:
                try:
                    get_connector(sink["type"])
                except ValueError as e:
                    errors.append(str(e))

        # Validate data flow connections
        all_step_ids = set()
        for source in self.pipeline_def.get("sources", []):
            all_step_ids.add(source.get("id", ""))
        for transform in self.pipeline_def.get("transforms", []):
            all_step_ids.add(transform.get("id", ""))
        for sink in self.pipeline_def.get("sinks", []):
            all_step_ids.add(sink.get("id", ""))

        for transform in self.pipeline_def.get("transforms", []):
            input_ref = transform.get("input", "")
            if input_ref and input_ref not in all_step_ids:
                errors.append(f"Transform '{transform.get('id')}' references unknown input '{input_ref}'")

        for sink in self.pipeline_def.get("sinks", []):
            input_ref = sink.get("input", "")
            if input_ref and input_ref not in all_step_ids:
                errors.append(f"Sink '{sink.get('id')}' references unknown input '{input_ref}'")

        return errors

    def run(self) -> PipelineResult:
        """Execute the pipeline.

        Loads the pipeline definition, resolves execution order,
        and runs each step in sequence, passing data between steps.

        Returns:
            A PipelineResult with execution details.
        """
        start_time = time.time()

        try:
            self.load()
        except (FileNotFoundError, ValueError) as e:
            return PipelineResult(
                pipeline_name=self.config_path,
                status="error",
                error=str(e),
            )

        pipeline_name = self.pipeline_def["name"]
        logger.info(f"Starting pipeline: {pipeline_name}")

        # Build the execution schedule
        self._build_schedule()

        # Resolve execution order
        try:
            execution_order = self.scheduler.resolve()
        except ValueError as e:
            return PipelineResult(
                pipeline_name=pipeline_name,
                status="error",
                error=str(e),
            )

        # Start incremental tracking
        run_id = self.incremental.start_pipeline_run(pipeline_name)

        steps_completed = 0
        total_steps = len(execution_order)
        final_data: list[dict[str, Any]] = []

        try:
            for step_id in execution_order:
                step_config = self.scheduler.get_step(step_id)
                if step_config is None:
                    logger.warning(f"Step '{step_id}' not found in schedule")
                    continue

                step_type = step_config.get("step_type", "")
                logger.info(f"Executing step: {step_id} (type: {step_type})")

                try:
                    if step_type == "source":
                        result_data = self._execute_source(step_id, step_config)
                    elif step_type == "transform":
                        result_data = self._execute_transform(step_id, step_config)
                    elif step_type == "sink":
                        result_data = self._execute_sink(step_id, step_config)
                    else:
                        logger.warning(f"Unknown step type: {step_type}")
                        continue

                    self._data_store[step_id] = result_data
                    final_data = result_data
                    steps_completed += 1

                    step_result = {
                        "step_id": step_id,
                        "step_type": step_type,
                        "status": "success",
                        "output_count": len(result_data),
                    }
                    logger.info(
                        f"Step '{step_id}' completed: {len(result_data)} records"
                    )

                except Exception as e:
                    logger.error(f"Step '{step_id}' failed: {e}")
                    step_result = {
                        "step_id": step_id,
                        "step_type": step_type,
                        "status": "error",
                        "error": str(e),
                    }
                    if hasattr(self, '_result'):
                        self._result.step_results.append(step_result)
                    raise

                if hasattr(self, '_result'):
                    self._result.step_results.append(step_result)

            # Run quality checks
            quality_results = self._run_quality_checks(final_data)

            # Check if quality violations should fail the pipeline
            if self.strict and quality_results.get("fail_count", 0) > 0:
                self.incremental.end_pipeline_run(
                    run_id,
                    status="quality_failure",
                    records_processed=len(final_data),
                )
                return PipelineResult(
                    pipeline_name=pipeline_name,
                    status="quality_failure",
                    records_output=len(final_data),
                    steps_completed=steps_completed,
                    steps_total=total_steps,
                    duration=time.time() - start_time,
                    quality_results=quality_results,
                    error="Quality checks failed in strict mode",
                )

            self.incremental.end_pipeline_run(
                run_id,
                status="completed",
                records_processed=len(final_data),
            )

            return PipelineResult(
                pipeline_name=pipeline_name,
                status="success",
                records_output=len(final_data),
                steps_completed=steps_completed,
                steps_total=total_steps,
                duration=time.time() - start_time,
                quality_results=quality_results,
            )

        except Exception as e:
            self.incremental.end_pipeline_run(
                run_id,
                status="error",
                records_processed=len(final_data),
            )
            return PipelineResult(
                pipeline_name=pipeline_name,
                status="error",
                records_output=len(final_data),
                steps_completed=steps_completed,
                steps_total=total_steps,
                duration=time.time() - start_time,
                error=str(e),
            )

    def _build_schedule(self) -> None:
        """Build the execution schedule from the pipeline definition.

        Adds all sources, transforms, and sinks to the scheduler
        and sets up dependency edges based on input references.
        """
        self.scheduler.reset()

        # Add sources
        for source in self.pipeline_def.get("sources", []):
            source_id = source["id"]
            self.scheduler.add_step(source_id, {**source, "step_type": "source"})

        # Add transforms with dependencies
        for transform in self.pipeline_def.get("transforms", []):
            transform_id = transform["id"]
            self.scheduler.add_step(transform_id, {**transform, "step_type": "transform"})
            input_ref = transform.get("input", "")
            if input_ref:
                self.scheduler.add_dependency(transform_id, input_ref)

        # Add sinks with dependencies
        for sink in self.pipeline_def.get("sinks", []):
            sink_id = sink["id"]
            self.scheduler.add_step(sink_id, {**sink, "step_type": "sink"})
            input_ref = sink.get("input", "")
            if input_ref:
                self.scheduler.add_dependency(sink_id, input_ref)

    def _execute_source(self, step_id: str, step_config: dict[str, Any]) -> list[dict[str, Any]]:
        """Execute a source step (read data).

        Args:
            step_id: Step identifier.
            step_config: Step configuration.

        Returns:
            A list of records read from the source.
        """
        connector_type = step_config.get("type", "file")
        connector_cls = get_connector(connector_type)
        connector = connector_cls(step_config.get("config", {}))

        try:
            data = connector.read()
            # Record lineage for source records
            for record in data:
                self.lineage.record_source(
                    pipeline_name=self.pipeline_def["name"],
                    step_id=step_id,
                    record=record,
                    source_type=connector_type,
                    source_path=step_config.get("config", {}).get("path", ""),
                )
            return data
        finally:
            connector.close()

    def _execute_transform(self, step_id: str, step_config: dict[str, Any]) -> list[dict[str, Any]]:
        """Execute a transform step.

        Args:
            step_id: Step identifier.
            step_config: Step configuration.

        Returns:
            A list of transformed records.
        """
        input_ref = step_config.get("input", "")
        input_data = self._data_store.get(input_ref, [])

        transform_type = step_config.get("type", "")
        transform_cls = get_transform(transform_type)
        transform = transform_cls(step_config.get("config", {}))

        output_data = transform.transform(input_data)

        # Record lineage
        self.lineage.record_lineage(
            pipeline_name=self.pipeline_def["name"],
            step_id=step_id,
            input_records=input_data,
            output_records=output_data,
            transform_type=transform_type,
        )

        return output_data

    def _execute_sink(self, step_id: str, step_config: dict[str, Any]) -> list[dict[str, Any]]:
        """Execute a sink step (write data).

        Args:
            step_id: Step identifier.
            step_config: Step configuration.

        Returns:
            The input data (unchanged by the sink).
        """
        input_ref = step_config.get("input", "")
        input_data = self._data_store.get(input_ref, [])

        connector_type = step_config.get("type", "file")
        connector_cls = get_connector(connector_type)
        connector = connector_cls(step_config.get("config", {}))

        try:
            connector.write(input_data)
        finally:
            connector.close()

        return input_data

    def _run_quality_checks(self, data: list[dict[str, Any]]) -> dict[str, Any]:
        """Run quality checks on pipeline output.

        Args:
            data: Pipeline output records.

        Returns:
            Quality check results dictionary.
        """
        quality_config = self.pipeline_def.get("quality", {})
        rules = quality_config.get("rules", [])

        if not rules:
            return {"pass_count": 0, "fail_count": 0, "warning_count": 0, "rules": []}

        checker = QualityChecker()
        for rule in rules:
            checker.add_rule(rule)

        results = checker.check(data)
        logger.info(
            f"Quality checks: {results['pass_count']} passed, "
            f"{results['fail_count']} failed, {results['warning_count']} warnings"
        )
        return results

    def get_status(self) -> dict[str, Any]:
        """Get the current status of the pipeline.

        Returns:
            A dictionary with pipeline status information.
        """
        if not self.pipeline_def:
            return {"loaded": False}

        pipeline_name = self.pipeline_def.get("name", "unknown")
        history = self.incremental.get_pipeline_history(pipeline_name, limit=5)

        return {
            "loaded": True,
            "pipeline_name": pipeline_name,
            "version": self.pipeline_def.get("version", "1.0"),
            "sources": len(self.pipeline_def.get("sources", [])),
            "transforms": len(self.pipeline_def.get("transforms", [])),
            "sinks": len(self.pipeline_def.get("sinks", [])),
            "recent_runs": history,
        }

    def close(self) -> None:
        """Close all resources."""
        self.incremental.close()
        self.lineage.close()
