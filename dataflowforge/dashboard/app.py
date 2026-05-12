"""Flask web dashboard for monitoring DataFlowForge pipelines.

Provides a web interface for viewing pipeline status, run history,
data lineage, and quality check results.
"""

import os
from typing import Any

from dataflowforge.engine.incremental import IncrementalProcessor
from dataflowforge.engine.lineage import LineageTracker
from dataflowforge.templates.builtin import BuiltinTemplates
from dataflowforge.utils.helpers import format_duration, load_yaml
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


def create_app(state_dir: str = ".dataflowforge") -> Any:
    """Create and configure the Flask application.

    Args:
        state_dir: Directory for storing pipeline state.

    Returns:
        A configured Flask application instance.
    """
    try:
        from flask import Flask, jsonify, render_template_string
    except ImportError:
        logger.error(
            "Flask is not installed. Install it with: pip install flask"
        )
        raise

    app = Flask(__name__)
    app.config["STATE_DIR"] = state_dir

    # HTML template for the dashboard
    DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DataFlowForge Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f172a; color: #e2e8f0; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { color: #38bdf8; margin-bottom: 8px; font-size: 28px; }
        .subtitle { color: #94a3b8; margin-bottom: 24px; }
        .card { background: #1e293b; border-radius: 12px; padding: 20px; margin-bottom: 16px; border: 1px solid #334155; }
        .card h2 { color: #38bdf8; font-size: 18px; margin-bottom: 12px; }
        .card h3 { color: #94a3b8; font-size: 14px; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.5px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid #334155; font-size: 14px; }
        th { color: #94a3b8; font-weight: 600; }
        .status-success { color: #4ade80; }
        .status-error { color: #f87171; }
        .status-running { color: #fbbf24; }
        .status-partial { color: #fb923c; }
        .status-quality_failure { color: #f472b6; }
        .stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }
        .stat { background: #0f172a; border-radius: 8px; padding: 16px; text-align: center; }
        .stat-value { font-size: 32px; font-weight: 700; color: #38bdf8; }
        .stat-label { font-size: 12px; color: #94a3b8; margin-top: 4px; }
        .lineage-node { display: inline-block; background: #334155; padding: 6px 12px; border-radius: 6px; margin: 4px; font-size: 13px; }
        .lineage-edge { color: #64748b; margin: 0 8px; }
        .empty { color: #64748b; font-style: italic; padding: 20px; text-align: center; }
        a { color: #38bdf8; text-decoration: none; }
        a:hover { text-decoration: underline; }
        .nav { margin-bottom: 24px; }
        .nav a { margin-right: 16px; color: #94a3b8; }
        .nav a:hover { color: #38bdf8; }
        pre { background: #0f172a; padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 13px; color: #94a3b8; }
    </style>
</head>
<body>
    <div class="container">
        <h1>DataFlowForge</h1>
        <p class="subtitle">AI Data Pipeline Orchestration Engine</p>

        <div class="nav">
            <a href="/">Dashboard</a>
            <a href="/pipelines">Pipelines</a>
            <a href="/history">Run History</a>
            <a href="/lineage">Lineage</a>
            <a href="/templates">Templates</a>
        </div>

        {% block content %}{% endblock %}
    </div>
</body>
</html>
    """

    INDEX_TEMPLATE = DASHBOARD_HTML.replace(
        "{% block content %}{% endblock %}",
        """
        <div class="stat-grid">
            <div class="stat">
                <div class="stat-value">{{ stats.total_runs }}</div>
                <div class="stat-label">Total Pipeline Runs</div>
            </div>
            <div class="stat">
                <div class="stat-value" style="color: #4ade80;">{{ stats.successful_runs }}</div>
                <div class="stat-label">Successful</div>
            </div>
            <div class="stat">
                <div class="stat-value" style="color: #f87171;">{{ stats.failed_runs }}</div>
                <div class="stat-label">Failed</div>
            </div>
            <div class="stat">
                <div class="stat-value">{{ stats.total_records }}</div>
                <div class="stat-label">Records Processed</div>
            </div>
        </div>

        <div class="card">
            <h2>Recent Pipeline Runs</h2>
            {% if runs %}
            <table>
                <tr><th>ID</th><th>Pipeline</th><th>Status</th><th>Records</th><th>Duration</th></tr>
                {% for run in runs %}
                <tr>
                    <td>{{ run.id }}</td>
                    <td>{{ run.pipeline_name }}</td>
                    <td class="status-{{ run.status }}">{{ run.status }}</td>
                    <td>{{ run.records_processed }}</td>
                    <td>{{ run.duration }}</td>
                </tr>
                {% endfor %}
            </table>
            {% else %}
            <p class="empty">No pipeline runs recorded yet. Run a pipeline to see results here.</p>
            {% endif %}
        </div>
        """,
    )

    PIPELINES_TEMPLATE = DASHBOARD_HTML.replace(
        "{% block content %}{% endblock %}",
        """
        <div class="card">
            <h2>Available Pipeline Templates</h2>
            <table>
                <tr><th>Name</th><th>Description</th></tr>
                {% for tmpl in templates %}
                <tr>
                    <td><a href="/templates">{{ tmpl.name }}</a></td>
                    <td>{{ tmpl.description }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
        """,
    )

    HISTORY_TEMPLATE = DASHBOARD_HTML.replace(
        "{% block content %}{% endblock %}",
        """
        <div class="card">
            <h2>Pipeline Run History</h2>
            {% if runs %}
            <table>
                <tr><th>ID</th><th>Pipeline</th><th>Status</th><th>Records</th><th>Files Changed</th><th>Files Skipped</th><th>Duration</th></tr>
                {% for run in runs %}
                <tr>
                    <td>{{ run.id }}</td>
                    <td>{{ run.pipeline_name }}</td>
                    <td class="status-{{ run.status }}">{{ run.status }}</td>
                    <td>{{ run.records_processed }}</td>
                    <td>{{ run.files_changed }}</td>
                    <td>{{ run.files_skipped }}</td>
                    <td>{{ run.duration }}</td>
                </tr>
                {% endfor %}
            </table>
            {% else %}
            <p class="empty">No pipeline runs recorded yet.</p>
            {% endif %}
        </div>
        """,
    )

    LINEAGE_TEMPLATE = DASHBOARD_HTML.replace(
        "{% block content %}{% endblock %}",
        """
        <div class="card">
            <h2>Data Lineage Graph</h2>
            <h3>Summary</h3>
            <p>Nodes: {{ lineage.node_count }}, Edges: {{ lineage.edge_count }}</p>
            {% if lineage.edges %}
            <h3>Connections</h3>
            <div style="margin-top: 8px;">
                {% for edge in lineage.edges[:50] %}
                <span class="lineage-node">{{ edge.from[:12] }}</span>
                <span class="lineage-edge">&rarr; [{{ edge.step }}] &rarr;</span>
                <span class="lineage-node">{{ edge.to[:12] }}</span>
                <br>
                {% endfor %}
            </div>
            {% else %}
            <p class="empty">No lineage data recorded yet. Run a pipeline to see lineage information.</p>
            {% endif %}
        </div>
        """,
    )

    TEMPLATES_PAGE_TEMPLATE = DASHBOARD_HTML.replace(
        "{% block content %}{% endblock %}",
        """
        <div class="card">
            <h2>Built-in Pipeline Templates</h2>
            <table>
                <tr><th>Name</th><th>Description</th></tr>
                {% for tmpl in templates %}
                <tr>
                    <td><strong>{{ tmpl.name }}</strong></td>
                    <td>{{ tmpl.description }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
        """,
    )

    def _get_incremental() -> IncrementalProcessor:
        """Get an incremental processor instance.

        Returns:
            An IncrementalProcessor instance.
        """
        return IncrementalProcessor(state_dir)

    def _get_lineage() -> LineageTracker:
        """Get a lineage tracker instance.

        Returns:
            A LineageTracker instance.
        """
        return LineageTracker(state_dir)

    @app.route("/")
    def index() -> str:
        """Render the main dashboard page.

        Returns:
            HTML string for the dashboard.
        """
        incremental = _get_incremental()
        try:
            runs = incremental.get_pipeline_history(limit=10)
            all_runs = incremental.get_pipeline_history(limit=1000)

            total_runs = len(all_runs)
            successful = sum(1 for r in all_runs if r["status"] == "completed")
            failed = sum(1 for r in all_runs if r["status"] in ("error", "quality_failure"))
            total_records = sum(r.get("records_processed", 0) for r in all_runs)

            # Format durations
            for run in runs:
                if run.get("end_time") and run.get("start_time"):
                    duration = run["end_time"] - run["start_time"]
                    run["duration"] = format_duration(duration)
                else:
                    run["duration"] = "-"

            stats = {
                "total_runs": total_runs,
                "successful_runs": successful,
                "failed_runs": failed,
                "total_records": total_records,
            }
        finally:
            incremental.close()

        return render_template_string(INDEX_TEMPLATE, stats=stats, runs=runs)

    @app.route("/pipelines")
    def pipelines() -> str:
        """Render the pipelines page.

        Returns:
            HTML string listing available templates.
        """
        templates = BuiltinTemplates.list_templates()
        return render_template_string(PIPELINES_TEMPLATE, templates=templates)

    @app.route("/history")
    def history() -> str:
        """Render the run history page.

        Returns:
            HTML string with pipeline run history.
        """
        incremental = _get_incremental()
        try:
            runs = incremental.get_pipeline_history(limit=50)
            for run in runs:
                if run.get("end_time") and run.get("start_time"):
                    duration = run["end_time"] - run["start_time"]
                    run["duration"] = format_duration(duration)
                else:
                    run["duration"] = "-"
        finally:
            incremental.close()

        return render_template_string(HISTORY_TEMPLATE, runs=runs)

    @app.route("/lineage")
    def lineage() -> str:
        """Render the data lineage page.

        Returns:
            HTML string with lineage graph visualization.
        """
        tracker = _get_lineage()
        try:
            lineage_data = tracker.get_lineage_graph()
        finally:
            tracker.close()

        return render_template_string(LINEAGE_TEMPLATE, lineage=lineage_data)

    @app.route("/templates")
    def templates() -> str:
        """Render the templates page.

        Returns:
            HTML string listing available templates.
        """
        templates = BuiltinTemplates.list_templates()
        return render_template_string(TEMPLATES_PAGE_TEMPLATE, templates=templates)

    @app.route("/api/status")
    def api_status() -> Any:
        """Return pipeline status as JSON.

        Returns:
            JSON response with status information.
        """
        incremental = _get_incremental()
        try:
            runs = incremental.get_pipeline_history(limit=10)
            all_runs = incremental.get_pipeline_history(limit=1000)
        finally:
            incremental.close()

        return jsonify({
            "total_runs": len(all_runs),
            "successful": sum(1 for r in all_runs if r["status"] == "completed"),
            "failed": sum(1 for r in all_runs if r["status"] in ("error", "quality_failure")),
            "recent_runs": runs,
        })

    @app.route("/api/lineage")
    def api_lineage() -> Any:
        """Return lineage data as JSON.

        Returns:
            JSON response with lineage graph data.
        """
        tracker = _get_lineage()
        try:
            data = tracker.get_lineage_graph()
        finally:
            tracker.close()

        return jsonify(data)

    @app.route("/api/templates")
    def api_templates() -> Any:
        """Return available templates as JSON.

        Returns:
            JSON response with template list.
        """
        return jsonify(BuiltinTemplates.list_templates())

    return app
