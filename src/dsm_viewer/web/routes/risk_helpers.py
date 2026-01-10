"""Helper functions for Risk API stakeholder summary.

Provides business-friendly risk analysis for the stakeholder view.
"""

from __future__ import annotations

from typing import Any


def calculate_risk_metrics(project: Any) -> dict[str, Any]:
    """Calculate risk metrics from project data."""
    metrics: dict[str, Any] = {
        "feedback_count": 0,
        "coupling_density": 0.0,
        "cluster_count": 0,
        "risk_percentage": 0.0,
        "high_risk_tasks": 0,
        "total_tasks": 0,
    }

    if project.dacu_data:
        stats = project.dacu_data.dsm_graph.stats
        nodes = project.dacu_data.dsm_graph.nodes
        feedback_nodes = [n for n in nodes if n.is_feedback]

        metrics.update(
            {
                "total_tasks": len(nodes),
                "feedback_count": stats.feedback_loops,
                "cluster_count": stats.clusters_count,
                "coupling_density": stats.coupling_density,
                "high_risk_tasks": len(feedback_nodes),
                "risk_percentage": (len(feedback_nodes) / len(nodes) * 100 if nodes else 0),
            }
        )
    elif project.dsm_data:
        tasks = project.dsm_data.tasks
        total_feedback = sum(len(t.feedbacks) for t in tasks)
        feedback_tasks = [t for t in tasks if t.feedbacks]

        metrics.update(
            {
                "total_tasks": len(tasks),
                "feedback_count": total_feedback,
                "high_risk_tasks": len(feedback_tasks),
                "risk_percentage": (len(feedback_tasks) / len(tasks) * 100 if tasks else 0),
            }
        )

    return metrics


def determine_overall_risk_level(metrics: dict[str, Any]) -> str:
    """Determine overall risk level from metrics."""
    feedback_count = metrics.get("feedback_count", 0)
    coupling_density = metrics.get("coupling_density", 0)
    risk_percentage = metrics.get("risk_percentage", 0)

    # High risk conditions
    if feedback_count > 10 or coupling_density > 0.3 or risk_percentage > 30:
        return "HIGH"
    # Medium risk conditions
    if feedback_count > 5 or coupling_density > 0.15 or risk_percentage > 15:
        return "MEDIUM"
    return "LOW"


def get_risk_summary_text(level: str, metrics: dict[str, Any]) -> str:
    """Get summary text based on risk level."""
    feedback = metrics.get("feedback_count", 0)
    tasks = metrics.get("high_risk_tasks", 0)

    if level == "HIGH":
        return f"High complexity detected: {feedback} feedback loops affecting {tasks} tasks"
    elif level == "MEDIUM":
        return f"Moderate complexity: {feedback} feedback loops require monitoring"
    return "Low complexity profile - minimal rework risk identified"


def build_critical_risks(project: Any, metrics: dict[str, Any]) -> list[dict[str, Any]]:
    """Build critical risks list with business-friendly language."""
    risks: list[dict[str, Any]] = []

    feedback_count = metrics.get("feedback_count", 0)
    coupling = metrics.get("coupling_density", 0)

    # Integration complexity risk
    if feedback_count > 10:
        risks.append(
            {
                "title": "Integration Complexity",
                "level": "HIGH",
                "impact": "Multiple interdependent components require coordination",
                "mitigation": "Weekly architecture syncs + interface freeze",
                "owner": "Tech Lead",
            }
        )
    elif feedback_count > 5:
        risks.append(
            {
                "title": "Dependencies Need Monitoring",
                "level": "MEDIUM",
                "impact": "Cross-team dependencies identified",
                "mitigation": "Daily standups active",
                "owner": "PM",
            }
        )

    # Coupling density risk
    if coupling > 0.3:
        risks.append(
            {
                "title": "Tight Module Coupling",
                "level": "HIGH",
                "impact": "Changes may cascade across components",
                "mitigation": "Interface contracts + staged rollout",
                "owner": "Architect",
            }
        )
    elif coupling > 0.15:
        risks.append(
            {
                "title": "Moderate Coupling",
                "level": "MEDIUM",
                "impact": "Some change propagation expected",
                "mitigation": "Code review focus on interfaces",
                "owner": "Tech Lead",
            }
        )

    # Check for specific risks from questions
    if project.dsm_data and project.dsm_data.questions:
        for q in project.dsm_data.questions[:3]:  # Top 3 unresolved
            if q.status.upper() not in ("RESOLVED", "ANSWERED", "CLOSED"):
                q_type = getattr(q, "type", "UNKNOWN") if hasattr(q, "type") else "UNKNOWN"
                if q_type == "TECHNICAL":
                    risks.append(
                        {
                            "title": f"Technical: {q.question[:50]}...",
                            "level": "MEDIUM",
                            "impact": "Decision required before implementation",
                            "mitigation": "Schedule technical review",
                            "owner": q.owner or "TBD",
                        }
                    )

    return risks[:5]  # Limit to top 5


