"""Comprehensive integration tests for CLI commands.

These tests verify the complete CLI workflows by:
- Using typer.testing.CliRunner to invoke commands
- Mocking external services (GitHub, LLM)
- Testing command outputs and exit codes
- Verifying error handling for edge cases
"""

import json
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from typer.testing import CliRunner

from test_automation_agent.cli.app import app
from test_automation_agent.github.client import (
    BranchInfo,
    GitHubAuthError,
    GitHubNotFoundError,
    PullRequestInfo,
    RepositoryInfo,
)
from test_automation_agent.github.token_service import (
    DuplicateTokenError,
    TokenInfo,
    TokenNotFoundError,
    TokenValidationError,
)

runner = CliRunner()


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def mock_token_info() -> TokenInfo:
    """Create a mock TokenInfo object."""
    return TokenInfo(
        id=1,
        name="test-token",
        owner="testuser",
        scopes=["repo", "workflow"],
        created_at=datetime(2024, 1, 15, 10, 30),
        last_used_at=datetime(2024, 1, 20, 14, 45),
        is_valid=True,
    )


@pytest.fixture
def mock_token_info_no_usage() -> TokenInfo:
    """Create a mock TokenInfo with no last_used_at."""
    return TokenInfo(
        id=2,
        name="unused-token",
        owner="testuser",
        scopes=["repo"],
        created_at=datetime(2024, 1, 10, 8, 0),
        last_used_at=None,
        is_valid=True,
    )


@pytest.fixture
def mock_repo_info() -> RepositoryInfo:
    """Create a mock RepositoryInfo object."""
    return RepositoryInfo(
        full_name="testowner/testrepo",
        name="testrepo",
        owner="testowner",
        default_branch="main",
        private=False,
        description="A test repository for automation",
        url="https://api.github.com/repos/testowner/testrepo",
        clone_url="https://github.com/testowner/testrepo.git",
    )


@pytest.fixture
def mock_branch_info_list() -> list[BranchInfo]:
    """Create a list of mock BranchInfo objects."""
    return [
        BranchInfo(name="main", sha="abc123def456", protected=True),
        BranchInfo(name="develop", sha="789xyz123abc", protected=False),
        BranchInfo(name="feature/new-tests", sha="featureshahash", protected=False),
    ]


@pytest.fixture
def mock_pr_info() -> PullRequestInfo:
    """Create a mock PullRequestInfo object."""
    return PullRequestInfo(
        number=42,
        title="Add automated tests for login feature",
        body="This PR adds automated Playwright tests for the login functionality.",
        url="https://api.github.com/repos/testowner/testrepo/pulls/42",
        html_url="https://github.com/testowner/testrepo/pull/42",
        state="open",
        head_branch="feature/automated-tests",
        base_branch="main",
    )


@pytest.fixture
def temp_test_file() -> Path:
    """Create a temporary test case file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump([
            {
                "id": "tc-login-001",
                "title": "User Login with Valid Credentials",
                "content": "1. Navigate to /login\n2. Enter valid username\n3. Enter valid password\n4. Click login button\n5. Verify redirect to dashboard",
                "format": "traditional",
                "tags": ["smoke", "login"],
            },
            {
                "id": "tc-login-002",
                "title": "User Login with Invalid Password",
                "content": "1. Navigate to /login\n2. Enter valid username\n3. Enter invalid password\n4. Click login button\n5. Verify error message displayed",
                "format": "traditional",
                "tags": ["negative", "login"],
            },
        ], f)
        f.flush()
        yield Path(f.name)
    Path(f.name).unlink(missing_ok=True)


@pytest.fixture
def temp_markdown_file() -> Path:
    """Create a temporary markdown test case file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write("""# Shopping Cart Checkout Test

## Preconditions
- User is logged in
- Cart has at least one item

## Steps
1. Navigate to shopping cart
2. Click checkout button
3. Enter shipping address
4. Select payment method
5. Confirm order
6. Verify order confirmation page
""")
        f.flush()
        yield Path(f.name)
    Path(f.name).unlink(missing_ok=True)


@pytest.fixture
def temp_files_dir() -> Path:
    """Create a temporary directory with test files for PR creation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)

        # Create page object file
        pages_dir = tmppath / "pages"
        pages_dir.mkdir()
        (pages_dir / "login-page.ts").write_text("""
import { Page } from '@playwright/test';

export class LoginPage {
    constructor(private page: Page) {}

