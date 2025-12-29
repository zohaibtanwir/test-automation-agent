"""Health check endpoints."""

from fastapi import APIRouter

from test_automation_agent import __version__
from test_automation_agent.api.models import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check API health status.

    Returns:
        Health status and component information
    """
    return HealthResponse(
        status="healthy",
        version=__version__,
        components={
            "api": "healthy",
            "database": "healthy",
        },
    )


@router.get("/")
async def root() -> dict[str, str]:
    """API root endpoint.

    Returns:
        Welcome message and version
    """
    return {
        "name": "Test Automation Agent API",
        "version": __version__,
        "docs": "/api/docs",
    }
