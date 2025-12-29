"""GitHub integration module."""

from test_automation_agent.github.client import (
    BranchInfo,
    FileContent,
    GitHubAuthError,
    GitHubClient,
    GitHubClientError,
    GitHubNotFoundError,
    GitHubRateLimitError,
    PullRequestInfo,
    RepositoryInfo,
)
from test_automation_agent.github.token_service import (
    DuplicateTokenError,
    TokenInfo,
    TokenNotFoundError,
    TokenService,
    TokenServiceError,
    TokenValidationError,
)

__all__ = [
    # Client
    "GitHubClient",
    "GitHubClientError",
    "GitHubAuthError",
    "GitHubNotFoundError",
    "GitHubRateLimitError",
    # Data classes
    "RepositoryInfo",
    "BranchInfo",
    "FileContent",
    "PullRequestInfo",
    # Token service
    "TokenService",
    "TokenServiceError",
    "TokenNotFoundError",
    "TokenValidationError",
    "DuplicateTokenError",
    "TokenInfo",
]
