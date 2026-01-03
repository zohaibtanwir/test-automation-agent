"""Main entry point for Test Automation Agent."""

import asyncio
import signal
import sys
from concurrent import futures
from pathlib import Path

import grpc
import structlog
import uvicorn
from fastapi import FastAPI

from test_automation_agent.config import settings
from test_automation_agent.db.database import init_database
from test_automation_agent.server.grpc_server import TestAutomationServicer
from test_automation_agent.api.app import create_app

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.dev.ConsoleRenderer() if settings.log_level == "DEBUG" else structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


async def serve_grpc() -> grpc.aio.Server:
    """Start the gRPC server."""
    server = grpc.aio.server(futures.ThreadPoolExecutor(max_workers=10))

    # Register the TestAutomationService
    from test_automation_agent.proto import test_automation_pb2_grpc
    test_automation_pb2_grpc.add_TestAutomationServiceServicer_to_server(
        TestAutomationServicer(), server
    )

    # Add reflection for debugging (allows grpcurl to discover services)
    from grpc_reflection.v1alpha import reflection
    from test_automation_agent.proto import test_automation_pb2
    SERVICE_NAMES = (
        test_automation_pb2.DESCRIPTOR.services_by_name['TestAutomationService'].full_name,
        reflection.SERVICE_NAME,
    )
    reflection.enable_server_reflection(SERVICE_NAMES, server)

    listen_addr = f"[::]:{settings.grpc_port}"
    server.add_insecure_port(listen_addr)
    await server.start()
    logger.info("gRPC server started", port=settings.grpc_port)
    return server


async def serve_http() -> None:
    """Start the HTTP server with full API."""
    app = create_app()
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=settings.http_port,
        log_level=settings.log_level.lower(),
    )
    server = uvicorn.Server(config)
    await server.serve()


async def shutdown(grpc_server: grpc.aio.Server) -> None:
    """Graceful shutdown handler."""
    logger.info("Shutting down servers...")
    await grpc_server.stop(grace=5)
    logger.info("Shutdown complete")


async def main_async() -> None:
    """Main async entry point."""
    # Ensure data directory exists
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
    Path(settings.repo_cache_dir).mkdir(parents=True, exist_ok=True)

    # Initialize database
    await init_database()
    logger.info("Database initialized", path=str(settings.database_path))

    # Start gRPC server
    grpc_server = await serve_grpc()

    # Setup shutdown handler
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(shutdown(grpc_server)))

    # Start HTTP server (blocks until shutdown)
    try:
        await serve_http()
    except asyncio.CancelledError:
        pass

    # Wait for gRPC server to finish
    await grpc_server.wait_for_termination()


def main() -> None:
    """Main entry point."""
    logger.info(
        "Starting Test Automation Agent",
        version="0.1.0",
        grpc_port=settings.grpc_port,
        http_port=settings.http_port,
    )
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
        sys.exit(0)


if __name__ == "__main__":
    main()
