"""Unit tests for Git integration module."""

import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from test_automation_agent.git.file_writer import FileWriter, FileWriterError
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
from test_automation_agent.git.pr_service import PRService, PRServiceError


class TestGitModels:
    """Tests for Git models."""

    def test_file_change_creation(self) -> None:
        """Test FileChange creation."""
        change = FileChange(
            path="tests/login.spec.ts",
            content="test content",
            change_type=FileChangeType.ADDED,
            description="Login test",
        )
        assert change.path == "tests/login.spec.ts"
        assert change.content == "test content"
        assert change.change_type == FileChangeType.ADDED
        assert change.description == "Login test"

    def test_file_change_to_dict(self) -> None:
        """Test FileChange serialization."""
        change = FileChange(
            path="pages/login.ts",
            content="page content",
            change_type=FileChangeType.MODIFIED,
        )
        data = change.to_dict()
        assert data["path"] == "pages/login.ts"
        assert data["change_type"] == "modified"

    def test_file_change_from_dict(self) -> None:
        """Test FileChange deserialization."""
        data = {
            "path": "tests/test.ts",
            "content": "content",
            "change_type": "added",
            "description": "Test file",
        }
        change = FileChange.from_dict(data)
        assert change.path == "tests/test.ts"
        assert change.change_type == FileChangeType.ADDED

    def test_commit_info_to_dict(self) -> None:
        """Test CommitInfo serialization."""
        commit = CommitInfo(
            sha="abc123",
            message="Add tests",
            author="Test Author",
            timestamp="2024-01-01T00:00:00",
            files_changed=3,
        )
        data = commit.to_dict()
        assert data["sha"] == "abc123"
        assert data["files_changed"] == 3

    def test_pr_request_creation(self) -> None:
        """Test PRRequest creation."""
        request = PRRequest(
            repository_url="https://github.com/owner/repo",
            base_branch="main",
            files=[
                FileChange(path="test.ts", content="content", change_type=FileChangeType.ADDED)
            ],
            title="Add tests",
            description="Test PR",
        )
        assert request.repository_url == "https://github.com/owner/repo"
        assert len(request.files) == 1
        assert request.title == "Add tests"

    def test_pr_request_to_dict(self) -> None:
        """Test PRRequest serialization."""
        request = PRRequest(
            repository_url="https://github.com/owner/repo",
            base_branch="main",
            files=[],
            title="Test",
            draft=True,
        )
        data = request.to_dict()
        assert data["draft"] is True
        assert data["base_branch"] == "main"

    def test_pr_result_creation(self) -> None:
        """Test PRResult creation."""
        result = PRResult(
            success=True,
            pr_number=42,
            pr_url="https://github.com/owner/repo/pull/42",
            branch_name="feature/test",
            commit_sha="abc123",
            files_committed=5,
            status=PRStatus.CREATED,
        )
        assert result.success is True
        assert result.pr_number == 42
        assert result.status == PRStatus.CREATED

    def test_pr_result_to_dict(self) -> None:
        """Test PRResult serialization."""
        result = PRResult(
            success=False,
            error="Clone failed",
            status=PRStatus.FAILED,
        )
        data = result.to_dict()
        assert data["success"] is False
        assert data["error"] == "Clone failed"
        assert data["status"] == "failed"

    def test_branch_config_generate_name(self) -> None:
        """Test BranchConfig branch name generation."""
        config = BranchConfig(
            prefix="test-automation",
            separator="/",
            include_timestamp=False,
        )
        name = config.generate_branch_name("Login Tests")
        assert name == "test-automation/login-tests"

    def test_branch_config_sanitize_name(self) -> None:
        """Test BranchConfig name sanitization."""
        config = BranchConfig(include_timestamp=False)
        name = config.generate_branch_name("Feature: Add @special & chars!")
        assert "@" not in name
        assert "&" not in name
        assert "!" not in name

    def test_branch_config_max_length(self) -> None:
        """Test BranchConfig max length enforcement."""
        config = BranchConfig(max_length=30, include_timestamp=False)
        name = config.generate_branch_name("this-is-a-very-long-feature-name-that-exceeds-limit")
        assert len(name) <= 30

    def test_git_config_format_message(self) -> None:
        """Test GitConfig commit message formatting."""
        config = GitConfig(commit_message_prefix="[auto]")
        message = config.format_commit_message("Add tests")
        assert message == "[auto] Add tests"

    def test_git_config_format_message_no_prefix(self) -> None:
        """Test GitConfig without prefix."""
        config = GitConfig(commit_message_prefix="")
        message = config.format_commit_message("Add tests")
        assert message == "Add tests"


