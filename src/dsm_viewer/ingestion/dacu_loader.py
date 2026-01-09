"""DACU data loader.

Parses all DACU methodology outputs: cost analysis, DSM graph, discount viability,
and pricing analysis.
"""

from __future__ import annotations

import csv
import json
import logging
from datetime import datetime
from pathlib import Path

from .schema import (
    AnalysisMetadata,
    CostConfig,
    DACUData,
    DiscountScenario,
    DSMGraph,
    DSMNode,
    DSMStats,
    PERTDistribution,
    PriceAnalysis,
    PricingAnalysis,
    PricingConfig,
    SlotCostAnalysis,
    TeamConfig,
)

logger = logging.getLogger(__name__)


def _read_json(path: Path) -> dict | list | None:
    """Read JSON file and return parsed data."""
    if not path.exists():
        logger.debug(f"JSON file not found: {path}")
        return None

    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        logger.warning(f"Error reading JSON {path}: {e}")
        return None


def _read_csv(path: Path) -> list[dict[str, str]]:
    """Read CSV file and return list of row dictionaries."""
    if not path.exists():
        logger.debug(f"CSV file not found: {path}")
        return []

    try:
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            return list(reader)
    except (csv.Error, UnicodeDecodeError) as e:
        logger.warning(f"Error reading CSV {path}: {e}")
        return []


def _parse_float(value: str | float | None, default: float = 0.0) -> float:
    """Parse float from string or number with default."""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value) if value and str(value).strip() else default
    except (ValueError, TypeError):
        return default


def _parse_bool(value: str | bool) -> bool:
    """Parse boolean from string or bool."""
    if isinstance(value, bool):
        return value
    return str(value).lower() in ("true", "yes", "1", "y")


