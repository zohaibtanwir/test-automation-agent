"""Scaffold endpoints for creating new Playwright projects."""

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status

from test_automation_agent.api.deps import DbSession, TokenSvc
from test_automation_agent.api.models import (
    ErrorResponse,
    ScaffoldRequest,
    ScaffoldResponse,
)
from test_automation_agent.github import GitHubClientError, TokenNotFoundError
from test_automation_agent.scaffold import ScaffoldService, ScaffoldConfig

router = APIRouter()


@router.post(
    "",
    response_model=ScaffoldResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        404: {"model": ErrorResponse, "description": "Token not found"},
        500: {"model": ErrorResponse, "description": "Scaffold failed"},
    },
)
async def scaffold_project(
    request: ScaffoldRequest,
    x_token_id: Annotated[int, Header(description="GitHub token ID")],
    db: DbSession,
    token_service: TokenSvc,
) -> ScaffoldResponse:
    """Scaffold a new Playwright project in a GitHub repository.

    Creates a complete project structure including:
    - Package configuration (package.json, tsconfig.json)
    - Playwright configuration
    - Base page objects and fixtures
    - Sample tests (optional)
    - GitHub Actions CI (optional)
    - Docker support (optional)

    Args:
        request: Scaffold configuration
        x_token_id: Token ID from header
        db: Database session
        token_service: Token service

    Returns:
        Scaffold result with files created
    """
    try:
        # Get GitHub client
        client = await token_service.get_client(x_token_id)

        # Create scaffold config
        config = ScaffoldConfig(
            project_name=request.project_name,
            base_url=request.base_url,
            package_manager=request.package_manager,
            include_ci=request.include_ci,
            include_sample_tests=request.include_sample_tests,
            include_docker=request.include_docker,
        )

        # Run scaffold
        service = ScaffoldService(client)
        result = service.scaffold(
            repository_url=request.repository_url,
            config=config,
            branch_name=request.branch_name,
            create_pr=False,  # Push directly to branch
        )

        client.close()

        if not result.success:
            return ScaffoldResponse(
                success=False,
                error=result.error,
            )

        return ScaffoldResponse(
            success=True,
            repository_url=request.repository_url,
            branch_name=result.branch_name,
            files_created=result.files_created,
            pr_url=result.pr_url,
            pr_number=result.pr_number,
        )

    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {x_token_id} not found",
        )
    except GitHubClientError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"GitHub error: {e}",
        )
    except Exception as e:
        return ScaffoldResponse(
            success=False,
            error=f"Scaffold failed: {e}",
        )
