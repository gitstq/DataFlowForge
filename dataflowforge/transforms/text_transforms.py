"""Text transform operations for DataFlowForge.

Provides text cleaning, chunking, and extraction transforms.
"""

import re
import unicodedata
from typing import Any, Optional

from dataflowforge.transforms.base import BaseTransform
from dataflowforge.utils.helpers import generate_id
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class TextCleanTransform(BaseTransform):
    """Clean and normalize text content in records.

    Supports stripping whitespace, removing empty content,
    normalizing Unicode, and removing special characters.

    Configuration:
        - field (str): Field name containing text to clean (default: 'content').
        - remove_empty (bool): Remove records with empty content (default: True).
        - strip_whitespace (bool): Strip leading/trailing whitespace (default: True).
        - normalize_unicode (bool): Normalize Unicode to NFKC (default: True).
        - remove_special_chars (bool): Remove non-printable characters (default: False).
        - lowercase (bool): Convert text to lowercase (default: False).
        - remove_extra_whitespace (bool): Collapse multiple spaces into one (default: True).
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the text clean transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.field = config.get("field", "content")
        self.remove_empty = config.get("remove_empty", True)
        self.strip_whitespace = config.get("strip_whitespace", True)
        self.normalize_unicode = config.get("normalize_unicode", True)
        self.remove_special_chars = config.get("remove_special_chars", False)
        self.lowercase = config.get("lowercase", False)
        self.remove_extra_whitespace = config.get("remove_extra_whitespace", True)

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Clean text content in each record.

        Args:
            data: Input records.

        Returns:
            Cleaned records with empty records optionally removed.
        """
        result: list[dict[str, Any]] = []

        for record in data:
            cleaned = dict(record)
            text = cleaned.get(self.field, "")

            if not isinstance(text, str):
                text = str(text)

            # Normalize Unicode
            if self.normalize_unicode:
                text = unicodedata.normalize("NFKC", text)

            # Strip whitespace
            if self.strip_whitespace:
                text = text.strip()

            # Remove extra whitespace
            if self.remove_extra_whitespace:
                text = re.sub(r"[ \t]+", " ", text)
                text = re.sub(r"\n{3,}", "\n\n", text)

            # Remove special characters (keep printable + newlines)
            if self.remove_special_chars:
                text = re.sub(r"[^\P{C}\n]+", "", text, flags=re.UNICODE)

            # Lowercase
            if self.lowercase:
                text = text.lower()

            cleaned[self.field] = text

            # Skip empty records
            if self.remove_empty and not text:
                continue

            result.append(cleaned)

        self._update_stats(len(data), len(result))
        logger.debug(f"TextClean: {len(data)} -> {len(result)} records")
        return result


class TextChunkTransform(BaseTransform):
    """Split text content into overlapping chunks.

    Useful for preparing text for embedding or RAG indexing.

    Configuration:
        - field (str): Field name containing text to chunk (default: 'content').
        - chunk_size (int): Maximum characters per chunk (default: 500).
        - overlap (int): Number of overlapping characters between chunks (default: 50).
        - separator (str): Preferred separator for splitting (default: '\\n').
        - include_metadata (bool): Include chunk index and source info (default: True).
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the text chunk transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.field = config.get("field", "content")
        self.chunk_size = config.get("chunk_size", 500)
        self.overlap = config.get("overlap", 50)
        self.separator = config.get("separator", "\n")
        self.include_metadata = config.get("include_metadata", True)

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Split text records into chunks.

        Args:
            data: Input records.

        Returns:
            A list of chunked records.
        """
        result: list[dict[str, Any]] = []

        for record in data:
            text = record.get(self.field, "")
            if not isinstance(text, str) or not text.strip():
                continue

            chunks = self._chunk_text(text)
            for idx, chunk_text in enumerate(chunks):
                chunk_record = dict(record)
                chunk_record[self.field] = chunk_text
                chunk_record["id"] = generate_id("chunk")

                if self.include_metadata:
                    chunk_record["chunk_index"] = idx
                    chunk_record["chunk_total"] = len(chunks)
                    chunk_record["chunk_size"] = len(chunk_text)
                    chunk_record["source_id"] = record.get("id", "")

                result.append(chunk_record)

        self._update_stats(len(data), len(result))
        logger.debug(f"TextChunk: {len(data)} -> {len(result)} chunks")
        return result

    def _chunk_text(self, text: str) -> list[str]:
        """Split text into overlapping chunks.

        Tries to split at separator boundaries first. Falls back to
        character-based splitting if no separators are found.

        Args:
            text: Input text.

        Returns:
            A list of text chunks.
        """
        if len(text) <= self.chunk_size:
            return [text]

        chunks: list[str] = []
        start = 0

        while start < len(text):
            end = start + self.chunk_size

            if end >= len(text):
                chunks.append(text[start:])
                break

            # Try to find a separator near the end of the chunk
            sep_pos = text.rfind(self.separator, start, end)
            if sep_pos != -1 and sep_pos > start:
                end = sep_pos + len(self.separator)

            chunks.append(text[start:end])

            # Calculate next start with overlap
            next_start = end - self.overlap
            if next_start <= start:
                next_start = end
            start = next_start

        return chunks


class TextExtractTransform(BaseTransform):
    """Extract information from text using regex patterns and keyword matching.

    Configuration:
        - field (str): Field name containing text to process (default: 'content').
        - patterns (dict): Mapping of output field names to regex patterns.
        - keywords (list[str]): Keywords to extract and count.
        - output_field (str): Field to store extracted data (default: 'extracted').
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the text extract transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.field = config.get("field", "content")
        self.patterns = config.get("patterns", {})
        self.keywords = config.get("keywords", [])
        self.output_field = config.get("output_field", "extracted")

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Extract information from text records.

        Args:
            data: Input records.

        Returns:
            Records with extracted information added.
        """
        result: list[dict[str, Any]] = []

        for record in data:
            text = record.get(self.field, "")
            if not isinstance(text, str):
                text = str(text)

            extracted: dict[str, Any] = {}

            # Apply regex patterns
            for name, pattern in self.patterns.items():
                try:
                    match = re.search(pattern, text)
                    if match:
                        extracted[name] = match.group(0)
                        if match.groups():
                            extracted[f"{name}_groups"] = list(match.groups())
                except re.error as e:
                    logger.warning(f"Invalid regex pattern '{name}': {e}")

            # Keyword extraction
            if self.keywords:
                keyword_counts: dict[str, int] = {}
                text_lower = text.lower()
                for keyword in self.keywords:
                    keyword_lower = keyword.lower()
                    count = text_lower.count(keyword_lower)
                    if count > 0:
                        keyword_counts[keyword] = count
                if keyword_counts:
                    extracted["keywords"] = keyword_counts

            output_record = dict(record)
            output_record[self.output_field] = extracted
            result.append(output_record)

        self._update_stats(len(data), len(result))
        logger.debug(f"TextExtract: processed {len(result)} records")
        return result