class TestFileWriter:
    """Tests for FileWriter."""

    def test_init(self) -> None:
        """Test FileWriter initialization."""
        writer = FileWriter("/tmp/test")
        assert writer._base_path == Path("/tmp/test")

    def test_convert_generated_files(self) -> None:
        """Test converting GeneratedFiles to FileChanges."""
        from test_automation_agent.generator.models import (
            ChangeType,
            GeneratedFile,
            GeneratedFileType,
        )

        gen_files = [
            GeneratedFile(
                path="pages/login.ts",
                content="class LoginPage {}",
                file_type=GeneratedFileType.PAGE_OBJECT,
                change_type=ChangeType.NEW,
                description="Login page",
            ),
            GeneratedFile(
                path="tests/login.spec.ts",
                content="test('login', () => {})",
                file_type=GeneratedFileType.TEST_SPEC,
                change_type=ChangeType.MODIFIED,
                description="Login test",
            ),
        ]

        writer = FileWriter("/tmp/test")
        changes = writer.convert_generated_files(gen_files)

        assert len(changes) == 2
        assert changes[0].change_type == FileChangeType.ADDED
        assert changes[1].change_type == FileChangeType.MODIFIED

    def test_write_files_dry_run(self) -> None:
        """Test write_files in dry run mode."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            writer = FileWriter(tmp_dir)
            files = [
                FileChange(
                    path="test.ts",
                    content="test content",
                    change_type=FileChangeType.ADDED,
                )
            ]

            results = writer.write_files(files, dry_run=True)

            assert len(results) == 1
            assert results[0]["success"] is True
            assert results[0]["dry_run"] is True
            # File should not exist
            assert not (Path(tmp_dir) / "test.ts").exists()

    def test_write_files_actual(self) -> None:
        """Test actual file writing."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            writer = FileWriter(tmp_dir)
            files = [
                FileChange(
                    path="pages/login.ts",
                    content="export class LoginPage {}",
                    change_type=FileChangeType.ADDED,
                ),
                FileChange(
                    path="tests/login.spec.ts",
                    content="test('login')",
                    change_type=FileChangeType.ADDED,
                ),
            ]

            results = writer.write_files(files)

            assert len(results) == 2
            assert all(r["success"] for r in results)
            assert (Path(tmp_dir) / "pages/login.ts").exists()
            assert (Path(tmp_dir) / "tests/login.spec.ts").exists()

    def test_write_files_delete(self) -> None:
        """Test file deletion."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            # Create file first
            test_file = Path(tmp_dir) / "delete_me.ts"
            test_file.write_text("content")

            writer = FileWriter(tmp_dir)
            files = [
                FileChange(
                    path="delete_me.ts",
                    content="",
                    change_type=FileChangeType.DELETED,
                )
            ]

            results = writer.write_files(files)

            assert results[0]["success"] is True
            assert not test_file.exists()

    def test_validate_paths_valid(self) -> None:
        """Test path validation with valid paths."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            writer = FileWriter(tmp_dir)
            files = [
                FileChange(path="tests/test.ts", content="", change_type=FileChangeType.ADDED),
                FileChange(path="pages/login.ts", content="", change_type=FileChangeType.ADDED),
            ]

            results = writer.validate_paths(files)

            assert all(r["valid"] for r in results)

    def test_validate_paths_traversal(self) -> None:
        """Test path validation detects traversal."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            writer = FileWriter(tmp_dir)
            files = [
                FileChange(
                    path="../../../etc/passwd",
                    content="",
                    change_type=FileChangeType.ADDED,
                )
            ]

            results = writer.validate_paths(files)

            assert not results[0]["valid"]
            assert any("traversal" in issue.lower() for issue in results[0]["issues"])

    def test_validate_paths_dangerous(self) -> None:
        """Test path validation detects dangerous patterns."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            writer = FileWriter(tmp_dir)
            files = [
                FileChange(path=".git/config", content="", change_type=FileChangeType.ADDED),
                FileChange(path=".env", content="", change_type=FileChangeType.ADDED),
            ]

            results = writer.validate_paths(files)

            assert not results[0]["valid"]  # .git/
            assert not results[1]["valid"]  # .env

    def test_get_existing_content(self) -> None:
        """Test getting existing file content."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            # Create a file
            test_file = Path(tmp_dir) / "existing.ts"
            test_file.write_text("existing content")

            writer = FileWriter(tmp_dir)
            content = writer.get_existing_content("existing.ts")

            assert content == "existing content"

    def test_get_existing_content_not_found(self) -> None:
        """Test getting content of non-existent file."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            writer = FileWriter(tmp_dir)
            content = writer.get_existing_content("nonexistent.ts")

            assert content is None

    def test_backup_files(self) -> None:
        """Test file backup."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            # Create a file
            test_file = Path(tmp_dir) / "backup_me.ts"
            test_file.write_text("original content")

            writer = FileWriter(tmp_dir)
            backed_up = writer.backup_files(["backup_me.ts"])

            assert len(backed_up) == 1
            backup_path = Path(backed_up[0])
            assert backup_path.exists()
            assert backup_path.read_text() == "original content"


class TestGitOperations:
    """Tests for GitOperations."""

    def test_init(self) -> None:
        """Test GitOperations initialization."""
        ops = GitOperations()
        assert ops._repo is None
        assert ops._work_dir is None

    def test_init_with_config(self) -> None:
        """Test GitOperations initialization with config."""
        config = GitConfig(author_name="Test", author_email="test@test.com")
        ops = GitOperations(config)
        assert ops._config.author_name == "Test"

    def test_repo_property_raises_without_clone(self) -> None:
        """Test repo property raises when not cloned."""
        ops = GitOperations()
        with pytest.raises(GitOperationsError, match="No repository loaded"):
            _ = ops.repo

    def test_work_dir_property_raises_without_clone(self) -> None:
        """Test work_dir property raises when not set."""
        ops = GitOperations()
        with pytest.raises(GitOperationsError, match="No working directory"):
            _ = ops.work_dir

    @patch("test_automation_agent.git.operations.Repo")
    @patch("tempfile.mkdtemp")
    def test_clone_success(self, mock_mkdtemp: MagicMock, mock_repo: MagicMock) -> None:
        """Test successful clone."""
        mock_mkdtemp.return_value = "/tmp/test-clone"
        mock_repo_instance = MagicMock()
        mock_repo_instance.active_branch.name = "main"
        mock_repo.clone_from.return_value = mock_repo_instance

        ops = GitOperations()
        result = ops.clone("https://github.com/owner/repo")

        assert result == Path("/tmp/test-clone")
        mock_repo.clone_from.assert_called_once()

    @patch("test_automation_agent.git.operations.Repo")
    @patch("tempfile.mkdtemp")
    def test_clone_with_token(self, mock_mkdtemp: MagicMock, mock_repo: MagicMock) -> None:
        """Test clone with authentication token."""
        mock_mkdtemp.return_value = "/tmp/test-clone"
        mock_repo_instance = MagicMock()
        mock_repo_instance.active_branch.name = "main"
        mock_repo.clone_from.return_value = mock_repo_instance

        ops = GitOperations()
        ops.clone("https://github.com/owner/repo", token="ghp_test123")

        # Verify token was added to URL
        call_args = mock_repo.clone_from.call_args
        assert "ghp_test123@github.com" in call_args[0][0]

    @patch("test_automation_agent.git.operations.Repo")
    def test_open_existing(self, mock_repo: MagicMock) -> None:
        """Test opening existing repository."""
        mock_repo_instance = MagicMock()
        mock_repo_instance.active_branch.name = "main"
        mock_repo.return_value = mock_repo_instance

        ops = GitOperations()
        result = ops.open_existing("/path/to/repo")

        assert result == mock_repo_instance
        mock_repo.assert_called_once_with(Path("/path/to/repo"))

    def test_create_branch(self) -> None:
        """Test branch creation."""
        ops = GitOperations()
        ops._repo = MagicMock()
        ops._repo.branches = []
        mock_head = MagicMock()
        ops._repo.create_head.return_value = mock_head

        result = ops.create_branch("feature/test")

        assert result == "feature/test"
        ops._repo.create_head.assert_called_once_with("feature/test")
        mock_head.checkout.assert_called_once()

    def test_create_branch_already_exists(self) -> None:
        """Test creating branch that already exists."""
        ops = GitOperations()
        ops._repo = MagicMock()

        mock_branch = MagicMock()
        mock_branch.name = "existing-branch"
        ops._repo.branches = [mock_branch]

        result = ops.create_branch("existing-branch")

        assert result == "existing-branch"
        ops._repo.create_head.assert_not_called()
        ops._repo.git.checkout.assert_called_once_with("existing-branch")

    def test_write_files(self) -> None:
        """Test writing files."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            ops = GitOperations()
            ops._work_dir = Path(tmp_dir)

            files = [
                FileChange(
                    path="test.ts",
                    content="test content",
                    change_type=FileChangeType.ADDED,
                )
            ]

            result = ops.write_files(files)

            assert result == ["test.ts"]
            assert (Path(tmp_dir) / "test.ts").read_text() == "test content"

    def test_stage_files(self) -> None:
        """Test staging files."""
        ops = GitOperations()
        ops._repo = MagicMock()
        ops._repo.index.diff.return_value = [1, 2, 3]  # 3 staged files

        result = ops.stage_files(["file1.ts", "file2.ts"])

        assert result == 3
        assert ops._repo.index.add.call_count == 2

    def test_stage_all_files(self) -> None:
        """Test staging all files."""
        ops = GitOperations()
        ops._repo = MagicMock()
        ops._repo.index.diff.return_value = [1, 2]

        result = ops.stage_files()

        ops._repo.git.add.assert_called_once_with(A=True)
        assert result == 2

    def test_commit(self) -> None:
        """Test creating commit."""
        ops = GitOperations()
        ops._config = GitConfig(
            author_name="Test Author",
            author_email="test@test.com",
            commit_message_prefix="[test]",
        )
        ops._repo = MagicMock()

        mock_commit = MagicMock()
        mock_commit.hexsha = "abc123"
        mock_commit.committed_datetime.isoformat.return_value = "2024-01-01T00:00:00"
        mock_commit.stats.files = {"file1.ts": 10}
        ops._repo.index.commit.return_value = mock_commit

        result = ops.commit("Add tests")

        assert result.sha == "abc123"
        assert result.files_changed == 1
        ops._repo.index.commit.assert_called_once_with("[test] Add tests")

    def test_push(self) -> None:
        """Test pushing to remote."""
        ops = GitOperations()
        ops._repo = MagicMock()
        ops._repo.active_branch.name = "feature/test"

        ops.push()

        ops._repo.git.push.assert_called_once_with("origin", "feature/test", "-u")

    def test_push_specific_branch(self) -> None:
        """Test pushing specific branch."""
        ops = GitOperations()
        ops._repo = MagicMock()

        ops.push(remote="upstream", branch="main", set_upstream=False)

        ops._repo.git.push.assert_called_once_with("upstream", "main")

    def test_get_current_branch(self) -> None:
        """Test getting current branch."""
        ops = GitOperations()
        ops._repo = MagicMock()
        ops._repo.active_branch.name = "develop"

        result = ops.get_current_branch()

        assert result == "develop"

    def test_has_changes(self) -> None:
        """Test checking for changes."""
        ops = GitOperations()
        ops._repo = MagicMock()
        ops._repo.is_dirty.return_value = True

        result = ops.has_changes()

        assert result is True
        ops._repo.is_dirty.assert_called_once_with(untracked_files=True)

    def test_get_status(self) -> None:
        """Test getting repository status."""
        ops = GitOperations()
        ops._repo = MagicMock()

        mock_diff_m = MagicMock()
        mock_diff_m.change_type = "M"
        mock_diff_m.a_path = "modified.ts"

        mock_diff_a = MagicMock()
        mock_diff_a.change_type = "A"
        mock_diff_a.a_path = "added.ts"

        ops._repo.index.diff.return_value = [mock_diff_m, mock_diff_a]
        ops._repo.untracked_files = ["untracked.ts"]

        status = ops.get_status()

        assert "modified.ts" in status["modified"]
        assert "added.ts" in status["added"]
        assert "untracked.ts" in status["untracked"]

    def test_cleanup(self) -> None:
        """Test cleanup."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            ops = GitOperations()
            ops._repo = MagicMock()
            ops._temp_dir = tmp_dir
            ops._work_dir = Path(tmp_dir)

            ops.cleanup()

            assert ops._repo is None
            assert ops._temp_dir is None
            assert ops._work_dir is None

    def test_context_manager(self) -> None:
        """Test context manager usage."""
        with patch.object(GitOperations, "cleanup") as mock_cleanup:
            with GitOperations() as ops:
                pass
            mock_cleanup.assert_called_once()


class TestPRService:
    """Tests for PRService."""

    def test_init(self) -> None:
        """Test PRService initialization."""
        mock_client = MagicMock()
        service = PRService(mock_client)
        assert service._github == mock_client

    def test_init_with_config(self) -> None:
        """Test PRService initialization with config."""
        mock_client = MagicMock()
        git_config = GitConfig(author_name="Custom")
        branch_config = BranchConfig(prefix="custom")

        service = PRService(mock_client, git_config, branch_config)

        assert service._git_config.author_name == "Custom"
        assert service._branch_config.prefix == "custom"

    def test_extract_repo_name_https(self) -> None:
        """Test extracting repo name from HTTPS URL."""
        mock_client = MagicMock()
        service = PRService(mock_client)

        name = service._extract_repo_name("https://github.com/owner/repo")
        assert name == "owner/repo"

    def test_extract_repo_name_https_with_git(self) -> None:
        """Test extracting repo name from HTTPS URL with .git."""
        mock_client = MagicMock()
        service = PRService(mock_client)

        name = service._extract_repo_name("https://github.com/owner/repo.git")
        assert name == "owner/repo"

    def test_extract_repo_name_ssh(self) -> None:
        """Test extracting repo name from SSH URL."""
        mock_client = MagicMock()
        service = PRService(mock_client)

        name = service._extract_repo_name("git@github.com:owner/repo.git")
        assert name == "owner/repo"

    def test_extract_repo_name_invalid(self) -> None:
        """Test extracting repo name from invalid URL."""
        mock_client = MagicMock()
        service = PRService(mock_client)

        with pytest.raises(PRServiceError, match="Cannot extract repository"):
            service._extract_repo_name("invalid-url")

    def test_generate_pr_title(self) -> None:
        """Test PR title generation."""
        from test_automation_agent.generator.models import GenerationResult

        mock_client = MagicMock()
        service = PRService(mock_client)

        result = GenerationResult(
            request_id="123",
            success=True,
            test_specs_created=2,
            page_objects_created=1,
            fixtures_created=1,
        )

        title = service._generate_pr_title(result)

        assert "2 test spec(s)" in title
        assert "1 page object(s)" in title
        assert "1 fixture(s)" in title

    def test_generate_pr_description(self) -> None:
        """Test PR description generation."""
        from test_automation_agent.generator.models import (
            ChangeType,
            GeneratedFile,
            GeneratedFileType,
            GenerationResult,
        )

        mock_client = MagicMock()
        service = PRService(mock_client)

        result = GenerationResult(
            request_id="123",
            success=True,
            files=[
                GeneratedFile(
                    path="pages/login.ts",
                    content="",
                    file_type=GeneratedFileType.PAGE_OBJECT,
                    change_type=ChangeType.NEW,
                ),
                GeneratedFile(
                    path="tests/login.spec.ts",
                    content="",
                    file_type=GeneratedFileType.TEST_SPEC,
                    change_type=ChangeType.NEW,
                ),
            ],
            test_specs_created=1,
            page_objects_created=1,
            tokens_used=1000,
            generation_time_ms=500,
        )

        description = service._generate_pr_description(result)

        assert "pages/login.ts" in description
        assert "tests/login.spec.ts" in description
        assert "1000" in description  # tokens
        assert "Test Automation Agent" in description

    def test_generate_commit_message_single_file(self) -> None:
        """Test commit message for single file."""
        mock_client = MagicMock()
        service = PRService(mock_client)

        request = PRRequest(
            repository_url="https://github.com/owner/repo",
            base_branch="main",
            files=[FileChange(path="tests/login.spec.ts", content="", change_type=FileChangeType.ADDED)],
        )

        message = service._generate_commit_message(request)

        assert "tests/login.spec.ts" in message

    def test_generate_commit_message_multiple_files(self) -> None:
        """Test commit message for multiple files."""
        mock_client = MagicMock()
        service = PRService(mock_client)

        request = PRRequest(
            repository_url="https://github.com/owner/repo",
            base_branch="main",
            files=[
                FileChange(path="tests/login.spec.ts", content="", change_type=FileChangeType.ADDED),
                FileChange(path="tests/signup.spec.ts", content="", change_type=FileChangeType.ADDED),
                FileChange(path="pages/login.ts", content="", change_type=FileChangeType.ADDED),
            ],
        )

        message = service._generate_commit_message(request)

        assert "2 test spec(s)" in message
        assert "1 page object(s)" in message

    def test_create_pr_from_generation_failed_result(self) -> None:
        """Test create_pr_from_generation with failed generation."""
        from test_automation_agent.generator.models import GenerationResult

        mock_client = MagicMock()
        service = PRService(mock_client)

        result = GenerationResult(
            request_id="123",
            success=False,
            error="Generation failed",
        )

        pr_result = service.create_pr_from_generation(
            result,
            "https://github.com/owner/repo",
            "main",
        )

        assert pr_result.success is False
        assert "Generation failed" in pr_result.error

    def test_create_pr_from_generation_no_files(self) -> None:
        """Test create_pr_from_generation with no files."""
        from test_automation_agent.generator.models import GenerationResult

        mock_client = MagicMock()
        service = PRService(mock_client)

        result = GenerationResult(
            request_id="123",
            success=True,
            files=[],
        )

        pr_result = service.create_pr_from_generation(
            result,
            "https://github.com/owner/repo",
            "main",
        )

        assert pr_result.success is False
        assert "No files" in pr_result.error

    def test_create_pr_via_api_success(self) -> None:
        """Test successful PR creation via API."""
        mock_client = MagicMock()
        mock_client._token = "test-token"

        mock_pr_info = MagicMock()
        mock_pr_info.number = 42
        mock_pr_info.html_url = "https://github.com/owner/repo/pull/42"
        mock_client.create_pull_request.return_value = mock_pr_info

        mock_client.get_file_content.side_effect = Exception("Not found")
        mock_client.create_or_update_file.return_value = {"commit_sha": "abc123"}

        service = PRService(mock_client)
        service._branch_config = BranchConfig(include_timestamp=False)

        request = PRRequest(
            repository_url="https://github.com/owner/repo",
            base_branch="main",
            files=[FileChange(path="test.ts", content="content", change_type=FileChangeType.ADDED)],
            title="Test PR",
        )

        result = service.create_pr_via_api(request)

        assert result.success is True
        assert result.pr_number == 42
        assert result.pr_url == "https://github.com/owner/repo/pull/42"

    def test_create_pr_via_api_failure(self) -> None:
        """Test PR creation via API failure."""
        from test_automation_agent.github.client import GitHubClientError

        mock_client = MagicMock()
        mock_client._token = "test-token"
        mock_client.create_branch.side_effect = GitHubClientError("API error")

        service = PRService(mock_client)

        request = PRRequest(
            repository_url="https://github.com/owner/repo",
            base_branch="main",
            files=[FileChange(path="test.ts", content="content", change_type=FileChangeType.ADDED)],
        )

        result = service.create_pr_via_api(request)

        assert result.success is False
        assert "API error" in result.error

    def test_convert_to_file_changes(self) -> None:
        """Test converting GeneratedFiles to FileChanges."""
        from test_automation_agent.generator.models import (
            ChangeType,
            GeneratedFile,
            GeneratedFileType,
        )

        mock_client = MagicMock()
        service = PRService(mock_client)

        files = [
            GeneratedFile(
                path="test.ts",
                content="content",
                file_type=GeneratedFileType.TEST_SPEC,
                change_type=ChangeType.NEW,
            ),
            GeneratedFile(
                path="page.ts",
                content="content",
                file_type=GeneratedFileType.PAGE_OBJECT,
                change_type=ChangeType.MODIFIED,
            ),
        ]

        changes = service._convert_to_file_changes(files)

        assert len(changes) == 2
        assert changes[0].change_type == FileChangeType.ADDED
        assert changes[1].change_type == FileChangeType.MODIFIED