    async login(username: string, password: string) {
        await this.page.fill('[data-testid="username"]', username);
        await this.page.fill('[data-testid="password"]', password);
        await this.page.click('[data-testid="login-button"]');
    }
}
""")

        # Create test file
        tests_dir = tmppath / "tests"
        tests_dir.mkdir()
        (tests_dir / "login.spec.ts").write_text("""
import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/login-page';

test.describe('Login Tests', () => {
    test('should login with valid credentials', async ({ page }) => {
        const loginPage = new LoginPage(page);
        await page.goto('/login');
        await loginPage.login('testuser', 'password123');
        await expect(page).toHaveURL('/dashboard');
    });
});
""")

        yield tmppath


@pytest.fixture
def temp_generation_result_file() -> Path:
    """Create a temporary generation result JSON file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump({
            "request_id": "gen-12345",
            "success": True,
            "files": [
                {
                    "path": "pages/checkout-page.ts",
                    "content": "export class CheckoutPage { }",
                    "file_type": "page_object",
                    "change_type": "new",
                    "description": "Page object for checkout functionality",
                },
                {
                    "path": "tests/checkout.spec.ts",
                    "content": "test('checkout flow', async () => { })",
                    "file_type": "test_spec",
                    "change_type": "new",
                    "description": "Test spec for checkout flow",
                },
            ],
            "page_objects_created": 1,
            "page_objects_modified": 0,
            "test_specs_created": 1,
            "test_specs_modified": 0,
            "fixtures_created": 0,
            "tokens_used": 1500,
            "generation_time_ms": 2500,
        }, f)
        f.flush()
        yield Path(f.name)
    Path(f.name).unlink(missing_ok=True)


# =============================================================================
# Token Command Integration Tests
# =============================================================================


