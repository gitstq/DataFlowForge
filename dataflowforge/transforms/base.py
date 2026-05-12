"""Abstract base transform for DataFlowForge."""

import abc
from typing import Any


class BaseTransform(abc.ABC):
    """Abstract base class for all DataFlowForge transforms.

    Transforms process data records and return modified records.
    Each transform must implement the transform() method.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the transform with configuration.

        Args:
            config: Transform-specific configuration dictionary.
        """
        self.config = config
        self._stats: dict[str, int] = {"input_count": 0, "output_count": 0}

    @abc.abstractmethod
    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Transform the input data.

        Args:
            data: A list of dictionaries representing input records.

        Returns:
            A list of dictionaries representing transformed records.
        """
        ...

    def get_stats(self) -> dict[str, int]:
        """Get transform statistics from the last run.

        Returns:
            A dictionary with 'input_count' and 'output_count'.
        """
        return dict(self._stats)

    def _update_stats(self, input_count: int, output_count: int) -> None:
        """Update transform statistics.

        Args:
            input_count: Number of input records.
            output_count: Number of output records.
        """
        self._stats["input_count"] = input_count
        self._stats["output_count"] = output_count
