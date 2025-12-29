"""Tests for GitHub client."""

from unittest.mock import MagicMock, patch

import pytest
from github import GithubException

from test_automation_agent.github.client import (
    BranchInfo,
    FileContent,
    GitHubAuthError,
    GitHubClient,
    GitHubClientError,
    GitHubNotFoundError,
    PullRequestInfo,
    RepositoryInfo,
)


class TestGitHubClient:
    """Test GitHub client functionality."""

    @pytest.fixture
    def mock_github(self):
        """Create a mock GitHub instance."""
        with patch("test_automation_agent.github.client.Github") as mock:
            yield mock

    @pytest.fixture
    def client(self, mock_github):
        """Create a GitHubClient with mocked GitHub."""
        return GitHubClient("test_token")

    def test_init(self):
        """Test client initialization."""
        client = GitHubClient("test_token")
        assert client._token == "test_token"
        assert client._github is None

    def test_validate_token_success(self, client, mock_github):
        """Test successful token validation."""
        mock_user = MagicMock()
        mock_user.login = "testuser"
        mock_user.name = "Test User"
        mock_user.email = "test@example.com"
        mock_user.avatar_url = "https://example.com/avatar.png"

        mock_github.return_value.get_user.return_value = mock_user
        mock_github.return_value.get_rate_limit.return_value = MagicMock()

        result = client.validate_token()

        assert result["login"] == "testuser"
        assert result["name"] == "Test User"
        assert result["email"] == "test@example.com"

    def test_validate_token_invalid(self, client, mock_github):
        """Test validation with invalid token."""
        mock_github.return_value.get_user.side_effect = GithubException(
            401, {"message": "Bad credentials"}, {}
        )

        with pytest.raises(GitHubAuthError):
            client.validate_token()

    def test_list_repositories(self, client, mock_github):
        """Test listing repositories."""
        mock_repo = MagicMock()
        mock_repo.full_name = "owner/repo"
        mock_repo.name = "repo"
        mock_repo.owner.login = "owner"
        mock_repo.default_branch = "main"
        mock_repo.private = False
        mock_repo.description = "Test repo"
        mock_repo.url = "https://api.github.com/repos/owner/repo"
        mock_repo.clone_url = "https://github.com/owner/repo.git"

        mock_user = MagicMock()
        mock_user.get_repos.return_value = [mock_repo]
        mock_github.return_value.get_user.return_value = mock_user

        repos = client.list_repositories()

        assert len(repos) == 1
        assert repos[0].full_name == "owner/repo"
        assert repos[0].name == "repo"
        assert repos[0].owner == "owner"
        assert repos[0].default_branch == "main"

    def test_get_repository(self, client, mock_github):
        """Test getting a repository."""
        mock_repo = MagicMock()
        mock_repo.full_name = "owner/repo"
        mock_repo.name = "repo"
        mock_repo.owner.login = "owner"
        mock_repo.default_branch = "main"
        mock_repo.private = False
        mock_repo.description = "Test repo"
        mock_repo.url = "https://api.github.com/repos/owner/repo"
        mock_repo.clone_url = "https://github.com/owner/repo.git"

        mock_github.return_value.get_repo.return_value = mock_repo

        repo = client.get_repository("owner/repo")

        assert repo.full_name == "owner/repo"
        assert repo.name == "repo"

    def test_get_repository_not_found(self, client, mock_github):
        """Test getting a non-existent repository."""
        mock_github.return_value.get_repo.side_effect = GithubException(
            404, {"message": "Not Found"}, {}
        )

        with pytest.raises(GitHubNotFoundError):
            client.get_repository("owner/nonexistent")

    def test_list_branches(self, client, mock_github):
        """Test listing branches."""
        mock_branch = MagicMock()
        mock_branch.name = "main"
        mock_branch.commit.sha = "abc123"
        mock_branch.protected = True

        mock_repo = MagicMock()
        mock_repo.get_branches.return_value = [mock_branch]
        mock_github.return_value.get_repo.return_value = mock_repo

        branches = client.list_branches("owner/repo")

        assert len(branches) == 1
        assert branches[0].name == "main"
        assert branches[0].sha == "abc123"
        assert branches[0].protected is True

    def test_get_file_content(self, client, mock_github):
        """Test getting file content."""
        mock_content = MagicMock()
        mock_content.path = "test.txt"
        mock_content.decoded_content = b"Hello, World!"
        mock_content.sha = "abc123"
        mock_content.size = 13
        mock_content.encoding = "base64"

        mock_repo = MagicMock()
        mock_repo.get_contents.return_value = mock_content
        mock_github.return_value.get_repo.return_value = mock_repo

        content = client.get_file_content("owner/repo", "test.txt")

        assert content.path == "test.txt"
        assert content.content == "Hello, World!"
        assert content.sha == "abc123"

    def test_get_file_content_not_found(self, client, mock_github):
        """Test getting non-existent file."""
        mock_repo = MagicMock()
        mock_repo.get_contents.side_effect = GithubException(
            404, {"message": "Not Found"}, {}
        )
        mock_github.return_value.get_repo.return_value = mock_repo

        with pytest.raises(GitHubNotFoundError):
            client.get_file_content("owner/repo", "nonexistent.txt")

    def test_get_file_content_directory(self, client, mock_github):
        """Test getting content when path is a directory."""
        mock_repo = MagicMock()
        mock_repo.get_contents.return_value = [MagicMock(), MagicMock()]
        mock_github.return_value.get_repo.return_value = mock_repo

        with pytest.raises(GitHubClientError) as exc_info:
            client.get_file_content("owner/repo", "src")

        assert "is a directory" in str(exc_info.value)

    def test_create_branch(self, client, mock_github):
        """Test creating a branch."""
        mock_source_branch = MagicMock()
        mock_source_branch.commit.sha = "abc123"

        mock_repo = MagicMock()
        mock_repo.default_branch = "main"
        mock_repo.get_branch.return_value = mock_source_branch
        mock_github.return_value.get_repo.return_value = mock_repo

        branch = client.create_branch("owner/repo", "feature-branch")

        assert branch.name == "feature-branch"
        assert branch.sha == "abc123"
        mock_repo.create_git_ref.assert_called_once_with(
            ref="refs/heads/feature-branch",
            sha="abc123",
        )

    def test_create_pull_request(self, client, mock_github):
        """Test creating a pull request."""
        mock_pr = MagicMock()
        mock_pr.number = 123
        mock_pr.title = "Test PR"
        mock_pr.body = "PR description"
        mock_pr.url = "https://api.github.com/repos/owner/repo/pulls/123"
        mock_pr.html_url = "https://github.com/owner/repo/pull/123"
        mock_pr.state = "open"
        mock_pr.head.ref = "feature"
        mock_pr.base.ref = "main"

        mock_repo = MagicMock()
        mock_repo.create_pull.return_value = mock_pr
        mock_github.return_value.get_repo.return_value = mock_repo

        pr = client.create_pull_request(
            "owner/repo",
            "Test PR",
            "PR description",
            "feature",
            "main",
        )

        assert pr.number == 123
        assert pr.title == "Test PR"
        assert pr.html_url == "https://github.com/owner/repo/pull/123"

    def test_close(self, client, mock_github):
        """Test closing the client."""
        # Access github property to create instance
        _ = client.github
        assert client._github is not None

        client.close()

        assert client._github is None