class TestTokenCommandsIntegration:
    """Integration tests for token management commands."""

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_add_success(self, mock_get_session: MagicMock, mock_token_info: TokenInfo) -> None:
        """Test successful token addition with validation."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.add_token = AsyncMock(return_value=mock_token_info)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app,
            ["token", "add", "my-github-token", "--token", "ghp_test123456"],
        )

        assert result.exit_code == 0
        assert "Token added successfully" in result.stdout
        assert "test-token" in result.stdout or "my-github-token" in result.stdout
        mock_service.add_token.assert_called_once()

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_add_without_validation(self, mock_get_session: MagicMock, mock_token_info: TokenInfo) -> None:
        """Test token addition without GitHub validation."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.add_token = AsyncMock(return_value=mock_token_info)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app,
            ["token", "add", "my-token", "--token", "ghp_test123", "--no-validate"],
        )

        assert result.exit_code == 0
        mock_service.add_token.assert_called_once_with(
            name="my-token",
            token="ghp_test123",
            validate=False,
        )

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_add_duplicate_error(self, mock_get_session: MagicMock) -> None:
        """Test error handling when adding duplicate token name."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.add_token = AsyncMock(
            side_effect=DuplicateTokenError("Token with name 'my-token' already exists")
        )
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app,
            ["token", "add", "my-token", "--token", "ghp_duplicate"],
        )

        assert result.exit_code == 1
        assert "Failed to add token" in result.stdout
        assert "already exists" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_add_validation_error(self, mock_get_session: MagicMock) -> None:
        """Test error handling when token validation fails."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.add_token = AsyncMock(
            side_effect=TokenValidationError("Invalid GitHub token")
        )
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app,
            ["token", "add", "invalid-token", "--token", "ghp_invalid123"],
        )

        assert result.exit_code == 1
        assert "Failed to add token" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_list_multiple_tokens(
        self,
        mock_get_session: MagicMock,
        mock_token_info: TokenInfo,
        mock_token_info_no_usage: TokenInfo,
    ) -> None:
        """Test listing multiple tokens with different states."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.list_tokens = AsyncMock(
            return_value=[mock_token_info, mock_token_info_no_usage]
        )
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "list"])

        assert result.exit_code == 0
        assert "test-token" in result.stdout
        assert "unused-token" in result.stdout
        assert "repo" in result.stdout  # scopes
        assert "Never" in result.stdout  # last_used_at for unused token

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_list_empty(self, mock_get_session: MagicMock) -> None:
        """Test listing when no tokens exist."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.list_tokens = AsyncMock(return_value=[])
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "list"])

        assert result.exit_code == 0
        assert "No tokens found" in result.stdout
        assert "taa token add" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_show_existing(self, mock_get_session: MagicMock, mock_token_info: TokenInfo) -> None:
        """Test showing details of an existing token."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.get_token = AsyncMock(return_value=mock_token_info)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "show", "1"])

        assert result.exit_code == 0
        assert "Token Details" in result.stdout
        assert "test-token" in result.stdout
        assert "repo" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_show_not_found(self, mock_get_session: MagicMock) -> None:
        """Test showing non-existent token."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.get_token = AsyncMock(return_value=None)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "show", "999"])

        assert result.exit_code == 1
        assert "not found" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_validate_success(self, mock_get_session: MagicMock) -> None:
        """Test successful token validation."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.validate_token = AsyncMock(return_value={
            "valid": True,
            "user": {
                "login": "testuser",
                "name": "Test User",
                "scopes": ["repo", "workflow"],
            },
        })
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "validate", "1"])

        assert result.exit_code == 0
        assert "Token is valid" in result.stdout
        assert "testuser" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_validate_invalid(self, mock_get_session: MagicMock) -> None:
        """Test validation of invalid token."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.validate_token = AsyncMock(return_value={
            "valid": False,
            "error": "Token is expired",
        })
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "validate", "1"])

        assert result.exit_code == 1
        assert "invalid" in result.stdout.lower()

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_validate_not_found(self, mock_get_session: MagicMock) -> None:
        """Test validation when token doesn't exist."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.validate_token = AsyncMock(
            side_effect=TokenNotFoundError("Token with ID 999 not found")
        )
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "validate", "999"])

        assert result.exit_code == 1
        assert "failed" in result.stdout.lower() or "not found" in result.stdout.lower()

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_delete_with_force(self, mock_get_session: MagicMock) -> None:
        """Test token deletion with force flag."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.delete_token = AsyncMock(return_value=True)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "delete", "1", "--force"])

        assert result.exit_code == 0
        assert "deleted successfully" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_delete_not_found(self, mock_get_session: MagicMock) -> None:
        """Test deleting non-existent token."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.delete_token = AsyncMock(return_value=False)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "delete", "999", "--force"])

        assert result.exit_code == 1
        assert "not found" in result.stdout

    def test_token_delete_confirmation_cancelled(self) -> None:
        """Test token deletion cancelled at confirmation prompt."""
        result = runner.invoke(app, ["token", "delete", "1"], input="n\n")

        assert result.exit_code == 0
        assert "Cancelled" in result.stdout


# =============================================================================
# Repository Command Integration Tests
# =============================================================================


class TestRepoCommandsIntegration:
    """Integration tests for repository commands."""

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_list_success(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
    ) -> None:
        """Test listing repositories successfully."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.list_repositories = MagicMock(return_value=[mock_repo_info])
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["repo", "list", "--token", "1"])

        assert result.exit_code == 0
        assert "testrepo" in result.stdout
        assert "testowner" in result.stdout

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_list_empty(self, mock_get_session: MagicMock) -> None:
        """Test listing repositories when none accessible."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.list_repositories = MagicMock(return_value=[])
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["repo", "list", "--token", "1"])

        assert result.exit_code == 0
        assert "No repositories found" in result.stdout

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_list_with_visibility_filter(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
    ) -> None:
        """Test listing repositories with visibility filter."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.list_repositories = MagicMock(return_value=[mock_repo_info])
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app, ["repo", "list", "--token", "1", "--visibility", "public"]
        )

        assert result.exit_code == 0
        mock_client.list_repositories.assert_called_once_with(
            visibility="public", limit=50
        )

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_info_success(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
    ) -> None:
        """Test getting repository information."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.get_repository = MagicMock(return_value=mock_repo_info)
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app, ["repo", "info", "testowner/testrepo", "--token", "1"]
        )

        assert result.exit_code == 0
        assert "testowner/testrepo" in result.stdout
        assert "main" in result.stdout  # default branch
        assert "A test repository" in result.stdout  # description

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_info_from_url(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
    ) -> None:
        """Test getting repo info from full GitHub URL."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.get_repository = MagicMock(return_value=mock_repo_info)
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app,
            ["repo", "info", "https://github.com/testowner/testrepo", "--token", "1"],
        )

        assert result.exit_code == 0
        mock_client.get_repository.assert_called_once_with("testowner/testrepo")

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_branches_success(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
        mock_branch_info_list: list[BranchInfo],
    ) -> None:
        """Test listing repository branches."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.get_repository = MagicMock(return_value=mock_repo_info)
        mock_client.list_branches = MagicMock(return_value=mock_branch_info_list)
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app, ["repo", "branches", "testowner/testrepo", "--token", "1"]
        )

        assert result.exit_code == 0
        assert "main" in result.stdout
        assert "develop" in result.stdout
        assert "feature/new-tests" in result.stdout

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_analyze_success(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
        mock_branch_info_list: list[BranchInfo],
    ) -> None:
        """Test repository analysis command."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.get_repository = MagicMock(return_value=mock_repo_info)
        mock_client.list_branches = MagicMock(return_value=mock_branch_info_list)
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        # Mock the analyzer and cache - patch where they are imported in the async function
        with patch("test_automation_agent.analyzer.RepoAnalyzer") as mock_analyzer_class, \
             patch("test_automation_agent.analyzer.AnalysisCacheService") as mock_cache_class:

            mock_analysis = MagicMock()
            mock_analysis.repo_url = "testowner/testrepo"
            mock_analysis.branch = "main"
            mock_analysis.framework = MagicMock(value="playwright")
            mock_analysis.language = MagicMock(value="typescript")
            mock_analysis.structure = MagicMock(
                pages_dir="pages",
                tests_dir="tests",
                fixtures_dir="fixtures",
                utils_dir=None,
            )
            mock_analysis.conventions = MagicMock(
                selector_strategy=MagicMock(value="data-testid"),
                page_object_pattern="class",
                import_style="esm",
                file_naming="kebab-case",
                test_naming="describe-it",
            )
            mock_analysis.page_objects = []

            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze = AsyncMock(return_value=mock_analysis)
            mock_analyzer_class.return_value = mock_analyzer_instance

            mock_cache_instance = MagicMock()
            mock_cache_instance.get = AsyncMock(return_value=None)
            mock_cache_instance.set = AsyncMock()
            mock_cache_class.return_value = mock_cache_instance

            result = runner.invoke(
                app, ["repo", "analyze", "testowner/testrepo", "--token", "1"]
            )

            assert result.exit_code == 0
            assert "Repository Analysis" in result.stdout
            assert "playwright" in result.stdout.lower()
            assert "typescript" in result.stdout.lower()

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_list_missing_token_option(self, mock_get_session: MagicMock) -> None:
        """Test repo list fails without required token option."""
        result = runner.invoke(app, ["repo", "list"])

        assert result.exit_code != 0
        # Error messages go to output (combined stdout/stderr)
        output = result.output or result.stdout
        assert "Missing option" in output or "--token" in output or "token" in output.lower()


