"""API dependencies."""

from typing import Annotated, AsyncGenerator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from test_automation_agent.db.database import async_session_maker
from test_automation_agent.github import GitHubClient, TokenNotFoundError, TokenService


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session dependency."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_token_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenService:
    """Get token service dependency."""
    return TokenService(db)


async def get_github_client(
    token_id: int,
    token_service: Annotated[TokenService, Depends(get_token_service)],
) -> GitHubClient:
    """Get GitHub client for a token ID.

    Args:
        token_id: Token ID to use
        token_service: Token service dependency

    Returns:
        Configured GitHub client

    Raises:
        HTTPException: If token not found
    """
    try:
        return await token_service.get_client(token_id)
    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {token_id} not found",
        )


async def get_github_client_from_header(
    x_token_id: Annotated[int, Header(description="GitHub token ID")],
    token_service: Annotated[TokenService, Depends(get_token_service)],
) -> GitHubClient:
    """Get GitHub client from X-Token-ID header.

    Args:
        x_token_id: Token ID from header
        token_service: Token service dependency

    Returns:
        Configured GitHub client

    Raises:
        HTTPException: If token not found
    """
    try:
        return await token_service.get_client(x_token_id)
    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {x_token_id} not found",
        )


# Type aliases for cleaner annotations
DbSession = Annotated[AsyncSession, Depends(get_db)]
TokenSvc = Annotated[TokenService, Depends(get_token_service)]
GHClient = Annotated[GitHubClient, Depends(get_github_client_from_header)]
