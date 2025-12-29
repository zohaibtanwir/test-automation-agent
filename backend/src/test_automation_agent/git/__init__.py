"""Git integration module."""

from test_automation_agent.git.file_writer import (
    FileWriter,
    FileWriterError,
)
from test_automation_agent.git.models import (
    BranchConfig,
    CommitInfo,
    FileChange,
    FileChangeType,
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
    GitOperationsError,
    GitPushError,
)
from test_automation_agent.git.pr_service import (
    PRService,
    PRServiceError,
)

__all__ = [
    # Models
    "PRStatus",
    "FileChangeType",
    "FileChange",
    "CommitInfo",
    "PRRequest",
    "PRResult",
    "BranchConfig",
    "GitConfig",
    # Operations
    "GitOperations",
    "GitOperationsError",
    "GitCloneError",
    "GitBranchError",
    "GitCommitError",
    "GitPushError",
    # File Writer
    "FileWriter",
    "FileWriterError",
    # PR Service
    "PRService",
    "PRServiceError",
]
