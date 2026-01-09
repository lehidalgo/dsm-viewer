"""FastAPI application for DSM Planning web dashboard."""

from __future__ import annotations

import csv
import json
import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .routes import (
    aggregation_router,
    chart_router,
    dashboard_router,
    developer_router,
    project_htmx_router,
    project_router,
    risk_router,
    scope_router,
    team_router,
    whatif_router,
)
from .routes.aggregation_api import configure as configure_aggregation
from .routes.chart_api import configure as configure_chart_api
from .routes.dashboard import configure as configure_dashboard
from .routes.data_quality import configure as configure_data_quality
from .routes.data_quality import htmx_router as quality_htmx_router
from .routes.data_quality import router as quality_router
from .routes.developer_api import configure as configure_developer
from .routes.project_api import configure as configure_project_api
from .routes.risk_api import configure as configure_risk
from .routes.scope_api import configure as configure_scope
from .routes.team_api import configure as configure_team
from .routes.whatif import configure as configure_whatif
from .services import OutputScanner

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsm_viewer.schemas.models import CostingConfig

logger = logging.getLogger(__name__)


def _load_costing_config() -> CostingConfig:
    """Load costing config from environment or use defaults.

    The DSM_VIEWER_CONFIG environment variable is set by the CLI when starting
    the server. If not present, default CostingConfig values are used.
    """
    from dsm_viewer.schemas.models import CostingConfig, ViewerConfig

    config_json = os.environ.get("DSM_VIEWER_CONFIG")
    if config_json:
        try:
            viewer_config = ViewerConfig.model_validate_json(config_json)
            return viewer_config.costing
        except Exception as e:
            logger.warning("Failed to parse DSM_VIEWER_CONFIG: %s", e)

    return CostingConfig()


def _run_analysis_if_needed(output_dir: Path, costing_config: CostingConfig) -> int:
    """Run cost analysis for executions with simulation data but no cost analysis.

    This runs synchronously at startup to ensure data is ready when the dashboard loads.

    Args:
        output_dir: Root output directory to scan.
        costing_config: Configuration for cost analysis.

    Returns:
        Number of executions that were analyzed.
    """
    from dsm_viewer.cli import execute_cost_analysis

    scanner = OutputScanner(output_dir)
    analyzed = 0

    for project in scanner.list_projects():
        for execution in scanner.list_executions(project.name):
            exec_path = output_dir / execution.path
            cost_file = exec_path / "cost_analysis.json"
            sim_files = list(exec_path.glob("simulation_results*.csv"))

            if sim_files and not cost_file.exists():
                logger.info("Running cost analysis for %s", execution.path)
                try:
                    execute_cost_analysis(costing_config, exec_path)
                    analyzed += 1
                except Exception as e:
                    logger.warning("Failed to run cost analysis for %s: %s", execution.path, e)

    return analyzed