class TestExtractRepoName:
    """Test repository name extraction."""

    def test_https_url(self):
        """Test extracting from HTTPS URL."""
        from test_automation_agent.server.grpc_server import _extract_repo_name

        assert _extract_repo_name("https://github.com/owner/repo") == "owner/repo"

    def test_https_url_with_git_suffix(self):
        """Test extracting from HTTPS URL with .git suffix."""
        from test_automation_agent.server.grpc_server import _extract_repo_name

        assert _extract_repo_name("https://github.com/owner/repo.git") == "owner/repo"

    def test_ssh_url(self):
        """Test extracting from SSH URL."""
        from test_automation_agent.server.grpc_server import _extract_repo_name

        assert _extract_repo_name("git@github.com:owner/repo") == "owner/repo"

    def test_ssh_url_with_git_suffix(self):
        """Test extracting from SSH URL with .git suffix."""
        from test_automation_agent.server.grpc_server import _extract_repo_name

        assert _extract_repo_name("git@github.com:owner/repo.git") == "owner/repo"

    def test_plain_name(self):
        """Test with plain repository name."""
        from test_automation_agent.server.grpc_server import _extract_repo_name

        assert _extract_repo_name("owner/repo") == "owner/repo"

    def test_trailing_slash(self):
        """Test with trailing slash."""
        from test_automation_agent.server.grpc_server import _extract_repo_name

        assert _extract_repo_name("https://github.com/owner/repo/") == "owner/repo"
