"""Tests for database models."""

import pytest
from sqlalchemy import select

from test_automation_agent.db.models import AutomationHistory, GitHubToken, RepoAnalysisCache


class TestGitHubTokenModel:
    """Tests for GitHubToken model."""

    @pytest.mark.asyncio
    async def test_create_github_token(self, db_session) -> None:
        """Test creating a GitHub token."""
        token = GitHubToken(
            name="test-token",
            encrypted_token=b"encrypted_data",
            scopes=["repo"],
        )
        db_session.add(token)
        await db_session.commit()

        result = await db_session.execute(
            select(GitHubToken).where(GitHubToken.name == "test-token")
        )
        saved_token = result.scalar_one()
        assert saved_token.name == "test-token"
        assert saved_token.encrypted_token == b"encrypted_data"
        assert saved_token.scopes == ["repo"]
        assert saved_token.id is not None
        assert saved_token.created_at is not None

    @pytest.mark.asyncio
    async def test_token_defaults(self, db_session) -> None:
        """Test default values for token."""
        token = GitHubToken(
            name="default-test",
            encrypted_token=b"data",
        )
        db_session.add(token)
        await db_session.commit()

        result = await db_session.execute(
            select(GitHubToken).where(GitHubToken.name == "default-test")
        )
        saved_token = result.scalar_one()
        assert saved_token.user_id == "default"
        assert saved_token.is_valid is True
        assert saved_token.last_used_at is None


class TestRepoAnalysisCacheModel:
    """Tests for RepoAnalysisCache model."""

    @pytest.mark.asyncio
    async def test_create_cache_entry(self, db_session) -> None:
        """Test creating a cache entry."""
        cache = RepoAnalysisCache(
            cache_key="abc123",
            repo_url="https://github.com/test/repo",
            branch="main",
            commit_sha="def456",
            analysis_json='{"framework": "playwright"}',
        )
        db_session.add(cache)
        await db_session.commit()

        result = await db_session.execute(
            select(RepoAnalysisCache).where(RepoAnalysisCache.cache_key == "abc123")
        )
        saved_cache = result.scalar_one()
        assert saved_cache.repo_url == "https://github.com/test/repo"
        assert saved_cache.branch == "main"

    @pytest.mark.asyncio
    async def test_cache_key_unique(self, db_session) -> None:
        """Test that cache_key must be unique."""
        cache1 = RepoAnalysisCache(
            cache_key="unique_key",
            repo_url="https://github.com/test/repo1",
            branch="main",
            commit_sha="sha1",
            analysis_json="{}",
        )
        db_session.add(cache1)
        await db_session.commit()

        cache2 = RepoAnalysisCache(
            cache_key="unique_key",  # Same key
            repo_url="https://github.com/test/repo2",
            branch="main",
            commit_sha="sha2",
            analysis_json="{}",
        )
        db_session.add(cache2)

        with pytest.raises(Exception):
            await db_session.commit()


class TestAutomationHistoryModel:
    """Tests for AutomationHistory model."""

    @pytest.mark.asyncio
    async def test_create_history_entry(self, db_session) -> None:
        """Test creating a history entry."""
        history = AutomationHistory(
            test_cases_json='[{"title": "Test 1"}]',
            repo_url="https://github.com/test/repo",
            base_branch="main",
            feature_branch="test/feature",
            status="pr_created",
            pr_url="https://github.com/test/repo/pull/1",
            pr_number=1,
        )
        db_session.add(history)
        await db_session.commit()

        result = await db_session.execute(
            select(AutomationHistory).where(AutomationHistory.status == "pr_created")
        )
        saved_history = result.scalar_one()
        assert saved_history.repo_url == "https://github.com/test/repo"
        assert saved_history.pr_number == 1

    @pytest.mark.asyncio
    async def test_history_defaults(self, db_session) -> None:
        """Test default values for history."""
        history = AutomationHistory(
            test_cases_json="[]",
            repo_url="https://github.com/test/repo",
            base_branch="main",
            feature_branch="test/branch",
            status="failed",
        )
        db_session.add(history)
        await db_session.commit()

        result = await db_session.execute(
            select(AutomationHistory).where(AutomationHistory.status == "failed")
        )
        saved_history = result.scalar_one()
        assert saved_history.user_id == "default"
        assert saved_history.screenshots_count == 0
        assert saved_history.pr_url is None