def build_raid_items(project: Any) -> list[dict[str, Any]]:
    """Build RAID register from questions and inferred items."""
    items: list[dict[str, Any]] = []

    if project.dsm_data and project.dsm_data.questions:
        for q in project.dsm_data.questions:
            # Map question type to RAID category
            q_type_str = getattr(q, "type", "") if hasattr(q, "type") else ""
            raid_type = _map_question_to_raid(q_type_str)

            items.append(
                {
                    "id": q.id,
                    "type": raid_type,
                    "description": q.question,
                    "owner": q.owner or "",
                    "deadline": "",  # Questions don't have deadlines
                    "is_resolved": q.status.upper() in ("RESOLVED", "ANSWERED", "CLOSED"),
                }
            )

    # Add inferred dependencies if tasks have external deps
    if project.dsm_data and project.dsm_data.tasks:
        for task in project.dsm_data.tasks[:10]:
            task_name_lower = task.name.lower()
            if any(kw in task_name_lower for kw in ["client", "vendor", "external", "api"]):
                items.append(
                    {
                        "id": f"DEP-{task.id}",
                        "type": "DEPENDENCY",
                        "description": f"External dependency: {task.name}",
                        "owner": task.team or "",
                        "deadline": "",
                        "is_resolved": task.status.value == "COMPLETED",
                    }
                )

    return items


def _map_question_to_raid(q_type: str) -> str:
    """Map question type to RAID category."""
    q_type_upper = q_type.upper() if q_type else ""
    if q_type_upper in ("TECHNICAL", "ARCHITECTURE"):
        return "RISK"
    if q_type_upper in ("BUSINESS", "ASSUMPTION"):
        return "ASSUMPTION"
    if q_type_upper in ("LEGAL", "COMPLIANCE", "BUG"):
        return "ISSUE"
    if q_type_upper == "DEPENDENCY":
        return "DEPENDENCY"
    return "ISSUE"  # Default


def build_privacy_controls(project: Any) -> dict[str, Any]:
    """Build privacy controls status."""
    # Check for privacy-related metrics or questions
    has_privacy_metrics = False
    privacy_checks: list[str] = []

    if project.dsm_data and project.dsm_data.metrics:
        for metric in project.dsm_data.metrics:
            if "privacy" in metric.name.lower() or "pii" in metric.name.lower():
                has_privacy_metrics = True
                privacy_checks.append(metric.name)

    if project.dsm_data and project.dsm_data.questions:
        for q in project.dsm_data.questions:
            if "privacy" in q.question.lower() or "pii" in q.question.lower():
                privacy_checks.append(f"Q: {q.question[:40]}...")

    if has_privacy_metrics or privacy_checks:
        return {
            "status": "PARTIAL" if privacy_checks else "COMPLIANT",
            "checks": privacy_checks[:4],  # Limit display
        }

    return {"status": "NOT_REVIEWED", "checks": []}


def build_ai_guardrails(project: Any) -> dict[str, Any]:
    """Build AI guardrails status."""
    # Check for AI-related features or tasks
    has_ai = False
    ai_criteria: list[str] = []

    if project.dsm_data:
        for feature in project.dsm_data.features:
            name_lower = feature.name.lower()
            if any(kw in name_lower for kw in ["ai", "llm", "ml", "model", "predict"]):
                has_ai = True
                ai_criteria.append(f"Feature: {feature.name}")

        for task in project.dsm_data.tasks:
            name_lower = task.name.lower()
            if any(kw in name_lower for kw in ["ai", "llm", "ml", "model", "prompt"]):
                has_ai = True

    if has_ai:
        return {
            "status": "IN_PROGRESS",
            "criteria": ai_criteria[:3] if ai_criteria else ["AI components detected"],
            "go_no_go": "Pending quality review",
        }

    return {"status": "NOT_APPLICABLE", "criteria": [], "go_no_go": None}


def build_mitigation_milestones(
    project: Any, critical_risks: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Build mitigation milestone roadmap."""
    milestones: list[dict[str, Any]] = []

    # Add milestones based on critical risks
    if any(r["level"] == "HIGH" for r in critical_risks):
        milestones.append(
            {
                "title": "Risk Review Complete",
                "description": "All HIGH risks reviewed with stakeholders",
                "status": "PENDING",
                "date": "",
            }
        )

    milestones.append(
        {
            "title": "Architecture Sign-off",
            "description": "Interface contracts approved",
            "status": "PENDING",
            "date": "",
        }
    )

    # Add from project features if MVP
    if project.dsm_data:
        mvp_features = [f for f in project.dsm_data.features if f.is_mvp]
        if mvp_features:
            milestones.append(
                {
                    "title": "MVP Scope Locked",
                    "description": f"{len(mvp_features)} features in MVP scope",
                    "status": "DONE",
                    "date": "",
                }
            )

    milestones.append(
        {
            "title": "Go-Live Readiness",
            "description": "All risks mitigated or accepted",
            "status": "PENDING",
            "date": "",
        }
    )

    return milestones[:5]