class DACULoader:
    """Loads and parses DACU methodology data."""

    def __init__(self, base_path: Path) -> None:
        """Initialize loader with base path.

        Args:
            base_path: Path to DACU data directory.
        """
        self.base_path = Path(base_path)

    def load(self) -> DACUData:
        """Load all DACU data.

        Returns:
            Complete DACUData object.
        """
        return DACUData(
            metadata=self._load_metadata(),
            cost_analysis=self._load_cost_analysis(),
            dsm_graph=self._load_dsm_graph(),
            discount_viability=self._load_discount_viability(),
            pricing_analysis=self._load_pricing_analysis(),
        )

    def _load_metadata(self) -> AnalysisMetadata:
        """Load analysis metadata from analysis_metadata.json."""
        data = _read_json(self.base_path / "analysis_metadata.json")
        if not data or not isinstance(data, dict):
            return AnalysisMetadata()

        try:
            # Parse timestamp
            timestamp = None
            if data.get("timestamp"):
                try:
                    timestamp = datetime.fromisoformat(data["timestamp"])
                except (ValueError, TypeError):
                    pass

            # Parse input info
            input_info = data.get("input", {})

            return AnalysisMetadata(
                analysis_type=data.get("analysis_type", "dsm_analysis"),
                timestamp=timestamp,
                input_path=input_info.get("original_path", ""),
                input_filename=input_info.get("filename", ""),
                output_directory=data.get("output_directory", ""),
                config=data.get("config", {}),
            )
        except Exception as e:
            logger.warning(f"Error parsing analysis metadata: {e}")
            return AnalysisMetadata()

    def _load_cost_analysis(self) -> dict[str, SlotCostAnalysis]:
        """Load cost analysis from cost_analysis.json."""
        data = _read_json(self.base_path / "cost_analysis.json")
        if not data or not isinstance(data, dict):
            return {}

        cost_analysis: dict[str, SlotCostAnalysis] = {}

        for slot_id, slot_data in data.items():
            try:
                cost_analysis[slot_id] = self._parse_slot_cost(slot_id, slot_data)
            except Exception as e:
                logger.warning(f"Error parsing cost analysis for slot {slot_id}: {e}")

        logger.info(f"Loaded cost analysis for {len(cost_analysis)} slot configs")
        return cost_analysis

    def _parse_slot_cost(self, slot_id: str, data: dict) -> SlotCostAnalysis:
        """Parse a single slot cost analysis entry."""
        # Parse PERT distributions
        duration = data.get("duration", {})
        cost = data.get("cost", {})
        break_even = data.get("break_even_rate", {})

        # Parse team config
        team_data = data.get("team", {})
        team = TeamConfig(
            devs=team_data.get("devs", 3),
            hours_per_week_per_dev=team_data.get("hours_per_week_per_dev", 20.0),
            focus_factor=team_data.get("focus_factor", 0.65),
        )

        # Parse costs config
        costs_data = data.get("costs", {})
        costs = CostConfig(
            labor_rate_per_hour=costs_data.get("labor_rate_per_hour", 10.36),
            fixed_monthly=costs_data.get("fixed_monthly", 700.0),
        )

        # Parse pricing config
        pricing_data = data.get("pricing", {})
        pricing = PricingConfig(
            market_rate=pricing_data.get("market_rate", 67.0),
        )

        return SlotCostAnalysis(
            slot_config=slot_id,
            n_simulations=data.get("n_simulations", 1000),
            duration=PERTDistribution(
                p50=duration.get("p50", 0),
                p85=duration.get("p85", 0),
                p95=duration.get("p95"),
                unit=duration.get("unit", "days"),
            ),
            cost=PERTDistribution(
                p50=cost.get("p50", 0),
                p85=cost.get("p85", 0),
                p95=cost.get("p95"),
                unit=cost.get("unit", "EUR"),
            ),
            break_even_rate=PERTDistribution(
                p50=break_even.get("p50", 0),
                p85=break_even.get("p85", 0),
                p95=break_even.get("p95"),
                unit=break_even.get("unit", "EUR/hour"),
            ),
            max_safe_discount=data.get("max_safe_discount", 0),
            safe_probability_threshold=data.get("safe_probability_threshold", 0.85),
            team=team,
            costs=costs,
            pricing=pricing,
        )

    def _load_dsm_graph(self) -> DSMGraph:
        """Load DSM graph from dsm_relations_clusters.json."""
        data = _read_json(self.base_path / "dsm_relations_clusters.json")
        if not data or not isinstance(data, dict):
            return DSMGraph()

        nodes: list[DSMNode] = []
        clusters: set[str] = set()
        total_dependencies = 0
        feedback_loops = 0

        stories = data.get("stories", [])
        for story in stories:
            try:
                node = self._parse_dsm_node(story)
                nodes.append(node)

                # Track clusters
                if node.cluster:
                    clusters.add(node.cluster)

                # Count dependencies and feedback loops
                total_dependencies += len(node.out_edges)
                if node.in_edges:
                    feedback_loops += 1

            except Exception as e:
                logger.warning(f"Error parsing DSM node: {e}")

        # Calculate coupling density
        n = len(nodes)
        max_edges = n * (n - 1) if n > 1 else 1
        coupling_density = total_dependencies / max_edges if max_edges > 0 else 0

        stats = DSMStats(
            total_tasks=len(nodes),
            total_dependencies=total_dependencies,
            feedback_loops=feedback_loops,
            clusters_count=len(clusters),
            coupling_density=coupling_density,
        )

        logger.info(f"Loaded DSM graph with {len(nodes)} nodes, {len(clusters)} clusters")
        return DSMGraph(
            nodes=nodes,
            clusters=sorted(clusters),
            stats=stats,
        )

    def _parse_dsm_node(self, data: dict) -> DSMNode:
        """Parse a single DSM node from story data."""
        # Parse the combined id (e.g., "T-UAE-FF-01-001 | Design query API...")
        full_id = data.get("id", "")
        parts = full_id.split(" | ", 1)
        task_id = parts[0] if parts else ""
        task_name = parts[1] if len(parts) > 1 else ""

        # Parse metadata for PERT values
        metadata = data.get("metadata", {})

        return DSMNode(
            id=full_id,
            task_id=task_id,
            task_name=task_name,
            optimistic=_parse_float(metadata.get("Optimistic", 1)),
            most_likely=_parse_float(metadata.get("Most_Likely", 2)),
            pessimistic=_parse_float(metadata.get("Pessimistic", 3)),
            cluster=data.get("cluster"),
            color=data.get("color"),
            in_edges=data.get("in", []),
            out_edges=data.get("out", []),
        )

    def _load_discount_viability(self) -> list[DiscountScenario]:
        """Load discount viability from discount_viability.csv."""
        rows = _read_csv(self.base_path / "discount_viability.csv")
        scenarios: list[DiscountScenario] = []

        for row in rows:
            try:
                scenarios.append(
                    DiscountScenario(
                        discount_pct=int(_parse_float(row.get("discount_pct", "0"))),
                        effective_rate=_parse_float(row.get("effective_rate", "0")),
                        revenue_p50=_parse_float(row.get("revenue_p50", "0")),
                        revenue_p85=_parse_float(row.get("revenue_p85", "0")),
                        cost_p50=_parse_float(row.get("cost_p50", "0")),
                        cost_p85=_parse_float(row.get("cost_p85", "0")),
                        margin_p50=_parse_float(row.get("margin_p50", "0")),
                        margin_p85=_parse_float(row.get("margin_p85", "0")),
                        margin_pct_p50=_parse_float(row.get("margin_pct_p50", "0")),
                        profit_probability=_parse_float(row.get("profit_probability", "0")),
                        is_safe=_parse_bool(row.get("is_safe", "False")),
                        slot_config=row.get("slot_config", ""),
                    )
                )
            except Exception as e:
                logger.warning(f"Error parsing discount scenario: {e}")

        logger.info(f"Loaded {len(scenarios)} discount scenarios")
        return scenarios

    def _load_pricing_analysis(self) -> dict[str, PricingAnalysis]:
        """Load pricing analysis from pricing_*/pricing_analysis.json files."""
        pricing_analysis: dict[str, PricingAnalysis] = {}

        # Find all pricing directories
        for pricing_dir in sorted(self.base_path.glob("pricing_*")):
            if not pricing_dir.is_dir():
                continue

            slot_id = pricing_dir.name.replace("pricing_", "")
            pricing_file = pricing_dir / "pricing_analysis.json"

            data = _read_json(pricing_file)
            if not data or not isinstance(data, dict):
                continue

            try:
                pricing_analysis[slot_id] = self._parse_pricing_analysis(data)
            except Exception as e:
                logger.warning(f"Error parsing pricing for slot {slot_id}: {e}")

        logger.info(f"Loaded pricing analysis for {len(pricing_analysis)} slots")
        return pricing_analysis

    def _parse_pricing_analysis(self, data: dict) -> PricingAnalysis:
        """Parse pricing analysis data."""
        # Parse price analyses
        price_analyses: list[PriceAnalysis] = []
        for analysis in data.get("price_analyses", []):
            price_analyses.append(
                PriceAnalysis(
                    price=analysis.get("price", 0),
                    cost_p85=analysis.get("cost_p85", 0),
                    total_hours_p85=analysis.get("total_hours_p85", 0),
                    profit_expected=analysis.get("profit_expected", 0),
                    profit_p15=analysis.get("profit_p15", 0),
                    profit_p50=analysis.get("profit_p50", 0),
                    profit_p85=analysis.get("profit_p85", 0),
                    margin_expected=analysis.get("margin_expected", 0),
                    margin_p15=analysis.get("margin_p15", 0),
                    loss_probability=analysis.get("loss_probability", 0),
                    loss_amount_if_loss=analysis.get("loss_amount_if_loss", 0),
                )
            )

        return PricingAnalysis(
            cost_basis=data.get("cost_basis", {}),
            recommended_prices=data.get("recommended_prices", {}),
            price_analyses=price_analyses,
            constraints=data.get("constraints", {}),
        )


def load_dacu(base_path: str | Path) -> DACUData:
    """Convenience function to load DACU data.

    Args:
        base_path: Path to DACU data directory.

    Returns:
        Complete DACUData object.
    """
    loader = DACULoader(Path(base_path))
    return loader.load()
