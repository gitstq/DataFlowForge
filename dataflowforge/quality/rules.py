"""Built-in quality rules for DataFlowForge.

Each rule implements a specific data quality check that can be applied
to pipeline output records.
"""

import re
from abc import ABC, abstractmethod
from typing import Any


class QualityRule(ABC):
    """Abstract base class for quality rules."""

    @abstractmethod
    def check(self, record: dict[str, Any]) -> tuple[bool, str]:
        """Check a single record against this rule.

        Args:
            record: A data record dictionary.

        Returns:
            A tuple of (passed: bool, message: str).
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Get the name of this rule."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Get a description of this rule."""
        ...


class NotEmptyRule(QualityRule):
    """Check that a field is not empty.

    Configuration:
        - field (str): Field name to check.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the rule.

        Args:
            config: Rule configuration with 'field' key.
        """
        self.field = config.get("field", "content")

    def check(self, record: dict[str, Any]) -> tuple[bool, str]:
        """Check that the field value is not empty.

        Args:
            record: A data record.

        Returns:
            (True, '') if the field is not empty, (False, message) otherwise.
        """
        value = record.get(self.field)
        if value is None:
            return False, f"Field '{self.field}' is None"
        if isinstance(value, str) and not value.strip():
            return False, f"Field '{self.field}' is empty or whitespace"
        if isinstance(value, (list, dict)) and len(value) == 0:
            return False, f"Field '{self.field}' is an empty collection"
        return True, ""

    @property
    def name(self) -> str:
        """Return the rule name."""
        return "not_empty"

    @property
    def description(self) -> str:
        """Return the rule description."""
        return f"Field '{self.field}' must not be empty"


class MinLengthRule(QualityRule):
    """Check that a field meets a minimum length.

    Configuration:
        - field (str): Field name to check.
        - value (int): Minimum length.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the rule.

        Args:
            config: Rule configuration with 'field' and 'value' keys.
        """
        self.field = config.get("field", "content")
        self.min_length = int(config.get("value", 1))

    def check(self, record: dict[str, Any]) -> tuple[bool, str]:
        """Check that the field meets the minimum length.

        Args:
            record: A data record.

        Returns:
            (True, '') if the field meets the minimum length, (False, message) otherwise.
        """
        value = record.get(self.field)
        if value is None:
            return False, f"Field '{self.field}' is None (min_length={self.min_length})"
        length = len(str(value))
        if length < self.min_length:
            return False, f"Field '{self.field}' length {length} < minimum {self.min_length}"
        return True, ""

    @property
    def name(self) -> str:
        """Return the rule name."""
        return "min_length"

    @property
    def description(self) -> str:
        """Return the rule description."""
        return f"Field '{self.field}' must have at least {self.min_length} characters"


class MaxLengthRule(QualityRule):
    """Check that a field does not exceed a maximum length.

    Configuration:
        - field (str): Field name to check.
        - value (int): Maximum length.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the rule.

        Args:
            config: Rule configuration with 'field' and 'value' keys.
        """
        self.field = config.get("field", "content")
        self.max_length = int(config.get("value", 10000))

    def check(self, record: dict[str, Any]) -> tuple[bool, str]:
        """Check that the field does not exceed the maximum length.

        Args:
            record: A data record.

        Returns:
            (True, '') if the field is within the limit, (False, message) otherwise.
        """
        value = record.get(self.field)
        if value is None:
            return True, ""
        length = len(str(value))
        if length > self.max_length:
            return False, f"Field '{self.field}' length {length} > maximum {self.max_length}"
        return True, ""

    @property
    def name(self) -> str:
        """Return the rule name."""
        return "max_length"

    @property
    def description(self) -> str:
        """Return the rule description."""
        return f"Field '{self.field}' must not exceed {self.max_length} characters"


