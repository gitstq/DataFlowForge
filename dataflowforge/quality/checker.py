"""Data quality checker for DataFlowForge.

Runs quality rules against pipeline output data and reports results.
"""

from typing import Any

from dataflowforge.quality.rules import QualityRule, get_rule_class
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class QualityChecker:
    """Check data quality using configurable rules.

    Applies a set of quality rules to data records and reports
    pass/fail/warning counts and details.

    Attributes:
        rules: List of quality rules to apply.
    """

    def __init__(self) -> None:
        """Initialize the quality checker."""
        self._rules: list[QualityRule] = []

    def add_rule(self, rule_config: dict[str, Any]) -> None:
        """Add a quality rule from a configuration dictionary.

        Args:
            rule_config: Rule configuration with 'type' key and rule-specific keys.

        Raises:
            ValueError: If the rule type is not recognized.
        """
        rule_type = rule_config.get("type", "")
        rule_cls = get_rule_class(rule_type)
        rule = rule_cls(rule_config)
        self._rules.append(rule)

    def add_rules(self, rules_config: list[dict[str, Any]]) -> None:
        """Add multiple quality rules.

        Args:
            rules_config: List of rule configuration dictionaries.
        """
        for rule_config in rules_config:
            self.add_rule(rule_config)

    def check(self, data: list[dict[str, Any]]) -> dict[str, Any]:
        """Run all quality rules against the data.

        Args:
            data: List of data records to check.

        Returns:
            A dictionary with:
                - pass_count (int): Number of records that passed all rules.
                - fail_count (int): Number of records that failed at least one rule.
                - warning_count (int): Number of warnings (currently 0).
                - total_records (int): Total number of records checked.
                - total_rules (int): Total number of rules applied.
                - rule_results (list[dict]): Per-rule results.
                - record_results (list[dict]): Per-record results.
        """
        if not self._rules:
            return {
                "pass_count": len(data),
                "fail_count": 0,
                "warning_count": 0,
                "total_records": len(data),
                "total_rules": 0,
                "rule_results": [],
                "record_results": [],
            }

        pass_count = 0
        fail_count = 0
        rule_results: list[dict[str, Any]] = []
        record_results: list[dict[str, Any]] = []

        # Per-rule tracking
        rule_pass_counts: dict[str, int] = {}
        rule_fail_counts: dict[str, int] = {}
        rule_failures: dict[str, list[dict[str, Any]]] = {}

        for rule in self._rules:
            rule_pass_counts[rule.name] = 0
            rule_fail_counts[rule.name] = 0
            rule_failures[rule.name] = []

        for idx, record in enumerate(data):
            record_passed = True
            record_failures: list[dict[str, str]] = []

            for rule in self._rules:
                passed, message = rule.check(record)
                if passed:
                    rule_pass_counts[rule.name] += 1
                else:
                    rule_fail_counts[rule.name] += 1
                    rule_failures[rule.name].append({
                        "record_index": idx,
                        "record_id": record.get("id", f"record_{idx}"),
                        "message": message,
                    })
                    record_passed = False
                    record_failures.append({
                        "rule": rule.name,
                        "message": message,
                    })

            if record_passed:
                pass_count += 1
            else:
                fail_count += 1

            record_results.append({
                "record_index": idx,
                "record_id": record.get("id", f"record_{idx}"),
                "passed": record_passed,
                "failures": record_failures,
            })

        # Build per-rule results
        for rule in self._rules:
            rule_results.append({
                "rule": rule.name,
                "description": rule.description,
                "pass_count": rule_pass_counts[rule.name],
                "fail_count": rule_fail_counts[rule.name],
                "failures": rule_failures[rule.name][:10],  # Limit to first 10 failures
            })

        result = {
            "pass_count": pass_count,
            "fail_count": fail_count,
            "warning_count": 0,
            "total_records": len(data),
            "total_rules": len(self._rules),
            "rule_results": rule_results,
            "record_results": record_results[:100],  # Limit to first 100 records
        }

        logger.info(
            f"Quality check: {pass_count}/{len(data)} records passed "
            f"({len(self._rules)} rules)"
        )
        return result

    def clear(self) -> None:
        """Remove all configured rules."""
        self._rules.clear()

    @property
    def rules(self) -> list[QualityRule]:
        """Get the list of configured rules.

        Returns:
            A copy of the rules list.
        """
        return list(self._rules)

    @property
    def rule_count(self) -> int:
        """Get the number of configured rules.

        Returns:
            The number of rules.
        """
        return len(self._rules)
