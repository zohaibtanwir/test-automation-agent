"""PR service - orchestrates Git operations and PR creation."""

import re
from typing import Any

import structlog

from test_automation_agent.generator.models import GeneratedFile, GenerationResult
from test_automation_agent.git.file_writer import FileWriter
from test_automation_agent.git.models import (
    BranchConfig,
    FileChange,
    GitConfig,
    PRRequest,
    PRResult,
    PRStatus,
)
from test_automation_agent.git.operations import (
    GitBranchError,
    GitCloneError,
    GitCommitError,
    GitOperations,
    GitPushError,
)
from test_automation_agent.github.client import (
    GitHubClient,
    GitHubClientError,
    PullRequestInfo,
)

logger = structlog.get_logger(__name__)


class PRServiceError(Exception):
    """Base exception for PR service errors."""

    pass


class PRService:
    """Orchestrates Git operations and PR creation."""

    def __init__(
        self,
        github_client: GitHubClient,
        git_config: GitConfig | None = None,
        branch_config: BranchConfig | None = None,
    ) -> None:
        """Initialize PR service.

        Args:
            github_client: GitHub client for API operations
            git_config: Git configuration (optional)
            branch_config: Branch naming configuration (optional)
        """
        self._github = github_client
        self._git_config = git_config or GitConfig()
        self._branch_config = branch_config or BranchConfig()
        self._log = logger.bind(component="pr_service")

    def create_pr_from_generation(
        self,
        generation_result: GenerationResult,
        repository_url: str,
        base_branch: str,
        title: str | None = None,
        description: str | None = None,
        draft: bool = False,
    ) -> PRResult:
        """Create a PR from generation results.

        Args:
            generation_result: Result from code generation
            repository_url: Target repository URL
            base_branch: Base branch for PR
            title: PR title (auto-generated if not provided)
            description: PR description (auto-generated if not provided)
            draft: Create as draft PR

        Returns:
            PRResult with PR details
        """
        if not generation_result.success:
            return PRResult(
                success=False,
                error=f"Generation failed: {generation_result.error}",
                status=PRStatus.FAILED,
            )

        if not generation_result.files:
            return PRResult(
                success=False,
                error="No files to commit",
                status=PRStatus.FAILED,
            )

        # Convert generated files to file changes
        file_changes = self._convert_to_file_changes(generation_result.files)

        # Generate PR title and description if not provided
        if not title:
            title = self._generate_pr_title(generation_result)
        if not description:
            description = self._generate_pr_description(generation_result)

        # Create PR request
        pr_request = PRRequest(
            repository_url=repository_url,
            base_branch=base_branch,
            files=file_changes,
            title=title,
            description=description,
            draft=draft,
        )

        return self.create_pr(pr_request)

    def create_pr(self, request: PRRequest) -> PRResult:
        """Create a pull request with the given files.

        Args:
            request: PR request with files and metadata

        Returns:
            PRResult with PR details
        """
        self._log.info(
            "creating_pr",
            repo=request.repository_url,
            files=len(request.files),
        )

        git_ops = GitOperations(self._git_config)

        try:
            # Extract repo full name from URL
            full_name = self._extract_repo_name(request.repository_url)

            # Get token from GitHub client
            token = self._github._token

            # Clone repository
            work_dir = git_ops.clone(
                url=request.repository_url,
                branch=request.base_branch,
                token=token,
            )

            # Generate branch name
            branch_name = request.branch_name or self._branch_config.generate_branch_name(
                request.title or "test-automation"
            )

            # Create and checkout branch
            git_ops.create_branch(branch_name, checkout=True)

            # Write files
            file_writer = FileWriter(work_dir)

            # Validate paths first
            validations = file_writer.validate_paths(request.files)
            invalid_paths = [v for v in validations if not v["valid"]]
            if invalid_paths:
                return PRResult(
                    success=False,
                    error=f"Invalid file paths: {invalid_paths}",
                    status=PRStatus.FAILED,
                )

            # Write files
            write_results = file_writer.write_files(request.files)
            failed_writes = [r for r in write_results if not r.get("success", False)]
            if failed_writes:
                return PRResult(
                    success=False,
                    error=f"Failed to write files: {failed_writes}",
                    status=PRStatus.FAILED,
                )

            # Stage files
            paths_to_stage = [f.path for f in request.files]
            git_ops.stage_files(paths_to_stage)

            # Create commit
            commit_message = self._generate_commit_message(request)
            commit_info = git_ops.commit(commit_message)

            # Push to remote
            git_ops.push(branch=branch_name, set_upstream=True)

            # Create PR via GitHub API
            pr_info = self._github.create_pull_request(
                full_name=full_name,
                title=request.title or "Add test automation",
                body=request.description or "",
                head=branch_name,
                base=request.base_branch,
                draft=request.draft,
            )

            self._log.info(
                "pr_created",
                pr_number=pr_info.number,
                url=pr_info.html_url,
            )

            return PRResult(
                success=True,
                pr_number=pr_info.number,
                pr_url=pr_info.html_url,
                branch_name=branch_name,
                commit_sha=commit_info.sha,
                files_committed=len(request.files),
                status=PRStatus.CREATED,
            )

        except GitCloneError as e:
            self._log.error("pr_creation_failed", stage="clone", error=str(e))
            return PRResult(
                success=False,
                error=f"Clone failed: {e}",
                status=PRStatus.FAILED,
            )

        except GitBranchError as e:
            self._log.error("pr_creation_failed", stage="branch", error=str(e))
            return PRResult(
                success=False,
                error=f"Branch creation failed: {e}",
                status=PRStatus.FAILED,
            )

        except GitCommitError as e:
            self._log.error("pr_creation_failed", stage="commit", error=str(e))
            return PRResult(
                success=False,
                error=f"Commit failed: {e}",
                status=PRStatus.FAILED,
            )

        except GitPushError as e:
            self._log.error("pr_creation_failed", stage="push", error=str(e))
            return PRResult(
                success=False,
                error=f"Push failed: {e}",
                status=PRStatus.FAILED,
            )

        except GitHubClientError as e:
            self._log.error("pr_creation_failed", stage="pr", error=str(e))
            return PRResult(
                success=False,
                error=f"PR creation failed: {e}",
                status=PRStatus.FAILED,
            )

        except Exception as e:
            self._log.error("pr_creation_failed", stage="unknown", error=str(e))
            return PRResult(
                success=False,
                error=f"Unexpected error: {e}",
                status=PRStatus.FAILED,
            )

        finally:
            git_ops.cleanup()

    def create_pr_via_api(
        self,
        request: PRRequest,
    ) -> PRResult:
        """Create a PR using only GitHub API (without local clone).

        This is faster but requires creating files via the API.

        Args:
            request: PR request with files and metadata

        Returns:
            PRResult with PR details
        """
        self._log.info(
            "creating_pr_via_api",
            repo=request.repository_url,
            files=len(request.files),
        )

        try:
            # Extract repo full name
            full_name = self._extract_repo_name(request.repository_url)

            # Generate branch name
            branch_name = request.branch_name or self._branch_config.generate_branch_name(
                request.title or "test-automation"
            )

            # Create branch via API
            self._github.create_branch(
                full_name=full_name,
                branch_name=branch_name,
                source_branch=request.base_branch,
            )

            # Create/update files via API
            commit_sha = ""
            for file_change in request.files:
                # Check if file exists
                existing_sha = None
                try:
                    existing = self._github.get_file_content(
                        full_name=full_name,
                        path=file_change.path,
                        ref=branch_name,
                    )
                    existing_sha = existing.sha
                except Exception:
                    pass  # File doesn't exist

                result = self._github.create_or_update_file(
                    full_name=full_name,
                    path=file_change.path,
                    content=file_change.content,
                    message=f"Add {file_change.path}",
                    branch=branch_name,
                    sha=existing_sha,
                )
                commit_sha = result["commit_sha"]

            # Create PR
            pr_info = self._github.create_pull_request(
                full_name=full_name,
                title=request.title or "Add test automation",
                body=request.description or "",
                head=branch_name,
                base=request.base_branch,
                draft=request.draft,
            )

            self._log.info(
                "pr_created_via_api",
                pr_number=pr_info.number,
                url=pr_info.html_url,
            )

            return PRResult(
                success=True,
                pr_number=pr_info.number,
                pr_url=pr_info.html_url,
                branch_name=branch_name,
                commit_sha=commit_sha,
                files_committed=len(request.files),
                status=PRStatus.CREATED,
            )

        except GitHubClientError as e:
            self._log.error("pr_creation_via_api_failed", error=str(e))
            return PRResult(
                success=False,
                error=f"GitHub API error: {e}",
                status=PRStatus.FAILED,
            )

        except Exception as e:
            self._log.error("pr_creation_via_api_failed", error=str(e))
            return PRResult(
                success=False,
                error=f"Unexpected error: {e}",
                status=PRStatus.FAILED,
            )

    def _convert_to_file_changes(
        self,
        files: list[GeneratedFile],
    ) -> list[FileChange]:
        """Convert GeneratedFiles to FileChanges."""
        from test_automation_agent.git.models import FileChangeType

        changes = []
        for gen_file in files:
            change_type = FileChangeType.MODIFIED
            if gen_file.change_type.value == "new":
                change_type = FileChangeType.ADDED

            changes.append(FileChange(
                path=gen_file.path,
                content=gen_file.content,
                change_type=change_type,
                description=gen_file.description,
            ))

        return changes

    def _extract_repo_name(self, url: str) -> str:
        """Extract owner/repo from GitHub URL.

        Args:
            url: GitHub repository URL

        Returns:
            Full repository name (owner/repo)
        """
        # Handle various URL formats
        # Clean up URL first
        url = url.rstrip("/")
        if url.endswith(".git"):
            url = url[:-4]

        # Simple extraction: get everything after github.com/
        match = re.search(r"github\.com[:/]([^/]+)/([^/]+)", url)
        if match:
            owner = match.group(1)
            repo = match.group(2)
            return f"{owner}/{repo}"

        raise PRServiceError(f"Cannot extract repository name from URL: {url}")

    def _generate_pr_title(self, result: GenerationResult) -> str:
        """Generate a PR title from generation results."""
        parts = []

        if result.test_specs_created:
            parts.append(f"{result.test_specs_created} test spec(s)")
        if result.page_objects_created:
            parts.append(f"{result.page_objects_created} page object(s)")
        if result.fixtures_created:
            parts.append(f"{result.fixtures_created} fixture(s)")

        if parts:
            return f"Add {', '.join(parts)}"

        return "Add test automation"

    def _generate_pr_description(self, result: GenerationResult) -> str:
        """Generate a PR description from generation results."""
        lines = ["## Summary", "", "This PR adds automated test code generated by Test Automation Agent.", ""]

        # Files section
        lines.append("### Generated Files")
        lines.append("")

        for file in result.files:
            icon = "📄"
            if "page" in file.path.lower():
                icon = "📑"
            elif "test" in file.path.lower() or "spec" in file.path.lower():
                icon = "🧪"
            elif "fixture" in file.path.lower():
                icon = "📦"

            status = "new" if file.change_type.value == "new" else "modified"
            lines.append(f"- {icon} `{file.path}` ({status})")

        lines.append("")

        # Metrics section
        lines.append("### Metrics")
        lines.append("")
        lines.append(f"- Page Objects: {result.page_objects_created} created, {result.page_objects_modified} modified")
        lines.append(f"- Test Specs: {result.test_specs_created} created, {result.test_specs_modified} modified")
        lines.append(f"- Fixtures: {result.fixtures_created} created")
        lines.append(f"- Tokens Used: {result.tokens_used}")
        lines.append(f"- Generation Time: {result.generation_time_ms:.0f}ms")
        lines.append("")

        # Footer
        lines.append("---")
        lines.append("*Generated by [Test Automation Agent](https://github.com/test-automation-agent)*")

        return "\n".join(lines)

    def _generate_commit_message(self, request: PRRequest) -> str:
        """Generate a commit message for the PR."""
        file_count = len(request.files)

        if file_count == 1:
            return f"Add {request.files[0].path}"

        # Group files by type
        page_objects = [f for f in request.files if "page" in f.path.lower()]
        test_specs = [f for f in request.files if "test" in f.path.lower() or "spec" in f.path.lower()]
        fixtures = [f for f in request.files if "fixture" in f.path.lower()]

        parts = []
        if test_specs:
            parts.append(f"{len(test_specs)} test spec(s)")
        if page_objects:
            parts.append(f"{len(page_objects)} page object(s)")
        if fixtures:
            parts.append(f"{len(fixtures)} fixture(s)")

        if parts:
            return f"Add {', '.join(parts)}"

        return f"Add {file_count} test automation files"
