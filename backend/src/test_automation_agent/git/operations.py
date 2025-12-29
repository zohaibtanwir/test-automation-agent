"""Git operations using GitPython."""

import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

import structlog
from git import GitCommandError, InvalidGitRepositoryError, Repo
from git.exc import NoSuchPathError

from test_automation_agent.git.models import (
    CommitInfo,
    FileChange,
    FileChangeType,
    GitConfig,
)

logger = structlog.get_logger(__name__)


class GitOperationsError(Exception):
    """Base exception for Git operations errors."""

    pass


class GitCloneError(GitOperationsError):
    """Error during repository clone."""

    pass


class GitBranchError(GitOperationsError):
    """Error during branch operations."""

    pass


class GitCommitError(GitOperationsError):
    """Error during commit operations."""

    pass


class GitPushError(GitOperationsError):
    """Error during push operations."""

    pass


class GitOperations:
    """Handles local Git operations using GitPython."""

    def __init__(self, config: GitConfig | None = None) -> None:
        """Initialize Git operations.

        Args:
            config: Git configuration (optional)
        """
        self._config = config or GitConfig()
        self._log = logger.bind(component="git_operations")
        self._repo: Repo | None = None
        self._work_dir: Path | None = None
        self._temp_dir: str | None = None

    @property
    def repo(self) -> Repo:
        """Get the current repository.

        Raises:
            GitOperationsError: If no repository is loaded
        """
        if self._repo is None:
            raise GitOperationsError("No repository loaded. Call clone() first.")
        return self._repo

    @property
    def work_dir(self) -> Path:
        """Get the working directory.

        Raises:
            GitOperationsError: If no working directory is set
        """
        if self._work_dir is None:
            raise GitOperationsError("No working directory set. Call clone() first.")
        return self._work_dir

    def clone(
        self,
        url: str,
        branch: str | None = None,
        token: str | None = None,
    ) -> Path:
        """Clone a repository to a temporary directory.

        Args:
            url: Repository URL (HTTPS)
            branch: Branch to checkout (optional, uses default branch)
            token: GitHub token for authentication (optional)

        Returns:
            Path to cloned repository

        Raises:
            GitCloneError: If clone fails
        """
        self._log.info("cloning_repository", url=url, branch=branch)

        try:
            # Create temp directory for clone
            self._temp_dir = tempfile.mkdtemp(prefix="test-automation-")
            self._work_dir = Path(self._temp_dir)

            # Add token to URL if provided
            clone_url = url
            if token:
                # Convert https://github.com/owner/repo to https://token@github.com/owner/repo
                if clone_url.startswith("https://"):
                    clone_url = clone_url.replace("https://", f"https://{token}@")

            # Clone the repository
            clone_args: dict[str, Any] = {"depth": 1}  # Shallow clone for speed
            if branch:
                clone_args["branch"] = branch

            self._repo = Repo.clone_from(
                clone_url,
                self._work_dir,
                **clone_args,
            )

            self._log.info(
                "repository_cloned",
                path=str(self._work_dir),
                branch=self._repo.active_branch.name,
            )

            return self._work_dir

        except GitCommandError as e:
            self._log.error("clone_failed", url=url, error=str(e))
            self.cleanup()
            raise GitCloneError(f"Failed to clone repository: {e}") from e
        except Exception as e:
            self._log.error("clone_failed", url=url, error=str(e))
            self.cleanup()
            raise GitCloneError(f"Unexpected error during clone: {e}") from e

    def open_existing(self, path: str | Path) -> Repo:
        """Open an existing Git repository.

        Args:
            path: Path to repository

        Returns:
            Repository instance

        Raises:
            GitOperationsError: If repository cannot be opened
        """
        try:
            self._work_dir = Path(path)
            self._repo = Repo(self._work_dir)

            self._log.info(
                "repository_opened",
                path=str(self._work_dir),
                branch=self._repo.active_branch.name,
            )

            return self._repo

        except InvalidGitRepositoryError as e:
            raise GitOperationsError(f"Not a valid Git repository: {path}") from e
        except NoSuchPathError as e:
            raise GitOperationsError(f"Path does not exist: {path}") from e

    def create_branch(self, branch_name: str, checkout: bool = True) -> str:
        """Create a new branch.

        Args:
            branch_name: Name for the new branch
            checkout: Whether to checkout the new branch

        Returns:
            Name of created branch

        Raises:
            GitBranchError: If branch creation fails
        """
        self._log.info("creating_branch", name=branch_name)

        try:
            # Check if branch already exists
            existing_branches = [b.name for b in self.repo.branches]
            if branch_name in existing_branches:
                self._log.warning("branch_exists", name=branch_name)
                if checkout:
                    self.repo.git.checkout(branch_name)
                return branch_name

            # Create new branch
            new_branch = self.repo.create_head(branch_name)

            if checkout:
                new_branch.checkout()

            self._log.info("branch_created", name=branch_name)
            return branch_name

        except GitCommandError as e:
            self._log.error("branch_creation_failed", name=branch_name, error=str(e))
            raise GitBranchError(f"Failed to create branch {branch_name}: {e}") from e

    def checkout_branch(self, branch_name: str) -> None:
        """Checkout an existing branch.

        Args:
            branch_name: Name of branch to checkout

        Raises:
            GitBranchError: If checkout fails
        """
        try:
            self.repo.git.checkout(branch_name)
            self._log.info("branch_checked_out", name=branch_name)
        except GitCommandError as e:
            raise GitBranchError(f"Failed to checkout branch {branch_name}: {e}") from e

    def write_files(self, files: list[FileChange]) -> list[str]:
        """Write files to the repository.

        Args:
            files: List of file changes to write

        Returns:
            List of written file paths

        Raises:
            GitOperationsError: If file write fails
        """
        written_paths = []

        for file_change in files:
            try:
                file_path = self.work_dir / file_change.path

                if file_change.change_type == FileChangeType.DELETED:
                    if file_path.exists():
                        file_path.unlink()
                        self._log.debug("file_deleted", path=file_change.path)
                else:
                    # Create parent directories if needed
                    file_path.parent.mkdir(parents=True, exist_ok=True)

                    # Write content
                    file_path.write_text(file_change.content)
                    self._log.debug("file_written", path=file_change.path)

                written_paths.append(file_change.path)

            except Exception as e:
                self._log.error(
                    "file_write_failed",
                    path=file_change.path,
                    error=str(e),
                )
                raise GitOperationsError(
                    f"Failed to write file {file_change.path}: {e}"
                ) from e

        self._log.info("files_written", count=len(written_paths))
        return written_paths

    def stage_files(self, paths: list[str] | None = None) -> int:
        """Stage files for commit.

        Args:
            paths: Specific paths to stage (None = stage all changes)

        Returns:
            Number of files staged

        Raises:
            GitOperationsError: If staging fails
        """
        try:
            if paths:
                for path in paths:
                    self.repo.index.add([path])
            else:
                # Stage all changes
                self.repo.git.add(A=True)

            # Count staged files
            staged = len(self.repo.index.diff("HEAD"))
            self._log.info("files_staged", count=staged)
            return staged

        except GitCommandError as e:
            raise GitOperationsError(f"Failed to stage files: {e}") from e

    def commit(self, message: str) -> CommitInfo:
        """Create a commit with staged changes.

        Args:
            message: Commit message

        Returns:
            CommitInfo with commit details

        Raises:
            GitCommitError: If commit fails
        """
        self._log.info("creating_commit", message=message[:50])

        try:
            # Configure author
            self.repo.config_writer().set_value(
                "user", "name", self._config.author_name
            ).release()
            self.repo.config_writer().set_value(
                "user", "email", self._config.author_email
            ).release()

            # Format commit message
            formatted_message = self._config.format_commit_message(message)

            # Create commit
            commit = self.repo.index.commit(formatted_message)

            commit_info = CommitInfo(
                sha=commit.hexsha,
                message=formatted_message,
                author=f"{self._config.author_name} <{self._config.author_email}>",
                timestamp=commit.committed_datetime.isoformat(),
                files_changed=len(commit.stats.files),
            )

            self._log.info(
                "commit_created",
                sha=commit.hexsha[:8],
                files=len(commit.stats.files),
            )

            return commit_info

        except GitCommandError as e:
            self._log.error("commit_failed", error=str(e))
            raise GitCommitError(f"Failed to create commit: {e}") from e

    def push(
        self,
        remote: str = "origin",
        branch: str | None = None,
        set_upstream: bool = True,
    ) -> None:
        """Push commits to remote.

        Args:
            remote: Remote name (default: origin)
            branch: Branch to push (default: current branch)
            set_upstream: Set upstream tracking

        Raises:
            GitPushError: If push fails
        """
        branch_name = branch or self.repo.active_branch.name
        self._log.info("pushing_to_remote", remote=remote, branch=branch_name)

        try:
            push_args = []
            if set_upstream:
                push_args.append("-u")

            self.repo.git.push(remote, branch_name, *push_args)

            self._log.info("push_completed", remote=remote, branch=branch_name)

        except GitCommandError as e:
            self._log.error("push_failed", error=str(e))
            raise GitPushError(f"Failed to push to {remote}/{branch_name}: {e}") from e

    def get_current_branch(self) -> str:
        """Get the current branch name.

        Returns:
            Current branch name
        """
        return self.repo.active_branch.name

    def get_remote_url(self, remote: str = "origin") -> str:
        """Get the URL of a remote.

        Args:
            remote: Remote name

        Returns:
            Remote URL
        """
        return self.repo.remotes[remote].url

    def has_changes(self) -> bool:
        """Check if there are uncommitted changes.

        Returns:
            True if there are changes
        """
        return self.repo.is_dirty(untracked_files=True)

    def get_status(self) -> dict[str, list[str]]:
        """Get repository status.

        Returns:
            Dictionary with modified, added, deleted, untracked files
        """
        status: dict[str, list[str]] = {
            "modified": [],
            "added": [],
            "deleted": [],
            "untracked": [],
        }

        # Get staged changes
        for diff in self.repo.index.diff("HEAD"):
            if diff.change_type == "M":
                status["modified"].append(diff.a_path)
            elif diff.change_type == "A":
                status["added"].append(diff.a_path)
            elif diff.change_type == "D":
                status["deleted"].append(diff.a_path)

        # Get untracked files
        status["untracked"] = list(self.repo.untracked_files)

        return status

    def cleanup(self) -> None:
        """Clean up temporary files and close repository."""
        if self._repo:
            self._repo.close()
            self._repo = None

        if self._temp_dir and os.path.exists(self._temp_dir):
            try:
                shutil.rmtree(self._temp_dir)
                self._log.info("cleanup_completed", path=self._temp_dir)
            except Exception as e:
                self._log.warning("cleanup_failed", path=self._temp_dir, error=str(e))

        self._temp_dir = None
        self._work_dir = None

    def __enter__(self) -> "GitOperations":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit - cleanup resources."""
        self.cleanup()
