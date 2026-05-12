"""Abstract base connector for DataFlowForge."""

import abc
from typing import Any, Optional


class BaseConnector(abc.ABC):
    """Abstract base class for all DataFlowForge connectors.

    Connectors are responsible for reading data from sources and writing
    data to sinks. Each connector must implement the read() and write()
    methods.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the connector with configuration.

        Args:
            config: Connector-specific configuration dictionary.
        """
        self.config = config
        self._metadata: dict[str, Any] = {}

    @abc.abstractmethod
    def read(self) -> list[dict[str, Any]]:
        """Read data from the source.

        Returns:
            A list of dictionaries, where each dictionary represents a record.
        """
        ...

    @abc.abstractmethod
    def write(self, data: list[dict[str, Any]]) -> int:
        """Write data to the sink.

        Args:
            data: A list of dictionaries to write.

        Returns:
            The number of records written.
        """
        ...

    def get_metadata(self) -> dict[str, Any]:
        """Get metadata about the last read/write operation.

        Returns:
            A dictionary with metadata such as record count, source info, etc.
        """
        return dict(self._metadata)

    def close(self) -> None:
        """Close any open resources.

        Override this method if the connector needs to clean up resources
        such as file handles or database connections.
        """
        pass

    def __enter__(self) -> "BaseConnector":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.close()
