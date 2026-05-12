"""Task scheduler with dependency resolution for DataFlowForge.

Uses topological sorting to determine the execution order of pipeline steps.
"""

from typing import Any, Optional

from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class TaskScheduler:
    """Schedule pipeline steps respecting dependencies.

    Uses Kahn's algorithm for topological sorting to determine the
    correct execution order of pipeline sources, transforms, and sinks.

    Attributes:
        steps: List of step definitions.
        edges: Dependency edges between steps.
    """

    def __init__(self) -> None:
        """Initialize the task scheduler."""
        self._steps: dict[str, dict[str, Any]] = {}
        self._edges: dict[str, set[str]] = {}  # step -> set of steps it depends on
        self._execution_order: list[str] = []

    def add_step(self, step_id: str, step_config: dict[str, Any]) -> None:
        """Add a step to the scheduler.

        Args:
            step_id: Unique identifier for the step.
            step_config: Step configuration dictionary.
        """
        self._steps[step_id] = step_config
        if step_id not in self._edges:
            self._edges[step_id] = set()

    def add_dependency(self, step_id: str, depends_on: str) -> None:
        """Add a dependency edge between steps.

        Args:
            step_id: The step that depends on another step.
            depends_on: The step that must run first.
        """
        if step_id not in self._edges:
            self._edges[step_id] = set()
        self._edges[step_id].add(depends_on)

    def resolve(self) -> list[str]:
        """Resolve the execution order using topological sort.

        Uses Kahn's algorithm to produce a valid topological ordering
        of pipeline steps.

        Returns:
            A list of step IDs in execution order.

        Raises:
            ValueError: If there is a circular dependency.
        """
        # Build in-degree map
        in_degree: dict[str, int] = {step: 0 for step in self._steps}
        # Build adjacency list (reverse edges: dependency -> dependents)
        adjacency: dict[str, list[str]] = {step: [] for step in self._steps}

        for step_id, dependencies in self._edges.items():
            for dep in dependencies:
                if dep in self._steps:
                    in_degree[step_id] = in_degree.get(step_id, 0) + 1
                    adjacency[dep].append(step_id)

        # Start with steps that have no dependencies
        queue: list[str] = [step for step, degree in in_degree.items() if degree == 0]
        queue.sort()  # Deterministic ordering

        order: list[str] = []

        while queue:
            current = queue.pop(0)
            order.append(current)

            for dependent in sorted(adjacency.get(current, [])):
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)

        if len(order) != len(self._steps):
            # Circular dependency detected
            remaining = set(self._steps.keys()) - set(order)
            raise ValueError(
                f"Circular dependency detected among steps: {', '.join(sorted(remaining))}"
            )

        self._execution_order = order
        logger.debug(f"Execution order: {' -> '.join(order)}")
        return order

    def get_execution_order(self) -> list[str]:
        """Get the resolved execution order.

        Returns:
            List of step IDs in execution order. Returns an empty list
            if resolve() has not been called yet.
        """
        return list(self._execution_order)

    def get_step(self, step_id: str) -> Optional[dict[str, Any]]:
        """Get a step configuration by ID.

        Args:
            step_id: The step identifier.

        Returns:
            The step configuration dictionary, or None if not found.
        """
        return self._steps.get(step_id)

    def get_dependencies(self, step_id: str) -> set[str]:
        """Get the dependencies of a step.

        Args:
            step_id: The step identifier.

        Returns:
            A set of step IDs that the given step depends on.
        """
        return set(self._edges.get(step_id, set()))

    def get_dependents(self, step_id: str) -> list[str]:
        """Get steps that depend on the given step.

        Args:
            step_id: The step identifier.

        Returns:
            A list of step IDs that depend on the given step.
        """
        dependents: list[str] = []
        for s, deps in self._edges.items():
            if step_id in deps:
                dependents.append(s)
        return sorted(dependents)

    def get_parallel_groups(self) -> list[list[str]]:
        """Group steps into levels that can run in parallel.

        Steps in the same group have no dependencies between them
        and can be executed concurrently.

        Returns:
            A list of groups, where each group is a list of step IDs.
        """
        if not self._execution_order:
            self.resolve()

        if not self._execution_order:
            return []

        # Compute the level of each step
        levels: dict[str, int] = {}

        def get_level(step_id: str) -> int:
            """Recursively compute the level of a step.

            Args:
                step_id: The step identifier.

            Returns:
                The level (depth) of the step in the dependency graph.
            """
            if step_id in levels:
                return levels[step_id]
            deps = self._edges.get(step_id, set())
            if not deps:
                levels[step_id] = 0
            else:
                levels[step_id] = max(get_level(d) for d in deps) + 1
            return levels[step_id]

        for step_id in self._steps:
            get_level(step_id)

        # Group by level
        max_level = max(levels.values()) if levels else 0
        groups: list[list[str]] = []
        for level in range(max_level + 1):
            group = sorted(step for step, lvl in levels.items() if lvl == level)
            if group:
                groups.append(group)

        return groups

    def reset(self) -> None:
        """Reset the scheduler, clearing all steps and dependencies."""
        self._steps.clear()
        self._edges.clear()
        self._execution_order.clear()
