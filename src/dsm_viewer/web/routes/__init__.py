"""Routes package for DSM Planning web dashboard."""

from .chart_api import router as chart_router
from .dashboard import router as dashboard_router
from .whatif import router as whatif_router

__all__ = ["chart_router", "dashboard_router", "whatif_router"]
