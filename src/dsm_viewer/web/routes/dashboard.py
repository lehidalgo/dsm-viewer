"""Dashboard routes for DSM Planning web dashboard.

Provides HTMX routes for the dashboard tabs and sections.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from .utils import (
    find_html_visualizations,
    find_simulation_files,
    find_tasks_csv,
    load_discount_viability,
    load_json_file,
    load_task_sequence,
)

if TYPE_CHECKING:
    from fastapi.templating import Jinja2Templates

    from ..services import OutputScanner

router = APIRouter(prefix="/htmx/dashboard", tags=["dashboard"])

# These will be set by the app factory
_templates: Jinja2Templates | None = None
_scanner: OutputScanner | None = None
_output_dir: Path | None = None


def configure(
    templates: Jinja2Templates,
    scanner: OutputScanner,
    output_dir: Path,
) -> None:
    """Configure the dashboard router with dependencies.

    Args:
        templates: Jinja2 templates instance.
        scanner: Output scanner service.
        output_dir: Base output directory.
    """
    global _templates, _scanner, _output_dir
    _templates = templates
    _scanner = scanner
    _output_dir = output_dir


@router.get("/{execution:path}/nav", response_class=HTMLResponse)
async def dashboard_nav(request: Request, execution: str) -> HTMLResponse:
    """Render the dashboard navigation tabs."""
    if _templates is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    return _templates.TemplateResponse(
        "partials/dashboard_nav.html",
        {
            "request": request,
            "execution": execution,
        },
    )


@router.get("/{execution:path}/overview", response_class=HTMLResponse)
async def dashboard_overview(
    request: Request, execution: str, slot: str | None = None, discount: str | None = None
) -> HTMLResponse:
    """Render the overview dashboard with summary cards."""
    if _templates is None or _output_dir is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    execution_path = Path(execution)

    # Load cost analysis data
    cost_data = load_json_file(execution_path, "cost_analysis.json", _output_dir)

    # Load pricing data for selected slot or first available
    pricing_data = None
    if slot:
        pricing_data = load_json_file(
            execution_path / f"pricing_{slot}",
            "pricing_analysis.json",
            _output_dir,
        )
    if not pricing_data:
        for slot_dir in ["pricing_1", "pricing_0", ""]:
            pricing_data = load_json_file(
                execution_path / slot_dir if slot_dir else execution_path,
                "pricing_analysis.json",
                _output_dir,
            )
            if pricing_data:
                break

    # Load discount viability data
    discount_data = load_discount_viability(execution_path, _output_dir, slot)
    selected_discount = int(discount) if discount else 0
    selected_discount_data = next(
        (d for d in discount_data if int(d.get("discount_pct", -1)) == selected_discount),
        None,
    )

    # Extract summary metrics
    summary: dict[str, Any] = {
        "has_cost_data": cost_data is not None,
        "has_pricing_data": pricing_data is not None,
        "cost_p85": None,
        "duration_p85": None,
        "hours_p85": None,
        "market_rate": None,
        "max_safe_discount": None,
        "slot_configs": [],
        "total_tasks": 0,
        "selected_slot": slot,
        "selected_discount": selected_discount,
        "discount_data": selected_discount_data,
    }

    if cost_data:
        # Get slot-specific or first slot config data
        if slot and slot in cost_data:
            slot_data: dict[str, Any] = cost_data[slot]
        else:
            slot_data = next(iter(cost_data.values()), {})

        if isinstance(slot_data, dict):
            summary["cost_p85"] = slot_data.get("cost", {}).get("p85")
            summary["duration_p85"] = slot_data.get("duration", {}).get("p85")
            summary["max_safe_discount"] = slot_data.get("max_safe_discount")
            summary["slot_configs"] = list(cost_data.keys())
            summary["market_rate"] = slot_data.get("pricing", {}).get("market_rate")
            # Calculate hours from duration (8 hours/workday)
            if summary["duration_p85"]:
                summary["hours_p85"] = summary["duration_p85"] * 8

    # Find simulation files (filtered by slot if specified)
    simulation_data = find_simulation_files(execution_path, _output_dir, slot)

    # Also check for DSM analysis
    dsm_relations = load_json_file(execution_path, "dsm_relations_clusters.json", _output_dir)
    if dsm_relations:
        stories = dsm_relations.get("stories", [])
        summary["total_tasks"] = len(stories) if isinstance(stories, list) else 0

    return _templates.TemplateResponse(
        "partials/overview.html",
        {
            "request": request,
            "execution": execution,
            "summary": summary,
            "cost_data": cost_data,
            "pricing_data": pricing_data,
            "simulation_plots": simulation_data.get("plots", []),
            "has_simulation": bool(simulation_data.get("plots")),
            "selected_slot": slot,
            "selected_discount": selected_discount,
            "selected_discount_data": selected_discount_data,
        },
    )


@router.get("/{execution:path}/dsm", response_class=HTMLResponse)
async def dashboard_dsm(request: Request, execution: str) -> HTMLResponse:
    """Render the DSM matrix visualization dashboard."""
    if _templates is None or _output_dir is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    execution_path = Path(execution)

    # Find the base path for this execution
    base_path = _output_dir.parent / execution_path
    if not base_path.exists():
        base_path = _output_dir / execution_path

    # Find all DSM HTML files
    dsm_views: list[dict[str, str]] = []
    dsm_stats: dict[str, int] | None = None

    if base_path.exists():
        # Define the DSM views we're looking for (in display order)
        dsm_files = [
            ("dsm_matrix.html", "Base DSM Matrix"),
            ("dsm_matrix_clusters.html", "Clustered DSM"),
            ("dsm_torn_matrix_clusters_scc_tearing.html", "Torn Matrix (SCC Tearing)"),
            ("dsm_torn_matrix_clusters_tarjans_dfs.html", "Torn Matrix (Tarjan's DFS)"),
        ]

        for filename, label in dsm_files:
            filepath = base_path / filename
            if filepath.exists():
                # Use the /view/ endpoint to serve the HTML file
                dsm_views.append(
                    {
                        "key": filename.replace(".html", ""),
                        "label": label,
                        "url": f"/view/{execution}/{filename}",
                    }
                )

        # Try to load relations JSON for statistics
        relations_file = base_path / "dsm_relations_clusters.json"
        if relations_file.exists():
            try:
                relations_data = json.loads(relations_file.read_text(encoding="utf-8"))
                # Extract stats from relations data
                # Structure: {"stories": [{"id": ..., "cluster": ..., "in": [...], "out": [...]}]}
                stories = relations_data.get("stories", [])
                if isinstance(stories, list):
                    total_tasks = len(stories)
                    total_dependencies = 0
                    clusters = set()
                    feedback_count = 0

                    for story in stories:
                        if isinstance(story, dict):
                            # Count outgoing dependencies
                            out_deps = story.get("out", [])
                            total_dependencies += len(out_deps) if isinstance(out_deps, list) else 0

                            # Track clusters
                            cluster = story.get("cluster")
                            if cluster:
                                clusters.add(cluster)

                            # Count feedback (tasks that have incoming deps from "later" tasks)
                            in_deps = story.get("in", [])
                            if isinstance(in_deps, list) and len(in_deps) > 0:
                                # This is a rough heuristic for feedback loops
                                feedback_count += 1

                    dsm_stats = {
                        "total_tasks": total_tasks,
                        "total_dependencies": total_dependencies,
                        "clusters": len(clusters) if clusters else 0,
                        "feedback_loops": feedback_count,
                    }
            except (json.JSONDecodeError, OSError, KeyError, TypeError):
                pass

    # Load task execution sequence
    task_sequence = load_task_sequence(execution_path, _output_dir)

    return _templates.TemplateResponse(
        "partials/dsm_analysis.html",
        {
            "request": request,
            "execution": execution,
            "dsm_views": dsm_views,
            "dsm_stats": dsm_stats,
            "has_dsm_data": bool(dsm_views),
            "task_sequence": task_sequence,
        },
    )


@router.get("/{execution:path}/gantt", response_class=HTMLResponse)
async def dashboard_gantt(request: Request, execution: str) -> HTMLResponse:
    """Render the Gantt chart view."""
    if _templates is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    execution_path = Path(execution)
    tasks_csv = find_tasks_csv(execution_path, _output_dir)

    return _templates.TemplateResponse(
        "partials/gantt.html",
        {
            "request": request,
            "execution": execution,
            "has_tasks": tasks_csv is not None,
            "tasks_file": str(tasks_csv) if tasks_csv else None,
        },
    )


@router.get("/{execution:path}/discounts")
async def get_discount_tiers(execution: str, slot: str | None = None) -> dict[str, list[int]]:
    """Return available discount tiers for an execution."""
    execution_path = Path(execution)
    discount_data = load_discount_viability(execution_path, _output_dir, slot)
    tiers = sorted({int(d["discount_pct"]) for d in discount_data if "discount_pct" in d})
    return {"discounts": tiers}


@router.get("/{execution:path}/cost", response_class=HTMLResponse)
async def dashboard_cost(
    request: Request, execution: str, slot: str | None = None, discount: str | None = None
) -> HTMLResponse:
    """Render the cost analysis dashboard."""
    if _templates is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    execution_path = Path(execution)
    cost_data = load_json_file(execution_path, "cost_analysis.json", _output_dir)

    # Filter cost data by slot if specified
    filtered_cost_data = None
    if cost_data:
        filtered_cost_data = {slot: cost_data[slot]} if slot and slot in cost_data else cost_data

    # Load discount viability data
    discount_data = load_discount_viability(execution_path, _output_dir, slot)

    # Get selected discount data (default to 0% if not specified)
    selected_discount = int(discount) if discount else 0
    selected_discount_data = next(
        (d for d in discount_data if int(d.get("discount_pct", -1)) == selected_discount),
        None,
    )

    # Find pre-generated HTML visualizations (filtered by slot)
    html_viz = find_html_visualizations(execution_path, _output_dir, slot)

    return _templates.TemplateResponse(
        "partials/cost_analysis.html",
        {
            "request": request,
            "execution": execution,
            "cost_data": filtered_cost_data,
            "has_cost_data": filtered_cost_data is not None,
            "discount_data": discount_data,
            "selected_discount": selected_discount,
            "selected_discount_data": selected_discount_data,
            "cost_distributions": html_viz.get("cost_distribution", []),
            "break_evens": html_viz.get("break_even", []),
            "other_charts": html_viz.get("other", []),
            "selected_slot": slot,
        },
    )


@router.get("/{execution:path}/pricing", response_class=HTMLResponse)
async def dashboard_pricing(
    request: Request, execution: str, slot: str | None = None, discount: str | None = None
) -> HTMLResponse:
    """Render the pricing analysis dashboard."""
    if _templates is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    execution_path = Path(execution)

    # Load discount viability data for discount context
    discount_data = load_discount_viability(execution_path, _output_dir, slot)
    selected_discount = int(discount) if discount else 0
    selected_discount_data = next(
        (d for d in discount_data if int(d.get("discount_pct", -1)) == selected_discount),
        None,
    )

    # Collect pricing data from all slots or specific slot
    pricing_slots: dict[str, Any] = {}
    base_path = _output_dir.parent / execution_path if _output_dir else execution_path

    if _output_dir and not base_path.exists():
        base_path = _output_dir / execution_path

    if base_path.exists():
        if slot:
            # Load only the specified slot's pricing data
            pricing_dir = base_path / f"pricing_{slot}"
            pricing_file = pricing_dir / "pricing_analysis.json"
            if pricing_file.exists():
                try:
                    data = json.loads(pricing_file.read_text(encoding="utf-8"))
                    pricing_slots[f"pricing_{slot}"] = data
                except (json.JSONDecodeError, OSError):
                    pass
        else:
            # Load all pricing subdirectories
            for pricing_dir in sorted(base_path.glob("pricing_*")):
                pricing_file = pricing_dir / "pricing_analysis.json"
                if pricing_file.exists():
                    try:
                        data = json.loads(pricing_file.read_text(encoding="utf-8"))
                        pricing_slots[pricing_dir.name] = data
                    except (json.JSONDecodeError, OSError):
                        continue

        # Also check for pricing_analysis.json in root (only if no slot filter)
        if not slot:
            root_pricing = base_path / "pricing_analysis.json"
            if root_pricing.exists() and not pricing_slots:
                try:
                    data = json.loads(root_pricing.read_text(encoding="utf-8"))
                    pricing_slots["default"] = data
                except (json.JSONDecodeError, OSError):
                    pass

    return _templates.TemplateResponse(
        "partials/pricing_analysis.html",
        {
            "request": request,
            "execution": execution,
            "pricing_slots": pricing_slots,
            "has_pricing_data": bool(pricing_slots),
            "selected_slot": slot,
            "selected_discount": selected_discount,
            "selected_discount_data": selected_discount_data,
        },
    )


@router.get("/{execution:path}/data", response_class=HTMLResponse)
async def dashboard_data(request: Request, execution: str) -> HTMLResponse:
    """Render the data explorer with CSV files."""
    if _templates is None or _output_dir is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    execution_path = Path(execution)

    # Find base path
    base_path = _output_dir.parent / execution_path
    if not base_path.exists():
        base_path = _output_dir / execution_path

    # Find all CSV files in the execution directory
    csv_files: list[dict[str, str]] = []
    if base_path.exists():
        csv_files.extend(
            {
                "name": csv_file.name,
                "label": csv_file.stem.replace("_", " ").title(),
                "path": str(csv_file.relative_to(base_path)),
            }
            for csv_file in sorted(base_path.glob("*.csv"))
        )

    return _templates.TemplateResponse(
        "partials/data_explorer.html",
        {
            "request": request,
            "execution": execution,
            "csv_files": csv_files,
            "has_csv_files": bool(csv_files),
        },
    )


@router.get("/{execution:path}/guide", response_class=HTMLResponse)
async def dashboard_guide(request: Request, execution: str) -> HTMLResponse:
    """Render the methodology guide explaining the DSM pipeline."""
    if _templates is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    return _templates.TemplateResponse(
        "partials/guide.html",
        {
            "request": request,
            "execution": execution,
        },
    )


@router.get("/{execution:path}/sidebar", response_class=HTMLResponse)
async def dashboard_sidebar(
    request: Request,
    execution: str,
    slot: str | None = None,
    discount: str | None = None,
) -> HTMLResponse:
    """Render sidebar with current config values and parameter controls."""
    if _templates is None or _output_dir is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    execution_path = Path(execution)

    # Load cost analysis data
    cost_data = load_json_file(execution_path, "cost_analysis.json", _output_dir)

    # Get slot list
    slots = list(cost_data.keys()) if cost_data else []
    current_slot = slot or (slots[0] if slots else "1")

    # Get config from the selected slot with defaults
    default_config = {
        "team": {
            "devs": 3,
            "hours_per_week_per_dev": 20.0,
            "focus_factor": 0.65,
        },
        "costs": {
            "labor_rate_per_hour": 10.36,
            "fixed_monthly": 700.0,
        },
        "pricing": {
            "market_rate": 67.0,
        },
    }
    config = default_config.copy()
    if cost_data and current_slot in cost_data:
        slot_data = cost_data[current_slot]
        if isinstance(slot_data, dict):
            # Merge with defaults (slot data takes precedence)
            for key in ("team", "costs", "pricing"):
                if key in slot_data and isinstance(slot_data[key], dict):
                    config[key] = {**default_config[key], **slot_data[key]}

    # Load discount viability data
    discount_data = load_discount_viability(execution_path, _output_dir, slot)
    discounts = sorted({int(d["discount_pct"]) for d in discount_data if "discount_pct" in d})
    current_discount = int(discount) if discount else (discounts[0] if discounts else 0)

    # Developer weighting defaults
    developer_config = {
        "enabled": False,
        "seniority_rates": {
            "junior": {"hourly_rate": 25.0},
            "mid": {"hourly_rate": 50.0},
            "senior": {"hourly_rate": 85.0},
        },
        "composition": {
            "junior": 0,
            "mid": 2,
            "senior": 1,
        },
        "blended_rate": 55.0,
    }

    return _templates.TemplateResponse(
        "partials/sidebar.html",
        {
            "request": request,
            "execution": execution,
            "slots": slots,
            "current_slot": current_slot,
            "discounts": discounts,
            "current_discount": current_discount,
            "config": config,
            "developer_config": developer_config,
        },
    )


@router.get("/{execution:path}/compare", response_class=HTMLResponse)
async def dashboard_compare(request: Request, execution: str) -> HTMLResponse:
    """Render the simulation comparison view."""
    if _templates is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    return _templates.TemplateResponse(
        "partials/compare.html",
        {
            "request": request,
            "execution": execution,
        },
    )


@router.get("/{execution:path}/whatif", response_class=HTMLResponse)
async def dashboard_whatif(
    request: Request, execution: str, slot: str | None = None
) -> HTMLResponse:
    """Render the what-if analysis form."""
    if _templates is None:
        raise HTTPException(status_code=500, detail="Dashboard not configured")

    execution_path = Path(execution)
    cost_data = load_json_file(execution_path, "cost_analysis.json", _output_dir)

    # Extract current parameters from cost data
    current_params = {
        "team": {"devs": 3, "hours_per_week_per_dev": 20, "focus_factor": 0.65},
        "costs": {"labor_rate_per_hour": 10, "fixed_monthly": 700},
        "pricing": {"market_rate": 67, "target_margin": 0.30, "max_loss_risk": 0.05},
    }

    if cost_data:
        # Get slot-specific or first slot config data
        if slot and slot in cost_data:
            slot_data: dict[str, Any] = cost_data[slot]
        else:
            slot_data = next(iter(cost_data.values()), {})

        if isinstance(slot_data, dict):
            team = slot_data.get("team", {})
            costs = slot_data.get("costs", {})
            pricing_cfg = slot_data.get("pricing", {})

            current_params["team"] = {
                "devs": team.get("devs", 3),
                "hours_per_week_per_dev": team.get("hours_per_week_per_dev", 20),
                "focus_factor": team.get("focus_factor", 0.65),
            }
            current_params["costs"] = {
                "labor_rate_per_hour": costs.get("labor_rate_per_hour", 10),
                "fixed_monthly": costs.get("fixed_monthly", 700),
            }
            current_params["pricing"] = {
                "market_rate": pricing_cfg.get("market_rate", 67),
                "target_margin": 0.30,
                "max_loss_risk": 0.05,
            }

    slot_configs = list(cost_data.keys()) if cost_data else []

    return _templates.TemplateResponse(
        "partials/whatif_form.html",
        {
            "request": request,
            "execution": execution,
            "current_params": current_params,
            "slot_configs": slot_configs,
            "has_cost_data": cost_data is not None,
            "selected_slot": slot,
        },
    )