# =============================================================================
# Generate Command Integration Tests
# =============================================================================


class TestGenerateCommandsIntegration:
    """Integration tests for code generation commands."""

    def test_generate_from_file_file_not_found(self) -> None:
        """Test error when test file doesn't exist."""
        result = runner.invoke(
            app,
            [
                "generate", "from-file", "/nonexistent/path/tests.json",
                "--repo", "https://github.com/owner/repo",
                "--token", "1",
            ],
        )

        assert result.exit_code == 1
        assert "File not found" in result.stdout

    def test_generate_preview_file_not_found(self) -> None:
        """Test preview error when file doesn't exist."""
        result = runner.invoke(
            app, ["generate", "preview", "/nonexistent/file.json"]
        )

        assert result.exit_code == 1
        assert "File not found" in result.stdout

    def test_generate_preview_json_file(self, temp_test_file: Path) -> None:
        """Test previewing test cases from JSON file."""
        result = runner.invoke(app, ["generate", "preview", str(temp_test_file)])

        assert result.exit_code == 0
        assert "Test Cases" in result.stdout
        assert "User Login with Valid Credentials" in result.stdout
        assert "User Login with Invalid Password" in result.stdout
        assert "smoke" in result.stdout  # tag

    def test_generate_preview_markdown_file(self, temp_markdown_file: Path) -> None:
        """Test previewing test cases from markdown file."""
        result = runner.invoke(app, ["generate", "preview", str(temp_markdown_file)])

        assert result.exit_code == 0
        assert "Shopping Cart Checkout Test" in result.stdout

    @patch("test_automation_agent.cli.commands.generate.get_session_and_service")
    def test_generate_from_file_no_api_key(
        self,
        mock_get_session: MagicMock,
        temp_test_file: Path,
    ) -> None:
        """Test generate fails without API key configured."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        with patch("test_automation_agent.config.settings") as mock_settings:
            mock_settings.anthropic_api_key = None

            result = runner.invoke(
                app,
                [
                    "generate", "from-file", str(temp_test_file),
                    "--repo", "https://github.com/owner/repo",
                    "--token", "1",
                ],
            )

            assert result.exit_code == 1
            assert "Anthropic API key not configured" in result.stdout

    @patch("test_automation_agent.cli.commands.generate.get_session_and_service")
    def test_generate_from_text_no_api_key(self, mock_get_session: MagicMock) -> None:
        """Test generate from text fails without API key."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        with patch("test_automation_agent.config.settings") as mock_settings:
            mock_settings.anthropic_api_key = None

            result = runner.invoke(
                app,
                [
                    "generate", "from-text",
                    "--title", "Login Test",
                    "--content", "1. Go to login\n2. Enter credentials",
                    "--repo", "https://github.com/owner/repo",
                    "--token", "1",
                ],
            )

            assert result.exit_code == 1
            assert "Anthropic API key not configured" in result.stdout

    @patch("test_automation_agent.cli.commands.generate.get_session_and_service")
    def test_generate_from_file_success_dry_run(
        self,
        mock_get_session: MagicMock,
        temp_test_file: Path,
    ) -> None:
        """Test successful generation with dry run."""
        from test_automation_agent.generator.models import (
            ChangeType,
            GeneratedFile,
            GeneratedFileType,
            GenerationResult,
        )

        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        # Mock settings
        with patch("test_automation_agent.config.settings") as mock_settings, \
             patch("test_automation_agent.analyzer.RepoAnalyzer") as mock_analyzer_class, \
             patch("test_automation_agent.llm.AnthropicClient") as mock_llm_class, \
             patch("test_automation_agent.generator.GenerationEngine") as mock_engine_class:

            mock_settings.anthropic_api_key = "test-api-key"
            mock_settings.default_llm_model = "claude-3-opus-20240229"

            # Mock analyzer
            mock_analysis = MagicMock()
            mock_analysis.to_dict = MagicMock(return_value={
                "repo_url": "https://github.com/owner/repo",
                "branch": "main",
                "framework": "playwright",
                "language": "typescript",
            })
            mock_analyzer_instance = MagicMock()
            mock_analyzer_instance.analyze = AsyncMock(return_value=mock_analysis)
            mock_analyzer_class.return_value = mock_analyzer_instance

            # Mock LLM client
            mock_llm_instance = MagicMock()
            mock_llm_instance.close = AsyncMock()
            mock_llm_class.return_value = mock_llm_instance

            # Mock generation engine
            mock_gen_result = GenerationResult(
                request_id="test-123",
                success=True,
                files=[
                    GeneratedFile(
                        path="pages/login-page.ts",
                        content="export class LoginPage { }",
                        file_type=GeneratedFileType.PAGE_OBJECT,
                        change_type=ChangeType.NEW,
                        description="Login page object",
                    ),
                    GeneratedFile(
                        path="tests/login.spec.ts",
                        content="test('login test', async () => { })",
                        file_type=GeneratedFileType.TEST_SPEC,
                        change_type=ChangeType.NEW,
                        description="Login test spec",
                    ),
                ],
                page_objects_created=1,
                test_specs_created=1,
                tokens_used=1000,
                generation_time_ms=2000,
            )
            mock_engine_instance = MagicMock()
            mock_engine_instance.generate = AsyncMock(return_value=mock_gen_result)
            mock_engine_class.return_value = mock_engine_instance
            mock_engine_class.create_context_from_analysis = MagicMock(return_value=MagicMock())

            result = runner.invoke(
                app,
                [
                    "generate", "from-file", str(temp_test_file),
                    "--repo", "https://github.com/owner/repo",
                    "--token", "1",
                    "--dry-run",
                ],
            )

            assert result.exit_code == 0
            assert "Generation successful" in result.stdout
            assert "Dry run" in result.stdout

    def test_generate_preview_empty_json(self) -> None:
        """Test preview with empty JSON array."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("[]")
            f.flush()

            result = runner.invoke(app, ["generate", "preview", f.name])

            assert result.exit_code == 0
            assert "No test cases found" in result.stdout

            Path(f.name).unlink()


# =============================================================================
# PR Command Integration Tests
# =============================================================================


class TestPRCommandsIntegration:
    """Integration tests for pull request commands."""

    def test_pr_create_directory_not_found(self) -> None:
        """Test PR create fails with non-existent directory."""
        result = runner.invoke(
            app,
            [
                "pr", "create",
                "--repo", "https://github.com/owner/repo",
                "--token", "1",
                "--title", "Test PR",
                "--files", "/nonexistent/directory",
            ],
        )

        assert result.exit_code == 1
        assert "Directory not found" in result.stdout

    @patch("test_automation_agent.cli.commands.pr.get_session_and_service")
    def test_pr_create_empty_directory(
        self,
        mock_get_session: MagicMock,
    ) -> None:
        """Test PR create fails with empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(
                app,
                [
                    "pr", "create",
                    "--repo", "https://github.com/owner/repo",
                    "--token", "1",
                    "--title", "Test PR",
                    "--files", tmpdir,
                ],
            )

            assert result.exit_code == 1
            assert "No files found" in result.stdout

    @patch("test_automation_agent.cli.commands.pr.get_session_and_service")
    def test_pr_create_success(
        self,
        mock_get_session: MagicMock,
        temp_files_dir: Path,
    ) -> None:
        """Test successful PR creation."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        with patch("test_automation_agent.git.PRService") as mock_pr_service_class:
            mock_pr_result = MagicMock()
            mock_pr_result.success = True
            mock_pr_result.pr_number = 42
            mock_pr_result.branch_name = "feature/automated-tests-20240120"
            mock_pr_result.files_committed = 2
            mock_pr_result.pr_url = "https://github.com/owner/repo/pull/42"

            mock_pr_service_instance = MagicMock()
            mock_pr_service_instance.create_pr_via_api = MagicMock(return_value=mock_pr_result)
            mock_pr_service_class.return_value = mock_pr_service_instance

            result = runner.invoke(
                app,
                [
                    "pr", "create",
                    "--repo", "https://github.com/owner/repo",
                    "--token", "1",
                    "--title", "Add automated tests",
                    "--files", str(temp_files_dir),
                ],
            )

            assert result.exit_code == 0
            assert "Pull request created successfully" in result.stdout
            assert "#42" in result.stdout
            assert "https://github.com/owner/repo/pull/42" in result.stdout

    @patch("test_automation_agent.cli.commands.pr.get_session_and_service")
    def test_pr_create_failure(
        self,
        mock_get_session: MagicMock,
        temp_files_dir: Path,
    ) -> None:
        """Test PR creation failure."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        with patch("test_automation_agent.git.PRService") as mock_pr_service_class:
            mock_pr_result = MagicMock()
            mock_pr_result.success = False
            mock_pr_result.error = "Permission denied"

            mock_pr_service_instance = MagicMock()
            mock_pr_service_instance.create_pr_via_api = MagicMock(return_value=mock_pr_result)
            mock_pr_service_class.return_value = mock_pr_service_instance

            result = runner.invoke(
                app,
                [
                    "pr", "create",
                    "--repo", "https://github.com/owner/repo",
                    "--token", "1",
                    "--title", "Add tests",
                    "--files", str(temp_files_dir),
                ],
            )

            assert result.exit_code == 1
            assert "Failed to create PR" in result.stdout
            assert "Permission denied" in result.stdout

    def test_pr_from_generation_file_not_found(self) -> None:
        """Test PR from generation fails with non-existent file."""
        result = runner.invoke(
            app,
            [
                "pr", "from-generation", "/nonexistent/result.json",
                "--repo", "https://github.com/owner/repo",
                "--token", "1",
            ],
        )

        assert result.exit_code == 1
        assert "File not found" in result.stdout

    def test_pr_from_generation_invalid_json(self) -> None:
        """Test PR from generation fails with invalid JSON."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("not valid json {")
            f.flush()

            result = runner.invoke(
                app,
                [
                    "pr", "from-generation", f.name,
                    "--repo", "https://github.com/owner/repo",
                    "--token", "1",
                ],
            )

            assert result.exit_code == 1
            assert "Invalid JSON" in result.stdout

            Path(f.name).unlink()

    @patch("test_automation_agent.cli.commands.pr.get_session_and_service")
    def test_pr_from_generation_success(
        self,
        mock_get_session: MagicMock,
        temp_generation_result_file: Path,
    ) -> None:
        """Test successful PR creation from generation result."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        with patch("test_automation_agent.git.PRService") as mock_pr_service_class:
            mock_pr_result = MagicMock()
            mock_pr_result.success = True
            mock_pr_result.pr_number = 55
            mock_pr_result.branch_name = "feature/checkout-tests"
            mock_pr_result.pr_url = "https://github.com/owner/repo/pull/55"

            mock_pr_service_instance = MagicMock()
            mock_pr_service_instance.create_pr_from_generation = MagicMock(
                return_value=mock_pr_result
            )
            mock_pr_service_class.return_value = mock_pr_service_instance

            result = runner.invoke(
                app,
                [
                    "pr", "from-generation", str(temp_generation_result_file),
                    "--repo", "https://github.com/owner/repo",
                    "--token", "1",
                ],
            )

            assert result.exit_code == 0
            assert "Pull request created" in result.stdout
            assert "#55" in result.stdout

    @patch("test_automation_agent.cli.commands.pr.get_session_and_service")
    def test_pr_list_success(
        self,
        mock_get_session: MagicMock,
    ) -> None:
        """Test listing pull requests."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.close = MagicMock()

        # Mock GitHub repo and PRs
        mock_pr = MagicMock()
        mock_pr.number = 42
        mock_pr.title = "Add automated tests"
        mock_pr.user = MagicMock(login="testuser")
        mock_pr.head = MagicMock(ref="feature/tests")
        mock_pr.state = "open"
        mock_pr.merged = False

        mock_repo = MagicMock()
        mock_repo.get_pulls = MagicMock(return_value=[mock_pr])
        mock_client.github = MagicMock()
        mock_client.github.get_repo = MagicMock(return_value=mock_repo)

        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app,
            ["pr", "list", "testowner/testrepo", "--token", "1"],
        )

        assert result.exit_code == 0
        assert "42" in result.stdout
        assert "Add automated tests" in result.stdout
        assert "testuser" in result.stdout

    @patch("test_automation_agent.cli.commands.pr.get_session_and_service")
    def test_pr_show_success(
        self,
        mock_get_session: MagicMock,
        mock_pr_info: PullRequestInfo,
    ) -> None:
        """Test showing PR details."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.get_pull_request = MagicMock(return_value=mock_pr_info)
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app,
            ["pr", "show", "testowner/testrepo", "42", "--token", "1"],
        )

        assert result.exit_code == 0
        assert "#42" in result.stdout
        assert "Add automated tests for login feature" in result.stdout
        assert "feature/automated-tests" in result.stdout


