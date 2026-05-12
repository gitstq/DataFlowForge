"""Built-in pipeline templates for DataFlowForge.

Provides pre-configured pipeline templates for common use cases
that can be used as starting points for new pipelines.
"""

from typing import Any


# Template definitions
TEMPLATES: dict[str, dict[str, Any]] = {
    "rag_index": {
        "name": "rag_index",
        "description": "RAG indexing pipeline - process documents into chunks for vector search",
        "pipeline": {
            "name": "rag-index-pipeline",
            "version": "1.0",
            "sources": [
                {
                    "id": "docs",
                    "type": "file",
                    "config": {
                        "path": "./data/docs",
                        "format": "markdown",
                        "recursive": True,
                    },
                }
            ],
            "transforms": [
                {
                    "id": "chunk",
                    "type": "text_chunk",
                    "input": "docs",
                    "config": {
                        "chunk_size": 500,
                        "overlap": 50,
                    },
                },
                {
                    "id": "clean",
                    "type": "text_clean",
                    "input": "chunk",
                    "config": {
                        "remove_empty": True,
                        "strip_whitespace": True,
                        "normalize_unicode": True,
                    },
                },
            ],
            "sinks": [
                {
                    "id": "output",
                    "type": "file",
                    "input": "clean",
                    "config": {
                        "path": "./output/rag_index.jsonl",
                        "format": "jsonl",
                    },
                }
            ],
            "quality": {
                "rules": [
                    {"type": "not_empty", "field": "content"},
                    {"type": "min_length", "field": "content", "value": 10},
                ]
            },
        },
    },
    "doc_processor": {
        "name": "doc_processor",
        "description": "Document processing pipeline - clean and extract information from documents",
        "pipeline": {
            "name": "doc-processor-pipeline",
            "version": "1.0",
            "sources": [
                {
                    "id": "docs",
                    "type": "file",
                    "config": {
                        "path": "./data/docs",
                        "format": "txt",
                        "recursive": True,
                    },
                }
            ],
            "transforms": [
                {
                    "id": "clean",
                    "type": "text_clean",
                    "input": "docs",
                    "config": {
                        "remove_empty": True,
                        "strip_whitespace": True,
                        "normalize_unicode": True,
                        "remove_extra_whitespace": True,
                    },
                },
                {
                    "id": "extract",
                    "type": "text_extract",
                    "input": "clean",
                    "config": {
                        "keywords": ["important", "note", "warning", "TODO", "FIXME"],
                    },
                },
            ],
            "sinks": [
                {
                    "id": "output",
                    "type": "file",
                    "input": "extract",
                    "config": {
                        "path": "./output/doc_processor.csv",
                        "format": "csv",
                    },
                }
            ],
            "quality": {
                "rules": [
                    {"type": "not_empty", "field": "content"},
                ]
            },
        },
    },
    "web_crawler": {
        "name": "web_crawler",
        "description": "Web content pipeline - fetch and process web pages",
        "pipeline": {
            "name": "web-crawler-pipeline",
            "version": "1.0",
            "sources": [
                {
                    "id": "pages",
                    "type": "web",
                    "config": {
                        "urls": [],
                        "extract_text": True,
                        "timeout": 30,
                    },
                }
            ],
            "transforms": [
                {
                    "id": "clean",
                    "type": "text_clean",
                    "input": "pages",
                    "config": {
                        "remove_empty": True,
                        "strip_whitespace": True,
                        "remove_extra_whitespace": True,
                    },
                },
                {
                    "id": "chunk",
                    "type": "text_chunk",
                    "input": "clean",
                    "config": {
                        "chunk_size": 1000,
                        "overlap": 100,
                    },
                },
            ],
            "sinks": [
                {
                    "id": "output",
                    "type": "file",
                    "input": "chunk",
                    "config": {
                        "path": "./output/web_content.jsonl",
                        "format": "jsonl",
                    },
                }
            ],
            "quality": {
                "rules": [
                    {"type": "not_empty", "field": "content"},
                    {"type": "min_length", "field": "content", "value": 20},
                ]
            },
        },
    },
    "data_etl": {
        "name": "data_etl",
        "description": "Data ETL pipeline - extract, transform, filter, and load data",
        "pipeline": {
            "name": "data-etl-pipeline",
            "version": "1.0",
            "sources": [
                {
                    "id": "raw_data",
                    "type": "file",
                    "config": {
                        "path": "./data/input.csv",
                        "format": "csv",
                    },
                }
            ],
            "transforms": [
                {
                    "id": "filter",
                    "type": "filter",
                    "input": "raw_data",
                    "config": {
                        "conditions": [
                            {"field": "status", "op": "eq", "value": "active"},
                        ],
                        "logic": "and",
                    },
                },
                {
                    "id": "transform",
                    "type": "map",
                    "input": "filter",
                    "config": {
                        "mappings": {
                            "name": "full_name",
                            "email": "contact_email",
                        },
                        "remove_fields": ["password", "internal_id"],
                    },
                },
                {
                    "id": "summary",
                    "type": "aggregate",
                    "input": "transform",
                    "config": {
                        "group_by": "department",
                        "aggregations": {
                            "employee_count": ("id", "count"),
                            "avg_salary": ("salary", "avg"),
                        },
                    },
                },
            ],
            "sinks": [
                {
                    "id": "output",
                    "type": "database",
                    "input": "summary",
                    "config": {
                        "path": "./output/etl_results.db",
                        "table": "department_summary",
                        "create_table": True,
                    },
                }
            ],
            "quality": {
                "rules": [
                    {"type": "not_empty", "field": "department"},
                    {"type": "range_check", "field": "employee_count", "min": 0},
                ]
            },
        },
    },
}


class BuiltinTemplates:
    """Manage built-in pipeline templates.

    Provides access to pre-configured pipeline templates that can be
    used as starting points for new pipelines.
    """

    @staticmethod
    def list_templates() -> list[dict[str, str]]:
        """List all available templates.

        Returns:
            A list of dictionaries with 'name' and 'description' keys.
        """
        return [
            {"name": name, "description": info["description"]}
            for name, info in sorted(TEMPLATES.items())
        ]

    @staticmethod
    def get_template(name: str) -> dict[str, Any]:
        """Get a template by name.

        Args:
            name: Template name.

        Returns:
            The template's pipeline definition.

        Raises:
            ValueError: If the template name is not found.
        """
        if name not in TEMPLATES:
            available = ", ".join(sorted(TEMPLATES.keys()))
            raise ValueError(
                f"Unknown template '{name}'. Available templates: {available}"
            )
        return TEMPLATES[name]["pipeline"]

    @staticmethod
    def get_template_info(name: str) -> dict[str, Any]:
        """Get full template information including metadata.

        Args:
            name: Template name.

        Returns:
            A dictionary with 'name', 'description', and 'pipeline' keys.
        """
        if name not in TEMPLATES:
            available = ", ".join(sorted(TEMPLATES.keys()))
            raise ValueError(
                f"Unknown template '{name}'. Available templates: {available}"
            )
        return TEMPLATES[name]


def get_template(name: str) -> dict[str, Any]:
    """Get a pipeline template by name.

    Args:
        name: Template name.

    Returns:
        The pipeline definition dictionary.
    """
    return BuiltinTemplates.get_template(name)
