"""Data transform operations for DataFlowForge.

Provides filtering, mapping, deduplication, and aggregation transforms.
"""

import statistics
from typing import Any, Optional

from dataflowforge.transforms.base import BaseTransform
from dataflowforge.utils.helpers import generate_id
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class FilterTransform(BaseTransform):
    """Filter records based on field conditions.

    Configuration:
        - conditions (list[dict]): List of filter conditions. Each condition has:
            - field (str): Field name to check.
            - op (str): Operator (eq, ne, gt, gte, lt, lte, contains, not_contains,
                       in, not_in, exists, not_exists, starts_with, ends_with).
            - value (Any): Value to compare against.
        - logic (str): How to combine conditions - 'and' or 'or' (default: 'and').
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the filter transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.conditions = config.get("conditions", [])
        self.logic = config.get("logic", "and").lower()

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Filter records based on configured conditions.

        Args:
            data: Input records.

        Returns:
            Filtered records that match all (AND) or any (OR) conditions.
        """
        if not self.conditions:
            self._update_stats(len(data), len(data))
            return data

        result: list[dict[str, Any]] = []

        for record in data:
            matches = self._evaluate_conditions(record)
            if self.logic == "or":
                if any(matches):
                    result.append(record)
            else:
                if all(matches):
                    result.append(record)

        self._update_stats(len(data), len(result))
        logger.debug(f"Filter: {len(data)} -> {len(result)} records")
        return result

    def _evaluate_conditions(self, record: dict[str, Any]) -> list[bool]:
        """Evaluate all conditions against a record.

        Args:
            record: A data record.

        Returns:
            A list of booleans indicating whether each condition is met.
        """
        results: list[bool] = []

        for condition in self.conditions:
            field = condition.get("field", "")
            op = condition.get("op", "eq")
            value = condition.get("value")
            field_value = record.get(field)

            results.append(self._evaluate_one(field_value, op, value))

        return results

    def _evaluate_one(self, field_value: Any, op: str, value: Any) -> bool:
        """Evaluate a single condition.

        Args:
            field_value: The value of the field in the record.
            op: The comparison operator.
            value: The value to compare against.

        Returns:
            True if the condition is met.
        """
        try:
            if op == "eq":
                return field_value == value
            elif op == "ne":
                return field_value != value
            elif op == "gt":
                return self._to_number(field_value) > self._to_number(value)
            elif op == "gte":
                return self._to_number(field_value) >= self._to_number(value)
            elif op == "lt":
                return self._to_number(field_value) < self._to_number(value)
            elif op == "lte":
                return self._to_number(field_value) <= self._to_number(value)
            elif op == "contains":
                return str(value) in str(field_value)
            elif op == "not_contains":
                return str(value) not in str(field_value)
            elif op == "in":
                return field_value in value if isinstance(value, (list, tuple)) else False
            elif op == "not_in":
                return field_value not in value if isinstance(value, (list, tuple)) else True
            elif op == "exists":
                return field_value is not None
            elif op == "not_exists":
                return field_value is None
            elif op == "starts_with":
                return str(field_value).startswith(str(value))
            elif op == "ends_with":
                return str(field_value).endswith(str(value))
            elif op == "regex":
                import re
                return bool(re.search(str(value), str(field_value)))
            else:
                logger.warning(f"Unknown filter operator: {op}")
                return True
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _to_number(value: Any) -> float:
        """Convert a value to a number.

        Args:
            value: Value to convert.

        Returns:
            Numeric representation of the value.
        """
        if isinstance(value, (int, float)):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0


class MapTransform(BaseTransform):
    """Transform, rename, or compute fields in records.

    Configuration:
        - mappings (dict): Mapping of old_field: new_field for renaming.
        - computed (dict): Mapping of field_name: expression for computed fields.
          Expressions can reference other fields using {field_name} syntax.
        - remove_fields (list[str]): Fields to remove from records.
        - keep_fields (list[str]): If specified, only these fields are kept.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the map transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.mappings = config.get("mappings", {})
        self.computed = config.get("computed", {})
        self.remove_fields = config.get("remove_fields", [])
        self.keep_fields = config.get("keep_fields", [])

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Transform records by renaming, computing, and removing fields.

        Args:
            data: Input records.

        Returns:
            Transformed records.
        """
        result: list[dict[str, Any]] = []

        for record in data:
            output = dict(record)

            # Rename fields (key=old_name, value=new_name)
            for old_name, new_name in self.mappings.items():
                if old_name in output:
                    output[new_name] = output.pop(old_name)

            # Compute new fields
            for field_name, expression in self.computed.items():
                try:
                    # Replace field references in expression
                    computed_value = expression
                    for key, val in output.items():
                        if isinstance(val, (str, int, float)):
                            computed_value = computed_value.replace(
                                f"{{{key}}}", str(val)
                            )
                    # Try to evaluate as a Python expression
                    try:
                        output[field_name] = eval(computed_value)  # noqa: S307
                    except Exception:
                        output[field_name] = computed_value
                except Exception as e:
                    logger.warning(f"Failed to compute field '{field_name}': {e}")

            # Remove specified fields
            for field in self.remove_fields:
                output.pop(field, None)

            # Keep only specified fields
            if self.keep_fields:
                output = {k: v for k, v in output.items() if k in self.keep_fields}

            result.append(output)

        self._update_stats(len(data), len(result))
        logger.debug(f"Map: processed {len(result)} records")
        return result