def create_app(output_dir: Path | None = None) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        output_dir: Path to the output directory. Reads from DSM_OUTPUT_DIR
                   environment variable if not provided. Defaults to ./output.

    Returns:
        Configured FastAPI application.
    """
    if output_dir is None:
        # Read from environment variable (set by CLI)
        env_path = os.environ.get("DSM_OUTPUT_DIR")
        output_dir = Path(env_path) if env_path else Path("output")

    output_dir = Path(output_dir).resolve()

    # Run cost analysis for any execution with simulation data but no cost analysis
    if output_dir.exists():
        costing_config = _load_costing_config()
        analyzed = _run_analysis_if_needed(output_dir, costing_config)
        if analyzed:
            logger.info("Completed cost analysis for %d execution(s) at startup", analyzed)

    app = FastAPI(
        title="DSM Planning Viewer",
        description="Interactive dashboard for DSM analysis visualizations",
        version="0.1.0",
    )

    # Initialize services
    scanner = OutputScanner(output_dir)

    # Setup templates
    templates_dir = Path(__file__).parent / "templates"
    templates = Jinja2Templates(directory=str(templates_dir))

    # Mount static files
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    # Mount output directory for serving visualization files
    if output_dir.exists():
        app.mount("/output", StaticFiles(directory=str(output_dir)), name="output")

    # Configure and include routes
    configure_dashboard(templates, scanner, output_dir)
    configure_chart_api(output_dir)
    configure_whatif(output_dir)
    configure_data_quality(output_dir, templates)
    configure_developer(output_dir)
    configure_aggregation(output_dir)
    configure_project_api(output_dir, templates)
    configure_scope(output_dir)
    configure_risk(output_dir)
    configure_team(output_dir)
    app.include_router(dashboard_router)
    app.include_router(chart_router)
    app.include_router(whatif_router)
    app.include_router(quality_router)
    app.include_router(quality_htmx_router)
    app.include_router(developer_router)
    app.include_router(aggregation_router)
    app.include_router(project_router)
    app.include_router(project_htmx_router)
    app.include_router(scope_router)
    app.include_router(risk_router)
    app.include_router(team_router)

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request) -> HTMLResponse:
        """Render the main dashboard page."""
        projects = scanner.list_projects()
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "projects": projects,
                "output_dir": output_dir,
            },
        )

    @app.get("/htmx/projects", response_class=HTMLResponse)
    async def htmx_projects(request: Request) -> HTMLResponse:
        """Return project list partial for HTMX updates."""
        projects = scanner.list_projects()
        return templates.TemplateResponse(
            "partials/projects.html",
            {
                "request": request,
                "projects": projects,
            },
        )

    @app.get("/htmx/executions/{project}", response_class=HTMLResponse)
    async def htmx_executions(request: Request, project: str) -> HTMLResponse:
        """Return execution list partial for HTMX updates."""
        executions = scanner.list_executions(project)
        return templates.TemplateResponse(
            "partials/executions.html",
            {
                "request": request,
                "executions": executions,
                "project": project,
            },
        )

    @app.get("/htmx/files/{path:path}", response_class=HTMLResponse)
    async def htmx_files(request: Request, path: str) -> HTMLResponse:
        """Return categorized file list partial for HTMX updates."""
        execution_path = Path(path)
        files_by_category = scanner.list_files(execution_path)

        # Get active category from query params, default to first non-empty
        category = request.query_params.get("category", "")
        if not category:
            for cat in ["dsm", "cost", "pricing", "simulation", "other"]:
                if files_by_category.get(cat):
                    category = cat
                    break

        return templates.TemplateResponse(
            "partials/files.html",
            {
                "request": request,
                "files": files_by_category,
                "base_path": path,
                "active_category": category,
            },
        )

    @app.get("/view/{path:path}")
    async def view_file(path: str) -> FileResponse:
        """Serve a visualization file."""
        # Resolve relative to output_dir parent (project root)
        file_path = output_dir.parent / path

        if not file_path.exists():
            # Try relative to output_dir directly
            file_path = output_dir / path

        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {path}")

        # Security check: ensure path is within allowed directories
        try:
            file_path.resolve().relative_to(output_dir.resolve())
        except ValueError:
            try:
                file_path.resolve().relative_to(output_dir.parent.resolve())
            except ValueError as exc:
                raise HTTPException(status_code=403, detail="Access denied") from exc

        # Don't set filename - this prevents download and allows inline display
        return FileResponse(
            path=file_path,
            media_type="text/html",
        )

    @app.get("/render/csv/{path:path}", response_class=HTMLResponse)
    async def render_csv(path: str) -> HTMLResponse:
        """Render a CSV file as an HTML table."""
        file_path = output_dir.parent / path
        if not file_path.exists():
            file_path = output_dir / path
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {path}")

        # Read CSV and convert to HTML table
        try:
            with file_path.open(newline="", encoding="utf-8") as f:
                reader = csv.reader(f)
                rows = list(reader)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error reading CSV: {e}") from e

        if not rows:
            return HTMLResponse("<p>Empty CSV file</p>")

        # Build HTML table
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <script src="https://cdn.tailwindcss.com"></script>
            <style>
                body { font-family: system-ui, sans-serif; padding: 1rem; background: #f9fafb; }
                table { border-collapse: collapse; width: 100%; background: white; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
                th { background: #1f2937; color: white; padding: 0.75rem; text-align: left; font-weight: 600; position: sticky; top: 0; }
                td { padding: 0.5rem 0.75rem; border-bottom: 1px solid #e5e7eb; }
                tr:hover { background: #f3f4f6; }
                tr:nth-child(even) { background: #f9fafb; }
                tr:nth-child(even):hover { background: #f3f4f6; }
                .row-num { color: #9ca3af; font-size: 0.75rem; width: 50px; }
            </style>
        </head>
        <body>
            <table>
        """

        # Header row
        html += "<thead><tr><th class='row-num'>#</th>"
        for cell in rows[0]:
            html += f"<th>{cell}</th>"
        html += "</tr></thead><tbody>"

        # Data rows
        for i, row in enumerate(rows[1:], 1):
            html += f"<tr><td class='row-num'>{i}</td>"
            for cell in row:
                # Truncate long cells
                display = cell[:100] + "..." if len(cell) > 100 else cell
                html += f"<td title='{cell}'>{display}</td>"
            html += "</tr>"

        html += "</tbody></table></body></html>"
        return HTMLResponse(html)

    @app.get("/render/json/{path:path}", response_class=HTMLResponse)
    async def render_json(path: str) -> HTMLResponse:
        """Render a JSON file with syntax highlighting."""
        file_path = output_dir.parent / path
        if not file_path.exists():
            file_path = output_dir / path
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {path}")

        try:
            with file_path.open(encoding="utf-8") as f:
                data = json.load(f)
            formatted = json.dumps(data, indent=2, ensure_ascii=False)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error reading JSON: {e}") from e

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: 'Monaco', 'Menlo', monospace; padding: 1rem; background: #1e1e1e; color: #d4d4d4; }}
                pre {{ margin: 0; white-space: pre-wrap; word-wrap: break-word; line-height: 1.5; }}
                .string {{ color: #ce9178; }}
                .number {{ color: #b5cea8; }}
                .boolean {{ color: #569cd6; }}
                .null {{ color: #569cd6; }}
                .key {{ color: #9cdcfe; }}
            </style>
        </head>
        <body>
            <pre>{formatted}</pre>
            <script>
                // Basic JSON syntax highlighting
                const pre = document.querySelector('pre');
                let html = pre.innerHTML;
                html = html.replace(/"([^"]+)":/g, '<span class="key">"$1"</span>:');
                html = html.replace(/: "([^"]*)"/g, ': <span class="string">"$1"</span>');
                html = html.replace(/: (\\d+\\.?\\d*)/g, ': <span class="number">$1</span>');
                html = html.replace(/: (true|false)/g, ': <span class="boolean">$1</span>');
                html = html.replace(/: (null)/g, ': <span class="null">$1</span>');
                pre.innerHTML = html;
            </script>
        </body>
        </html>
        """
        return HTMLResponse(html)

    @app.get("/render/md/{path:path}", response_class=HTMLResponse)
    async def render_markdown(path: str) -> HTMLResponse:
        """Render a Markdown file as HTML."""
        file_path = output_dir.parent / path
        if not file_path.exists():
            file_path = output_dir / path
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {path}")

        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error reading file: {e}") from e

        # Try to use markdown library if available, otherwise show raw
        try:
            import markdown

            html_content = markdown.markdown(
                content,
                extensions=["tables", "fenced_code", "codehilite", "toc"],
            )
        except ImportError:
            # Fallback: basic conversion
            import html as html_lib

            html_content = "<pre>" + html_lib.escape(content) + "</pre>"

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: system-ui, sans-serif; padding: 2rem; max-width: 900px; margin: 0 auto; background: #fff; line-height: 1.6; }}
                h1, h2, h3 {{ color: #1f2937; margin-top: 1.5em; }}
                h1 {{ border-bottom: 2px solid #e5e7eb; padding-bottom: 0.5rem; }}
                h2 {{ border-bottom: 1px solid #e5e7eb; padding-bottom: 0.3rem; }}
                code {{ background: #f3f4f6; padding: 0.2em 0.4em; border-radius: 3px; font-size: 0.9em; }}
                pre {{ background: #1f2937; color: #e5e7eb; padding: 1rem; border-radius: 6px; overflow-x: auto; }}
                pre code {{ background: none; padding: 0; }}
                table {{ border-collapse: collapse; width: 100%; margin: 1em 0; }}
                th, td {{ border: 1px solid #e5e7eb; padding: 0.5rem; text-align: left; }}
                th {{ background: #f9fafb; }}
                blockquote {{ border-left: 4px solid #3b82f6; margin: 1em 0; padding-left: 1em; color: #6b7280; }}
                a {{ color: #3b82f6; }}
                ul, ol {{ padding-left: 2em; }}
            </style>
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        return HTMLResponse(html)

    @app.get("/api/projects")
    async def api_projects() -> Sequence[dict]:
        """JSON API endpoint for project list."""
        projects = scanner.list_projects()
        return [
            {
                "name": p.name,
                "path": str(p.path),
                "execution_count": p.execution_count,
                "latest_execution": p.latest_execution.isoformat() if p.latest_execution else None,
            }
            for p in projects
        ]

    @app.get("/api/executions/{project}")
    async def api_executions(project: str) -> Sequence[dict]:
        """JSON API endpoint for execution list."""
        executions = scanner.list_executions(project)
        return [
            {
                "name": e.name,
                "path": str(e.path),
                "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                "description": e.description,
                "file_count": e.file_count,
            }
            for e in executions
        ]

    @app.get("/api/slots/{path:path}")
    async def api_slots(path: str) -> dict:
        """JSON API endpoint for available slots in an execution."""
        execution_path = Path(path)

        # Try different path resolutions
        paths_to_try = [
            output_dir.parent / execution_path / "cost_analysis.json",
            output_dir / execution_path / "cost_analysis.json",
        ]

        slots: list[str] = []
        for cost_file in paths_to_try:
            if cost_file.exists():
                try:
                    data = json.loads(cost_file.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        # Slot keys are the top-level keys (e.g., "1", "2", etc.)
                        slots = sorted(data.keys(), key=lambda x: int(x) if x.isdigit() else x)
                    break
                except (json.JSONDecodeError, OSError):
                    continue

        return {"slots": slots, "count": len(slots)}

    return app
