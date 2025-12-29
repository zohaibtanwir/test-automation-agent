"""Unit tests for CLI module."""

import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from typer.testing import CliRunner

from test_automation_agent.cli.app import app

runner = CliRunner()


class TestCLIApp:
    """Tests for main CLI app."""

    def test_app_help(self) -> None:
        """Test app shows help."""
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "Test Automation Agent" in result.stdout

    def test_version_command(self) -> None:
        """Test version command."""
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert "Test Automation Agent" in result.stdout
        assert "0.1.0" in result.stdout

    def test_status_command(self) -> None:
        """Test status command."""
        result = runner.invoke(app, ["status"])
        assert result.exit_code == 0
        assert "Configuration Status" in result.stdout

    def test_token_help(self) -> None:
        """Test token subcommand help."""
        result = runner.invoke(app, ["token", "--help"])
        assert result.exit_code == 0
        assert "Manage GitHub tokens" in result.stdout

    def test_repo_help(self) -> None:
        """Test repo subcommand help."""
        result = runner.invoke(app, ["repo", "--help"])
        assert result.exit_code == 0
        assert "Repository operations" in result.stdout

    def test_generate_help(self) -> None:
        """Test generate subcommand help."""
        result = runner.invoke(app, ["generate", "--help"])
        assert result.exit_code == 0
        assert "Generate test automation" in result.stdout

    def test_pr_help(self) -> None:
        """Test pr subcommand help."""
        result = runner.invoke(app, ["pr", "--help"])
        assert result.exit_code == 0
        assert "Pull request operations" in result.stdout


class TestTokenCommands:
    """Tests for token commands."""

    def test_token_add_help(self) -> None:
        """Test token add help."""
        result = runner.invoke(app, ["token", "add", "--help"])
        assert result.exit_code == 0
        assert "Add a new GitHub token" in result.stdout

    def test_token_list_help(self) -> None:
        """Test token list help."""
        result = runner.invoke(app, ["token", "list", "--help"])
        assert result.exit_code == 0
        assert "List all stored" in result.stdout

    def test_token_delete_help(self) -> None:
        """Test token delete help."""
        result = runner.invoke(app, ["token", "delete", "--help"])
        assert result.exit_code == 0
        assert "Delete a GitHub token" in result.stdout

    def test_token_validate_help(self) -> None:
        """Test token validate help."""
        result = runner.invoke(app, ["token", "validate", "--help"])
        assert result.exit_code == 0
        assert "Validate a GitHub token" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_list_empty(self, mock_get_session: MagicMock) -> None:
        """Test token list with no tokens."""
        mock_session = AsyncMock()
        mock_service = MagicMock()
        mock_service.list_tokens = AsyncMock(return_value=[])
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "list"])

        assert result.exit_code == 0
        assert "No tokens found" in result.stdout

    @patch("test_automation_agent.cli.commands.token.get_session_and_service")
    def test_token_list_with_tokens(self, mock_get_session: MagicMock) -> None:
        """Test token list with tokens."""
        from datetime import datetime

        mock_session = AsyncMock()
        mock_service = MagicMock()

        mock_token = MagicMock()
        mock_token.id = 1
        mock_token.name = "test-token"
        mock_token.scopes = ["repo", "workflow"]
        mock_token.created_at = datetime(2024, 1, 1, 12, 0)
        mock_token.last_used_at = None

        mock_service.list_tokens = AsyncMock(return_value=[mock_token])
        mock_get_session.return_value = (mock_session, mock_service)

        result = runner.invoke(app, ["token", "list"])

        assert result.exit_code == 0
        assert "test-token" in result.stdout


class TestRepoCommands:
    """Tests for repository commands."""

    def test_repo_list_help(self) -> None:
        """Test repo list help."""
        result = runner.invoke(app, ["repo", "list", "--help"])
        assert result.exit_code == 0
        assert "List accessible repositories" in result.stdout

    def test_repo_branches_help(self) -> None:
        """Test repo branches help."""
        result = runner.invoke(app, ["repo", "branches", "--help"])
        assert result.exit_code == 0
        assert "List branches" in result.stdout

    def test_repo_analyze_help(self) -> None:
        """Test repo analyze help."""
        result = runner.invoke(app, ["repo", "analyze", "--help"])
        assert result.exit_code == 0
        assert "Analyze a repository" in result.stdout

    def test_repo_info_help(self) -> None:
        """Test repo info help."""
        result = runner.invoke(app, ["repo", "info", "--help"])
        assert result.exit_code == 0
        assert "Show repository information" in result.stdout


