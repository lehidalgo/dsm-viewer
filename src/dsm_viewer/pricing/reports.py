"""Report generation for pricing analysis.

Generates formatted tables, JSON, and HTML outputs for pricing recommendations.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsm_viewer.pricing.calculator import PriceAnalysis, PricingRecommendation


def format_currency(value: float, symbol: str = "€") -> str:
    """Format value as currency with thousands separator."""
    return f"{symbol}{value:,.0f}"


def format_percent(value: float) -> str:
    """Format value as percentage."""
    return f"{value * 100:.1f}%"


def generate_price_comparison_table(
    analyses: list[PriceAnalysis],
    optimal_price: float | None = None,
) -> str:
    """Generate ASCII table comparing multiple prices.

    Args:
        analyses: List of PriceAnalysis objects to compare.
        optimal_price: Optional price to mark as optimal.

    Returns:
        Formatted ASCII table string.
    """
    if not analyses:
        return "No price analyses provided."

    # Header
    lines = [
        "┌─────────────┬───────────┬───────────┬───────────┬──────────┬───────────┐",
        "│    Price    │ Profit P50│ Profit P85│ Margin P15│ Loss Risk│ Assessment│",
        "├─────────────┼───────────┼───────────┼───────────┼──────────┼───────────┤",
    ]

    for analysis in analyses:
        # Mark optimal price with star
        marker = " *" if optimal_price and abs(analysis.price - optimal_price) < 1 else ""
        emoji = analysis.assessment_emoji

        price_str = f"{format_currency(analysis.price)}{marker}"
        profit_p50 = format_currency(analysis.profit_p50)
        profit_p85 = format_currency(analysis.profit_p85)
        margin_p15 = format_percent(analysis.margin_p15)
        loss_risk = format_percent(analysis.loss_probability)
        assessment = f"{emoji} {analysis.assessment[:8]}"

        lines.append(
            f"│ {price_str:>11} │ {profit_p50:>9} │ {profit_p85:>9} │"
            f" {margin_p15:>9} │ {loss_risk:>8} │ {assessment:<9} │"
        )

    lines.append("└─────────────┴───────────┴───────────┴───────────┴──────────┴───────────┘")

    # Legend
    lines.extend(
        [
            "",
            "Legend:",
            "  * = Optimal price (best risk/reward balance)",
            "  P50/P85 = Median/85th percentile outcomes",
            "  P15 = Worst-case (15th percentile) margin",
            "  Assessment: conservative < recommended < acceptable < high_risk < too_risky",
        ]
    )

    return "\n".join(lines)


def generate_recommendation_summary(recommendation: PricingRecommendation) -> str:
    """Generate summary text for pricing recommendation.

    Args:
        recommendation: PricingRecommendation object.

    Returns:
        Formatted summary string.
    """
    lines = [
        "=" * 60,
        "PRICING RECOMMENDATION SUMMARY",
        "=" * 60,
        "",
        "COST BASIS",
        "-" * 40,
        f"  Cost P50 (median):     {format_currency(recommendation.cost_p50)}",
        f"  Cost P85 (likely max): {format_currency(recommendation.cost_p85)}",
        f"  Cost P95 (worst case): {format_currency(recommendation.cost_p95)}",
        f"  Total Hours P85:       {recommendation.total_hours_p85:.0f} hours",
        "",
        "RECOMMENDED PRICES",
        "-" * 40,
        f"  Minimum Viable:  {format_currency(recommendation.minimum_viable)}",
        "    (break-even at P85 cost)",
        "",
        f"  Safe Price:      {format_currency(recommendation.safe_price)}",
        f"    (max {recommendation.constraints.max_loss_risk * 100:.0f}% loss risk)",
        "",
        f"  Target Price:    {format_currency(recommendation.target_price)}",
        f"    ({recommendation.constraints.target_margin * 100:.0f}% margin target)",
        "",
        f"  Optimal Price:   {format_currency(recommendation.optimal_price)}",
        "    (best risk/reward balance)",
        "",
        "=" * 60,
    ]

    return "\n".join(lines)


def generate_detailed_analysis(analysis: PriceAnalysis) -> str:
    """Generate detailed breakdown for a single price point.

    Args:
        analysis: PriceAnalysis object.

    Returns:
        Formatted detailed analysis string.
    """
    lines = [
        f"PRICE ANALYSIS: {format_currency(analysis.price)}",
        "-" * 50,
        "",
        "Profit Distribution:",
        f"  Expected (mean):    {format_currency(analysis.profit_expected)}",
        f"  P15 (worst case):   {format_currency(analysis.profit_p15)}",
        f"  P50 (median):       {format_currency(analysis.profit_p50)}",
        f"  P85 (good case):    {format_currency(analysis.profit_p85)}",
        "",
        "Margin Analysis:",
        f"  Expected margin:    {format_percent(analysis.margin_expected)}",
        f"  P15 margin:         {format_percent(analysis.margin_p15)}",
        "",
        "Risk Assessment:",
        f"  Loss probability:   {format_percent(analysis.loss_probability)}",
        f"  Expected loss:      {format_currency(analysis.loss_amount_if_loss)}"
        if analysis.loss_amount_if_loss > 0
        else "  Expected loss:      N/A",
        "",
        f"  Assessment: {analysis.assessment_emoji} {analysis.assessment.upper()}",
        "",
    ]

    return "\n".join(lines)


def save_pricing_json(
    recommendation: PricingRecommendation,
    output_path: Path,
) -> None:
    """Save pricing recommendation to JSON file.

    Args:
        recommendation: PricingRecommendation object.
        output_path: Path to save JSON file.
    """
    data = recommendation.to_dict()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w") as f:
        json.dump(data, f, indent=2)


def generate_pricing_html(
    recommendation: PricingRecommendation,
    title: str = "Pricing Analysis",
) -> str:
    """Generate interactive HTML report for pricing.

    Args:
        recommendation: PricingRecommendation object.
        title: Report title.

    Returns:
        HTML string.
    """
    # Build table rows
    rows_html = []
    for analysis in recommendation.analyses:
        is_optimal = abs(analysis.price - recommendation.optimal_price) < 1
        row_class = "optimal" if is_optimal else ""

        rows_html.append(f"""
        <tr class="{row_class}">
            <td class="price">{format_currency(analysis.price)}{" *" if is_optimal else ""}</td>
            <td class="profit">{format_currency(analysis.profit_p50)}</td>
            <td class="profit">{format_currency(analysis.profit_p85)}</td>
            <td class="margin">{format_percent(analysis.margin_expected)}</td>
            <td class="margin">{format_percent(analysis.margin_p15)}</td>
            <td class="risk">{format_percent(analysis.loss_probability)}</td>
            <td class="assessment">{analysis.assessment_emoji} {analysis.assessment}</td>
        </tr>
        """)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }}
        h1, h2 {{ color: #333; }}
        .summary-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .card h3 {{
            margin: 0 0 10px 0;
            color: #666;
            font-size: 14px;
            text-transform: uppercase;
        }}
        .card .value {{
            font-size: 28px;
            font-weight: bold;
            color: #333;
        }}
        .card .subtitle {{
            font-size: 12px;
            color: #999;
            margin-top: 5px;
        }}
        .card.optimal .value {{ color: #2e7d32; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        th, td {{
            padding: 12px 16px;
            text-align: right;
            border-bottom: 1px solid #eee;
        }}
        th {{
            background: #333;
            color: white;
            font-weight: 500;
            text-transform: uppercase;
            font-size: 12px;
        }}
        tr:hover {{ background: #f9f9f9; }}
        tr.optimal {{
            background: #e8f5e9;
            font-weight: bold;
        }}
        tr.optimal:hover {{ background: #c8e6c9; }}
        .price {{ text-align: left; font-weight: 500; }}
        .assessment {{ text-align: left; }}
        .legend {{
            margin-top: 20px;
            padding: 15px;
            background: white;
            border-radius: 8px;
            font-size: 14px;
            color: #666;
        }}
    </style>
</head>
<body>
    <h1>{title}</h1>

    <h2>Cost Basis</h2>
    <div class="summary-cards">
        <div class="card">
            <h3>Cost P50</h3>
            <div class="value">{format_currency(recommendation.cost_p50)}</div>
            <div class="subtitle">Median cost estimate</div>
        </div>
        <div class="card">
            <h3>Cost P85</h3>
            <div class="value">{format_currency(recommendation.cost_p85)}</div>
            <div class="subtitle">Likely maximum</div>
        </div>
        <div class="card">
            <h3>Cost P95</h3>
            <div class="value">{format_currency(recommendation.cost_p95)}</div>
            <div class="subtitle">Worst case</div>
        </div>
        <div class="card">
            <h3>Hours P85</h3>
            <div class="value">{recommendation.total_hours_p85:.0f}</div>
            <div class="subtitle">Total hours</div>
        </div>
    </div>

    <h2>Recommended Prices</h2>
    <div class="summary-cards">
        <div class="card">
            <h3>Minimum Viable</h3>
            <div class="value">{format_currency(recommendation.minimum_viable)}</div>
            <div class="subtitle">Break-even at P85</div>
        </div>
        <div class="card">
            <h3>Safe Price</h3>
            <div class="value">{format_currency(recommendation.safe_price)}</div>
            <div class="subtitle">Max {recommendation.constraints.max_loss_risk * 100:.0f}% loss risk</div>
        </div>
        <div class="card">
            <h3>Target Price</h3>
            <div class="value">{format_currency(recommendation.target_price)}</div>
            <div class="subtitle">{recommendation.constraints.target_margin * 100:.0f}% margin target</div>
        </div>
        <div class="card optimal">
            <h3>Optimal Price</h3>
            <div class="value">{format_currency(recommendation.optimal_price)}</div>
            <div class="subtitle">Best risk/reward</div>
        </div>
    </div>

    <h2>Price Comparison</h2>
    <table>
        <thead>
            <tr>
                <th style="text-align: left">Price</th>
                <th>Profit P50</th>
                <th>Profit P85</th>
                <th>Margin Exp.</th>
                <th>Margin P15</th>
                <th>Loss Risk</th>
                <th style="text-align: left">Assessment</th>
            </tr>
        </thead>
        <tbody>
            {"".join(rows_html)}
        </tbody>
    </table>

    <div class="legend">
        <strong>Legend:</strong>
        * = Optimal price |
        P50/P85 = Median/85th percentile |
        P15 = Worst-case (15th percentile) |
        Assessment levels: conservative &lt; recommended &lt; acceptable &lt; high_risk &lt; too_risky
    </div>
</body>
</html>"""

    return html


def save_pricing_html(
    recommendation: PricingRecommendation,
    output_path: Path,
    title: str = "Pricing Analysis",
) -> None:
    """Save pricing HTML report to file.

    Args:
        recommendation: PricingRecommendation object.
        output_path: Path to save HTML file.
        title: Report title.
    """
    html = generate_pricing_html(recommendation, title)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w") as f:
        f.write(html)


def format_pricing_report(
    recommendation: PricingRecommendation,
    detailed: bool = False,
) -> str:
    """Format complete pricing report as string.

    Args:
        recommendation: PricingRecommendation object.
        detailed: If True, include detailed analysis for each price.

    Returns:
        Formatted report string.
    """
    parts = [
        generate_recommendation_summary(recommendation),
        "",
        generate_price_comparison_table(
            recommendation.analyses,
            optimal_price=recommendation.optimal_price,
        ),
    ]

    if detailed:
        parts.extend(
            [
                "",
                "=" * 60,
                "DETAILED PRICE ANALYSES",
                "=" * 60,
            ]
        )
        for analysis in recommendation.analyses:
            parts.extend(["", generate_detailed_analysis(analysis)])

    return "\n".join(parts)
