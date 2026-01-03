"""gRPC service implementation for Test Automation Agent."""

from typing import Any, Callable

import grpc
import structlog
from google.protobuf import json_format
from sqlalchemy.ext.asyncio import AsyncSession

from test_automation_agent.db.database import async_session_maker
from test_automation_agent.github import (
    DuplicateTokenError,
    GitHubClient,
    GitHubClientError,
    GitHubNotFoundError,
    TokenNotFoundError,
    TokenService,
    TokenValidationError,
)
from test_automation_agent.proto import test_automation_pb2, test_automation_pb2_grpc

logger = structlog.get_logger(__name__)


def _extract_repo_name(url: str) -> str:
    """Extract repository full name from GitHub URL.

    Args:
        url: GitHub repository URL (https://github.com/owner/repo or owner/repo)

    Returns:
        Repository full name (owner/repo)
    """
    # Handle different URL formats
    url = url.rstrip("/")

    if url.startswith("https://github.com/"):
        url = url[19:]  # Remove https://github.com/
    elif url.startswith("git@github.com:"):
        url = url[15:]  # Remove git@github.com:

    # Remove .git suffix if present
    if url.endswith(".git"):
        url = url[:-4]

    return url


class TestAutomationServicer(test_automation_pb2_grpc.TestAutomationServiceServicer):
    """Implementation of TestAutomationService gRPC service."""

    def __init__(self) -> None:
        """Initialize the servicer."""
        self._log = logger.bind(component="grpc_servicer")

    async def _get_session(self) -> AsyncSession:
        """Get a database session.

        Note: Caller is responsible for closing the session.
        """
        session = async_session_maker()
        return session

    async def GenerateAutomation(
        self,
        request: test_automation_pb2.GenerateAutomationRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.GenerateAutomationResponse:
        """Generate automation scripts from test cases."""
        self._log.info(
            "GenerateAutomation called",
            request_id=request.request_id,
            test_case_count=len(request.test_cases),
            repo_url=request.repository_url,
        )

        try:
            from test_automation_agent.analyzer import RepoAnalyzer
            from test_automation_agent.config import settings
            from test_automation_agent.generator import (
                GenerationEngine,
                GenerationRequest,
                TestCaseFormat,
                TestCaseInput,
            )
            from test_automation_agent.llm import AnthropicClient
            from test_automation_agent.screenshot import ScreenshotAnalyzer

            # Validate API key
            if not settings.anthropic_api_key:
                return test_automation_pb2.GenerateAutomationResponse(
                    request_id=request.request_id,
                    success=False,
                    error="Anthropic API key not configured",
                )

            session = await self._get_session()
            token_service = TokenService(session)

            # Get GitHub client
            client = await token_service.get_client(int(request.github_token_id))

            # Analyze repository
            repo_name = _extract_repo_name(request.repository_url)
            analyzer = RepoAnalyzer(client)
            target_branch = request.base_branch if request.base_branch else None
            repo_analysis = await analyzer.analyze(request.repository_url, target_branch)

            # Create LLM client
            llm_client = AnthropicClient(
                api_key=settings.anthropic_api_key,
                model=settings.default_llm_model,
            )

            # Analyze screenshots if provided
            screenshot_analysis = []
            if request.screenshots:
                screenshot_analyzer = ScreenshotAnalyzer(llm_client)
                for screenshot in request.screenshots:
                    try:
                        analysis = await screenshot_analyzer.analyze(
                            image_data=bytes(screenshot.image_data),
                            filename=screenshot.filename,
                        )
                        screenshot_analysis.append(analysis.to_dict())
                    except Exception as e:
                        self._log.warning(
                            "screenshot_analysis_failed",
                            filename=screenshot.filename,
                            error=str(e),
                        )

            # Convert test cases
            test_cases = []
            for tc in request.test_cases:
                format_val = tc.format if tc.format else "traditional"
                try:
                    tc_format = TestCaseFormat(format_val)
                except ValueError:
                    tc_format = TestCaseFormat.TRADITIONAL

                test_cases.append(
                    TestCaseInput(
                        id=tc.id,
                        title=tc.title,
                        content=tc.content,
                        format=tc_format,
                        tags=list(tc.tags),
                    )
                )

            # Create generation context
            generation_context = GenerationEngine.create_context_from_analysis(
                repo_analysis.to_dict()
            )

            # Create generation request
            gen_request = GenerationRequest(
                request_id=request.request_id,
                test_cases=test_cases,
                context=generation_context,
                screenshot_analysis=screenshot_analysis,
            )

            # Generate code
            engine = GenerationEngine(llm_client)
            result = await engine.generate(gen_request)

            await llm_client.close()
            client.close()
            await session.close()

            if not result.success:
                return test_automation_pb2.GenerateAutomationResponse(
                    request_id=request.request_id,
                    success=False,
                    error=result.error,
                )

            # Convert to proto response
            generated_files = [
                test_automation_pb2.GeneratedFile(
                    path=f.path,
                    content=f.content,
                    change_type=f.change_type.value,
                    description=f.description,
                )
                for f in result.files
            ]

            return test_automation_pb2.GenerateAutomationResponse(
                request_id=request.request_id,
                success=True,
                files=generated_files,
                metadata=test_automation_pb2.GenerationMetadata(
                    llm_provider="anthropic",
                    tokens_used=result.tokens_used,
                    generation_time_ms=result.generation_time_ms,
                    test_count=len(test_cases),
                    files_created=result.page_objects_created + result.test_specs_created + result.fixtures_created,
                    files_modified=result.page_objects_modified + result.test_specs_modified,
                ),
            )

        except TokenNotFoundError as e:
            return test_automation_pb2.GenerateAutomationResponse(
                request_id=request.request_id,
                success=False,
                error=str(e),
            )
        except GitHubClientError as e:
            return test_automation_pb2.GenerateAutomationResponse(
                request_id=request.request_id,
                success=False,
                error=str(e),
            )
        except Exception as e:
            self._log.error("GenerateAutomation failed", error=str(e))
            return test_automation_pb2.GenerateAutomationResponse(
                request_id=request.request_id,
                success=False,
                error=f"Internal error: {e}",
            )

    async def ScaffoldProject(
        self,
        request: test_automation_pb2.ScaffoldProjectRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.ScaffoldProjectResponse:
        """Scaffold a new automation project."""
        self._log.info("ScaffoldProject called", request_id=request.request_id)
        # TODO: Implement scaffolding logic in Phase 3
        return test_automation_pb2.ScaffoldProjectResponse(
            request_id=request.request_id,
            success=False,
            error="Not implemented yet",
        )

    async def AnalyzeRepository(
        self,
        request: test_automation_pb2.AnalyzeRepositoryRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.AnalyzeRepositoryResponse:
        """Analyze a repository's structure and conventions."""
        self._log.info(
            "AnalyzeRepository called",
            request_id=request.request_id,
            repo_url=request.repository_url,
            branch=request.branch,
            force_refresh=request.force_refresh,
        )

        try:
            from test_automation_agent.analyzer import (
                AnalysisCacheService,
                RepoAnalyzer,
            )

            session = await self._get_session()
            token_service = TokenService(session)

            # Get GitHub client
            client = await token_service.get_client(int(request.github_token_id))

            # Extract repo name and get branch info
            repo_name = _extract_repo_name(request.repository_url)
            repo_info = client.get_repository(repo_name)
            target_branch = request.branch if request.branch else repo_info.default_branch

            # Get current commit SHA
            branches = client.list_branches(repo_name)
            current_sha = ""
            for b in branches:
                if b.name == target_branch:
                    current_sha = b.sha
                    break

            # Check cache first (unless force refresh)
            cache_service = AnalysisCacheService(session)
            from_cache = False

            if not request.force_refresh:
                cached_analysis = await cache_service.get(
                    request.repository_url,
                    target_branch,
                    current_sha,
                )
                if cached_analysis:
                    from_cache = True
                    analysis = cached_analysis

            if not from_cache:
                # Run full analysis
                analyzer = RepoAnalyzer(client)
                analysis = await analyzer.analyze(request.repository_url, target_branch)

                # Cache the result
                await cache_service.set(analysis)

            client.close()
            await session.close()

            # Build response
            return test_automation_pb2.AnalyzeRepositoryResponse(
                request_id=request.request_id,
                success=True,
                from_cache=from_cache,
                analysis=test_automation_pb2.RepositoryAnalysis(
                    repo_url=analysis.repo_url,
                    branch=analysis.branch,
                    commit_sha=analysis.commit_sha,
                    analyzed_at=analysis.analyzed_at.isoformat(),
                    framework=analysis.framework.value,
                    language=analysis.language.value,
                    structure=test_automation_pb2.DirectoryStructure(
                        root_dir=analysis.structure.root_dir,
                        pages_dir=analysis.structure.pages_dir,
                        tests_dir=analysis.structure.tests_dir,
                        fixtures_dir=analysis.structure.fixtures_dir,
                        utils_dir=analysis.structure.utils_dir,
                    ),
                    page_objects=[
                        test_automation_pb2.PageObjectInfo(
                            name=po.name,
                            path=po.path,
                            class_name=po.class_name,
                            selectors=po.selectors,
                            methods=po.methods,
                        )
                        for po in analysis.page_objects
                    ],
                    conventions=test_automation_pb2.Conventions(
                        selector_strategy=analysis.conventions.selector_strategy.value,
                        page_object_pattern=analysis.conventions.page_object_pattern,
                        import_style=analysis.conventions.import_style,
                        file_naming=analysis.conventions.file_naming,
                        test_naming=analysis.conventions.test_naming,
                    ),
                    samples=test_automation_pb2.CodeSamples(
                        page_object=analysis.samples.page_object,
                        test_spec=analysis.samples.test_spec,
                        fixture=analysis.samples.fixture,
                    ),
                ),
            )

        except TokenNotFoundError as e:
            return test_automation_pb2.AnalyzeRepositoryResponse(
                request_id=request.request_id,
                success=False,
                error=str(e),
            )
        except GitHubNotFoundError as e:
            return test_automation_pb2.AnalyzeRepositoryResponse(
                request_id=request.request_id,
                success=False,
                error=str(e),
            )
        except GitHubClientError as e:
            return test_automation_pb2.AnalyzeRepositoryResponse(
                request_id=request.request_id,
                success=False,
                error=str(e),
            )
        except Exception as e:
            self._log.error("AnalyzeRepository failed", error=str(e))
            return test_automation_pb2.AnalyzeRepositoryResponse(
                request_id=request.request_id,
                success=False,
                error=f"Internal error: {e}",
            )

    async def ListBranches(
        self,
        request: test_automation_pb2.ListBranchesRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.ListBranchesResponse:
        """List branches for a repository."""
        self._log.info(
            "ListBranches called",
            repo_url=request.repository_url,
            token_id=request.github_token_id,
        )

        try:
            session = await self._get_session()
            token_service = TokenService(session)

            # Get client for the token
            client = await token_service.get_client(int(request.github_token_id))

            # Extract repo name and list branches
            repo_name = _extract_repo_name(request.repository_url)
            repo_info = client.get_repository(repo_name)
            branches = client.list_branches(repo_name)

            # Convert to proto messages
            branch_infos = []
            for branch in branches:
                branch_infos.append(
                    test_automation_pb2.BranchInfo(
                        name=branch.name,
                        commit_sha=branch.sha,
                        is_default=(branch.name == repo_info.default_branch),
                        has_cached_analysis=False,  # TODO: Check cache
                    )
                )

            client.close()
            await session.close()

            return test_automation_pb2.ListBranchesResponse(branches=branch_infos)

        except TokenNotFoundError as e:
            return test_automation_pb2.ListBranchesResponse(error=str(e))
        except GitHubNotFoundError as e:
            return test_automation_pb2.ListBranchesResponse(error=str(e))
        except GitHubClientError as e:
            return test_automation_pb2.ListBranchesResponse(error=str(e))
        except Exception as e:
            self._log.error("ListBranches failed", error=str(e))
            return test_automation_pb2.ListBranchesResponse(error=f"Internal error: {e}")

    async def CreatePullRequest(
        self,
        request: test_automation_pb2.CreatePullRequestRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.CreatePullRequestResponse:
        """Create a pull request with generated code."""
        self._log.info(
            "CreatePullRequest called",
            request_id=request.request_id,
            file_count=len(request.files),
        )

        try:
            from test_automation_agent.git import (
                FileChange,
                FileChangeType,
                PRRequest,
                PRService,
                PRStatus,
            )

            session = await self._get_session()
            token_service = TokenService(session)

            # Get client for the token
            client = await token_service.get_client(int(request.github_token_id))

            # Convert files to FileChange objects
            file_changes = []
            for file in request.files:
                change_type = FileChangeType.ADDED
                if file.change_type == "modified":
                    change_type = FileChangeType.MODIFIED

                file_changes.append(FileChange(
                    path=file.path,
                    content=file.content,
                    change_type=change_type,
                    description=getattr(file, 'description', ''),
                ))

            # Create PR request
            pr_request = PRRequest(
                repository_url=request.repository_url,
                base_branch=request.base_branch,
                files=file_changes,
                title=request.title,
                description=request.description,
                branch_name=request.feature_branch,
                draft=getattr(request, 'draft', False),
            )

            # Use PRService to create PR via GitHub API (faster, no local clone)
            pr_service = PRService(client)
            result = pr_service.create_pr_via_api(pr_request)

            client.close()
            await session.close()

            if result.success:
                return test_automation_pb2.CreatePullRequestResponse(
                    success=True,
                    pull_request=test_automation_pb2.PullRequestInfo(
                        created=True,
                        url=result.pr_url or "",
                        number=result.pr_number or 0,
                        branch=result.branch_name,
                    ),
                )
            else:
                return test_automation_pb2.CreatePullRequestResponse(
                    success=False,
                    error=result.error or "Unknown error",
                )

        except TokenNotFoundError as e:
            return test_automation_pb2.CreatePullRequestResponse(
                success=False, error=str(e)
            )
        except GitHubClientError as e:
            return test_automation_pb2.CreatePullRequestResponse(
                success=False, error=str(e)
            )
        except Exception as e:
            self._log.error("CreatePullRequest failed", error=str(e))
            return test_automation_pb2.CreatePullRequestResponse(
                success=False, error=f"Internal error: {e}"
            )

    async def GetHistory(
        self,
        request: test_automation_pb2.GetHistoryRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.GetHistoryResponse:
        """Get generation history."""
        self._log.info("GetHistory called")
        # TODO: Implement history retrieval in Phase 5
        return test_automation_pb2.GetHistoryResponse(entries=[], total=0)

    async def AddGitHubToken(
        self,
        request: test_automation_pb2.AddTokenRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.AddTokenResponse:
        """Add a GitHub token."""
        self._log.info("AddGitHubToken called", name=request.name)

        try:
            session = await self._get_session()
            token_service = TokenService(session)

            token_info = await token_service.add_token(
                name=request.name,
                token=request.token,
                validate=True,
            )

            await session.close()

            return test_automation_pb2.AddTokenResponse(
                success=True,
                token_id=str(token_info.id),
                scopes=token_info.scopes,
            )

        except DuplicateTokenError as e:
            return test_automation_pb2.AddTokenResponse(success=False, error=str(e))
        except TokenValidationError as e:
            return test_automation_pb2.AddTokenResponse(success=False, error=str(e))
        except Exception as e:
            self._log.error("AddGitHubToken failed", error=str(e))
            return test_automation_pb2.AddTokenResponse(
                success=False, error=f"Internal error: {e}"
            )

    async def ListGitHubTokens(
        self,
        request: test_automation_pb2.ListTokensRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.ListTokensResponse:
        """List all GitHub tokens."""
        self._log.info("ListGitHubTokens called")

        try:
            session = await self._get_session()
            token_service = TokenService(session)

            tokens = await token_service.list_tokens()
            await session.close()

            token_infos = []
            for token in tokens:
                token_infos.append(
                    test_automation_pb2.TokenInfo(
                        id=str(token.id),
                        name=token.name,
                        scopes=token.scopes,
                        created_at=token.created_at.isoformat(),
                        last_used_at=(
                            token.last_used_at.isoformat() if token.last_used_at else ""
                        ),
                    )
                )

            return test_automation_pb2.ListTokensResponse(tokens=token_infos)

        except Exception as e:
            self._log.error("ListGitHubTokens failed", error=str(e))
            return test_automation_pb2.ListTokensResponse(tokens=[])

    async def DeleteGitHubToken(
        self,
        request: test_automation_pb2.DeleteTokenRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.DeleteTokenResponse:
        """Delete a GitHub token."""
        self._log.info("DeleteGitHubToken called", token_id=request.token_id)

        try:
            session = await self._get_session()
            token_service = TokenService(session)

            deleted = await token_service.delete_token(int(request.token_id))
            await session.close()

            if deleted:
                return test_automation_pb2.DeleteTokenResponse(success=True)
            else:
                return test_automation_pb2.DeleteTokenResponse(
                    success=False, error="Token not found"
                )

        except Exception as e:
            self._log.error("DeleteGitHubToken failed", error=str(e))
            return test_automation_pb2.DeleteTokenResponse(
                success=False, error=f"Internal error: {e}"
            )

    async def ValidateGitHubToken(
        self,
        request: test_automation_pb2.ValidateTokenRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.ValidateTokenResponse:
        """Validate a GitHub token."""
        self._log.info("ValidateGitHubToken called", token_id=request.token_id)

        try:
            session = await self._get_session()
            token_service = TokenService(session)

            result = await token_service.validate_token(int(request.token_id))
            await session.close()

            if result["valid"]:
                user = result.get("user", {})
                return test_automation_pb2.ValidateTokenResponse(
                    success=True,
                    valid=True,
                    owner=user.get("login", ""),
                    scopes=user.get("scopes", []),
                )
            else:
                return test_automation_pb2.ValidateTokenResponse(
                    success=True,
                    valid=False,
                    error=result.get("error", "Token validation failed"),
                )

        except TokenNotFoundError as e:
            return test_automation_pb2.ValidateTokenResponse(
                success=False, error=str(e)
            )
        except Exception as e:
            self._log.error("ValidateGitHubToken failed", error=str(e))
            return test_automation_pb2.ValidateTokenResponse(
                success=False, error=f"Internal error: {e}"
            )

    async def ListRepositories(
        self,
        request: test_automation_pb2.ListRepositoriesRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.ListRepositoriesResponse:
        """List repositories accessible with a token."""
        self._log.info(
            "ListRepositories called",
            token_id=request.github_token_id,
            visibility=request.visibility,
        )

        try:
            session = await self._get_session()
            token_service = TokenService(session)

            # Get client for the token
            client = await token_service.get_client(int(request.github_token_id))

            # List repositories
            limit = request.limit if request.limit > 0 else 100
            visibility = request.visibility if request.visibility else None
            repos = client.list_repositories(visibility=visibility, limit=limit)

            client.close()
            await session.close()

            # Convert to proto messages
            repo_infos = []
            for repo in repos:
                repo_infos.append(
                    test_automation_pb2.RepositoryInfo(
                        full_name=repo.full_name,
                        name=repo.name,
                        owner=repo.owner,
                        default_branch=repo.default_branch,
                        private=repo.private,
                        description=repo.description or "",
                        url=repo.url,
                        clone_url=repo.clone_url,
                    )
                )

            return test_automation_pb2.ListRepositoriesResponse(repositories=repo_infos)

        except TokenNotFoundError as e:
            return test_automation_pb2.ListRepositoriesResponse(error=str(e))
        except GitHubClientError as e:
            return test_automation_pb2.ListRepositoriesResponse(error=str(e))
        except Exception as e:
            self._log.error("ListRepositories failed", error=str(e))
            return test_automation_pb2.ListRepositoriesResponse(
                error=f"Internal error: {e}"
            )

    async def AnalyzeScreenshots(
        self,
        request: test_automation_pb2.AnalyzeScreenshotsRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.AnalyzeScreenshotsResponse:
        """Analyze screenshots using Claude Vision."""
        self._log.info(
            "AnalyzeScreenshots called",
            request_id=request.request_id,
            screenshot_count=len(request.screenshots),
            has_test_steps=bool(request.test_steps),
        )

        try:
            from test_automation_agent.config import settings
            from test_automation_agent.llm import AnthropicClient
            from test_automation_agent.screenshot import (
                ScreenshotAnalyzer,
                ScreenshotAnalyzerError,
            )

            # Validate API key
            if not settings.anthropic_api_key:
                return test_automation_pb2.AnalyzeScreenshotsResponse(
                    request_id=request.request_id,
                    success=False,
                    error="Anthropic API key not configured",
                )

            # Create LLM client and analyzer
            llm_client = AnthropicClient(
                api_key=settings.anthropic_api_key,
                model=settings.default_llm_model,
            )
            analyzer = ScreenshotAnalyzer(llm_client)

            # Extract test steps
            test_steps = list(request.test_steps) if request.test_steps else None

            # Analyze each screenshot
            results = []
            total_tokens = 0

            for screenshot in request.screenshots:
                try:
                    analysis = await analyzer.analyze(
                        image_data=bytes(screenshot.image_data),
                        filename=screenshot.filename,
                        test_steps=test_steps,
                    )
                    total_tokens += analysis.tokens_used

                    # Convert to proto
                    result = test_automation_pb2.ScreenshotAnalysisResult(
                        filename=analysis.filename,
                        width=analysis.width,
                        height=analysis.height,
                        page_title=analysis.page_title,
                        page_description=analysis.page_description,
                        detected_page_type=analysis.detected_page_type,
                        elements=[
                            test_automation_pb2.UIElementInfo(
                                element_type=e.element_type.value,
                                text=e.text or "",
                                placeholder=e.placeholder or "",
                                aria_label=e.aria_label or "",
                                description=e.description,
                                is_interactive=e.is_interactive,
                                state=e.state,
                                selectors=[
                                    test_automation_pb2.SuggestedSelectorInfo(
                                        selector_type=s.selector_type.value,
                                        value=s.value,
                                        confidence=s.confidence,
                                        playwright_code=s.playwright_code,
                                    )
                                    for s in e.suggested_selectors
                                ],
                            )
                            for e in analysis.elements
                        ],
                        step_mappings=[
                            test_automation_pb2.TestStepMappingInfo(
                                step_text=m.step_text,
                                step_number=m.step_number,
                                matched_elements=[
                                    test_automation_pb2.UIElementInfo(
                                        element_type=e.element_type.value,
                                        text=e.text or "",
                                        placeholder=e.placeholder or "",
                                        aria_label=e.aria_label or "",
                                        description=e.description,
                                        is_interactive=e.is_interactive,
                                        state=e.state,
                                        selectors=[
                                            test_automation_pb2.SuggestedSelectorInfo(
                                                selector_type=s.selector_type.value,
                                                value=s.value,
                                                confidence=s.confidence,
                                                playwright_code=s.playwright_code,
                                            )
                                            for s in e.suggested_selectors
                                        ],
                                    )
                                    for e in m.matched_elements
                                ],
                                suggested_action=m.suggested_action,
                                playwright_code=m.playwright_code,
                                confidence=m.confidence,
                            )
                            for m in analysis.step_mappings
                        ],
                        analysis_notes=analysis.analysis_notes,
                        tokens_used=analysis.tokens_used,
                    )
                    results.append(result)

                except ScreenshotAnalyzerError as e:
                    self._log.warning(
                        "Screenshot analysis failed",
                        filename=screenshot.filename,
                        error=str(e),
                    )
                    # Add partial result with error
                    results.append(
                        test_automation_pb2.ScreenshotAnalysisResult(
                            filename=screenshot.filename,
                            analysis_notes=f"Analysis failed: {e}",
                        )
                    )

            await llm_client.close()

            return test_automation_pb2.AnalyzeScreenshotsResponse(
                request_id=request.request_id,
                success=True,
                results=results,
                total_tokens_used=total_tokens,
            )

        except Exception as e:
            self._log.error("AnalyzeScreenshots failed", error=str(e))
            return test_automation_pb2.AnalyzeScreenshotsResponse(
                request_id=request.request_id,
                success=False,
                error=f"Internal error: {e}",
            )

    async def HealthCheck(
        self,
        request: test_automation_pb2.HealthCheckRequest,
        context: grpc.aio.ServicerContext,
    ) -> test_automation_pb2.HealthCheckResponse:
        """Health check endpoint."""
        self._log.debug("HealthCheck called")

        components = {
            "grpc": "healthy",
            "database": "healthy",  # TODO: Actually check database
        }

        return test_automation_pb2.HealthCheckResponse(
            status="healthy",
            components=components,
        )