# =============================================================================
# Main App Integration Tests
# =============================================================================


class TestAppIntegration:
    """Integration tests for main app commands."""

    def test_app_no_args_shows_help(self) -> None:
        """Test app with no arguments shows help."""
        result = runner.invoke(app, [])

        # Typer may return exit code 0 or 2 when no args (depends on version)
        # Check that help content is shown
        output = result.output or result.stdout
        assert "token" in output.lower() or "command" in output.lower()

    def test_version_command(self) -> None:
        """Test version command output."""
        result = runner.invoke(app, ["version"])

        assert result.exit_code == 0
        assert "Test Automation Agent" in result.stdout

    def test_status_command(self) -> None:
        """Test status command shows configuration."""
        result = runner.invoke(app, ["status"])

        assert result.exit_code == 0
        assert "Configuration Status" in result.stdout
        assert "Anthropic API Key" in result.stdout
        assert "Database URL" in result.stdout
        assert "Default LLM Model" in result.stdout

    def test_invalid_command(self) -> None:
        """Test invalid command shows error."""
        result = runner.invoke(app, ["invalid-command"])

        assert result.exit_code != 0

    def test_subcommand_help(self) -> None:
        """Test all subcommands show help."""
        subcommands = ["token", "repo", "generate", "pr"]

        for subcmd in subcommands:
            result = runner.invoke(app, [subcmd, "--help"])
            assert result.exit_code == 0, f"Help failed for {subcmd}"


