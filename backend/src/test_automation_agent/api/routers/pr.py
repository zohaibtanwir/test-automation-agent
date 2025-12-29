"""Pull request endpoints."""

from typing import Annotated, Optional

from fastapi import APIRouter, Header, HTTPException, Query, status

from test_automation_agent.api.deps import DbSession, TokenSvc
from test_automation_agent.api.models import (
    ErrorResponse,
    PRCreateRequest,
    PRCreateResponse,
    PRInfo,
)
from test_automation_agent.github import GitHubClientError, TokenNotFoundError

router = APIRouter()


@router.post(
    "",
    response_model=PRCreateResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        404: {"model": ErrorResponse, "description": "Token or repository not found"},
    },
)
async def create_pull_request(
    request: PRCreateRequest,
    x_token_id: Annotated[int, Header(description="GitHub token ID")],
    token_service: TokenSvc,
) -> PRCreateResponse:
    """Create a pull request with files.

    Args:
        request: PR creation request
        x_token_id: Token ID from header
        token_service: Token service

    Returns:
        Created PR information
    """
    from test_automation_agent.git import FileChange, FileChangeType, PRRequest, PRService

    try:
        client = await token_service.get_client(x_token_id)

        # Convert files to FileChanges
        file_changes = []
        for f in request.files:
            change_type = FileChangeType.ADDED
            if f.change_type == "modified":
                change_type = FileChangeType.MODIFIED

            file_changes.append(FileChange(
                path=f.path,
                content=f.content,
                change_type=change_type,
            ))

        # Create PR request
        pr_request = PRRequest(
            repository_url=request.repository_url,
            base_branch=request.base_branch,
            files=file_changes,
            title=request.title,
            description=request.description,
            branch_name=request.branch_name or "",
            draft=request.draft,
        )

        # Create PR via API
        pr_service = PRService(client)
        result = pr_service.create_pr_via_api(pr_request)

        client.close()

        return PRCreateResponse(
            success=result.success,
            pr_number=result.pr_number,
            pr_url=result.pr_url,
            branch_name=result.branch_name,
            files_committed=result.files_committed,
            error=result.error,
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


@router.get(
    "/{owner}/{repo}",
    response_model=list[PRInfo],
    responses={404: {"model": ErrorResponse, "description": "Repository not found"}},
)
async def list_pull_requests(
    owner: str,
    repo: str,
    x_token_id: Annotated[int, Header(description="GitHub token ID")],
    token_service: TokenSvc,
    state: str = Query("open", description="PR state (open/closed/all)"),
    limit: int = Query(30, ge=1, le=100, description="Maximum PRs to return"),
) -> list[PRInfo]:
    """List pull requests in a repository.

    Args:
        owner: Repository owner
        repo: Repository name
        x_token_id: Token ID from header
        token_service: Token service
        state: PR state filter
        limit: Maximum PRs

    Returns:
        List of PR information
    """
    try:
        client = await token_service.get_client(x_token_id)

        full_name = f"{owner}/{repo}"
        github_repo = client.github.get_repo(full_name)
        prs = github_repo.get_pulls(state=state, sort="updated", direction="desc")

        result = []
        count = 0
        for pr in prs:
            if count >= limit:
                break
            result.append(PRInfo(
                number=pr.number,
                title=pr.title,
                url=pr.html_url,
                state=pr.state,
                head_branch=pr.head.ref,
                base_branch=pr.base.ref,
            ))
            count += 1

        client.close()
        return result

    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {x_token_id} not found",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get(
    "/{owner}/{repo}/{pr_number}",
    response_model=PRInfo,
    responses={404: {"model": ErrorResponse, "description": "PR not found"}},
)
async def get_pull_request(
    owner: str,
    repo: str,
    pr_number: int,
    x_token_id: Annotated[int, Header(description="GitHub token ID")],
    token_service: TokenSvc,
) -> PRInfo:
    """Get a specific pull request.

    Args:
        owner: Repository owner
        repo: Repository name
        pr_number: PR number
        x_token_id: Token ID from header
        token_service: Token service

    Returns:
        PR information
    """
    try:
        client = await token_service.get_client(x_token_id)

        pr_info = client.get_pull_request(f"{owner}/{repo}", pr_number)

        client.close()

        return PRInfo(
            number=pr_info.number,
            title=pr_info.title,
            url=pr_info.html_url,
            state=pr_info.state,
            head_branch=pr_info.head_branch,
            base_branch=pr_info.base_branch,
        )

    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {x_token_id} not found",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"PR #{pr_number} not found: {e}",
        )
