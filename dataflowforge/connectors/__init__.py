"""Connector modules for DataFlowForge.

Connectors handle reading from and writing to various data sources
and sinks including files, databases, web URLs, and REST APIs.
"""

from dataflowforge.connectors.base import BaseConnector
from dataflowforge.connectors.file_connector import FileConnector
from dataflowforge.connectors.database_connector import DatabaseConnector
from dataflowforge.connectors.web_connector import WebConnector
from dataflowforge.connectors.api_connector import APIConnector

__all__ = [
    "BaseConnector",
    "FileConnector",
    "DatabaseConnector",
    "WebConnector",
    "APIConnector",
]

# Registry mapping connector type names to connector classes
CONNECTOR_REGISTRY: dict[str, type[BaseConnector]] = {
    "file": FileConnector,
    "database": DatabaseConnector,
    "sqlite": DatabaseConnector,
    "web": WebConnector,
    "api": APIConnector,
}


def get_connector(connector_type: str) -> type[BaseConnector]:
    """Get a connector class by type name.

    Args:
        connector_type: The connector type identifier (e.g., 'file', 'database').

    Returns:
        The corresponding connector class.

    Raises:
        ValueError: If the connector type is not recognized.
    """
    connector_cls = CONNECTOR_REGISTRY.get(connector_type)
    if connector_cls is None:
        available = ", ".join(sorted(CONNECTOR_REGISTRY.keys()))
        raise ValueError(
            f"Unknown connector type '{connector_type}'. Available types: {available}"
        )
    return connector_cls
