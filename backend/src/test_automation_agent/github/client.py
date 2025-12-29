"""GitHub API client for repository operations."""

from dataclasses import dataclass
from typing import Any

import structlog
from github import Auth, Github, GithubException
from github.Branch import Branch
from github.ContentFile import ContentFile
from github.PullRequest import PullRequest
from github.Repository import Repository

logger = structlog.get_logger(__name__)


@dataclass
class RepositoryInfo:
    """Repository information."""

    full_name: str
    name: str
    owner: str
    default_branch: str
    private: bool
    description: str | None
    url: str
    clone_url: str


@dataclass
class BranchInfo:
    """Branch information."""

    name: str
    sha: str
    protected: bool


@dataclass
class FileContent:
    """File content from repository."""

    path: str
    content: str
    sha: str
    size: int
    encoding: str


@dataclass
class PullRequestInfo:
    """Pull request information."""

    number: int
    title: str
    body: str
    url: str
    html_url: str
    state: str
    head_branch: str
    base_branch: str


class GitHubClientError(Exception):
    """Base exception for GitHub client errors."""

    pass


class GitHubAuthError(GitHubClientError):
    """Authentication error."""

    pass


class GitHubNotFoundError(GitHubClientError):
    """Resource not found error."""

    pass


class GitHubRateLimitError(GitHubClientError):
    """Rate limit exceeded error."""

    pass


