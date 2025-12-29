"""Token management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status

from test_automation_agent.api.deps import TokenSvc
from test_automation_agent.api.models import (
    ErrorResponse,
    TokenCreate,
    TokenResponse,
    TokenValidation,
)
from test_automation_agent.github import (
    DuplicateTokenError,
    TokenNotFoundError,
    TokenValidationError,
)

router = APIRouter()


@router.post(
    "",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid token"},
        409: {"model": ErrorResponse, "description": "Token already exists"},
    },
)
async def create_token(
    data: TokenCreate,
    token_service: TokenSvc,
) -> TokenResponse:
    """Add a new GitHub token.

    Args:
        data: Token creation data
        token_service: Token service dependency

    Returns:
        Created token information
    """
    try:
        token_info = await token_service.add_token(
            name=data.name,
            token=data.token,
            validate=data.validate_token,
        )
        return TokenResponse(
            id=token_info.id,
            name=token_info.name,
            scopes=token_info.scopes,
            created_at=token_info.created_at,
            last_used_at=token_info.last_used_at,
        )
    except DuplicateTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except TokenValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("", response_model=list[TokenResponse])
async def list_tokens(token_service: TokenSvc) -> list[TokenResponse]:
    """List all stored GitHub tokens.

    Args:
        token_service: Token service dependency

    Returns:
        List of token information
    """
    tokens = await token_service.list_tokens()
    return [
        TokenResponse(
            id=t.id,
            name=t.name,
            scopes=t.scopes,
            created_at=t.created_at,
            last_used_at=t.last_used_at,
        )
        for t in tokens
    ]


@router.get(
    "/{token_id}",
    response_model=TokenResponse,
    responses={404: {"model": ErrorResponse, "description": "Token not found"}},
)
async def get_token(
    token_id: Annotated[int, Path(description="Token ID")],
    token_service: TokenSvc,
) -> TokenResponse:
    """Get a specific token by ID.

    Args:
        token_id: Token ID
        token_service: Token service dependency

    Returns:
        Token information
    """
    try:
        token = await token_service.get_token(token_id)
        if not token:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Token with ID {token_id} not found",
            )
        return TokenResponse(
            id=token.id,
            name=token.name,
            scopes=token.scopes,
            created_at=token.created_at,
            last_used_at=token.last_used_at,
        )
    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {token_id} not found",
        )


@router.delete(
    "/{token_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse, "description": "Token not found"}},
)
async def delete_token(
    token_id: Annotated[int, Path(description="Token ID")],
    token_service: TokenSvc,
) -> None:
    """Delete a GitHub token.

    Args:
        token_id: Token ID to delete
        token_service: Token service dependency
    """
    deleted = await token_service.delete_token(token_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {token_id} not found",
        )


@router.post(
    "/{token_id}/validate",
    response_model=TokenValidation,
    responses={404: {"model": ErrorResponse, "description": "Token not found"}},
)
async def validate_token(
    token_id: Annotated[int, Path(description="Token ID")],
    token_service: TokenSvc,
) -> TokenValidation:
    """Validate a GitHub token.

    Args:
        token_id: Token ID to validate
        token_service: Token service dependency

    Returns:
        Validation result
    """
    try:
        result = await token_service.validate_token(token_id)
        if result.get("valid"):
            user = result.get("user", {})
            return TokenValidation(
                valid=True,
                owner=user.get("login"),
                scopes=user.get("scopes", []),
            )
        else:
            return TokenValidation(
                valid=False,
                error=result.get("error", "Validation failed"),
            )
    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {token_id} not found",
        )
