"""Cost estimation visualization functions."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

logger = logging.getLogger(__name__)


def plot_cost_distribution(
    costs_df: pd.DataFrame,
    slot_config: str,
    output_path: Path | None = None,
) -> go.Figure:
    """Plot cost distribution with P50/P85/P95 markers.

    Args:
        costs_df: DataFrame from calculate_costs().
        slot_config: String describing the slot configuration.
        output_path: Optional path to save HTML file.

    Returns:
        Plotly figure.
    """
    costs = costs_df["min_total_cost"].values
    p50 = np.percentile(costs, 50)
    p85 = np.percentile(costs, 85)
    p95 = np.percentile(costs, 95)

    fig = go.Figure()

    # Histogram
    fig.add_trace(
        go.Histogram(
            x=costs,
            nbinsx=50,
            name="Cost Distribution",
            marker_color="steelblue",
            opacity=0.7,
        )
    )

    # Percentile lines
    for pval, pname, color in [(p50, "P50", "green"), (p85, "P85", "orange"), (p95, "P95", "red")]:
        fig.add_vline(
            x=pval,
            line_dash="dash",
            line_color=color,
            annotation_text=f"{pname}: {pval:.0f} EUR",
            annotation_position="top",
        )

    fig.update_layout(
        title=f"Cost Distribution - Slot {slot_config}",
        xaxis_title="Total Cost (EUR)",
        yaxis_title="Frequency",
        showlegend=False,
        template="plotly_white",
    )

    if output_path:
        fig.write_html(
            output_path,
            include_plotlyjs="cdn",
            full_html=True,
            config={"responsive": True},
        )
        logger.info("Saved cost distribution to %s", output_path)

    return fig


def plot_break_even_chart(
    costs_df: pd.DataFrame,
    market_rate: float,
    slot_config: str,
    output_path: Path | None = None,
) -> go.Figure:
    """Plot break-even rate analysis.

    Args:
        costs_df: DataFrame from calculate_costs().
        market_rate: Reference market rate (EUR/hour).
        slot_config: String describing the slot configuration.
        output_path: Optional path to save HTML file.

    Returns:
        Plotly figure.
    """
    break_even = costs_df["break_even_rate"].values
    p50 = np.percentile(break_even, 50)
    p85 = np.percentile(break_even, 85)
    p95 = np.percentile(break_even, 95)

    fig = go.Figure()

    # Break-even distribution
    fig.add_trace(
        go.Histogram(
            x=break_even,
            nbinsx=40,
            name="Break-even Rate",
            marker_color="lightblue",
            opacity=0.7,
        )
    )

    # Market rate line
    fig.add_vline(
        x=market_rate,
        line_dash="solid",
        line_color="darkgreen",
        line_width=3,
        annotation_text=f"Market Rate: {market_rate:.0f} EUR/h",
        annotation_position="top right",
    )

    # Percentile lines
    for pval, pname, color in [(p50, "P50", "blue"), (p85, "P85", "orange"), (p95, "P95", "red")]:
        fig.add_vline(
            x=pval,
            line_dash="dash",
            line_color=color,
            annotation_text=f"{pname}: {pval:.2f}",
            annotation_position="top left",
        )

    # Add shaded loss zone (above market rate)
    fig.add_vrect(
        x0=market_rate,
        x1=max(break_even) * 1.1,
        fillcolor="red",
        opacity=0.1,
        layer="below",
        line_width=0,
        annotation_text="Loss Zone",
        annotation_position="top right",
    )

    fig.update_layout(
        title=f"Break-Even Rate Analysis - Slot {slot_config}",
        xaxis_title="Break-Even Rate (EUR/hour)",
        yaxis_title="Frequency",
        showlegend=False,
        template="plotly_white",
    )

    if output_path:
        fig.write_html(
            output_path,
            include_plotlyjs="cdn",
            full_html=True,
            config={"responsive": True},
        )
        logger.info("Saved break-even chart to %s", output_path)

    return fig


def plot_discount_heatmap(
    discount_analysis: pd.DataFrame,
    output_path: Path | None = None,
) -> go.Figure:
    """Plot discount viability heatmap.

    Args:
        discount_analysis: DataFrame from analyze_discount_tiers().
        output_path: Optional path to save HTML file.

    Returns:
        Plotly figure.
    """
    # Pivot data if multiple slot configs
    if "slot_config" in discount_analysis.columns:
        pivot = discount_analysis.pivot(
            index="slot_config",
            columns="discount_pct",
            values="profit_probability",
        )
    else:
        # Single slot config
        pivot = discount_analysis.set_index("discount_pct")[["profit_probability"]].T
        pivot.index = ["Default"]

    # Create color scale: red (0) -> yellow (0.5) -> green (1)
    colorscale = [
        [0.0, "rgb(220, 53, 69)"],  # Red - loss
        [0.5, "rgb(255, 193, 7)"],  # Yellow - risky
        [0.85, "rgb(40, 167, 69)"],  # Green - safe
        [1.0, "rgb(25, 135, 84)"],  # Dark green - very safe
    ]

    # Create annotations with percentage values
    annotations = []
    for i, row_label in enumerate(pivot.index):
        for j, col_label in enumerate(pivot.columns):
            val = pivot.iloc[i, j]
            annotations.append(
                {
                    "x": col_label,
                    "y": row_label,
                    "text": f"{val:.0%}",
                    "showarrow": False,
                    "font": {
                        "color": "white" if val < 0.5 or val > 0.85 else "black",
                        "size": 12,
                    },
                }
            )

    fig = go.Figure(
        data=go.Heatmap(
            z=pivot.values,
            x=[f"{d}%" for d in pivot.columns],
            y=pivot.index,
            colorscale=colorscale,
            zmin=0,
            zmax=1,
            colorbar={
                "title": "Profit<br>Probability",
                "tickformat": ".0%",
            },
        )
    )

    fig.update_layout(
        title="Discount Viability Analysis",
        xaxis_title="Discount Tier",
        yaxis_title="Slot Configuration",
        annotations=annotations,
        template="plotly_white",
    )

    if output_path:
        fig.write_html(
            output_path,
            include_plotlyjs="cdn",
            full_html=True,
            config={"responsive": True},
        )
        logger.info("Saved discount heatmap to %s", output_path)

    return fig


def plot_cost_summary(
    summaries: dict[str, dict[str, Any]],
    output_path: Path | None = None,
) -> go.Figure:
    """Plot cost summary across slot configurations.

    Args:
        summaries: Dictionary from run_cost_analysis().
        output_path: Optional path to save HTML file.

    Returns:
        Plotly figure.
    """
    configs = list(summaries.keys())
    cost_p50 = [s["cost"]["p50"] for s in summaries.values()]
    cost_p85 = [s["cost"]["p85"] for s in summaries.values()]
    break_even_p85 = [s["break_even_rate"]["p85"] for s in summaries.values()]
    max_safe_discount = [s["max_safe_discount"] for s in summaries.values()]

    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=[
            "Cost (P50 vs P85)",
            "Break-Even Rate (P85)",
            "Max Safe Discount",
            "Cost P85 vs Max Safe Discount",
        ],
    )

    # Cost P50 vs P85
    fig.add_trace(
        go.Bar(x=configs, y=cost_p50, name="Cost P50", marker_color="steelblue"),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(x=configs, y=cost_p85, name="Cost P85", marker_color="orange"),
        row=1,
        col=1,
    )

    # Break-even rate P85
    fig.add_trace(
        go.Bar(x=configs, y=break_even_p85, name="Break-even P85", marker_color="purple"),
        row=1,
        col=2,
    )

    # Max safe discount
    fig.add_trace(
        go.Bar(
            x=configs,
            y=max_safe_discount,
            name="Max Safe Discount",
            marker_color="green",
            text=[f"{d}%" for d in max_safe_discount],
            textposition="outside",
        ),
        row=2,
        col=1,
    )

    # Cost vs Discount scatter
    fig.add_trace(
        go.Scatter(
            x=cost_p85,
            y=max_safe_discount,
            mode="markers+text",
            text=configs,
            textposition="top center",
            marker={"size": 15, "color": "coral"},
            name="Config",
        ),
        row=2,
        col=2,
    )

    fig.update_layout(
        title="Cost Analysis Summary",
        showlegend=True,
        template="plotly_white",
        height=700,
    )

    fig.update_yaxes(title_text="EUR", row=1, col=1)
    fig.update_yaxes(title_text="EUR/hour", row=1, col=2)
    fig.update_yaxes(title_text="Discount %", row=2, col=1)
    fig.update_yaxes(title_text="Max Safe Discount %", row=2, col=2)
    fig.update_xaxes(title_text="Cost P85 (EUR)", row=2, col=2)

    if output_path:
        fig.write_html(
            output_path,
            include_plotlyjs="cdn",
            full_html=True,
            config={"responsive": True},
        )
        logger.info("Saved cost summary to %s", output_path)

    return fig


def save_all_cost_visualizations(
    costs_by_slot: dict[str, pd.DataFrame],
    discount_analyses: pd.DataFrame,
    summaries: dict[str, dict[str, Any]],
    market_rate: float,
    output_dir: Path,
) -> None:
    """Save all cost visualizations to output directory.

    Args:
        costs_by_slot: Dictionary mapping slot configs to cost DataFrames.
        discount_analyses: Combined discount analysis DataFrame.
        summaries: Dictionary of cost summaries.
        market_rate: Market rate for break-even chart.
        output_dir: Directory to save visualization files.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Per-slot visualizations
    for slot_config, costs_df in costs_by_slot.items():
        safe_name = slot_config.replace("+", "_")

        # Cost distribution
        plot_cost_distribution(
            costs_df,
            slot_config,
            output_dir / f"cost_distribution_{safe_name}.html",
        )

        # Break-even chart
        plot_break_even_chart(
            costs_df,
            market_rate,
            slot_config,
            output_dir / f"break_even_{safe_name}.html",
        )

    # Combined visualizations
    plot_discount_heatmap(
        discount_analyses,
        output_dir / "discount_heatmap.html",
    )

    if len(summaries) > 1:
        plot_cost_summary(
            summaries,
            output_dir / "cost_summary.html",
        )