class TestGenerateCommands:
    """Tests for generate commands."""

    def test_generate_from_file_help(self) -> None:
        """Test generate from-file help."""
        result = runner.invoke(app, ["generate", "from-file", "--help"])
        assert result.exit_code == 0
        assert "Generate test automation from a test case file" in result.stdout

    def test_generate_from_text_help(self) -> None:
        """Test generate from-text help."""
        result = runner.invoke(app, ["generate", "from-text", "--help"])
        assert result.exit_code == 0
        assert "Generate test automation from inline text" in result.stdout

    def test_generate_preview_help(self) -> None:
        """Test generate preview help."""
        result = runner.invoke(app, ["generate", "preview", "--help"])
        assert result.exit_code == 0
        assert "Preview test cases" in result.stdout

    def test_generate_from_file_not_found(self) -> None:
        """Test generate with non-existent file."""
        result = runner.invoke(app, [
            "generate", "from-file", "/nonexistent/file.json",
            "--repo", "https://github.com/owner/repo",
            "--token", "1",
        ])
        assert result.exit_code == 1
        assert "File not found" in result.stdout

    def test_generate_preview_valid_json(self) -> None:
        """Test preview with valid JSON file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump([{
                "id": "tc-1",
                "title": "Login Test",
                "content": "1. Open login page\n2. Enter credentials\n3. Click submit",
                "format": "traditional",
            }], f)
            f.flush()

            result = runner.invoke(app, ["generate", "preview", f.name])

            assert result.exit_code == 0
            assert "Login Test" in result.stdout
            assert "Test Case" in result.stdout

            Path(f.name).unlink()

    def test_generate_preview_valid_markdown(self) -> None:
        """Test preview with markdown file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
            f.write("# User Login Test\n\n1. Navigate to /login\n2. Enter username\n3. Enter password\n4. Click Login")
            f.flush()

            result = runner.invoke(app, ["generate", "preview", f.name])

            assert result.exit_code == 0
            assert "User Login Test" in result.stdout

            Path(f.name).unlink()


class TestPRCommands:
    """Tests for PR commands."""

    def test_pr_create_help(self) -> None:
        """Test pr create help."""
        result = runner.invoke(app, ["pr", "create", "--help"])
        assert result.exit_code == 0
        assert "Create a pull request" in result.stdout

    def test_pr_from_generation_help(self) -> None:
        """Test pr from-generation help."""
        result = runner.invoke(app, ["pr", "from-generation", "--help"])
        assert result.exit_code == 0
        assert "Create a PR from saved generation results" in result.stdout

    def test_pr_list_help(self) -> None:
        """Test pr list help."""
        result = runner.invoke(app, ["pr", "list", "--help"])
        assert result.exit_code == 0
        assert "List pull requests" in result.stdout

    def test_pr_show_help(self) -> None:
        """Test pr show help."""
        result = runner.invoke(app, ["pr", "show", "--help"])
        assert result.exit_code == 0
        assert "Show details of a pull request" in result.stdout

    def test_pr_create_no_directory(self) -> None:
        """Test pr create with non-existent directory."""
        result = runner.invoke(app, [
            "pr", "create",
            "--repo", "https://github.com/owner/repo",
            "--token", "1",
            "--title", "Test PR",
            "--files", "/nonexistent/dir",
        ])
        assert result.exit_code == 1
        assert "Directory not found" in result.stdout


class TestParseTestFile:
    """Tests for test file parsing."""

    def test_parse_json_array(self) -> None:
        """Test parsing JSON array of test cases."""
        from test_automation_agent.cli.commands.generate import _parse_test_file

        content = json.dumps([
            {"id": "1", "title": "Test 1", "content": "Step 1"},
            {"id": "2", "title": "Test 2", "content": "Step 2"},
        ])

        result = _parse_test_file(content, ".json")

        assert len(result) == 2
        assert result[0].title == "Test 1"
        assert result[1].title == "Test 2"

    def test_parse_json_object(self) -> None:
        """Test parsing single JSON object."""
        from test_automation_agent.cli.commands.generate import _parse_test_file

        content = json.dumps({
            "id": "tc-1",
            "title": "Single Test",
            "content": "Test content",
        })

        result = _parse_test_file(content, ".json")

        assert len(result) == 1
        assert result[0].title == "Single Test"

    def test_parse_markdown(self) -> None:
        """Test parsing markdown file."""
        from test_automation_agent.cli.commands.generate import _parse_test_file

        content = """# Login Feature Test

1. Open the application
2. Navigate to login page
3. Enter credentials
4. Click submit
5. Verify dashboard loads
"""

        result = _parse_test_file(content, ".md")

        assert len(result) == 1
        assert "Login Feature Test" in result[0].title

    def test_parse_invalid_json(self) -> None:
        """Test parsing invalid JSON."""
        from test_automation_agent.cli.commands.generate import _parse_test_file

        content = "not valid json {"

        result = _parse_test_file(content, ".json")

        assert len(result) == 0


class TestExtractRepoName:
    """Tests for repository name extraction."""

    def test_extract_https_url(self) -> None:
        """Test extracting from HTTPS URL."""
        from test_automation_agent.cli.commands.repo import _extract_repo_name

        result = _extract_repo_name("https://github.com/owner/repo")
        assert result == "owner/repo"

    def test_extract_https_with_git(self) -> None:
        """Test extracting from HTTPS URL with .git."""
        from test_automation_agent.cli.commands.repo import _extract_repo_name

        result = _extract_repo_name("https://github.com/owner/repo.git")
        assert result == "owner/repo"

    def test_extract_ssh_url(self) -> None:
        """Test extracting from SSH URL."""
        from test_automation_agent.cli.commands.repo import _extract_repo_name

        result = _extract_repo_name("git@github.com:owner/repo.git")
        assert result == "owner/repo"

    def test_extract_plain_name(self) -> None:
        """Test with plain owner/repo."""
        from test_automation_agent.cli.commands.repo import _extract_repo_name

        result = _extract_repo_name("owner/repo")
        assert result == "owner/repo"

    def test_extract_trailing_slash(self) -> None:
        """Test with trailing slash."""
        from test_automation_agent.cli.commands.repo import _extract_repo_name

        result = _extract_repo_name("https://github.com/owner/repo/")
        assert result == "owner/repo"
