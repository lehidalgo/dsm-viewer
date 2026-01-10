"""CLI for DSM Viewer - cost analysis and web dashboard."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import click
import yaml

if TYPE_CHECKING:
    import pandas as pd

from dsm_viewer.schemas.models import CostingConfig, ViewerConfig

logger = logging.getLogger(__name__)


def load_config(config_path: Path) -> ViewerConfig:
    """Load configuration from YAML file."""
    if not config_path.exists():
        click.echo(f"Config file not found: {config_path}", err=True)
        sys.exit(1)

    with config_path.open() as f:
        data = yaml.safe_load(f)

    return ViewerConfig(**data)


@click.group()
@click.version_option()
def main() -> None:
    """DSM Viewer - Cost analysis and web dashboard.

    Commands:
      serve    Start the web dashboard server
      analyze  Run cost analysis without starting server
      auth     Authenticate with Google Drive (ADC)

    Examples:
      dsm-viewer serve config.yaml
      dsm-viewer analyze config.yaml
      dsm-viewer auth
    """
    pass


@main.command()
@click.argument("config", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--stakeholder-mode",
    is_flag=True,
    help="Hide internal cost/profit data for client presentations",
)
def serve(config: Path, stakeholder_mode: bool) -> None:
    """Start the web dashboard server.

    CONFIG is the path to a YAML configuration file.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    viewer_config = load_config(config)
    start_server(viewer_config, stakeholder_mode=stakeholder_mode)