class DeduplicateTransform(BaseTransform):
    """Remove duplicate records based on specified fields.

    Configuration:
        - fields (list[str]): Fields to check for uniqueness (default: ['content']).
          If empty, all fields are used.
        - keep (str): Which duplicate to keep - 'first' or 'last' (default: 'first').
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the deduplicate transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.fields = config.get("fields", ["content"])
        self.keep = config.get("keep", "first")

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Remove duplicate records.

        Args:
            data: Input records.

        Returns:
            Deduplicated records.
        """
        seen: dict[str, dict[str, Any]] = {}

        for record in data:
            # Build a key from the specified fields
            if self.fields:
                key_parts = [str(record.get(f, "")) for f in self.fields]
            else:
                key_parts = [str(v) for v in record.values()]
            key = "|".join(key_parts)

            if key not in seen:
                seen[key] = record
            elif self.keep == "last":
                seen[key] = record

        result = list(seen.values())
        self._update_stats(len(data), len(result))
        logger.debug(f"Deduplicate: {len(data)} -> {len(result)} records")
        return result


class AggregateTransform(BaseTransform):
    """Aggregate records by grouping them and computing statistics.

    Configuration:
        - group_by (str): Field to group by.
        - aggregations (dict): Mapping of output_field: (source_field, operation).
          Operations: count, sum, avg, min, max, first, last, join.
        - output_all (bool): Whether to include all original fields (default: False).
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the aggregate transform.

        Args:
            config: Transform configuration dictionary.
        """
        super().__init__(config)
        self.group_by = config.get("group_by", "")
        self.aggregations = config.get("aggregations", {})
        self.output_all = config.get("output_all", False)

    def transform(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Aggregate records by the specified group field.

        Args:
            data: Input records.

        Returns:
            Aggregated records, one per group.
        """
        if not self.group_by:
            # No grouping - aggregate all records into one
            result = [self._aggregate_group(data, "all")]
            self._update_stats(len(data), len(result))
            return result

        # Group records
        groups: dict[str, list[dict[str, Any]]] = {}
        for record in data:
            key = str(record.get(self.group_by, ""))
            if key not in groups:
                groups[key] = []
            groups[key].append(record)

        # Aggregate each group
        result: list[dict[str, Any]] = []
        for key, group_records in groups.items():
            aggregated = self._aggregate_group(group_records, key)
            aggregated[self.group_by] = key
            result.append(aggregated)

        self._update_stats(len(data), len(result))
        logger.debug(f"Aggregate: {len(data)} -> {len(result)} groups")
        return result

    def _aggregate_group(
        self, records: list[dict[str, Any]], group_key: str
    ) -> dict[str, Any]:
        """Compute aggregations for a single group.

        Args:
            records: Records in the group.
            group_key: The group key value.

        Returns:
            An aggregated record.
        """
        result: dict[str, Any] = {"id": generate_id("agg"), "_group": group_key}

        if self.output_all and records:
            result.update(records[0])

        result["_count"] = len(records)

        for output_field, agg_config in self.aggregations.items():
            if isinstance(agg_config, str):
                source_field = agg_config
                operation = "count"
            elif isinstance(agg_config, (list, tuple)) and len(agg_config) >= 2:
                source_field = agg_config[0]
                operation = agg_config[1]
            else:
                continue

            values = [r.get(source_field) for r in records if r.get(source_field) is not None]

            if operation == "count":
                result[output_field] = len(values)
            elif operation == "sum":
                numeric = [self._to_number(v) for v in values]
                result[output_field] = sum(numeric)
            elif operation == "avg":
                numeric = [self._to_number(v) for v in values]
                result[output_field] = statistics.mean(numeric) if numeric else 0
            elif operation == "min":
                numeric = [self._to_number(v) for v in values]
                result[output_field] = min(numeric) if numeric else 0
            elif operation == "max":
                numeric = [self._to_number(v) for v in values]
                result[output_field] = max(numeric) if numeric else 0
            elif operation == "first":
                result[output_field] = values[0] if values else None
            elif operation == "last":
                result[output_field] = values[-1] if values else None
            elif operation == "join":
                result[output_field] = " ".join(str(v) for v in values)
            else:
                logger.warning(f"Unknown aggregation operation: {operation}")

        return result

    @staticmethod
    def _to_number(value: Any) -> float:
        """Convert a value to a number.

        Args:
            value: Value to convert.

        Returns:
            Numeric representation of the value.
        """
        if isinstance(value, (int, float)):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0
