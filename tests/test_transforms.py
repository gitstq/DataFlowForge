"""Tests for transforms."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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


class TestTextCleanTransform(unittest.TestCase):
    """Tests for the TextCleanTransform class."""

    def test_strip_whitespace(self) -> None:
        """Test stripping whitespace."""
        transform = TextCleanTransform({"strip_whitespace": True, "remove_empty": False})
        data = [{"content": "  hello world  "}]
        result = transform.transform(data)
        self.assertEqual(result[0]["content"], "hello world")

    def test_remove_empty(self) -> None:
        """Test removing empty records."""
        transform = TextCleanTransform({"remove_empty": True})
        data = [
            {"content": "hello"},
            {"content": ""},
            {"content": "   "},
            {"content": "world"},
        ]
        result = transform.transform(data)
        self.assertEqual(len(result), 2)

    def test_normalize_unicode(self) -> None:
        """Test Unicode normalization."""
        transform = TextCleanTransform({"normalize_unicode": True, "remove_empty": False})
        data = [{"content": "caf\u00e9"}]  # e with accent
        result = transform.transform(data)
        # Should be normalized
        self.assertIsNotNone(result[0]["content"])

    def test_lowercase(self) -> None:
        """Test converting to lowercase."""
        transform = TextCleanTransform({"lowercase": True, "remove_empty": False})
        data = [{"content": "Hello World"}]
        result = transform.transform(data)
        self.assertEqual(result[0]["content"], "hello world")

    def test_custom_field(self) -> None:
        """Test cleaning a custom field."""
        transform = TextCleanTransform({"field": "text", "strip_whitespace": True, "remove_empty": False})
        data = [{"text": "  hello  "}]
        result = transform.transform(data)
        self.assertEqual(result[0]["text"], "hello")

    def test_stats(self) -> None:
        """Test that stats are updated."""
        transform = TextCleanTransform({"remove_empty": True})
        data = [{"content": "hello"}, {"content": ""}]
        result = transform.transform(data)
        stats = transform.get_stats()
        self.assertEqual(stats["input_count"], 2)
        self.assertEqual(stats["output_count"], 1)


class TestTextChunkTransform(unittest.TestCase):
    """Tests for the TextChunkTransform class."""

    def test_basic_chunking(self) -> None:
        """Test basic text chunking."""
        transform = TextChunkTransform({"chunk_size": 20, "overlap": 5})
        data = [{"content": "A" * 100, "id": "test1"}]
        result = transform.transform(data)

        self.assertGreater(len(result), 1)
        for chunk in result:
            self.assertLessEqual(len(chunk["content"]), 25)  # Allow some flexibility

    def test_short_text_no_chunk(self) -> None:
        """Test that short text is not chunked."""
        transform = TextChunkTransform({"chunk_size": 500, "overlap": 50})
        data = [{"content": "Short text", "id": "test1"}]
        result = transform.transform(data)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["content"], "Short text")

    def test_chunk_metadata(self) -> None:
        """Test that chunk metadata is included."""
        transform = TextChunkTransform({"chunk_size": 20, "overlap": 5, "include_metadata": True})
        data = [{"content": "A" * 100, "id": "test1"}]
        result = transform.transform(data)

        for i, chunk in enumerate(result):
            self.assertIn("chunk_index", chunk)
            self.assertEqual(chunk["chunk_index"], i)
            self.assertIn("chunk_total", chunk)
            self.assertIn("source_id", chunk)

    def test_empty_content(self) -> None:
        """Test that empty content is skipped."""
        transform = TextChunkTransform({"chunk_size": 100})
        data = [{"content": "", "id": "test1"}]
        result = transform.transform(data)
        self.assertEqual(len(result), 0)


class TestTextExtractTransform(unittest.TestCase):
    """Tests for the TextExtractTransform class."""

    def test_regex_extraction(self) -> None:
        """Test regex pattern extraction."""
        transform = TextExtractTransform({
            "patterns": {
                "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            },
        })
        data = [{"content": "Contact us at hello@example.com for more info."}]
        result = transform.transform(data)

        self.assertIn("extracted", result[0])
        self.assertEqual(result[0]["extracted"]["email"], "hello@example.com")

    def test_keyword_extraction(self) -> None:
        """Test keyword extraction."""
        transform = TextExtractTransform({
            "keywords": ["python", "data", "AI"],
        })
        data = [{"content": "Python is great for data science and AI applications."}]
        result = transform.transform(data)

        self.assertIn("extracted", result[0])
        keywords = result[0]["extracted"]["keywords"]
        self.assertIn("python", keywords)
        self.assertIn("data", keywords)
        self.assertIn("AI", keywords)


class TestFilterTransform(unittest.TestCase):
    """Tests for the FilterTransform class."""

    def test_equality_filter(self) -> None:
        """Test equality filter."""
        transform = FilterTransform({
            "conditions": [{"field": "status", "op": "eq", "value": "active"}],
        })
        data = [
            {"status": "active", "name": "A"},
            {"status": "inactive", "name": "B"},
            {"status": "active", "name": "C"},
        ]
        result = transform.transform(data)
        self.assertEqual(len(result), 2)

    def test_comparison_filter(self) -> None:
        """Test comparison filters."""
        transform = FilterTransform({
            "conditions": [{"field": "age", "op": "gte", "value": 30}],
        })
        data = [
            {"age": 25, "name": "A"},
            {"age": 30, "name": "B"},
            {"age": 35, "name": "C"},
        ]
        result = transform.transform(data)
        self.assertEqual(len(result), 2)

    def test_contains_filter(self) -> None:
        """Test contains filter."""
        transform = FilterTransform({
            "conditions": [{"field": "text", "op": "contains", "value": "hello"}],
        })
        data = [
            {"text": "hello world"},
            {"text": "goodbye"},
            {"text": "say hello"},
        ]
        result = transform.transform(data)
        self.assertEqual(len(result), 2)

    def test_or_logic(self) -> None:
        """Test OR logic for multiple conditions."""
        transform = FilterTransform({
            "conditions": [
                {"field": "status", "op": "eq", "value": "active"},
                {"field": "status", "op": "eq", "value": "pending"},
            ],
            "logic": "or",
        })
        data = [
            {"status": "active"},
            {"status": "inactive"},
            {"status": "pending"},
        ]
        result = transform.transform(data)
        self.assertEqual(len(result), 2)

    def test_no_conditions(self) -> None:
        """Test that no conditions passes all records."""
        transform = FilterTransform({})
        data = [{"a": 1}, {"a": 2}]
        result = transform.transform(data)
        self.assertEqual(len(result), 2)


class TestMapTransform(unittest.TestCase):
    """Tests for the MapTransform class."""

    def test_rename_fields(self) -> None:
        """Test field renaming."""
        transform = MapTransform({"mappings": {"full_name": "name", "contact": "email"}})
        data = [{"full_name": "Alice", "contact": "alice@example.com", "age": 30}]
        result = transform.transform(data)

        self.assertIn("name", result[0])
        self.assertEqual(result[0]["name"], "Alice")
        self.assertNotIn("full_name", result[0])

    def test_remove_fields(self) -> None:
        """Test field removal."""
        transform = MapTransform({"remove_fields": ["password", "secret"]})
        data = [{"name": "Alice", "password": "123", "secret": "hidden"}]
        result = transform.transform(data)

        self.assertNotIn("password", result[0])
        self.assertNotIn("secret", result[0])
        self.assertIn("name", result[0])

    def test_keep_fields(self) -> None:
        """Test keeping only specified fields."""
        transform = MapTransform({"keep_fields": ["name", "email"]})
        data = [{"name": "Alice", "email": "a@b.com", "password": "123", "age": 30}]
        result = transform.transform(data)

        self.assertEqual(set(result[0].keys()), {"name", "email"})


class TestDeduplicateTransform(unittest.TestCase):
    """Tests for the DeduplicateTransform class."""

    def test_deduplicate_by_field(self) -> None:
        """Test deduplication by a specific field."""
        transform = DeduplicateTransform({"fields": ["name"]})
        data = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25},
            {"name": "Alice", "age": 35},
        ]
        result = transform.transform(data)

        self.assertEqual(len(result), 2)
        names = [r["name"] for r in result]
        self.assertEqual(names.count("Alice"), 1)

    def test_keep_last(self) -> None:
        """Test keeping the last duplicate."""
        transform = DeduplicateTransform({"fields": ["name"], "keep": "last"})
        data = [
            {"name": "Alice", "age": 30},
            {"name": "Alice", "age": 35},
        ]
        result = transform.transform(data)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["age"], 35)


class TestAggregateTransform(unittest.TestCase):
    """Tests for the AggregateTransform class."""

    def test_group_by(self) -> None:
        """Test grouping by a field."""
        transform = AggregateTransform({
            "group_by": "department",
            "aggregations": {
                "count": ("id", "count"),
            },
        })
        data = [
            {"department": "Engineering", "id": 1},
            {"department": "Marketing", "id": 2},
            {"department": "Engineering", "id": 3},
        ]
        result = transform.transform(data)

        self.assertEqual(len(result), 2)
        for record in result:
            if record["department"] == "Engineering":
                self.assertEqual(record["count"], 2)
            elif record["department"] == "Marketing":
                self.assertEqual(record["count"], 1)

    def test_aggregate_all(self) -> None:
        """Test aggregating all records without grouping."""
        transform = AggregateTransform({
            "aggregations": {
                "total": ("value", "sum"),
                "avg_val": ("value", "avg"),
            },
        })
        data = [{"value": 10}, {"value": 20}, {"value": 30}]
        result = transform.transform(data)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["total"], 60)


class TestEmbedTransform(unittest.TestCase):
    """Tests for the EmbedTransform class."""

    def test_generate_embeddings(self) -> None:
        """Test that embeddings are generated."""
        transform = EmbedTransform({"dimensions": 64})
        data = [{"content": "Hello world"}, {"content": "Test document"}]
        result = transform.transform(data)

        self.assertEqual(len(result), 2)
        self.assertIn("embedding", result[0])
        self.assertEqual(len(result[0]["embedding"]), 64)

    def test_deterministic_embeddings(self) -> None:
        """Test that embeddings are deterministic for the same input."""
        transform = EmbedTransform({"dimensions": 32})
        data = [{"content": "Test text"}]
        result1 = transform.transform(data)
        result2 = transform.transform(data)

        self.assertEqual(result1[0]["embedding"], result2[0]["embedding"])


class TestSummarizeTransform(unittest.TestCase):
    """Tests for the SummarizeTransform class."""

    def test_extractive_summary(self) -> None:
        """Test extractive summarization."""
        transform = SummarizeTransform({"max_sentences": 2})
        data = [{"content": "First sentence. Second sentence. Third sentence. Fourth sentence."}]
        result = transform.transform(data)

        self.assertEqual(len(result), 1)
        self.assertIn("summary", result[0])
        # Should have at most 2 sentences
        summary = result[0]["summary"]
        self.assertLessEqual(summary.count("."), 2)


class TestClassifyTransform(unittest.TestCase):
    """Tests for the ClassifyTransform class."""

    def test_keyword_classification(self) -> None:
        """Test keyword-based classification."""
        transform = ClassifyTransform({
            "categories": {
                "tech": ["python", "javascript", "code", "programming"],
                "sports": ["football", "basketball", "game", "score"],
            },
        })
        data = [
            {"content": "I love programming in python"},
            {"content": "The football game score was amazing"},
        ]
        result = transform.transform(data)

        self.assertEqual(result[0]["category"], "tech")
        self.assertEqual(result[1]["category"], "sports")

    def test_default_category(self) -> None:
        """Test default category for unmatched text."""
        transform = ClassifyTransform({
            "categories": {"tech": ["python"]},
            "default_category": "general",
        })
        data = [{"content": "Random text about cooking"}]
        result = transform.transform(data)

        self.assertEqual(result[0]["category"], "general")


if __name__ == "__main__":
    unittest.main()
