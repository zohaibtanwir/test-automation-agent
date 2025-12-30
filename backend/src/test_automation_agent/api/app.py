"""FastAPI application factory."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from test_automation_agent.api.routers import generation, health, pr, repos, scaffold, tokens
from test_automation_agent.config import settings
from test_automation_agent.db.database import init_database

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    logger.info(
        "Starting API server...",
        environment=settings.environment,
        debug=settings.debug,
    )
    await init_database()
    logger.info("Database initialized")

    yield

    # Shutdown
    logger.info("Shutting down API server...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application
    """
    # Disable docs in production unless debug is enabled
    docs_url = "/api/docs" if settings.debug or not settings.is_production else None
    redoc_url = "/api/redoc" if settings.debug or not settings.is_production else None

    app = FastAPI(
        title="Test Automation Agent API",
        description="Generate Playwright test automation from test cases",
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    # Configure CORS from settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routers
    app.include_router(health.router, prefix="/api", tags=["Health"])
    app.include_router(tokens.router, prefix="/api/tokens", tags=["Tokens"])
    app.include_router(repos.router, prefix="/api/repos", tags=["Repositories"])
    app.include_router(generation.router, prefix="/api/generate", tags=["Generation"])
    app.include_router(scaffold.router, prefix="/api/scaffold", tags=["Scaffold"])
    app.include_router(pr.router, prefix="/api/pr", tags=["Pull Requests"])

    return app


# Create default app instance
app = create_app()