class RegexMatchRule(QualityRule):
    """Check that a field matches a regular expression pattern.

    Configuration:
        - field (str): Field name to check.
        - pattern (str): Regular expression pattern.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the rule.

        Args:
            config: Rule configuration with 'field' and 'pattern' keys.
        """
        self.field = config.get("field", "content")
        self.pattern = config.get("pattern", "")
        self._compiled = re.compile(self.pattern) if self.pattern else None

    def check(self, record: dict[str, Any]) -> tuple[bool, str]:
        """Check that the field matches the regex pattern.

        Args:
            record: A data record.

        Returns:
            (True, '') if the field matches, (False, message) otherwise.
        """
        if self._compiled is None:
            return True, "No pattern configured"
        value = record.get(self.field)
        if value is None:
            return False, f"Field '{self.field}' is None"
        if not self._compiled.search(str(value)):
            return False, f"Field '{self.field}' does not match pattern '{self.pattern}'"
        return True, ""

    @property
    def name(self) -> str:
        """Return the rule name."""
        return "regex_match"

    @property
    def description(self) -> str:
        """Return the rule description."""
        return f"Field '{self.field}' must match pattern '{self.pattern}'"


class UniqueRule(QualityRule):
    """Check that field values are unique across all records.

    Configuration:
        - field (str): Field name to check for uniqueness.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the rule.

        Args:
            config: Rule configuration with 'field' key.
        """
        self.field = config.get("field", "content")
        self._seen_values: dict[str, int] = {}

    def check(self, record: dict[str, Any]) -> tuple[bool, str]:
        """Check that the field value is unique.

        Args:
            record: A data record.

        Returns:
            (True, '') if the value is unique, (False, message) otherwise.
        """
        value = record.get(self.field)
        value_str = str(value) if value is not None else ""
        if value_str in self._seen_values:
            self._seen_values[value_str] += 1
            return False, f"Duplicate value in field '{self.field}': '{value_str[:50]}'"
        self._seen_values[value_str] = 1
        return True, ""

    @property
    def name(self) -> str:
        """Return the rule name."""
        return "unique"

    @property
    def description(self) -> str:
        """Return the rule description."""
        return f"Field '{self.field}' values must be unique"


class RangeCheckRule(QualityRule):
    """Check that a numeric field falls within a specified range.

    Configuration:
        - field (str): Field name to check.
        - min (float, optional): Minimum allowed value.
        - max (float, optional): Maximum allowed value.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the rule.

        Args:
            config: Rule configuration with 'field', and optionally 'min'/'max' keys.
        """
        self.field = config.get("field", "content")
        self.min_val = config.get("min")
        self.max_val = config.get("max")

    def check(self, record: dict[str, Any]) -> tuple[bool, str]:
        """Check that the field value is within the specified range.

        Args:
            record: A data record.

        Returns:
            (True, '') if the value is in range, (False, message) otherwise.
        """
        value = record.get(self.field)
        if value is None:
            return True, ""  # None is not a violation for range checks

        try:
            num_value = float(value)
        except (TypeError, ValueError):
            return False, f"Field '{self.field}' value '{value}' is not numeric"

        if self.min_val is not None and num_value < float(self.min_val):
            return False, f"Field '{self.field}' value {num_value} < minimum {self.min_val}"

        if self.max_val is not None and num_value > float(self.max_val):
            return False, f"Field '{self.field}' value {num_value} > maximum {self.max_val}"

        return True, ""

    @property
    def name(self) -> str:
        """Return the rule name."""
        return "range_check"

    @property
    def description(self) -> str:
        """Return the rule description."""
        parts = []
        if self.min_val is not None:
            parts.append(f"min={self.min_val}")
        if self.max_val is not None:
            parts.append(f"max={self.max_val}")
        range_str = ", ".join(parts)
        return f"Field '{self.field}' must be in range ({range_str})"


# Registry mapping rule type names to rule classes
RULE_REGISTRY: dict[str, type[QualityRule]] = {
    "not_empty": NotEmptyRule,
    "min_length": MinLengthRule,
    "max_length": MaxLengthRule,
    "regex_match": RegexMatchRule,
    "unique": UniqueRule,
    "range_check": RangeCheckRule,
}


def get_rule_class(rule_type: str) -> type[QualityRule]:
    """Get a quality rule class by type name.

    Args:
        rule_type: The rule type identifier.

    Returns:
        The corresponding quality rule class.

    Raises:
        ValueError: If the rule type is not recognized.
    """
    rule_cls = RULE_REGISTRY.get(rule_type)
    if rule_cls is None:
        available = ", ".join(sorted(RULE_REGISTRY.keys()))
        raise ValueError(
            f"Unknown quality rule type '{rule_type}'. Available types: {available}"
        )
    return rule_cls
