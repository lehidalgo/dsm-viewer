"""Overview Dashboard Metrics.

Extracts value-driven metrics for the overview dashboard.
Focuses on stakeholder priorities: time-to-demo, decisions, risks, dependencies.

Phase 2: Added stakeholder-friendly fallbacks and business language translations.
Phase 3: Fixed P50 fallback to use business days (Mon-Fri).
"""

from datetime import datetime, timedelta
from typing import Any


def add_business_days(start_date: datetime, num_days: int) -> datetime:
    """Add business days (Mon-Fri) to a date, skipping weekends.

    Args:
        start_date: The starting date
        num_days: Number of business days to add

    Returns:
        The target date after adding business days
    """
    if num_days <= 0:
        return start_date

    current_date = start_date
    days_added = 0
    while days_added < num_days:
        current_date += timedelta(days=1)
        # weekday() returns 0=Monday, 4=Friday, 5=Saturday, 6=Sunday
        if current_date.weekday() < 5:  # Monday to Friday
            days_added += 1
    return current_date


# Business language translations for DSM metrics
RISK_TRANSLATIONS = {
    "feedback_loops": {
        "high": {
            "title": "Integration Complexity",
            "description": "Multiple interdependent components require careful coordination",
            "mitigation": "Weekly architecture syncs + interface freeze",
        },
        "medium": {
            "title": "Dependencies Need Monitoring",
            "description": "Some cross-team dependencies identified",
            "mitigation": "Daily standups active",
        },
        "low": {
            "title": "Minor Dependencies",
            "description": "Few cross-component dependencies",
            "mitigation": "Standard review process",
        },
    },
    "coupling_density": {
        "high": {
            "title": "Tight Module Coupling",
            "description": "Changes may cascade across components",
            "mitigation": "Interface contracts + staged rollout",
        },
    },
}


def get_first_milestone(features: list[dict[str, Any]] | None) -> dict[str, Any] | None:
    """Get earliest milestone from features with Milestone_Date.

    Args:
        features: List of feature dictionaries

    Returns:
        Dict with date, feature_name, days_remaining, mvp_criteria or None
    """
    if not features:
        return None

    earliest: dict[str, Any] | None = None
    earliest_date: datetime | None = None

    for feature in features:
        # Try various date field names
        date_str = (
            feature.get("milestone_date")
            or feature.get("Milestone_Date")
            or feature.get("Demo_Date")
            or feature.get("demo_date")
            or feature.get("Target_Date")
            or feature.get("target_date")
        )

        if not date_str:
            continue

        try:
            # Parse date string
            if isinstance(date_str, datetime):
                parsed_date = date_str
            elif isinstance(date_str, str):
                # Try common formats
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d"):
                    try:
                        parsed_date = datetime.strptime(date_str, fmt)
                        break
                    except ValueError:
                        continue
                else:
                    continue
            else:
                continue

            # Check if this is the earliest
            if earliest_date is None or parsed_date < earliest_date:
                earliest_date = parsed_date
                earliest = {
                    "date": parsed_date,
                    "feature_name": feature.get("name") or feature.get("Name") or "",
                    "feature_id": feature.get("id") or feature.get("ID") or "",
                    "days_remaining": (parsed_date - datetime.now()).days,
                    "mvp_criteria": feature.get("mvp_criteria")
                    or feature.get("MVP_Criteria")
                    or feature.get("scope")
                    or "",
                    "is_mvp": (feature.get("mvp") or feature.get("MVP") or "").upper() == "YES",
                }
        except (ValueError, TypeError):
            continue

    return earliest


