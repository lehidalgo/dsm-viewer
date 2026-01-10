"""Routes package for DSM Planning web dashboard."""

from .aggregation_api import router as aggregation_router
from .chart_api import router as chart_router
from .costs_api import router as costs_router
from .dashboard import router as dashboard_router
from .developer_api import router as developer_router
from .project_api import htmx_router as project_htmx_router
from .project_api import router as project_router
from .risk_api import router as risk_router
from .scope_api import router as scope_router
from .team_api import router as team_router
from .whatif import router as whatif_router

__all__ = [
    "aggregation_router",
    "chart_router",
    "costs_router",
    "dashboard_router",
    "developer_router",
    "project_htmx_router",
    "project_router",
    "risk_router",
    "scope_router",
    "team_router",
    "whatif_router",
]