class GitHubClient:
    """Client for GitHub API operations."""

    def __init__(self, token: str) -> None:
        """Initialize GitHub client with access token.

        Args:
            token: GitHub personal access token
        """
        self._token = token
        self._github: Github | None = None
        self._log = logger.bind(component="github_client")

    @property
    def github(self) -> Github:
        """Get or create GitHub client instance."""
        if self._github is None:
            auth = Auth.Token(self._token)
            self._github = Github(auth=auth)
        return self._github

    def validate_token(self) -> dict[str, Any]:
        """Validate the GitHub token and return user info.

        Returns:
            Dictionary with user information

        Raises:
            GitHubAuthError: If token is invalid
        """
        try:
            user = self.github.get_user()
            return {
                "login": user.login,
                "name": user.name,
                "email": user.email,
                "avatar_url": user.avatar_url,
                "scopes": self._get_token_scopes(),
            }
        except GithubException as e:
            if e.status == 401:
                raise GitHubAuthError("Invalid GitHub token") from e
            raise GitHubClientError(f"Failed to validate token: {e}") from e

    def _get_token_scopes(self) -> list[str]:
        """Get the scopes associated with the token."""
        try:
            # Make a request to get rate limit which includes scope headers
            self.github.get_rate_limit()
            # The scopes are available in the response headers
            if hasattr(self.github, "_Github__requester"):
                headers = self.github._Github__requester.requestHeaders
                if headers and "X-OAuth-Scopes" in headers:
                    return [s.strip() for s in headers["X-OAuth-Scopes"].split(",")]
            return []
        except Exception:
            return []

    def list_repositories(
        self,
        visibility: str | None = None,
        sort: str = "updated",
        limit: int = 100,
    ) -> list[RepositoryInfo]:
        """List repositories accessible with the token.

        Args:
            visibility: Filter by visibility (all, public, private)
            sort: Sort by (created, updated, pushed, full_name)
            limit: Maximum number of repositories to return

        Returns:
            List of repository information
        """
        try:
            user = self.github.get_user()
            repos = user.get_repos(
                visibility=visibility or "all",
                sort=sort,
            )

            result = []
            for repo in repos[:limit]:
                result.append(self._repo_to_info(repo))

            self._log.info(
                "listed_repositories",
                count=len(result),
                visibility=visibility,
            )
            return result

        except GithubException as e:
            self._handle_github_exception(e, "list repositories")
            raise  # This line is never reached but satisfies type checker

    def get_repository(self, full_name: str) -> RepositoryInfo:
        """Get repository information.

        Args:
            full_name: Full repository name (owner/repo)

        Returns:
            Repository information

        Raises:
            GitHubNotFoundError: If repository not found
        """
        try:
            repo = self.github.get_repo(full_name)
            return self._repo_to_info(repo)
        except GithubException as e:
            self._handle_github_exception(e, f"get repository {full_name}")
            raise

    def list_branches(
        self,
        full_name: str,
        limit: int = 100,
    ) -> list[BranchInfo]:
        """List branches in a repository.

        Args:
            full_name: Full repository name (owner/repo)
            limit: Maximum number of branches to return

        Returns:
            List of branch information
        """
        try:
            repo = self.github.get_repo(full_name)
            branches = repo.get_branches()

            result = []
            for branch in branches[:limit]:
                result.append(self._branch_to_info(branch))

            self._log.info(
                "listed_branches",
                repo=full_name,
                count=len(result),
            )
            return result

        except GithubException as e:
            self._handle_github_exception(e, f"list branches for {full_name}")
            raise

    def get_file_content(
        self,
        full_name: str,
        path: str,
        ref: str | None = None,
    ) -> FileContent:
        """Get file content from repository.

        Args:
            full_name: Full repository name (owner/repo)
            path: File path in repository
            ref: Branch, tag, or commit SHA (default: default branch)

        Returns:
            File content

        Raises:
            GitHubNotFoundError: If file not found
        """
        try:
            repo = self.github.get_repo(full_name)
            content = repo.get_contents(path, ref=ref)

            if isinstance(content, list):
                raise GitHubClientError(f"Path {path} is a directory, not a file")

            return self._content_to_info(content)

        except GithubException as e:
            self._handle_github_exception(e, f"get file {path} from {full_name}")
            raise

    def list_directory(
        self,
        full_name: str,
        path: str = "",
        ref: str | None = None,
    ) -> list[dict[str, Any]]:
        """List directory contents.

        Args:
            full_name: Full repository name (owner/repo)
            path: Directory path in repository
            ref: Branch, tag, or commit SHA

        Returns:
            List of file/directory entries
        """
        try:
            repo = self.github.get_repo(full_name)
            contents = repo.get_contents(path, ref=ref)

            if not isinstance(contents, list):
                contents = [contents]

            return [
                {
                    "name": item.name,
                    "path": item.path,
                    "type": item.type,
                    "size": item.size,
                    "sha": item.sha,
                }
                for item in contents
            ]

        except GithubException as e:
            self._handle_github_exception(e, f"list directory {path} in {full_name}")
            raise

    def create_branch(
        self,
        full_name: str,
        branch_name: str,
        source_branch: str | None = None,
    ) -> BranchInfo:
        """Create a new branch.

        Args:
            full_name: Full repository name (owner/repo)
            branch_name: Name for the new branch
            source_branch: Source branch (default: default branch)

        Returns:
            Created branch information
        """
        try:
            repo = self.github.get_repo(full_name)

            # Get source branch SHA
            source = source_branch or repo.default_branch
            source_ref = repo.get_branch(source)
            sha = source_ref.commit.sha

            # Create new branch
            ref = repo.create_git_ref(
                ref=f"refs/heads/{branch_name}",
                sha=sha,
            )

            self._log.info(
                "created_branch",
                repo=full_name,
                branch=branch_name,
                source=source,
            )

            return BranchInfo(
                name=branch_name,
                sha=sha,
                protected=False,
            )

        except GithubException as e:
            self._handle_github_exception(e, f"create branch {branch_name} in {full_name}")
            raise

    def create_or_update_file(
        self,
        full_name: str,
        path: str,
        content: str,
        message: str,
        branch: str,
        sha: str | None = None,
    ) -> dict[str, Any]:
        """Create or update a file in the repository.

        Args:
            full_name: Full repository name (owner/repo)
            path: File path in repository
            content: File content
            message: Commit message
            branch: Target branch
            sha: Current file SHA (required for updates)

        Returns:
            Commit information
        """
        try:
            repo = self.github.get_repo(full_name)

            if sha:
                # Update existing file
                result = repo.update_file(
                    path=path,
                    message=message,
                    content=content,
                    sha=sha,
                    branch=branch,
                )
            else:
                # Create new file
                result = repo.create_file(
                    path=path,
                    message=message,
                    content=content,
                    branch=branch,
                )

            self._log.info(
                "created_or_updated_file",
                repo=full_name,
                path=path,
                branch=branch,
            )

            return {
                "commit_sha": result["commit"].sha,
                "content_sha": result["content"].sha,
            }

        except GithubException as e:
            self._handle_github_exception(e, f"create/update file {path} in {full_name}")
            raise

    def create_pull_request(
        self,
        full_name: str,
        title: str,
        body: str,
        head: str,
        base: str,
        draft: bool = False,
    ) -> PullRequestInfo:
        """Create a pull request.

        Args:
            full_name: Full repository name (owner/repo)
            title: PR title
            body: PR description
            head: Head branch
            base: Base branch
            draft: Create as draft PR

        Returns:
            Pull request information
        """
        try:
            repo = self.github.get_repo(full_name)

            pr = repo.create_pull(
                title=title,
                body=body,
                head=head,
                base=base,
                draft=draft,
            )

            self._log.info(
                "created_pull_request",
                repo=full_name,
                pr_number=pr.number,
                head=head,
                base=base,
            )

            return self._pr_to_info(pr)

        except GithubException as e:
            self._handle_github_exception(e, f"create PR in {full_name}")
            raise

    def get_pull_request(self, full_name: str, pr_number: int) -> PullRequestInfo:
        """Get pull request information.

        Args:
            full_name: Full repository name (owner/repo)
            pr_number: Pull request number

        Returns:
            Pull request information
        """
        try:
            repo = self.github.get_repo(full_name)
            pr = repo.get_pull(pr_number)
            return self._pr_to_info(pr)
        except GithubException as e:
            self._handle_github_exception(e, f"get PR #{pr_number} in {full_name}")
            raise

    def close(self) -> None:
        """Close the GitHub client connection."""
        if self._github:
            self._github.close()
            self._github = None

    def _repo_to_info(self, repo: Repository) -> RepositoryInfo:
        """Convert Repository to RepositoryInfo."""
        return RepositoryInfo(
            full_name=repo.full_name,
            name=repo.name,
            owner=repo.owner.login,
            default_branch=repo.default_branch,
            private=repo.private,
            description=repo.description,
            url=repo.url,
            clone_url=repo.clone_url,
        )

    def _branch_to_info(self, branch: Branch) -> BranchInfo:
        """Convert Branch to BranchInfo."""
        return BranchInfo(
            name=branch.name,
            sha=branch.commit.sha,
            protected=branch.protected,
        )

    def _content_to_info(self, content: ContentFile) -> FileContent:
        """Convert ContentFile to FileContent."""
        return FileContent(
            path=content.path,
            content=content.decoded_content.decode("utf-8"),
            sha=content.sha,
            size=content.size,
            encoding=content.encoding,
        )

    def _pr_to_info(self, pr: PullRequest) -> PullRequestInfo:
        """Convert PullRequest to PullRequestInfo."""
        return PullRequestInfo(
            number=pr.number,
            title=pr.title,
            body=pr.body or "",
            url=pr.url,
            html_url=pr.html_url,
            state=pr.state,
            head_branch=pr.head.ref,
            base_branch=pr.base.ref,
        )

    def _handle_github_exception(self, e: GithubException, operation: str) -> None:
        """Handle GitHub exceptions and convert to appropriate error types."""
        if e.status == 401:
            raise GitHubAuthError(f"Authentication failed while trying to {operation}") from e
        elif e.status == 403:
            if "rate limit" in str(e.data).lower():
                raise GitHubRateLimitError(f"Rate limit exceeded while trying to {operation}") from e
            raise GitHubClientError(f"Access forbidden while trying to {operation}: {e}") from e
        elif e.status == 404:
            raise GitHubNotFoundError(f"Not found while trying to {operation}") from e
        else:
            raise GitHubClientError(f"GitHub API error while trying to {operation}: {e}") from e
