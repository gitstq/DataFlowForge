"""Transform modules for DataFlowForge.

Transforms process and modify data as it flows through a pipeline.
"""

from dataflowforge.transforms.base import BaseTransform
from dataflowforge.transforms.text_transforms import (
    TextCleanTransform,
    TextChunkTransform,
    TextExtractTransform,
)
from dataflowforge.transforms.data_transforms import (
    FilterTransform,
    MapTransform,
    DeduplicateTransform,
    AggregateTransform,
)
from dataflowforge.transforms.ai_transforms import (
    EmbedTransform,
    SummarizeTransform,
    ClassifyTransform,
)

__all__ = [
    "BaseTransform",
    "TextCleanTransform",
    "TextChunkTransform",
    "TextExtractTransform",
    "FilterTransform",
    "MapTransform",
    "DeduplicateTransform",
    "AggregateTransform",
    "EmbedTransform",
    "SummarizeTransform",
    "ClassifyTransform",
]

# Registry mapping transform type names to transform classes
TRANSFORM_REGISTRY: dict[str, type[BaseTransform]] = {
    "text_clean": TextCleanTransform,
    "text_chunk": TextChunkTransform,
    "text_extract": TextExtractTransform,
    "filter": FilterTransform,
    "map": MapTransform,
    "deduplicate": DeduplicateTransform,
    "aggregate": AggregateTransform,
    "embed": EmbedTransform,
    "summarize": SummarizeTransform,
    "classify": ClassifyTransform,
}


def get_transform(transform_type: str) -> type[BaseTransform]:
    """Get a transform class by type name.

    Args:
        transform_type: The transform type identifier (e.g., 'text_clean', 'filter').

    Returns:
        The corresponding transform class.

    Raises:
        ValueError: If the transform type is not recognized.
    """
    transform_cls = TRANSFORM_REGISTRY.get(transform_type)
    if transform_cls is None:
        available = ", ".join(sorted(TRANSFORM_REGISTRY.keys()))
        raise ValueError(
            f"Unknown transform type '{transform_type}'. Available types: {available}"
        )
    return transform_cls
