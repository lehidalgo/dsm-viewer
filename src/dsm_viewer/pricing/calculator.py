"""Core pricing calculations for DSM Planning.

Converts cost distributions into pricing recommendations and analysis.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

# Pricing calculation constants
DEFAULT_PRICE_PRECISION = 100.0  # EUR - default search precision
PRICE_ROUNDING_GRANULARITY = 500  # EUR - round prices to nearest 500
MAX_PRICE_MULTIPLIER = 1.5  # Multiplier above P99 cost for price search ceiling


@dataclass
class PriceAnalysis:
    """Analysis results for a single price point."""

    price: float
    cost_p85: float
    total_hours_p85: float

    # Profit metrics
    profit_expected: float
    profit_p15: float  # Worst case (15th percentile)
    profit_p50: float
    profit_p85: float

    # Margin metrics
    margin_expected: float
    margin_p15: float

    # Risk metrics
    loss_probability: float
    loss_amount_if_loss: float  # Expected loss when loss occurs

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "price": round(self.price, 2),
            "cost_p85": round(self.cost_p85, 2),
            "total_hours_p85": round(self.total_hours_p85, 2),
            "profit_expected": round(self.profit_expected, 2),
            "profit_p15": round(self.profit_p15, 2),
            "profit_p50": round(self.profit_p50, 2),
            "profit_p85": round(self.profit_p85, 2),
            "margin_expected": round(self.margin_expected * 100, 1),
            "margin_p15": round(self.margin_p15 * 100, 1),
            "loss_probability": round(self.loss_probability * 100, 1),
            "loss_amount_if_loss": round(self.loss_amount_if_loss, 2),
        }

    @property
    def assessment(self) -> str:
        """Return risk assessment label."""
        if self.loss_probability > 0.20:
            return "too_risky"
        if self.loss_probability > 0.10:
            return "high_risk"
        if self.loss_probability > 0.05:
            return "acceptable"
        if self.loss_probability > 0.02:
            return "recommended"
        return "conservative"

    @property
    def assessment_emoji(self) -> str:
        """Return emoji for assessment."""
        mapping = {
            "too_risky": "\u26d4",  # No entry
            "high_risk": "\u26a0\ufe0f",  # Warning
            "acceptable": "\u2713",  # Check
            "recommended": "\u2605",  # Star
            "conservative": "\u2713",  # Check
        }
        return mapping.get(self.assessment, "")


@dataclass
class PricingConstraints:
    """Constraints for pricing optimization."""

    target_margin: float = 0.30  # 30% default
    max_loss_risk: float = 0.05  # 5% max loss probability
    min_price: float | None = None
    max_price: float | None = None


@dataclass
class PricingRecommendation:
    """Complete pricing recommendation with multiple options."""

    # Cost basis
    cost_p50: float
    cost_p85: float
    cost_p95: float
    total_hours_p85: float

    # Key prices
    minimum_viable: float  # Break-even at P85
    safe_price: float  # Max loss risk threshold
    target_price: float  # Target margin price
    optimal_price: float  # Best balance

    # Analysis for recommended prices
    analyses: list[PriceAnalysis] = field(default_factory=list)

    # Constraints used
    constraints: PricingConstraints = field(default_factory=PricingConstraints)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "cost_basis": {
                "p50": round(self.cost_p50, 2),
                "p85": round(self.cost_p85, 2),
                "p95": round(self.cost_p95, 2),
                "total_hours_p85": round(self.total_hours_p85, 2),
            },
            "recommended_prices": {
                "minimum_viable": round(self.minimum_viable, 2),
                "safe_price": round(self.safe_price, 2),
                "target_price": round(self.target_price, 2),
                "optimal_price": round(self.optimal_price, 2),
            },
            "price_analyses": [a.to_dict() for a in self.analyses],
            "constraints": {
                "target_margin": self.constraints.target_margin,
                "max_loss_risk": self.constraints.max_loss_risk,
            },
        }


def analyze_price(
    price: float,
    cost_distribution: np.ndarray,
    hours_distribution: np.ndarray,
) -> PriceAnalysis:
    """Analyze a single price point against cost distribution.

    Args:
        price: The price to analyze.
        cost_distribution: Array of total costs from Monte Carlo simulation.
        hours_distribution: Array of total hours from Monte Carlo simulation.

    Returns:
        PriceAnalysis with profit, margin, and risk metrics.
    """
    if price <= 0:
        raise ValueError("Price must be positive")

    # Calculate profit distribution
    profit_distribution = price - cost_distribution
    margin_distribution = profit_distribution / price

    # Calculate loss metrics
    losses = profit_distribution[profit_distribution < 0]
    loss_probability = len(losses) / len(profit_distribution)
    loss_amount_if_loss = float(np.mean(np.abs(losses))) if len(losses) > 0 else 0.0

    return PriceAnalysis(
        price=price,
        cost_p85=float(np.percentile(cost_distribution, 85)),
        total_hours_p85=float(np.percentile(hours_distribution, 85)),
        profit_expected=float(np.mean(profit_distribution)),
        profit_p15=float(np.percentile(profit_distribution, 15)),
        profit_p50=float(np.percentile(profit_distribution, 50)),
        profit_p85=float(np.percentile(profit_distribution, 85)),
        margin_expected=float(np.mean(margin_distribution)),
        margin_p15=float(np.percentile(margin_distribution, 15)),
        loss_probability=loss_probability,
        loss_amount_if_loss=loss_amount_if_loss,
    )


def find_price_for_margin(
    target_margin: float,
    cost_p85: float,
) -> float:
    """Find price that achieves target margin at P85 cost.

    Args:
        target_margin: Target margin as decimal (0.30 = 30%).
        cost_p85: 85th percentile of cost distribution.

    Returns:
        Price that achieves target margin.
    """
    if target_margin >= 1.0:
        raise ValueError("Target margin must be less than 100%")
    if target_margin < 0:
        raise ValueError("Target margin must be non-negative")

    return cost_p85 / (1 - target_margin)


def find_safe_price(
    max_loss_risk: float,
    cost_distribution: np.ndarray,
    hours_distribution: np.ndarray,
    precision: float = DEFAULT_PRICE_PRECISION,
) -> float:
    """Find minimum price with loss probability <= max_loss_risk.

    Uses binary search to find the lowest price that meets the risk threshold.

    Args:
        max_loss_risk: Maximum acceptable loss probability (0.05 = 5%).
        cost_distribution: Array of total costs from Monte Carlo simulation.
        hours_distribution: Array of total hours from Monte Carlo simulation.
        precision: Price precision for search (default €100).

    Returns:
        Minimum price meeting the risk constraint.
    """
    # Set search bounds
    min_price = float(np.percentile(cost_distribution, 50))  # P50 cost
    max_price = float(np.percentile(cost_distribution, 99)) * MAX_PRICE_MULTIPLIER

    # Binary search for minimum safe price
    while max_price - min_price > precision:
        mid_price = (min_price + max_price) / 2
        analysis = analyze_price(mid_price, cost_distribution, hours_distribution)

        if analysis.loss_probability <= max_loss_risk:
            max_price = mid_price
        else:
            min_price = mid_price

    # Round up to precision
    return np.ceil(max_price / precision) * precision


def compare_prices(
    prices: list[float],
    cost_distribution: np.ndarray,
    hours_distribution: np.ndarray,
) -> list[PriceAnalysis]:
    """Compare multiple prices side-by-side.

    Args:
        prices: List of prices to analyze.
        cost_distribution: Array of total costs from Monte Carlo simulation.
        hours_distribution: Array of total hours from Monte Carlo simulation.

    Returns:
        List of PriceAnalysis for each price, sorted by price.
    """
    analyses = [analyze_price(p, cost_distribution, hours_distribution) for p in sorted(prices)]
    return analyses


def generate_price_range(
    cost_p85: float,
    num_prices: int = 6,
    margin_range: tuple[float, float] = (0.05, 0.50),
) -> list[float]:
    """Generate a range of prices to analyze based on margins.

    Args:
        cost_p85: 85th percentile of cost distribution.
        num_prices: Number of prices to generate.
        margin_range: Tuple of (min_margin, max_margin).

    Returns:
        List of prices spanning the margin range.
    """
    min_margin, max_margin = margin_range
    margins = np.linspace(min_margin, max_margin, num_prices)
    prices = [find_price_for_margin(m, cost_p85) for m in margins]
    # Round to nice numbers
    return [round(p / PRICE_ROUNDING_GRANULARITY) * PRICE_ROUNDING_GRANULARITY for p in prices]


def recommend_prices(
    cost_distribution: np.ndarray,
    hours_distribution: np.ndarray,
    constraints: PricingConstraints | None = None,
) -> PricingRecommendation:
    """Generate complete pricing recommendations.

    Args:
        cost_distribution: Array of total costs from Monte Carlo simulation.
        hours_distribution: Array of total hours from Monte Carlo simulation.
        constraints: Pricing constraints (uses defaults if None).

    Returns:
        PricingRecommendation with all pricing options and analyses.
    """
    if constraints is None:
        constraints = PricingConstraints()

    # Calculate cost percentiles
    cost_p50 = float(np.percentile(cost_distribution, 50))
    cost_p85 = float(np.percentile(cost_distribution, 85))
    cost_p95 = float(np.percentile(cost_distribution, 95))
    hours_p85 = float(np.percentile(hours_distribution, 85))

    # Calculate key prices
    minimum_viable = cost_p85  # Break-even at P85
    safe_price = find_safe_price(constraints.max_loss_risk, cost_distribution, hours_distribution)
    target_price = find_price_for_margin(constraints.target_margin, cost_p85)

    # Optimal price: balance between margin and risk
    # Use safe price if target is too risky, otherwise use target
    target_analysis = analyze_price(target_price, cost_distribution, hours_distribution)
    if target_analysis.loss_probability <= constraints.max_loss_risk:
        optimal_price = target_price
    else:
        optimal_price = safe_price

    # Generate range of prices to analyze
    prices_to_analyze = generate_price_range(cost_p85)

    # Ensure key prices are included
    for key_price in [minimum_viable, safe_price, target_price, optimal_price]:
        rounded = round(key_price / PRICE_ROUNDING_GRANULARITY) * PRICE_ROUNDING_GRANULARITY
        if rounded not in prices_to_analyze:
            prices_to_analyze.append(rounded)

    prices_to_analyze = sorted(set(prices_to_analyze))

    # Analyze all prices
    analyses = compare_prices(prices_to_analyze, cost_distribution, hours_distribution)

    return PricingRecommendation(
        cost_p50=cost_p50,
        cost_p85=cost_p85,
        cost_p95=cost_p95,
        total_hours_p85=hours_p85,
        minimum_viable=minimum_viable,
        safe_price=safe_price,
        target_price=target_price,
        optimal_price=optimal_price,
        analyses=analyses,
        constraints=constraints,
    )
