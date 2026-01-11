"""Dashboard routes for DSM Planning web dashboard.

Provides HTMX routes for the dashboard tabs and sections.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ..dependencies import get_costing_config, get_input_dir, get_stakeholder_mode, get_templates
from .dashboard_data import prepare_overview_data, prepare_scope_data
from .overview_metrics import get_all_decisions, get_client_dependencies
from .utils import (
    find_html_visualizations,
    find_simulation_files,
    find_tasks_csv,
    load_discount_viability,
    load_json_file,
    load_questions,
    load_task_sequence,
    load_tasks_list,
)

router = APIRouter(prefix="/htmx/dashboard", tags=["dashboard"])


@router.get("/{execution:path}/nav", response_class=HTMLResponse)
async def dashboard_nav(
    request: Request,
    execution: str,
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    """Render the dashboard navigation tabs."""
    return templates.TemplateResponse(
        "partials/dashboard_nav.html",
        {
            "request": request,
            "execution": execution,
        },
    )


@router.get("/{execution:path}/overview", response_class=HTMLResponse)
async def dashboard_overview(
    request: Request,
    execution: str,
    slot: str | None = None,
    discount: str | None = None,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
    stakeholder_mode: bool = Depends(get_stakeholder_mode),
) -> HTMLResponse:
    """Render the overview dashboard with summary cards."""
    execution_path = Path(execution)
    data = prepare_overview_data(execution_path, input_dir, slot, discount)

    return templates.TemplateResponse(
        "partials/overview.html",
        {"request": request, "execution": execution, "stakeholder_mode": stakeholder_mode, **data},
    )


@router.get("/{execution:path}/timeline", response_class=HTMLResponse)
async def dashboard_timeline(
    request: Request,
    execution: str,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    """Render the Timeline tab - Combined DSM matrix and Gantt chart views."""
    execution_path = Path(execution)

    # === Gantt Data ===
    tasks_csv = find_tasks_csv(execution_path, input_dir)

    # === DSM Data ===
    # Find the base path for this execution
    base_path = input_dir.parent / execution_path
    if not base_path.exists():
        base_path = input_dir / execution_path

    # Find all DSM HTML files
    dsm_views: list[dict[str, str]] = []
    dsm_stats: dict[str, int] | None = None

    if base_path.exists():
        # Define the DSM views we're looking for (in display order)
        # Each entry: (list of alternative filenames, display label)
        dsm_file_alternatives = [
            (["dsm_matrix.html", "dsm_matrix_original.html"], "Base DSM Matrix"),
            (["dsm_matrix_clusters.html", "dsm_matrix_clusters_markov.html"], "Clustered DSM"),
            (
                [
                    "dsm_torn_matrix_clusters_scc_tearing.html",
                    "dsm_torn_matrix_clusters_networkx_scc.html",
                ],
                "Torn Matrix (SCC)",
            ),
            (["dsm_torn_matrix_clusters_tarjans_dfs.html"], "Torn Matrix (Tarjan's DFS)"),
        ]

        # Build list of search paths (base_path + methodology subfolders)
        search_paths: list[tuple[Path, str]] = [(base_path, "")]
        for subdir in sorted(base_path.iterdir()):
            if subdir.is_dir() and not subdir.name.startswith("."):
                search_paths.append((subdir, subdir.name))

        # Search for DSM files in all paths
        found_labels: set[str] = set()
        for search_path, subdir_name in search_paths:
            for alternatives, label in dsm_file_alternatives:
                if label in found_labels:
                    continue  # Already found this view type
                for filename in alternatives:
                    filepath = search_path / filename
                    if filepath.exists():
                        found_labels.add(label)
                        # Build URL with subdir if needed
                        url_path = (
                            f"{execution}/{subdir_name}/{filename}"
                            if subdir_name
                            else f"{execution}/{filename}"
                        )
                        dsm_views.append(
                            {
                                "key": filename.replace(".html", ""),
                                "label": label,
                                "url": f"/view/{url_path}",
                            }
                        )
                        break  # Found one alternative, move to next view type

        # Try to load relations JSON for statistics (search in subfolders too)
        relations_data = None
        for search_path, _ in search_paths:
            relations_file = search_path / "dsm_relations_clusters.json"
            if relations_file.exists():
                try:
                    relations_data = json.loads(relations_file.read_text(encoding="utf-8"))
                    break
                except (json.JSONDecodeError, OSError):
                    continue

        if relations_data:
            try:
                # Extract stats from relations data
                stories = relations_data.get("stories", [])
                if isinstance(stories, list):
                    total_tasks = len(stories)
                    total_dependencies = 0
                    clusters = set()
                    feedback_count = 0

                    for story in stories:
                        if isinstance(story, dict):
                            out_deps = story.get("out", [])
                            total_dependencies += len(out_deps) if isinstance(out_deps, list) else 0
                            cluster = story.get("cluster")
                            if cluster:
                                clusters.add(cluster)
                            in_deps = story.get("in", [])
                            if isinstance(in_deps, list) and len(in_deps) > 0:
                                feedback_count += 1

                    dsm_stats = {
                        "total_tasks": total_tasks,
                        "total_dependencies": total_dependencies,
                        "clusters": len(clusters) if clusters else 0,
                        "feedback_loops": feedback_count,
                    }
            except (KeyError, TypeError):
                pass

    # Load task execution sequence
    task_sequence = load_task_sequence(execution_path, input_dir)

    return templates.TemplateResponse(
        "partials/timeline.html",
        {
            "request": request,
            "execution": execution,
            # Gantt data
            "has_tasks": tasks_csv is not None,
            "tasks_file": str(tasks_csv) if tasks_csv else None,
            # DSM data
            "dsm_views": dsm_views,
            "dsm_stats": dsm_stats,
            "has_dsm_data": bool(dsm_views),
            "task_sequence": task_sequence,
        },
    )


@router.get("/{execution:path}/discounts")
async def get_discount_tiers(
    execution: str,
    slot: str | None = None,
    input_dir: Path = Depends(get_input_dir),
) -> dict[str, list[int]]:
    """Return available discount tiers for an execution."""
    execution_path = Path(execution)
    discount_data = load_discount_viability(execution_path, input_dir, slot)
    tiers = sorted({int(d["discount_pct"]) for d in discount_data if "discount_pct" in d})
    return {"discounts": tiers}


@router.get("/{execution:path}/costs", response_class=HTMLResponse)
async def dashboard_costs(
    request: Request,
    execution: str,
    slot: str | None = None,
    discount: str | None = None,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
    stakeholder_mode: bool = Depends(get_stakeholder_mode),
) -> HTMLResponse:
    """Render the Costs tab - cost analysis dashboard."""
    execution_path = Path(execution)
    cost_data = load_json_file(execution_path, "cost_analysis.json", input_dir)

    # Default to minimum slot (lowest team size) if not specified
    slots = list(cost_data.keys()) if cost_data else []
    selected_slot = slot or (min(slots, key=int) if slots else None)

    # Filter cost data by slot if specified
    filtered_cost_data = None
    if cost_data:
        filtered_cost_data = (
            {selected_slot: cost_data[selected_slot]}
            if selected_slot and selected_slot in cost_data
            else cost_data
        )

    # Load discount viability data
    discount_data = load_discount_viability(execution_path, input_dir, selected_slot)

    # Get selected discount data (default to 0% if not specified)
    selected_discount = int(discount) if discount else 0
    selected_discount_data = next(
        (d for d in discount_data if int(d.get("discount_pct", -1)) == selected_discount),
        None,
    )

    # Find pre-generated HTML visualizations (filtered by slot)
    html_viz = find_html_visualizations(execution_path, input_dir, selected_slot)

    return templates.TemplateResponse(
        "partials/costs.html",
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
            "selected_slot": selected_slot,
            "stakeholder_mode": stakeholder_mode,
        },
    )


@router.get("/{execution:path}/pricing", response_class=HTMLResponse)
async def dashboard_pricing(
    request: Request,
    execution: str,
    slot: str | None = None,
    discount: str | None = None,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    """Render the pricing analysis dashboard."""
    execution_path = Path(execution)

    # Load discount viability data for discount context
    discount_data = load_discount_viability(execution_path, input_dir, slot)
    selected_discount = int(discount) if discount else 0
    selected_discount_data = next(
        (d for d in discount_data if int(d.get("discount_pct", -1)) == selected_discount),
        None,
    )

    # Collect pricing data from all slots or specific slot
    pricing_slots: dict[str, Any] = {}
    base_path = input_dir.parent / execution_path

    if not base_path.exists():
        base_path = input_dir / execution_path

    def _load_pricing_from_dir(search_path: Path) -> None:
        """Helper to load pricing data from a directory."""
        if slot:
            # Load only the specified slot's pricing data
            pricing_dir = search_path / f"pricing_{slot}"
            pricing_file = pricing_dir / "pricing_analysis.json"
            if pricing_file.exists():
                try:
                    data = json.loads(pricing_file.read_text(encoding="utf-8"))
                    pricing_slots[f"pricing_{slot}"] = data
                except (json.JSONDecodeError, OSError):
                    pass
        else:
            # Load all pricing subdirectories
            for pricing_dir in sorted(search_path.glob("pricing_*")):
                pricing_file = pricing_dir / "pricing_analysis.json"
                if pricing_file.exists():
                    try:
                        data = json.loads(pricing_file.read_text(encoding="utf-8"))
                        pricing_slots[pricing_dir.name] = data
                    except (json.JSONDecodeError, OSError):
                        continue

    if base_path.exists():
        # First try direct path
        _load_pricing_from_dir(base_path)

        # Then search in methodology subfolders (DSM and DACU folders)
        if not pricing_slots:
            for subdir in base_path.iterdir():
                if subdir.is_dir():
                    _load_pricing_from_dir(subdir)
                    if pricing_slots:
                        break

        # Also check for pricing_analysis.json in root (only if no slot filter)
        if not slot and not pricing_slots:
            root_pricing = base_path / "pricing_analysis.json"
            if root_pricing.exists():
                try:
                    data = json.loads(root_pricing.read_text(encoding="utf-8"))
                    pricing_slots["default"] = data
                except (json.JSONDecodeError, OSError):
                    pass

    return templates.TemplateResponse(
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


@router.get("/{execution:path}/sidebar", response_class=HTMLResponse)
async def dashboard_sidebar(
    request: Request,
    execution: str,
    slot: str | None = None,
    discount: str | None = None,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
    costing_config: Any = Depends(get_costing_config),
    stakeholder_mode: bool = Depends(get_stakeholder_mode),
) -> HTMLResponse:
    """Render sidebar with current config values and parameter controls."""
    execution_path = Path(execution)

    # Load cost analysis data for slot list only
    cost_data = load_json_file(execution_path, "cost_analysis.json", input_dir)

    # Get slot list
    slots = list(cost_data.keys()) if cost_data else []
    current_slot = slot or (min(slots, key=int) if slots else "1")

    # Use app config as the source of truth (not pre-generated data)
    config = {
        "team": {
            "devs": costing_config.team.devs,
            "hours_per_week_per_dev": costing_config.team.hours_per_week_per_dev,
            "focus_factor": costing_config.team.focus_factor,
        },
        "costs": {
            "labor_rate_per_hour": costing_config.costs.labor_rate_per_hour,
            "fixed_monthly": costing_config.costs.fixed_monthly,
        },
        "pricing": {
            "market_rate": costing_config.pricing.market_rate,
            "target_margin": costing_config.pricing.target_margin,
            "max_loss_risk": costing_config.pricing.max_loss_risk,
        },
    }

    # Load discount viability data
    discount_data = load_discount_viability(execution_path, input_dir, slot)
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

    return templates.TemplateResponse(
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
            "stakeholder_mode": stakeholder_mode,
        },
    )


@router.get("/{execution:path}/compare", response_class=HTMLResponse)
async def dashboard_compare(
    request: Request,
    execution: str,
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    """Render the simulation comparison view."""
    return templates.TemplateResponse(
        "partials/compare.html",
        {
            "request": request,
            "execution": execution,
        },
    )


@router.get("/{execution:path}/scope", response_class=HTMLResponse)
async def dashboard_scope(
    request: Request,
    execution: str,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
    stakeholder_mode: bool = Depends(get_stakeholder_mode),
) -> HTMLResponse:
    """Render the Scope tab - feature hierarchy and effort distribution."""
    execution_path = Path(execution)
    scope_data = prepare_scope_data(execution_path, input_dir)

    return templates.TemplateResponse(
        "partials/scope.html",
        {
            "request": request,
            "execution": execution,
            "stakeholder_mode": stakeholder_mode,
            **scope_data,
        },
    )


@router.get("/{execution:path}/risk", response_class=HTMLResponse)
async def dashboard_risk(
    request: Request,
    execution: str,
    templates: Jinja2Templates = Depends(get_templates),
    stakeholder_mode: bool = Depends(get_stakeholder_mode),
) -> HTMLResponse:
    """Render the Risk tab - dependency network and feedback loop analysis."""
    return templates.TemplateResponse(
        "partials/risk.html",
        {
            "request": request,
            "execution": execution,
            "stakeholder_mode": stakeholder_mode,
        },
    )


@router.get("/{execution:path}/team", response_class=HTMLResponse)
async def dashboard_team(
    request: Request,
    execution: str,
    slot: str | None = None,
    templates: Jinja2Templates = Depends(get_templates),
    input_dir: Path = Depends(get_input_dir),
) -> HTMLResponse:
    """Render the Team tab - workload distribution and capacity analysis."""
    execution_path = Path(execution)

    # Load simulation data for Resource Planning section
    simulation_data = find_simulation_files(execution_path, input_dir, slot)

    return templates.TemplateResponse(
        "partials/team.html",
        {
            "request": request,
            "execution": execution,
            "has_simulation": bool(simulation_data.get("plots")),
            "simulation_plots": simulation_data.get("plots", []),
        },
    )


# === Modal Routes for Detail Views ===


@router.get("/{execution:path}/modal/decisions", response_class=HTMLResponse)
async def modal_decisions(
    request: Request,
    execution: str,
    slot: str | None = None,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    """Render all decisions in modal format with expandable details."""
    execution_path = Path(execution)
    questions = load_questions(execution_path, input_dir)
    all_decisions = get_all_decisions(questions)

    # Count pending for header
    pending_count = sum(1 for d in all_decisions if not d.get("is_resolved"))

    return templates.TemplateResponse(
        "partials/modals/decisions_modal.html",
        {
            "request": request,
            "execution": execution,
            "all_decisions": all_decisions,
            "pending_count": pending_count,
        },
    )


@router.get("/{execution:path}/modal/dependencies", response_class=HTMLResponse)
async def modal_dependencies(
    request: Request,
    execution: str,
    slot: str | None = None,
    input_dir: Path = Depends(get_input_dir),
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    """Render all dependencies (keyword-matched tasks) in modal format."""
    execution_path = Path(execution)
    tasks = load_tasks_list(execution_path, input_dir)
    # Get all keyword-matched dependencies (no limit for modal view)
    client_dependencies = get_client_dependencies(tasks, limit=100)

    return templates.TemplateResponse(
        "partials/modals/dependencies_modal.html",
        {
            "request": request,
            "execution": execution,
            "client_dependencies": client_dependencies,
        },
    )