def get_first_milestone_with_fallback(
    features: list[dict[str, Any]] | None,
    cost_data: dict[str, Any] | None,
    slot: str | None = None,
) -> dict[str, Any] | None:
    """Get first milestone with fallback to P50 estimate.

    Priority:
    1. Milestone_Date from features (primary)
    2. P50 duration estimate + today's date (fallback)

    Args:
        features: List of feature dictionaries
        cost_data: Cost analysis data with duration estimates
        slot: Selected slot configuration

    Returns:
        Dict with date, feature_name, days_remaining, source, is_estimate
    """
    # Try primary: Milestone_Date from features
    milestone = get_first_milestone(features)
    if milestone:
        return {**milestone, "source": "milestone", "is_estimate": False}

    # Fallback: P50 duration + today
    if cost_data:
        # Get slot-specific data or first available
        if slot and slot in cost_data:
            slot_data = cost_data[slot]
        else:
            slot_data = next(iter(cost_data.values()), {})

        if isinstance(slot_data, dict):
            duration = slot_data.get("duration", {})
            p50_days = duration.get("p50") if isinstance(duration, dict) else None

            if p50_days is not None:
                # Use business days (Mon-Fri) for realistic delivery estimate
                estimated_date = add_business_days(datetime.now(), int(p50_days))
                return {
                    "date": estimated_date,
                    "feature_name": "First Deliverable",
                    "feature_id": None,
                    "days_remaining": int(p50_days),
                    "mvp_criteria": "Estimated based on P50 delivery timeline (business days)",
                    "is_mvp": True,
                    "source": "estimated",
                    "is_estimate": True,
                }

    return None


def get_delivery_estimates(cost_data: dict[str, Any] | None, slot: str | None) -> dict[str, Any]:
    """Extract P50/P85 delivery estimates with confidence.

    Args:
        cost_data: Cost analysis data
        slot: Selected slot configuration

    Returns:
        Dict with p50, p85, confidence, slot
    """
    result = {
        "p50": None,
        "p85": None,
        "confidence": 0.85,
        "slot": slot,
        "has_data": False,
    }

    if not cost_data:
        return result

    # Get slot-specific data or first available
    if slot and slot in cost_data:
        slot_data = cost_data[slot]
    else:
        # Get first available slot
        slot_data = next(iter(cost_data.values()), {})

    if not isinstance(slot_data, dict):
        return result

    duration = slot_data.get("duration", {})
    if isinstance(duration, dict):
        result["p50"] = duration.get("p50")
        result["p85"] = duration.get("p85")
        result["has_data"] = result["p50"] is not None or result["p85"] is not None

    return result


def get_top_risk(
    dsm_stats: dict[str, Any] | None, questions: list[dict[str, Any]] | None
) -> dict[str, Any] | None:
    """Identify #1 risk using business-friendly language.

    Translates DSM metrics into stakeholder-friendly language with
    one-line mitigation strategies.

    Args:
        dsm_stats: DSM statistics with feedback loop counts
        questions: List of questions for mitigation links

    Returns:
        Dict with title, description, severity, mitigation, mitigation_question
    """
    if not dsm_stats:
        return None

    feedback_loops = dsm_stats.get("feedback_loops", 0)

    # Determine severity and get business-friendly translation
    if feedback_loops > 10:
        severity = "HIGH"
        translation = RISK_TRANSLATIONS["feedback_loops"]["high"]
    elif feedback_loops > 5:
        severity = "MEDIUM"
        translation = RISK_TRANSLATIONS["feedback_loops"]["medium"]
    elif feedback_loops > 0:
        severity = "LOW"
        translation = RISK_TRANSLATIONS["feedback_loops"]["low"]
    else:
        return None

    # Find a related TECHNICAL question for mitigation link
    mitigation_question = None
    if questions:
        for q in questions:
            q_type = (q.get("type") or q.get("Type") or "").upper()
            if q_type == "TECHNICAL":
                mitigation_question = {
                    "id": q.get("id") or q.get("ID"),
                    "question": q.get("question") or q.get("Question"),
                }
                break

    return {
        "title": translation["title"],
        "description": translation["description"],
        "severity": severity,
        "mitigation": translation["mitigation"],
        "feedback_count": feedback_loops,
        "mitigation_question": mitigation_question,
    }


