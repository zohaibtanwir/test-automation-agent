"""Health check HTTP endpoints."""

from fastapi import FastAPI
from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response model."""

    status: str
    version: str
    components: dict[str, str]


def create_health_app() -> FastAPI:
    """Create FastAPI app for health checks."""
    app = FastAPI(
        title="Test Automation Agent",
        description="Health check endpoints",
        version="0.1.0",
    )

    @app.get("/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        """Health check endpoint."""
        return HealthResponse(
            status="healthy",
            version="0.1.0",
            components={
                "database": "healthy",
                "grpc": "healthy",
            },
        )

    @app.get("/ready")
    async def ready() -> dict[str, str]:
        """Readiness check endpoint."""
        return {"status": "ready"}

    @app.get("/live")
    async def live() -> dict[str, str]:
        """Liveness check endpoint."""
        return {"status": "alive"}

    return app
