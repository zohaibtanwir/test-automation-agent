"""Git integration models."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class PRStatus(Enum):
    """Pull request status."""

    PENDING = "pending"
    CREATED = "created"
    MERGED = "merged"
    CLOSED = "closed"
    FAILED = "failed"


class FileChangeType(Enum):
    """Type of file change."""

    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"


@dataclass
class FileChange:
    """Represents a file change to be committed."""

    path: str
    content: str
    change_type: FileChangeType = FileChangeType.ADDED
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "path": self.path,
            "content": self.content,
            "change_type": self.change_type.value,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FileChange":
        """Create from dictionary."""
        return cls(
            path=data["path"],
            content=data["content"],
            change_type=FileChangeType(data.get("change_type", "added")),
            description=data.get("description", ""),
        )


@dataclass
class CommitInfo:
    """Information about a commit."""

    sha: str
    message: str
    author: str
    timestamp: str
    files_changed: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "sha": self.sha,
            "message": self.message,
            "author": self.author,
            "timestamp": self.timestamp,
            "files_changed": self.files_changed,
        }


@dataclass
class PRRequest:
    """Request to create a pull request."""

    repository_url: str
    base_branch: str
    files: list[FileChange]
    title: str = ""
    description: str = ""
    branch_name: str = ""
    draft: bool = False
    labels: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "repository_url": self.repository_url,
            "base_branch": self.base_branch,
            "files": [f.to_dict() for f in self.files],
            "title": self.title,
            "description": self.description,
            "branch_name": self.branch_name,
            "draft": self.draft,
            "labels": self.labels,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PRRequest":
        """Create from dictionary."""
        return cls(
            repository_url=data["repository_url"],
            base_branch=data["base_branch"],
            files=[FileChange.from_dict(f) for f in data.get("files", [])],
            title=data.get("title", ""),
            description=data.get("description", ""),
            branch_name=data.get("branch_name", ""),
            draft=data.get("draft", False),
            labels=data.get("labels", []),
        )


@dataclass
class PRResult:
    """Result of PR creation."""

    success: bool
    pr_number: int | None = None
    pr_url: str | None = None
    branch_name: str = ""
    commit_sha: str = ""
    files_committed: int = 0
    error: str | None = None
    status: PRStatus = PRStatus.PENDING

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "pr_number": self.pr_number,
            "pr_url": self.pr_url,
            "branch_name": self.branch_name,
            "commit_sha": self.commit_sha,
            "files_committed": self.files_committed,
            "error": self.error,
            "status": self.status.value,
        }


@dataclass
class BranchConfig:
    """Configuration for branch creation."""

    prefix: str = "test-automation"
    separator: str = "/"
    include_timestamp: bool = True
    max_length: int = 100

    def generate_branch_name(self, feature_name: str) -> str:
        """Generate a branch name from feature name.

        Args:
            feature_name: Name of the feature/test being added

        Returns:
            Generated branch name
        """
        import re
        import time

        # Sanitize feature name
        sanitized = re.sub(r"[^a-zA-Z0-9\-_]", "-", feature_name.lower())
        sanitized = re.sub(r"-+", "-", sanitized).strip("-")

        # Build branch name
        parts = [self.prefix]
        if sanitized:
            parts.append(sanitized)

        if self.include_timestamp:
            timestamp = int(time.time())
            parts.append(str(timestamp))

        branch_name = self.separator.join(parts)

        # Truncate if needed
        if len(branch_name) > self.max_length:
            branch_name = branch_name[: self.max_length].rstrip("-")

        return branch_name


@dataclass
class GitConfig:
    """Git configuration for operations."""

    author_name: str = "Test Automation Agent"
    author_email: str = "test-automation@example.com"
    commit_message_prefix: str = "[test-automation]"
    work_dir: str = "/tmp/test-automation-repos"

    def format_commit_message(self, message: str) -> str:
        """Format a commit message with prefix.

        Args:
            message: Raw commit message

        Returns:
            Formatted commit message
        """
        if self.commit_message_prefix:
            return f"{self.commit_message_prefix} {message}"
        return message