def get_pending_decisions(
    questions: list[dict[str, Any]] | None, limit: int = 3
) -> list[dict[str, Any]]:
    """Get open decisions from questions.csv with impact chips.

    Includes real impact columns if available, or infers impact
    from question type for stakeholder-friendly display.

    Args:
        questions: List of question dictionaries
        limit: Maximum number of decisions to return

    Returns:
        List of decision dicts with id, question, type, responsible, deadline, impacts
    """
    if not questions:
        return []

    pending = []
    for q in questions:
        status = (q.get("status") or q.get("Status") or "").upper()
        # Include open, pending, deferred, or empty status
        if status not in ("RESOLVED", "ANSWERED", "CLOSED"):
            q_type = (q.get("type") or q.get("Type") or "UNKNOWN").upper()

            # Try real impact columns first
            impact_time = q.get("Impact_Time") or q.get("impact_time") or ""
            impact_cost = q.get("Impact_Cost") or q.get("impact_cost") or ""
            impact_risk = q.get("Impact_Risk") or q.get("impact_risk") or ""

            # Infer impact if not available
            if not any([impact_time, impact_cost, impact_risk]):
                if q_type == "TECHNICAL":
                    impact_time = "Timeline impact"
                elif q_type == "BUSINESS":
                    impact_cost = "Budget impact"
                elif q_type == "LEGAL":
                    impact_risk = "Compliance risk"
                elif q_type == "DEPENDENCY":
                    impact_time = "Blocking"

            pending.append(
                {
                    "id": q.get("id") or q.get("ID"),
                    "question": q.get("question") or q.get("Question"),
                    "type": q_type,
                    "responsible": q.get("responsible") or q.get("Responsible") or "",
                    "deadline": q.get("deadline") or q.get("Deadline") or "",
                    "feature": q.get("associated_element") or q.get("Associated_Element") or "",
                    "context": q.get("context") or q.get("Context") or "",
                    # Impact chips
                    "impact_time": impact_time,
                    "impact_cost": impact_cost,
                    "impact_risk": impact_risk,
                }
            )

    # Sort by deadline if available, otherwise keep original order
    pending.sort(
        key=lambda x: x.get("deadline") or "9999-99-99",
    )

    return pending[:limit]


def get_client_dependencies(
    tasks: list[dict[str, Any]] | None, limit: int = 5
) -> list[dict[str, Any]]:
    """Get tasks with client/vendor dependencies.

    Uses Dependency_Type column if available, otherwise infers from
    task names containing keywords like "client", "vendor", "external".

    Args:
        tasks: List of task dictionaries
        limit: Maximum number of dependencies to return

    Returns:
        List of dependency dicts with id, name, dependency_type, feature, status, inferred
    """
    if not tasks:
        return []

    # Keywords for name-based inference
    client_keywords = {"client", "customer", "stakeholder", "approval", "sign-off"}
    vendor_keywords = {"vendor", "external", "third-party", "api", "integration"}

    client_deps = []
    for task in tasks:
        task_name = (task.get("name") or task.get("Name") or task.get("task") or "").lower()

        # Try explicit Dependency_Type column first
        dep_type = (task.get("dependency_type") or task.get("Dependency_Type") or "").upper()

        inferred = False
        if dep_type in ("CLIENT", "VENDOR", "EXTERNAL"):
            pass  # Use explicit type
        else:
            # Infer from task name
            if any(kw in task_name for kw in client_keywords):
                dep_type = "CLIENT"
                inferred = True
            elif any(kw in task_name for kw in vendor_keywords):
                dep_type = "VENDOR"
                inferred = True

        if dep_type in ("CLIENT", "VENDOR", "EXTERNAL"):
            client_deps.append(
                {
                    "id": task.get("id") or task.get("ID"),
                    "name": task.get("name") or task.get("Name") or task.get("task") or "",
                    "dependency_type": dep_type,
                    "feature": task.get("feature_id") or task.get("Feature_ID") or "",
                    "status": task.get("status") or task.get("Status") or "",
                    "inferred": inferred,
                }
            )

    return client_deps[:limit]


def get_scenario_prices(pricing_data: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Extract recommended prices by scenario/slot.

    Args:
        pricing_data: Pricing analysis data

    Returns:
        List of scenario dicts with name, price, margin_pct, loss_prob
    """
    if not pricing_data:
        return []

    scenarios = []

    # Handle different pricing data structures
    if isinstance(pricing_data, dict):
        for slot_key, slot_data in pricing_data.items():
            if not isinstance(slot_data, dict):
                continue

            # Get pricing info
            price = slot_data.get("recommended_price") or slot_data.get("price_p85")
            margin = slot_data.get("margin_percentage") or slot_data.get("margin_pct")
            loss_prob = slot_data.get("loss_probability") or 0

            if price:
                scenarios.append(
                    {
                        "name": f"{slot_key} developers",
                        "slot": slot_key,
                        "price": price,
                        "margin_pct": margin or 0,
                        "loss_prob": loss_prob * 100 if loss_prob < 1 else loss_prob,
                    }
                )

    # Sort by slot (number of developers)
    scenarios.sort(key=lambda x: str(x.get("slot", "0")))

    return scenarios
