"""AI transform operations for DataFlowForge.

Provides embedding generation, summarization, and classification transforms.
These are placeholder implementations that log warnings when no API key is
configured, but provide functional output for testing and development.
"""

import hashlib
import os
import random
from typing import Any, Optional

from dataflowforge.transforms.base import BaseTransform
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class EmbedTransform(BaseTransform):
    """Generate embeddings for text content.

    This is a placeholder implementation that generates deterministic
    pseudo-embeddings based on text hashing. In production, this would
    call an embedding API (OpenAI, Cohere, etc.).

    Configuration:
        - field (str): Field containing text to embed (default: 'content').
        - output_field (str): Field to store embeddings (default: 'embedding').
        - model (str): Model name (for API-based implementations).
        - api_key (str): API key for the embedding service.
        - dimensions (int): Embedding dimensions (default: 128).
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the embed transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.field = config.get("field", "content")
        self.output_field = config.get("output_field", "embedding")
        self.model = config.get("model", "text-embedding-placeholder")
        self.api_key = config.get("api_key", os.environ.get("OPENAI_API_KEY", ""))
        self.dimensions = config.get("dimensions", 128)

        if not self.api_key:
            logger.warning(
                "No API key configured for EmbedTransform. "
                "Using deterministic pseudo-embeddings for testing."
            )

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Generate embeddings for text content.

        Args:
            data: Input records.

        Returns:
            Records with embedding vectors added.
        """
        result: list[dict[str, Any]] = []

        for record in data:
            text = record.get(self.field, "")
            if not isinstance(text, str):
                text = str(text)

            if self.api_key:
                # In a real implementation, this would call the embedding API
                embedding = self._generate_pseudo_embedding(text)
                logger.info("API key present but using placeholder embeddings (implement API call for production)")
            else:
                embedding = self._generate_pseudo_embedding(text)

            output_record = dict(record)
            output_record[self.output_field] = embedding
            output_record["embedding_model"] = self.model
            output_record["embedding_dimensions"] = self.dimensions
            result.append(output_record)

        self._update_stats(len(data), len(result))
        logger.debug(f"Embed: generated embeddings for {len(result)} records")
        return result

    def _generate_pseudo_embedding(self, text: str) -> list[float]:
        """Generate a deterministic pseudo-embedding from text.

        Uses MD5 hashing to create a deterministic vector that varies
        based on the input text.

        Args:
            text: Input text.

        Returns:
            A list of floats representing the pseudo-embedding.
        """
        # Create a deterministic seed from the text
        text_hash = hashlib.md5(text.encode("utf-8")).hexdigest()
        seed = int(text_hash[:8], 16)

        rng = random.Random(seed)
        # Generate normalized pseudo-embedding
        raw = [rng.gauss(0, 1) for _ in range(self.dimensions)]
        magnitude = sum(x * x for x in raw) ** 0.5
        if magnitude > 0:
            raw = [x / magnitude for x in raw]
        return raw


class SummarizeTransform(BaseTransform):
    """Generate summaries for text content.

    This is a placeholder implementation that creates extractive summaries
    by selecting the first N sentences. In production, this would call
    an LLM API for abstractive summarization.

    Configuration:
        - field (str): Field containing text to summarize (default: 'content').
        - output_field (str): Field to store summary (default: 'summary').
        - max_sentences (int): Maximum sentences in the summary (default: 3).
        - model (str): Model name (for API-based implementations).
        - api_key (str): API key for the summarization service.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the summarize transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.field = config.get("field", "content")
        self.output_field = config.get("output_field", "summary")
        self.max_sentences = config.get("max_sentences", 3)
        self.model = config.get("model", "gpt-placeholder")
        self.api_key = config.get("api_key", os.environ.get("OPENAI_API_KEY", ""))

        if not self.api_key:
            logger.warning(
                "No API key configured for SummarizeTransform. "
                "Using extractive summarization (first N sentences)."
            )

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Generate summaries for text content.

        Args:
            data: Input records.

        Returns:
            Records with summaries added.
        """
        result: list[dict[str, Any]] = []

        for record in data:
            text = record.get(self.field, "")
            if not isinstance(text, str):
                text = str(text)

            if self.api_key:
                summary = self._extractive_summary(text)
                logger.info("API key present but using extractive summary (implement API call for production)")
            else:
                summary = self._extractive_summary(text)

            output_record = dict(record)
            output_record[self.output_field] = summary
            output_record["summary_model"] = self.model
            result.append(output_record)

        self._update_stats(len(data), len(result))
        logger.debug(f"Summarize: generated summaries for {len(result)} records")
        return result

    def _extractive_summary(self, text: str) -> str:
        """Create an extractive summary by selecting the first N sentences.

        Args:
            text: Input text.

        Returns:
            A summary string containing the first N sentences.
        """
        # Simple sentence splitting
        sentences: list[str] = []
        current: list[str] = []

        for char in text:
            current.append(char)
            if char in (".", "!", "?"):
                sentence = "".join(current).strip()
                if sentence:
                    sentences.append(sentence)
                current = []

        # Handle remaining text without sentence-ending punctuation
        remaining = "".join(current).strip()
        if remaining:
            sentences.append(remaining)

        if not sentences:
            return text[:200] if len(text) > 200 else text

        selected = sentences[: self.max_sentences]
        return " ".join(selected)


class ClassifyTransform(BaseTransform):
    """Classify text content into categories.

    This is a placeholder implementation that uses keyword-based
    classification. In production, this would call an LLM API.

    Configuration:
        - field (str): Field containing text to classify (default: 'content').
        - output_field (str): Field to store classification (default: 'category').
        - categories (dict): Mapping of category names to lists of keywords.
        - default_category (str): Default category if no keywords match (default: 'unknown').
        - model (str): Model name (for API-based implementations).
        - api_key (str): API key for the classification service.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the classify transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.field = config.get("field", "content")
        self.output_field = config.get("output_field", "category")
        self.categories = config.get("categories", {})
        self.default_category = config.get("default_category", "unknown")
        self.model = config.get("model", "gpt-placeholder")
        self.api_key = config.get("api_key", os.environ.get("OPENAI_API_KEY", ""))

        if not self.api_key:
            logger.warning(
                "No API key configured for ClassifyTransform. "
                "Using keyword-based classification."
            )

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Classify text content.

        Args:
            data: Input records.

        Returns:
            Records with classification labels added.
        """
        result: list[dict[str, Any]] = []

        for record in data:
            text = record.get(self.field, "")
            if not isinstance(text, str):
                text = str(text)

            if self.api_key:
                category = self._keyword_classify(text)
                logger.info("API key present but using keyword classification (implement API call for production)")
            else:
                category = self._keyword_classify(text)

            output_record = dict(record)
            output_record[self.output_field] = category
            output_record["classification_model"] = self.model
            result.append(output_record)

        self._update_stats(len(data), len(result))
        logger.debug(f"Classify: classified {len(result)} records")
        return result

    def _keyword_classify(self, text: str) -> str:
        """Classify text based on keyword matching.

        Args:
            text: Input text.

        Returns:
            The matched category name, or the default category.
        """
        text_lower = text.lower()
        best_category = self.default_category
        best_score = 0

        for category, keywords in self.categories.items():
            score = 0
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    score += 1
            if score > best_score:
                best_score = score
                best_category = category

        return best_category