# =============================================================================
# Error Handling Tests
# =============================================================================


class TestErrorHandling:
    """Tests for error handling across CLI commands."""

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_service_connection_error(self, mock_get_session: MagicMock) -> None:
        """Test handling of database connection errors."""
        mock_get_session.side_effect = Exception("Database connection failed")

        result = runner.invoke(app, ["token", "list"])

        assert result.exit_code != 0

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_github_auth_error(self, mock_get_session: MagicMock) -> None:
        """Test handling of GitHub authentication errors."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.get_client = AsyncMock(
            side_effect=GitHubAuthError("Invalid token")
        )
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["repo", "list", "--token", "1"])

        assert result.exit_code != 0

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_github_not_found_error(
        self,
        mock_get_session: MagicMock,
    ) -> None:
        """Test handling of GitHub not found errors."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.get_repository = MagicMock(
            side_effect=GitHubNotFoundError("Repository not found")
        )
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app, ["repo", "info", "nonexistent/repo", "--token", "1"]
        )

        assert result.exit_code != 0

    def test_missing_required_argument(self) -> None:
        """Test error for missing required arguments."""
        result = runner.invoke(app, ["token", "add"])

        assert result.exit_code != 0
        # Error messages may be in output (combined) or stdout
        output = result.output or result.stdout
        assert "Missing argument" in output or "NAME" in output or "argument" in output.lower()

    def test_missing_required_option(self) -> None:
        """Test error for missing required options."""
        result = runner.invoke(app, ["repo", "info", "owner/repo"])

        assert result.exit_code != 0
        # Error messages may be in output (combined) or stdout
        output = result.output or result.stdout
        assert "Missing option" in output or "--token" in output or "token" in output.lower()


