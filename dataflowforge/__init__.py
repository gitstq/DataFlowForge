"""
DataFlowForge - A lightweight AI data pipeline orchestration engine.

Pure Python implementation for building and running data pipelines
with support for incremental processing, data lineage tracking,
and quality checks.
"""

__version__ = "1.0.0"
__author__ = "DataFlowForge Team"
__description__ = "Lightweight AI data pipeline orchestration engine"

from dataflowforge.engine.pipeline import PipelineEngine
from dataflowforge.engine.scheduler import TaskScheduler
from dataflowforge.engine.incremental import IncrementalProcessor
from dataflowforge.engine.lineage import LineageTracker

__all__ = [
    "PipelineEngine",
    "TaskScheduler",
    "IncrementalProcessor",
    "LineageTracker",
]
