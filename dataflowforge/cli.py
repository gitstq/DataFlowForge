"""CLI entry point for DataFlowForge.

Provides command-line interface for running pipelines, managing templates,
validating configurations, and monitoring pipeline execution.
"""

import argparse
import os
import sys
import time
from typing import Optional

from dataflowforge.utils.logger import setup_logger


def cmd_run(args: argparse.Namespace) -> int:
    """Execute the 'run' command.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    from dataflowforge.engine.pipeline import PipelineEngine

    pipeline_path = args.pipeline
    if not os.path.exists(pipeline_path):
        print(f"Error: Pipeline file not found: {pipeline_path}")
        return 1

    try:
        from rich.console import Console
        from rich.panel import Panel
        from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
        from rich.table import Table

        console = Console()
        console.print(Panel(
            f"[bold blue]DataFlowForge[/bold blue] - Running pipeline: {pipeline_path}",
            title="Pipeline Execution",
        ))

        engine = PipelineEngine(
            config_path=pipeline_path,
            state_dir=args.state_dir,
            force=args.force,
            strict=args.strict,
        )

        # Validate first
        errors = engine.validate()
        if errors:
            console.print("[bold red]Validation errors:[/bold red]")
            for error in errors:
                console.print(f"  - {error}")
            return 1

        # Run the pipeline
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Running pipeline...", total=None)
            result = engine.run()
            progress.update(task, completed=True)

        # Display results
        from dataflowforge.utils.helpers import format_duration

        status_color = {
            "success": "green",
            "error": "red",
            "quality_failure": "yellow",
        }.get(result.status, "white")

        console.print()
        console.print(f"[bold {status_color}]Status: {result.status.upper()}[/bold {status_color}]")

        summary_table = Table(title="Pipeline Results")
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="white")
        summary_table.add_row("Pipeline", result.pipeline_name)
        summary_table.add_row("Records Output", str(result.records_output))
        summary_table.add_row("Steps", f"{result.steps_completed}/{result.steps_total}")
        summary_table.add_row("Duration", format_duration(result.duration))
        console.print(summary_table)

        # Step results
        if result.step_results:
            step_table = Table(title="Step Results")
            step_table.add_column("Step", style="cyan")
            step_table.add_column("Type", style="white")
            step_table.add_column("Status", style="white")
            step_table.add_column("Records", style="white")

            for step in result.step_results:
                step_status_color = "green" if step["status"] == "success" else "red"
                step_table.add_row(
                    step["step_id"],
                    step["step_type"],
                    f"[{step_status_color}]{step['status']}[/{step_status_color}]",
                    str(step.get("output_count", 0)),
                )
            console.print(step_table)

        # Quality results
        if result.quality_results and result.quality_results.get("total_rules", 0) > 0:
            qr = result.quality_results
            quality_table = Table(title="Quality Check Results")
            quality_table.add_column("Rule", style="cyan")
            quality_table.add_column("Passed", style="green")
            quality_table.add_column("Failed", style="red")

            for rule in qr.get("rule_results", []):
                quality_table.add_row(
                    rule["description"],
                    str(rule["pass_count"]),
                    str(rule["fail_count"]),
                )
            console.print(quality_table)

        if result.error:
            console.print(f"\n[bold red]Error: {result.error}[/bold red]")

        engine.close()

        return 0 if result.status == "success" else 1

    except ImportError:
        # Fallback without Rich
        print(f"DataFlowForge - Running pipeline: {pipeline_path}")
        engine = PipelineEngine(
            config_path=pipeline_path,
            state_dir=args.state_dir,
            force=args.force,
            strict=args.strict,
        )
        result = engine.run()
        engine.close()

        print(f"\nStatus: {result.status}")
        print(f"Records Output: {result.records_output}")
        print(f"Steps: {result.steps_completed}/{result.steps_total}")
        print(f"Duration: {result.duration:.2f}s")

        if result.error:
            print(f"Error: {result.error}")

        return 0 if result.status == "success" else 1


def cmd_init(args: argparse.Namespace) -> int:
    """Execute the 'init' command.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    from dataflowforge.templates.builtin import BuiltinTemplates
    from dataflowforge.utils.helpers import save_yaml

    template_name = args.template
    output_name = args.name

    try:
        pipeline_def = BuiltinTemplates.get_template(template_name)
    except ValueError as e:
        print(f"Error: {e}")
        return 1

    # Customize the pipeline name
    pipeline_def["name"] = output_name

    output_path = f"{output_name}.yaml"
    save_yaml(pipeline_def, output_path)
    print(f"Created pipeline: {output_path}")
    print(f"Template: {template_name}")
    print(f"\nEdit the pipeline configuration and run with:")
    print(f"  dataflowforge run {output_path}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """Execute the 'list' command.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    from dataflowforge.templates.builtin import BuiltinTemplates

    try:
        from rich.console import Console
        from rich.table import Table

        console = Console()
        templates = BuiltinTemplates.list_templates()

        table = Table(title="Available Pipeline Templates")
        table.add_column("Name", style="cyan")
        table.add_column("Description", style="white")

        for tmpl in templates:
            table.add_row(tmpl["name"], tmpl["description"])

        console.print(table)

    except ImportError:
        templates = BuiltinTemplates.list_templates()
        print("Available Pipeline Templates:")
        print("-" * 50)
        for tmpl in templates:
            print(f"  {tmpl['name']:<20} {tmpl['description']}")

    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    """Execute the 'validate' command.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for valid, 1 for invalid).
    """
    from dataflowforge.engine.pipeline import PipelineEngine

    pipeline_path = args.pipeline
    if not os.path.exists(pipeline_path):
        print(f"Error: Pipeline file not found: {pipeline_path}")
        return 1

    try:
        from rich.console import Console

        console = Console()
        engine = PipelineEngine(config_path=pipeline_path)
        errors = engine.validate()

        if not errors:
            console.print(f"[bold green]Pipeline '{pipeline_path}' is valid.[/bold green]")
            return 0
        else:
            console.print(f"[bold red]Pipeline '{pipeline_path}' has {len(errors)} error(s):[/bold red]")
            for error in errors:
                console.print(f"  [red]- {error}[/red]")
            return 1

    except ImportError:
        engine = PipelineEngine(config_path=pipeline_path)
        errors = engine.validate()

        if not errors:
            print(f"Pipeline '{pipeline_path}' is valid.")
            return 0
        else:
            print(f"Pipeline '{pipeline_path}' has {len(errors)} error(s):")
            for error in errors:
                print(f"  - {error}")
            return 1


def cmd_lineage(args: argparse.Namespace) -> int:
    """Execute the 'lineage' command.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    from dataflowforge.engine.lineage import LineageTracker

    state_dir = args.state_dir
    pipeline_name = args.pipeline_name or ""

    try:
        from rich.console import Console
        from rich.table import Table

        console = Console()
        tracker = LineageTracker(state_dir)

        try:
            graph = tracker.get_lineage_graph(pipeline_name)

            console.print(f"\n[bold]Data Lineage Graph[/bold]")
            console.print(f"  Nodes: {graph['node_count']}")
            console.print(f"  Edges: {graph['edge_count']}")

            if graph["edges"]:
                table = Table(title="Lineage Connections")
                table.add_column("From", style="cyan")
                table.add_column("Step", style="white")
                table.add_column("To", style="green")

                for edge in graph["edges"][:50]:
                    table.add_row(
                        edge["from"][:20],
                        edge["step"],
                        edge["to"][:20],
                    )
                console.print(table)
            else:
                console.print("[yellow]No lineage data found. Run a pipeline first.[/yellow]")

        finally:
            tracker.close()

    except ImportError:
        tracker = LineageTracker(state_dir)
        try:
            graph = tracker.get_lineage_graph(pipeline_name)
            print(f"Data Lineage Graph:")
            print(f"  Nodes: {graph['node_count']}")
            print(f"  Edges: {graph['edge_count']}")
            if graph["edges"]:
                for edge in graph["edges"][:20]:
                    print(f"  {edge['from'][:20]} -> [{edge['step']}] -> {edge['to'][:20]}")
            else:
                print("No lineage data found. Run a pipeline first.")
        finally:
            tracker.close()

    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    """Execute the 'dashboard' command.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        from dataflowforge.dashboard.app import create_app
    except ImportError as e:
        print(f"Error: Flask is required for the dashboard. Install it with: pip install flask")
        print(f"Details: {e}")
        return 1

    from dataflowforge.utils.logger import get_logger

    logger = get_logger(__name__)
    host = args.host
    port = args.port
    state_dir = args.state_dir

    app = create_app(state_dir)

    try:
        from rich.console import Console

        console = Console()
        console.print(f"\n[bold green]Starting DataFlowForge Dashboard[/bold green]")
        console.print(f"  URL: [cyan]http://{host}:{port}[/cyan]")
        console.print(f"  State: {state_dir}")
        console.print(f"\nPress Ctrl+C to stop.\n")

    except ImportError:
        print(f"\nStarting DataFlowForge Dashboard")
        print(f"  URL: http://{host}:{port}")
        print(f"  State: {state_dir}")
        print(f"\nPress Ctrl+C to stop.\n")

    try:
        app.run(host=host, port=port, debug=False)
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    except OSError as e:
        print(f"Error: Could not start dashboard: {e}")
        return 1

    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Execute the 'status' command.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    from dataflowforge.engine.incremental import IncrementalProcessor
    from dataflowforge.utils.helpers import format_duration

    state_dir = args.state_dir
    pipeline_name = args.pipeline_name or ""

    try:
        from rich.console import Console
        from rich.table import Table

        console = Console()
        incremental = IncrementalProcessor(state_dir)

        try:
            runs = incremental.get_pipeline_history(pipeline_name, limit=20)

            if not runs:
                console.print("[yellow]No pipeline runs found.[/yellow]")
                return 0

            table = Table(title="Pipeline Run History")
            table.add_column("ID", style="cyan")
            table.add_column("Pipeline", style="white")
            table.add_column("Status", style="white")
            table.add_column("Records", style="white")
            table.add_column("Changed", style="white")
            table.add_column("Skipped", style="white")
            table.add_column("Duration", style="white")

            for run in runs:
                status_color = {
                    "completed": "green",
                    "error": "red",
                    "running": "yellow",
                    "quality_failure": "magenta",
                }.get(run["status"], "white")

                duration = "-"
                if run.get("end_time") and run.get("start_time"):
                    duration = format_duration(run["end_time"] - run["start_time"])

                table.add_row(
                    str(run["id"]),
                    run["pipeline_name"],
                    f"[{status_color}]{run['status']}[/{status_color}]",
                    str(run.get("records_processed", 0)),
                    str(run.get("files_changed", 0)),
                    str(run.get("files_skipped", 0)),
                    duration,
                )

            console.print(table)

        finally:
            incremental.close()

    except ImportError:
        incremental = IncrementalProcessor(state_dir)
        try:
            runs = incremental.get_pipeline_history(pipeline_name, limit=20)
            if not runs:
                print("No pipeline runs found.")
                return 0

            print(f"{'ID':<5} {'Pipeline':<25} {'Status':<15} {'Records':<10} {'Duration':<10}")
            print("-" * 70)
            for run in runs:
                duration = "-"
                if run.get("end_time") and run.get("start_time"):
                    duration = f"{run['end_time'] - run['start_time']:.1f}s"
                print(
                    f"{run['id']:<5} {run['pipeline_name']:<25} {run['status']:<15} "
                    f"{run.get('records_processed', 0):<10} {duration:<10}"
                )
        finally:
            incremental.close()

    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the DataFlowForge CLI.

    Returns:
        A configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="dataflowforge",
        description="DataFlowForge - Lightweight AI data pipeline orchestration engine",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"DataFlowForge {__import__('dataflowforge').__version__}",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose (debug) logging",
    )
    parser.add_argument(
        "--state-dir",
        default=".dataflowforge",
        help="Directory for storing pipeline state (default: .dataflowforge)",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # run command
    run_parser = subparsers.add_parser("run", help="Run a pipeline")
    run_parser.add_argument("pipeline", help="Path to pipeline YAML file")
    run_parser.add_argument("--force", "-f", action="store_true", help="Force full reprocessing")
    run_parser.add_argument("--strict", "-s", action="store_true", help="Fail on quality violations")

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize a new pipeline from template")
    init_parser.add_argument("name", help="Name for the new pipeline")
    init_parser.add_argument(
        "--template", "-t",
        default="rag_index",
        help="Template to use (default: rag_index)",
    )

    # list command
    subparsers.add_parser("list", help="List available pipeline templates")

    # validate command
    validate_parser = subparsers.add_parser("validate", help="Validate a pipeline configuration")
    validate_parser.add_argument("pipeline", help="Path to pipeline YAML file")

    # lineage command
    lineage_parser = subparsers.add_parser("lineage", help="Show data lineage")
    lineage_parser.add_argument("--pipeline-name", "-p", default="", help="Filter by pipeline name")

    # dashboard command
    dashboard_parser = subparsers.add_parser("dashboard", help="Start the web dashboard")
    dashboard_parser.add_argument("--host", default="localhost", help="Dashboard host (default: localhost)")
    dashboard_parser.add_argument("--port", type=int, default=8765, help="Dashboard port (default: 8765)")

    # status command
    status_parser = subparsers.add_parser("status", help="Show pipeline run history")
    status_parser.add_argument("--pipeline-name", "-p", default="", help="Filter by pipeline name")

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Main entry point for the DataFlowForge CLI.

    Args:
        argv: Command-line arguments. If None, uses sys.argv.

    Returns:
        Exit code (0 for success, non-zero for error).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # Set up logging
    log_level = "DEBUG" if getattr(args, "verbose", False) else "INFO"
    setup_logger(level=log_level)

    # Handle state_dir for subcommands
    state_dir = getattr(args, "state_dir", ".dataflowforge")
    if hasattr(args, "state_dir"):
        pass  # Already set by the parser

    # Dispatch to command handler
    command = args.command
    if command is None:
        parser.print_help()
        return 0

    # Inject state_dir into subcommand args
    if not hasattr(args, "state_dir"):
        args.state_dir = state_dir

    handlers = {
        "run": cmd_run,
        "init": cmd_init,
        "list": cmd_list,
        "validate": cmd_validate,
        "lineage": cmd_lineage,
        "dashboard": cmd_dashboard,
        "status": cmd_status,
    }

    handler = handlers.get(command)
    if handler is None:
        parser.print_help()
        return 1

    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
