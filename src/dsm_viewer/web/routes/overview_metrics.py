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
                    "project": feature.get("project") or feature.get("Project") or "",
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
        # Get slot-specific data or minimum slot (lowest team size)
        if slot and slot in cost_data:
            slot_data = cost_data[slot]
        else:
            min_slot = min(cost_data.keys(), key=int) if cost_data else None
            slot_data = cost_data.get(min_slot, {}) if min_slot else {}

        if isinstance(slot_data, dict):
            duration = slot_data.get("duration", {})
            p50_days = duration.get("p50") if isinstance(duration, dict) else None

            if p50_days is not None:
                # Use business days (Mon-Fri) for realistic delivery estimate
                estimated_date = add_business_days(datetime.now(), int(p50_days))
                return {
                    "date": estimated_date,
                    "feature_name": "Next Deliverable",
                    "feature_id": None,
                    "project": "",  # No project for estimated milestone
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

    # Get slot-specific data or minimum slot (lowest team size)
    if slot and slot in cost_data:
        slot_data = cost_data[slot]
    else:
        min_slot = min(cost_data.keys(), key=int) if cost_data else None
        slot_data = cost_data.get(min_slot, {}) if min_slot else {}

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


def _extract_question_data(q: dict[str, Any]) -> dict[str, Any]:
    """Extract all relevant fields from a question record.

    Args:
        q: Raw question dictionary from CSV

    Returns:
        Normalized question dict with all available fields
    """
    q_type = (q.get("type") or q.get("Type") or "UNKNOWN").upper()
    status = (q.get("status") or q.get("Status") or "").upper()

    # Try real impact columns first
    impact_time = q.get("Impact_Time") or q.get("impact_time") or ""
    impact_cost = q.get("Impact_Cost") or q.get("impact_cost") or ""
    impact_risk = q.get("Impact_Risk") or q.get("impact_risk") or ""

    # Infer impact if not available (only for pending questions)
    if status not in ("RESOLVED", "ANSWERED", "CLOSED"):
        if not any([impact_time, impact_cost, impact_risk]):
            if q_type == "TECHNICAL":
                impact_time = "Timeline impact"
            elif q_type == "BUSINESS":
                impact_cost = "Budget impact"
            elif q_type == "LEGAL":
                impact_risk = "Compliance risk"
            elif q_type == "DEPENDENCY":
                impact_time = "Blocking"

    return {
        "id": q.get("id") or q.get("ID") or "",
        "question": q.get("question") or q.get("Question") or "",
        "type": q_type,
        "status": status,
        "responsible": q.get("responsible") or q.get("Responsible") or "",
        "deadline": q.get("deadline") or q.get("Deadline") or "",
        "feature": q.get("associated_element") or q.get("Associated_Element") or "",
        "context": q.get("context") or q.get("Context") or "",
        "project": q.get("project") or q.get("Project") or "",
        "answer": q.get("answer") or q.get("Answer") or "",
        "resolution_date": q.get("resolution_date") or q.get("Resolution_Date") or "",
        # Impact chips
        "impact_time": impact_time,
        "impact_cost": impact_cost,
        "impact_risk": impact_risk,
        # Computed flags
        "is_resolved": status in ("RESOLVED", "ANSWERED", "CLOSED"),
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
        List of decision dicts with all available fields
    """
    if not questions:
        return []

    pending = []
    for q in questions:
        extracted = _extract_question_data(q)
        if not extracted["is_resolved"]:
            pending.append(extracted)

    # Sort by deadline if available, otherwise keep original order
    pending.sort(
        key=lambda x: x.get("deadline") or "9999-99-99",
    )

    return pending[:limit]


def get_all_decisions(
    questions: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """Get all decisions from questions.csv (pending and resolved).

    Used for the modal view to show complete decision history.

    Args:
        questions: List of question dictionaries

    Returns:
        List of all decision dicts, pending first then resolved
    """
    if not questions:
        return []

    all_decisions = [_extract_question_data(q) for q in questions]

    # Sort: pending first (by deadline), then resolved (by resolution date)
    pending = [d for d in all_decisions if not d["is_resolved"]]
    resolved = [d for d in all_decisions if d["is_resolved"]]

    pending.sort(key=lambda x: x.get("deadline") or "9999-99-99")
    resolved.sort(key=lambda x: x.get("resolution_date") or "9999-99-99", reverse=True)

    return pending + resolved


def get_client_dependencies(
    tasks: list[dict[str, Any]] | None, limit: int = 5
) -> list[dict[str, Any]]:
    """Get tasks with client/vendor dependencies with full task data.

    Uses Dependency_Type column if available, otherwise infers from
    task names containing keywords like "client", "vendor", "external".

    Args:
        tasks: List of task dictionaries
        limit: Maximum number of dependencies to return

    Returns:
        List of dependency dicts with all task fields plus dependency_type, inferred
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
            # Extract all task data and add dependency-specific fields
            task_data = _extract_task_data(task)
            task_data["dependency_type"] = dep_type
            task_data["inferred"] = inferred
            # Legacy field for backward compatibility
            task_data["feature"] = task_data.get("feature_id", "")
            client_deps.append(task_data)

    return client_deps[:limit]


def _extract_task_data(task: dict[str, Any]) -> dict[str, Any]:
    """Extract all relevant fields from a task record.

    Args:
        task: Raw task dictionary from CSV

    Returns:
        Normalized task dict with all available fields
    """
    status = (task.get("status") or task.get("Status") or "").upper()
    priority = (task.get("priority") or task.get("Priority") or "").upper()

    # Parse PERT estimates
    optimistic = 0.0
    most_likely = 0.0
    pessimistic = 0.0
    try:
        optimistic = float(task.get("optimistic") or task.get("Optimistic") or 0)
        most_likely = float(task.get("most_likely") or task.get("Most_Likely") or 0)
        pessimistic = float(task.get("pessimistic") or task.get("Pessimistic") or 0)
    except (ValueError, TypeError):
        pass

    # Calculate PERT expected duration
    pert_expected = (optimistic + 4 * most_likely + pessimistic) / 6 if most_likely > 0 else 0

    # Check for dependencies/feedbacks
    feedbacks = task.get("feedbacks") or task.get("Feedbacks") or ""
    has_dependencies = bool(feedbacks.strip()) if isinstance(feedbacks, str) else False

    return {
        "id": task.get("id") or task.get("ID") or "",
        "name": task.get("name") or task.get("Name") or task.get("task") or "",
        "project": task.get("project") or task.get("Project") or "",
        "feature_id": task.get("feature_id") or task.get("Feature_ID") or "",
        "story_id": task.get("story_id") or task.get("Story_ID") or "",
        "team": task.get("team") or task.get("Team") or "",
        "status": status,
        "priority": priority,
        # PERT estimates (in hours)
        "optimistic": optimistic,
        "most_likely": most_likely,
        "pessimistic": pessimistic,
        "pert_expected": round(pert_expected, 1),
        # Dependencies
        "feedforwards": task.get("feedforwards") or task.get("FeedForwards") or "",
        "feedbacks": feedbacks,
        "has_dependencies": has_dependencies,
        # Additional context
        "proposed_approach": task.get("proposed_approach") or task.get("Proposed_Approach") or "",
        # Computed flags
        "is_blocked": status in ("BLOCKED", "AT_RISK", "WAITING"),
        "is_high_priority": priority == "HIGH",
        "is_done": status in ("DONE", "COMPLETE", "COMPLETED"),
    }


def get_all_tasks(
    tasks: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Get all tasks with full details, grouped by project.

    Used for the modal view to show complete task breakdown.

    Args:
        tasks: List of task dictionaries

    Returns:
        Dict with tasks grouped by project and summary statistics
    """
    if not tasks:
        return {"by_project": {}, "total": 0, "blocked": 0, "high_priority": 0}

    all_tasks = [_extract_task_data(t) for t in tasks]

    # Group by project
    by_project: dict[str, list[dict[str, Any]]] = {}
    for task in all_tasks:
        project = task["project"] or "Unassigned"
        if project not in by_project:
            by_project[project] = []
        by_project[project].append(task)

    # Sort tasks within each project: blocked first, then by priority, then by status
    priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "": 3}
    status_order = {
        "BLOCKED": 0,
        "AT_RISK": 1,
        "WAITING": 2,
        "IN_PROGRESS": 3,
        "DRAFT": 4,
        "DONE": 5,
        "": 6,
    }

    for project in by_project:
        by_project[project].sort(
            key=lambda t: (
                0 if t["is_blocked"] else 1,
                priority_order.get(t["priority"], 3),
                status_order.get(t["status"], 6),
            )
        )

    # Calculate statistics
    total = len(all_tasks)
    blocked = sum(1 for t in all_tasks if t["is_blocked"])
    high_priority = sum(1 for t in all_tasks if t["is_high_priority"])
    done = sum(1 for t in all_tasks if t["is_done"])

    # Total effort estimate
    total_pert = sum(t["pert_expected"] for t in all_tasks)

    return {
        "by_project": by_project,
        "all_tasks": all_tasks,
        "total": total,
        "blocked": blocked,
        "high_priority": high_priority,
        "done": done,
        "total_pert_hours": round(total_pert, 1),
    }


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
