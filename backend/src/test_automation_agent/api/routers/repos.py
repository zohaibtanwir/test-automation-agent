"""Repository endpoints."""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from test_automation_agent.api.deps import DbSession, GHClient, TokenSvc
from test_automation_agent.api.models import (
    AnalysisRequest,
    AnalysisResponse,
    BranchInfo,
    Conventions,
    DirectoryStructure,
    ErrorResponse,
    PageObjectInfo,
    RepositoryInfo,
)
from test_automation_agent.github import GitHubClientError, GitHubNotFoundError

router = APIRouter()


@router.get(
    "",
    response_model=list[RepositoryInfo],
    responses={404: {"model": ErrorResponse, "description": "Token not found"}},
)
async def list_repositories(
    client: GHClient,
    visibility: Optional[str] = Query(None, description="Filter by visibility (public/private)"),
    limit: int = Query(100, ge=1, le=500, description="Maximum repositories to return"),
) -> list[RepositoryInfo]:
    """List repositories accessible with the token.

    Args:
        client: GitHub client
        visibility: Filter by visibility
        limit: Maximum number of repos

    Returns:
        List of repository information
    """
    try:
        repos = client.list_repositories(visibility=visibility, limit=limit)
        return [
            RepositoryInfo(
                full_name=r.full_name,
                name=r.name,
                owner=r.owner,
                default_branch=r.default_branch,
                private=r.private,
                description=r.description,
                clone_url=r.clone_url,
            )
            for r in repos
        ]
    except GitHubClientError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    finally:
        client.close()


@router.get(
    "/{owner}/{repo}",
    response_model=RepositoryInfo,
    responses={404: {"model": ErrorResponse, "description": "Repository not found"}},
)
async def get_repository(
    owner: str,
    repo: str,
    client: GHClient,
) -> RepositoryInfo:
    """Get repository information.

    Args:
        owner: Repository owner
        repo: Repository name
        client: GitHub client

    Returns:
        Repository information
    """
    try:
        repo_info = client.get_repository(f"{owner}/{repo}")
        return RepositoryInfo(
            full_name=repo_info.full_name,
            name=repo_info.name,
            owner=repo_info.owner,
            default_branch=repo_info.default_branch,
            private=repo_info.private,
            description=repo_info.description,
            clone_url=repo_info.clone_url,
        )
    except GitHubNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Repository {owner}/{repo} not found",
        )
    except GitHubClientError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    finally:
        client.close()


@router.get(
    "/{owner}/{repo}/branches",
    response_model=list[BranchInfo],
    responses={404: {"model": ErrorResponse, "description": "Repository not found"}},
)
async def list_branches(
    owner: str,
    repo: str,
    client: GHClient,
    limit: int = Query(100, ge=1, le=500, description="Maximum branches to return"),
) -> list[BranchInfo]:
    """List branches in a repository.

    Args:
        owner: Repository owner
        repo: Repository name
        client: GitHub client
        limit: Maximum branches

    Returns:
        List of branch information
    """
    try:
        full_name = f"{owner}/{repo}"
        repo_info = client.get_repository(full_name)
        branches = client.list_branches(full_name, limit=limit)

        return [
            BranchInfo(
                name=b.name,
                sha=b.sha,
                is_default=(b.name == repo_info.default_branch),
                protected=b.protected,
            )
            for b in branches
        ]
    except GitHubNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Repository {owner}/{repo} not found",
        )
    except GitHubClientError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    finally:
        client.close()


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    responses={404: {"model": ErrorResponse, "description": "Repository not found"}},
)
async def analyze_repository(
    request: AnalysisRequest,
    x_token_id: Annotated[int, Header(description="GitHub token ID")],
    db: DbSession,
    token_service: TokenSvc,
) -> AnalysisResponse:
    """Analyze a repository's test automation structure.

    Args:
        request: Analysis request
        x_token_id: Token ID from header
        db: Database session
        token_service: Token service

    Returns:
        Analysis results
    """
    from test_automation_agent.analyzer import AnalysisCacheService, RepoAnalyzer
    from test_automation_agent.github import TokenNotFoundError

    try:
        client = await token_service.get_client(x_token_id)

        # Extract repo name
        repo_url = request.repository_url.rstrip("/")
        if repo_url.startswith("https://github.com/"):
            repo_name = repo_url[19:]
        else:
            repo_name = repo_url

        if repo_name.endswith(".git"):
            repo_name = repo_name[:-4]

        # Get repo info and target branch
        repo_info = client.get_repository(repo_name)
        target_branch = request.branch or repo_info.default_branch

        # Check cache first
        cache_service = AnalysisCacheService(db)
        from_cache = False

        if not request.force_refresh:
            branches = client.list_branches(repo_name)
            current_sha = ""
            for b in branches:
                if b.name == target_branch:
                    current_sha = b.sha
                    break

            cached = await cache_service.get(request.repository_url, target_branch, current_sha)
            if cached:
                analysis = cached
                from_cache = True

        if not from_cache:
            analyzer = RepoAnalyzer(client)
            analysis = await analyzer.analyze(request.repository_url, target_branch)
            await cache_service.set(analysis)

        client.close()

        return AnalysisResponse(
            repo_url=analysis.repo_url,
            branch=analysis.branch,
            commit_sha=analysis.commit_sha,
            analyzed_at=analysis.analyzed_at,
            framework=analysis.framework.value,
            language=analysis.language.value,
            structure=DirectoryStructure(
                root_dir=analysis.structure.root_dir,
                pages_dir=analysis.structure.pages_dir,
                tests_dir=analysis.structure.tests_dir,
                fixtures_dir=analysis.structure.fixtures_dir,
                utils_dir=analysis.structure.utils_dir,
            ),
            conventions=Conventions(
                selector_strategy=analysis.conventions.selector_strategy.value,
                page_object_pattern=analysis.conventions.page_object_pattern,
                import_style=analysis.conventions.import_style,
                file_naming=analysis.conventions.file_naming,
                test_naming=analysis.conventions.test_naming,
            ),
            page_objects=[
                PageObjectInfo(
                    name=po.name,
                    path=po.path,
                    class_name=po.class_name,
                    selectors=po.selectors,
                    methods=po.methods,
                )
                for po in analysis.page_objects
            ],
            from_cache=from_cache,
        )

    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {x_token_id} not found",
        )
    except GitHubNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )
    except GitHubClientError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