@main.command()
@click.argument("config", type=click.Path(exists=True, path_type=Path))
def analyze(config: Path) -> None:
    """Run cost analysis without starting the web server.

    CONFIG is the path to a YAML configuration file.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    viewer_config = load_config(config)
    run_analysis(viewer_config)


@main.command()
def auth() -> None:
    """Authenticate with Google Drive using Application Default Credentials.

    This opens a browser for Google sign-in and stores credentials locally
    at ~/.config/gcloud/application_default_credentials.json

    Run this before using Google Drive as a data source.
    """
    from dsm_viewer.gdrive import check_adc_configured, ensure_adc_configured

    if check_adc_configured():
        click.echo("Already authenticated with Google Drive.")
        click.echo("To re-authenticate, run:")
        click.echo(
            "  gcloud auth application-default login --scopes=https://www.googleapis.com/auth/drive.readonly"
        )
        return

    if ensure_adc_configured(auto_login=True):
        click.echo("\nYou can now use Google Drive as a data source.")
    else:
        click.echo("\nAuthentication failed.", err=True)
        sys.exit(1)


def execute_cost_analysis(
    costing_config: CostingConfig,
    input_dir: Path,
) -> dict[str, dict] | None:
    """Execute cost analysis on simulation results.

    This is the core analysis function that can be called from both CLI and web app.

    Args:
        costing_config: CostingConfig with team/cost/pricing settings.
        input_dir: Directory containing simulation_results_*.csv files.

    Returns:
        Dictionary of summaries by slot config, or None if no simulation data found.
    """
    import pandas as pd

    from dsm_viewer.costing import (
        analyze_discount_tiers,
        calculate_costs,
        run_cost_analysis,
    )
    from dsm_viewer.pricing import (
        PricingConstraints,
        recommend_prices,
        save_pricing_html,
        save_pricing_json,
    )
    from dsm_viewer.visualization.cost_plots import save_all_cost_visualizations

    # Find simulation results
    results = find_simulation_results(input_dir)
    if not results:
        logger.warning("No simulation results found in %s", input_dir)
        return None

    logger.info("Found %d slot configurations in %s", len(results), input_dir)

    # Run cost analysis
    summaries = run_cost_analysis(
        simulation_results=results,
        config=costing_config,
        output_dir=input_dir,
    )

    # Generate visualizations
    costs_by_slot: dict[str, pd.DataFrame] = {}
    all_discount_analyses: list[pd.DataFrame] = []

    for slot_config, results_df in results.items():
        valid_df = (
            results_df[results_df["success"]] if "success" in results_df.columns else results_df
        )
        if valid_df.empty:
            valid_df = results_df

        durations = valid_df["duration"].values
        costs_df = calculate_costs(
            durations=durations,
            devs=costing_config.team.devs,
            hours_per_week_per_dev=costing_config.team.hours_per_week_per_dev,
            focus_factor=costing_config.team.focus_factor,
            labor_rate=costing_config.costs.labor_rate_per_hour,
            fixed_monthly=costing_config.costs.fixed_monthly,
        )
        costs_by_slot[slot_config] = costs_df

        discount_df = analyze_discount_tiers(
            costs_df=costs_df,
            market_rate=costing_config.pricing.market_rate,
            discount_tiers=costing_config.pricing.discount_tiers,
            safe_probability=costing_config.thresholds.safe_probability,
        )
        discount_df["slot_config"] = slot_config
        all_discount_analyses.append(discount_df)

    if costs_by_slot and all_discount_analyses:
        discount_analyses = pd.concat(all_discount_analyses, ignore_index=True)
        save_all_cost_visualizations(
            costs_by_slot=costs_by_slot,
            discount_analyses=discount_analyses,
            summaries=summaries,
            market_rate=costing_config.pricing.market_rate,
            output_dir=input_dir,
        )

    # Run pricing analysis
    pricing_constraints = PricingConstraints(
        target_margin=costing_config.pricing.target_margin,
        max_loss_risk=costing_config.pricing.max_loss_risk,
    )

    for slot_config, costs_df in costs_by_slot.items():
        cost_dist = costs_df["min_total_cost"].values
        hours_dist = costs_df["total_hours"].values

        recommendation = recommend_prices(
            cost_distribution=cost_dist,
            hours_distribution=hours_dist,
            constraints=pricing_constraints,
        )

        slot_output = input_dir / f"pricing_{slot_config}"
        slot_output.mkdir(parents=True, exist_ok=True)
        save_pricing_json(recommendation, slot_output / "pricing_analysis.json")
        save_pricing_html(
            recommendation,
            slot_output / "pricing_analysis.html",
            title=f"Pricing Analysis - {slot_config} slots",
        )
        logger.info("Saved pricing for slot %s", slot_config)

    return summaries


def run_analysis(config: ViewerConfig) -> None:
    """Run cost and pricing analysis on simulation results (CLI wrapper)."""
    # Validate data source
    if config.data_source.type != "local":
        click.echo("Analysis only supports local data source", err=True)
        sys.exit(1)

    if not config.data_source.local_path:
        click.echo("data_source.local_path is required", err=True)
        sys.exit(1)

    input_dir = Path(config.data_source.local_path)
    if not input_dir.exists():
        click.echo(f"Data directory not found: {input_dir}", err=True)
        sys.exit(1)

    click.echo(f"Loading simulation results from {input_dir}")
    click.echo(
        f"Using: {config.costing.team.devs} devs, "
        f"{config.costing.costs.labor_rate_per_hour} EUR/hour"
    )
    click.echo("\nRunning cost analysis...")

    # Execute core analysis
    summaries = execute_cost_analysis(config.costing, input_dir)

    if not summaries:
        click.echo("No simulation results found!", err=True)
        sys.exit(1)

    # Print summary
    click.echo("\n" + "=" * 50)
    click.echo("COST ANALYSIS COMPLETE")
    click.echo("=" * 50)
    for slot_config, summary in summaries.items():
        if isinstance(summary, dict) and "cost" in summary:
            click.echo(f"\nSlot {slot_config}:")
            click.echo(f"  Duration P85: {summary['duration']['p85']:.0f} days")
            click.echo(f"  Cost P85: {summary['cost']['p85']:,.0f} EUR")
            click.echo(f"  Break-even: {summary['break_even_rate']['p85']:.2f} EUR/hour")
            click.echo(f"  Max safe discount: {summary['max_safe_discount']}%")

    click.echo(f"\nResults saved to: {input_dir}")


def find_simulation_results(path: Path) -> dict[str, pd.DataFrame]:
    """Find and load all simulation result CSVs in a directory."""
    import pandas as pd

    results: dict[str, pd.DataFrame] = {}

    for csv_file in path.glob("simulation_results_*.csv"):
        slot = csv_file.stem.replace("simulation_results_", "")
        try:
            df = pd.read_csv(csv_file)
            if "duration" in df.columns:
                results[slot] = df
                logger.info("Loaded %s with %d runs", csv_file.name, len(df))
        except Exception as e:
            logger.warning("Failed to load %s: %s", csv_file, e)

    generic = path / "simulation_results.csv"
    if generic.exists() and not results:
        try:
            df = pd.read_csv(generic)
            if "duration" in df.columns:
                results["1"] = df
                logger.info("Loaded %s with %d runs", generic.name, len(df))
        except Exception as e:
            logger.warning("Failed to load %s: %s", generic, e)

    return results


def start_server(config: ViewerConfig, *, stakeholder_mode: bool = False) -> None:
    """Start the web dashboard server."""
    import os

    import uvicorn

    # Set environment for the app to read
    os.environ["DSM_VIEWER_CONFIG"] = str(config.model_dump_json())
    os.environ["DSM_STAKEHOLDER_MODE"] = "1" if stakeholder_mode else "0"

    if stakeholder_mode:
        click.echo("Running in stakeholder mode (internal data hidden)")

    # Resolve data source path
    if config.data_source.type == "local" and config.data_source.local_path:
        input_dir = Path(config.data_source.local_path).absolute()
        os.environ["DSM_INPUT_DIR"] = str(input_dir)
        click.echo(f"Data source: {input_dir}")
    elif config.data_source.type == "gdrive":
        # Ensure ADC is configured, auto-login if needed
        from dsm_viewer.gdrive import ensure_adc_configured

        if not ensure_adc_configured(auto_login=True):
            click.echo("Google Drive authentication failed or was cancelled.", err=True)
            sys.exit(1)

        os.environ["DSM_GDRIVE_FOLDER_ID"] = config.data_source.gdrive_folder_id or ""
        click.echo(f"Data source: Google Drive (folder: {config.data_source.gdrive_folder_id})")
        click.echo("Using Application Default Credentials (ADC)")
    else:
        click.echo("No data source configured", err=True)
        sys.exit(1)

    server = config.server

    # Find available port (auto-increment if configured port is in use)
    from dsm_viewer.web import find_available_port

    try:
        actual_port = find_available_port(server.port, max_attempts=10)
        if actual_port != server.port:
            click.echo(
                f"Port {server.port} is in use, using port {actual_port} instead",
                err=True,
            )
    except RuntimeError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    click.echo(f"Starting DSM Viewer at http://{server.host}:{actual_port}")

    uvicorn.run(
        "dsm_viewer.web:create_app",
        factory=True,
        host=server.host,
        port=actual_port,
        reload=server.reload,
    )


if __name__ == "__main__":
    main()
