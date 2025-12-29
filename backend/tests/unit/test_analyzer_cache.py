"""Tests for analysis cache service."""

import json
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from test_automation_agent.analyzer.cache import (
    AnalysisCacheService,
    CACHE_TTL_DAYS,
)
from test_automation_agent.analyzer.models import (
    CodeSamples,
    Conventions,
    DirectoryStructure,
    Language,
    PackageManager,
    RepositoryAnalysis,
    SelectorStrategy,
    TestFramework,
)
from test_automation_agent.db.models import RepoAnalysisCache


class TestAnalysisCacheService:
    """Tests for AnalysisCacheService."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.commit = AsyncMock()
        return session

    @pytest.fixture
    def cache_service(self, mock_session):
        """Create cache service with mock session."""
        return AnalysisCacheService(mock_session)

    @pytest.fixture
    def sample_analysis(self):
        """Create a sample analysis for testing."""
        return RepositoryAnalysis(
            repo_url="https://github.com/test/repo",
            branch="main",
            commit_sha="abc123def456",
            analyzed_at=datetime.now(timezone.utc),
            framework=TestFramework.PLAYWRIGHT,
            language=Language.TYPESCRIPT,
            package_manager=PackageManager.NPM,
            structure=DirectoryStructure(
                root_dir="",
                pages_dir="pages",
                tests_dir="tests",
            ),
            page_objects=[],
            conventions=Conventions(),
            samples=CodeSamples(),
        )

    def test_generate_cache_key(self, cache_service):
        """Test cache key generation."""
        key1 = cache_service.generate_cache_key("https://github.com/test/repo", "main")
        key2 = cache_service.generate_cache_key("https://github.com/test/repo", "main")
        key3 = cache_service.generate_cache_key("https://github.com/test/repo", "develop")

        # Same inputs should produce same key
        assert key1 == key2
        # Different inputs should produce different key
        assert key1 != key3
        # Key should be 32 characters (SHA256 truncated)
        assert len(key1) == 32

    async def test_get_cache_miss(self, cache_service, mock_session):
        """Test cache miss when entry doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await cache_service.get("https://github.com/test/repo", "main")

        assert result is None

    async def test_get_cache_hit(self, cache_service, mock_session, sample_analysis):
        """Test successful cache hit."""
        mock_cache = MagicMock(spec=RepoAnalysisCache)
        mock_cache.cached_at = datetime.now(timezone.utc) - timedelta(hours=1)
        mock_cache.commit_sha = "abc123def456"
        mock_cache.analysis_json = json.dumps(sample_analysis.to_dict())

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_cache
        mock_session.execute.return_value = mock_result

        result = await cache_service.get(
            "https://github.com/test/repo",
            "main",
            "abc123def456",
        )

        assert result is not None
        assert result.repo_url == "https://github.com/test/repo"
        assert result.framework == TestFramework.PLAYWRIGHT

    async def test_get_cache_expired(self, cache_service, mock_session, sample_analysis):
        """Test cache miss when entry is expired."""
        # Create a proper datetime that's older than TTL
        expired_time = datetime.now(timezone.utc) - timedelta(days=CACHE_TTL_DAYS + 1)

        mock_cache = MagicMock()
        mock_cache.cached_at = expired_time  # Direct assignment, not spec
        mock_cache.commit_sha = "abc123def456"
        mock_cache.analysis_json = json.dumps(sample_analysis.to_dict())

        # First call returns the cache entry, second call (delete) returns rowcount
        mock_select_result = MagicMock()
        mock_select_result.scalar_one_or_none.return_value = mock_cache

        mock_delete_result = MagicMock()
        mock_delete_result.rowcount = 1

        mock_session.execute.side_effect = [mock_select_result, mock_delete_result]

        result = await cache_service.get("https://github.com/test/repo", "main")

        assert result is None

    async def test_get_cache_stale_commit(self, cache_service, mock_session, sample_analysis):
        """Test cache miss when commit SHA doesn't match."""
        mock_cache = MagicMock(spec=RepoAnalysisCache)
        mock_cache.cached_at = datetime.now(timezone.utc) - timedelta(hours=1)
        mock_cache.commit_sha = "old_commit_sha"  # Different from current
        mock_cache.analysis_json = json.dumps(sample_analysis.to_dict())

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_cache
        mock_session.execute.return_value = mock_result

        result = await cache_service.get(
            "https://github.com/test/repo",
            "main",
            "new_commit_sha",  # Different SHA
        )

        assert result is None

    async def test_set_new_entry(self, cache_service, mock_session, sample_analysis):
        """Test setting a new cache entry."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None  # No existing entry
        mock_session.execute.return_value = mock_result

        await cache_service.set(sample_analysis)

        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()

    async def test_set_update_existing(self, cache_service, mock_session, sample_analysis):
        """Test updating an existing cache entry."""
        mock_existing = MagicMock(spec=RepoAnalysisCache)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_existing
        mock_session.execute.return_value = mock_result

        await cache_service.set(sample_analysis)

        # Should update existing, not add new
        mock_session.add.assert_not_called()
        assert mock_existing.commit_sha == sample_analysis.commit_sha
        mock_session.commit.assert_called_once()

    async def test_invalidate_success(self, cache_service, mock_session):
        """Test successful cache invalidation."""
        mock_result = MagicMock()
        mock_result.rowcount = 1
        mock_session.execute.return_value = mock_result

        result = await cache_service.invalidate("https://github.com/test/repo", "main")

        assert result is True
        mock_session.commit.assert_called_once()

    async def test_invalidate_not_found(self, cache_service, mock_session):
        """Test invalidation when entry doesn't exist."""
        mock_result = MagicMock()
        mock_result.rowcount = 0
        mock_session.execute.return_value = mock_result

        result = await cache_service.invalidate("https://github.com/test/repo", "main")

        assert result is False

    async def test_cleanup_expired(self, cache_service, mock_session):
        """Test cleaning up expired entries."""
        mock_result = MagicMock()
        mock_result.rowcount = 5  # 5 entries removed
        mock_session.execute.return_value = mock_result

        result = await cache_service.cleanup_expired()

        assert result == 5
        mock_session.commit.assert_called_once()


class TestCacheTTL:
    """Tests for cache TTL configuration."""

    def test_cache_ttl_value(self):
        """Test that TTL is set to 7 days."""
        assert CACHE_TTL_DAYS == 7
