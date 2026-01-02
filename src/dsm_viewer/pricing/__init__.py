"""Pricing module for DSM Viewer.

Converts cost analysis into actionable pricing recommendations.
"""

from dsm_viewer.pricing.calculator import (
    PriceAnalysis,
    PricingConstraints,
    PricingRecommendation,
    analyze_price,
    compare_prices,
    find_price_for_margin,
    find_safe_price,
    generate_price_range,
    recommend_prices,
)
from dsm_viewer.pricing.reports import (
    format_pricing_report,
    generate_detailed_analysis,
    generate_price_comparison_table,
    generate_pricing_html,
    generate_recommendation_summary,
    save_pricing_html,
    save_pricing_json,
)

__all__ = [
    "PriceAnalysis",
    "PricingConstraints",
    "PricingRecommendation",
    "analyze_price",
    "compare_prices",
    "find_price_for_margin",
    "find_safe_price",
    "format_pricing_report",
    "generate_detailed_analysis",
    "generate_price_comparison_table",
    "generate_price_range",
    "generate_pricing_html",
    "generate_recommendation_summary",
    "recommend_prices",
    "save_pricing_html",
    "save_pricing_json",
]
