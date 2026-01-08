"""Routes package for DSM Planning web dashboard."""

from .aggregation_api import router as aggregation_router
from .chart_api import router as chart_router
from .dashboard import router as dashboard_router
from .developer_api import router as developer_router
from .whatif import router as whatif_router

__all__ = [
    "aggregation_router",
    "chart_router",
    "dashboard_router",
    "developer_router",
    "whatif_router",
]