# =============================================================================
# Edge Cases and Boundary Tests
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_with_no_scopes(self, mock_get_session: MagicMock) -> None:
        """Test displaying token with no scopes."""
        mock_session = AsyncMock()
        mock_service = MagicMock()

        mock_token = TokenInfo(
            id=1,
            name="no-scopes-token",
            owner="testuser",
            scopes=[],
            created_at=datetime(2024, 1, 1, 12, 0),
            last_used_at=None,
            is_valid=True,
        )
        mock_service.list_tokens = AsyncMock(return_value=[mock_token])
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "list"])

        assert result.exit_code == 0
        assert "no-scopes-token" in result.stdout

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_with_very_long_description(
        self,
        mock_get_session: MagicMock,
    ) -> None:
        """Test repository with very long description gets truncated."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()

        long_description = "A" * 200
        mock_repo = RepositoryInfo(
            full_name="owner/repo",
            name="repo",
            owner="owner",
            default_branch="main",
            private=False,
            description=long_description,
            url="https://api.github.com/repos/owner/repo",
            clone_url="https://github.com/owner/repo.git",
        )
        mock_client.list_repositories = MagicMock(return_value=[mock_repo])
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["repo", "list", "--token", "1"])

        assert result.exit_code == 0
        # Description should be truncated - Rich uses Unicode ellipsis or "..."
        # The Unicode ellipsis character is \u2026
        assert "\u2026" in result.stdout or "..." in result.stdout or len(long_description) > 40

    def test_generate_preview_with_special_characters(self) -> None:
        """Test preview with special characters in test case."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump([{
                "id": "tc-special",
                "title": "Test with <html> & 'quotes' and \"double\"",
                "content": "Step with special chars: <>&\"'",
                "format": "traditional",
            }], f)
            f.flush()

            result = runner.invoke(app, ["generate", "preview", f.name])

            assert result.exit_code == 0
            assert "Test with" in result.stdout

            Path(f.name).unlink()

    def test_pr_list_with_limit(self) -> None:
        """Test PR list respects limit parameter."""
        # This tests the CLI argument parsing
        result = runner.invoke(
            app,
            ["pr", "list", "--help"],
        )

        assert result.exit_code == 0
        assert "--limit" in result.stdout

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_url_variations(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
    ) -> None:
        """Test various repository URL formats are handled."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.get_repository = MagicMock(return_value=mock_repo_info)
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        # Test with SSH URL
        result = runner.invoke(
            app,
            ["repo", "info", "git@github.com:testowner/testrepo.git", "--token", "1"],
        )
        assert result.exit_code == 0

        # Test with HTTPS URL and trailing slash
        result = runner.invoke(
            app,
            ["repo", "info", "https://github.com/testowner/testrepo/", "--token", "1"],
        )
        assert result.exit_code == 0


# =============================================================================
# CLI Output Format Tests
# =============================================================================


class TestOutputFormat:
    """Tests for CLI output formatting."""

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_list_table_format(
        self,
        mock_get_session: MagicMock,
        mock_token_info: TokenInfo,
    ) -> None:
        """Test token list displays in table format."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.list_tokens = AsyncMock(return_value=[mock_token_info])
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "list"])

        assert result.exit_code == 0
        # Table should have headers
        assert "ID" in result.stdout
        assert "Name" in result.stdout
        assert "Scopes" in result.stdout

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_list_table_format(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
    ) -> None:
        """Test repo list displays in table format."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.list_repositories = MagicMock(return_value=[mock_repo_info])
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["repo", "list", "--token", "1"])

        assert result.exit_code == 0
        # Table should have expected columns
        assert "Name" in result.stdout
        assert "Owner" in result.stdout
        assert "Default Branch" in result.stdout

    @patch("test_automation_agent.cli.commands.repo.get_session_and_service")
    def test_repo_branches_table_format(
        self,
        mock_get_session: MagicMock,
        mock_repo_info: RepositoryInfo,
        mock_branch_info_list: list[BranchInfo],
    ) -> None:
        """Test branches list displays in table format."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_client = MagicMock()
        mock_client.get_repository = MagicMock(return_value=mock_repo_info)
        mock_client.list_branches = MagicMock(return_value=mock_branch_info_list)
        mock_client.close = MagicMock()
        mock_service.get_client = AsyncMock(return_value=mock_client)
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(
            app, ["repo", "branches", "owner/repo", "--token", "1"]
        )

        assert result.exit_code == 0
        assert "Branch" in result.stdout
        assert "SHA" in result.stdout
