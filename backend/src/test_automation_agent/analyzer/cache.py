"""Cache service for repository analysis."""

import hashlib
import json
from datetime import datetime, timedelta, timezone

import structlog
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from test_automation_agent.analyzer.models import RepositoryAnalysis
from test_automation_agent.db.models import RepoAnalysisCache

logger = structlog.get_logger(__name__)

# Cache TTL: 7 days
CACHE_TTL_DAYS = 7


class AnalysisCacheError(Exception):
    """Base exception for cache errors."""

    pass


class AnalysisCacheService:
    """Service for caching repository analysis results."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize cache service.

        Args:
            session: Database session
        """
        self._session = session
        self._log = logger.bind(component="analysis_cache")

    @staticmethod
    def generate_cache_key(repo_url: str, branch: str) -> str:
        """Generate a cache key for repository+branch combination.

        Args:
            repo_url: Repository URL
            branch: Branch name

        Returns:
            SHA256 hash as cache key
        """
        key_string = f"{repo_url}:{branch}"
        return hashlib.sha256(key_string.encode()).hexdigest()[:32]

    async def get(
        self,
        repo_url: str,
        branch: str,
        current_commit_sha: str | None = None,
    ) -> RepositoryAnalysis | None:
        """Get cached analysis if valid.

        Args:
            repo_url: Repository URL
            branch: Branch name
            current_commit_sha: Current commit SHA to validate freshness

        Returns:
            Cached analysis if valid, None otherwise
        """
        cache_key = self.generate_cache_key(repo_url, branch)

        result = await self._session.execute(
            select(RepoAnalysisCache).where(RepoAnalysisCache.cache_key == cache_key)
        )
        cache_entry = result.scalar_one_or_none()

        if not cache_entry:
            self._log.debug("cache_miss", repo_url=repo_url, branch=branch)
            return None

        # Check TTL
        cache_age = datetime.now(timezone.utc) - cache_entry.cached_at.replace(tzinfo=timezone.utc)
        if cache_age > timedelta(days=CACHE_TTL_DAYS):
            self._log.info(
                "cache_expired",
                repo_url=repo_url,
                branch=branch,
                age_days=cache_age.days,
            )
            # Delete expired entry
            await self._delete(cache_key)
            return None

        # Check commit SHA if provided
        if current_commit_sha and cache_entry.commit_sha != current_commit_sha:
            self._log.info(
                "cache_stale",
                repo_url=repo_url,
                branch=branch,
                cached_sha=cache_entry.commit_sha[:8],
                current_sha=current_commit_sha[:8],
            )
            return None

        try:
            analysis_data = json.loads(cache_entry.analysis_json)
            analysis = RepositoryAnalysis.from_dict(analysis_data)

            self._log.info(
                "cache_hit",
                repo_url=repo_url,
                branch=branch,
                cached_at=cache_entry.cached_at.isoformat(),
            )

            return analysis

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self._log.warning(
                "cache_parse_error",
                repo_url=repo_url,
                error=str(e),
            )
            await self._delete(cache_key)
            return None

    async def set(self, analysis: RepositoryAnalysis) -> None:
        """Cache an analysis result.

        Args:
            analysis: Repository analysis to cache
        """
        cache_key = self.generate_cache_key(analysis.repo_url, analysis.branch)

        # Check if entry exists
        result = await self._session.execute(
            select(RepoAnalysisCache).where(RepoAnalysisCache.cache_key == cache_key)
        )
        existing = result.scalar_one_or_none()

        analysis_json = json.dumps(analysis.to_dict())

        if existing:
            # Update existing entry
            existing.commit_sha = analysis.commit_sha
            existing.analysis_json = analysis_json
            existing.cached_at = datetime.now(timezone.utc)
        else:
            # Create new entry
            cache_entry = RepoAnalysisCache(
                cache_key=cache_key,
                repo_url=analysis.repo_url,
                branch=analysis.branch,
                commit_sha=analysis.commit_sha,
                analysis_json=analysis_json,
            )
            self._session.add(cache_entry)

        await self._session.commit()

        self._log.info(
            "cache_set",
            repo_url=analysis.repo_url,
            branch=analysis.branch,
            commit_sha=analysis.commit_sha[:8],
        )

    async def invalidate(self, repo_url: str, branch: str) -> bool:
        """Invalidate cached analysis.

        Args:
            repo_url: Repository URL
            branch: Branch name

        Returns:
            True if entry was deleted, False if not found
        """
        cache_key = self.generate_cache_key(repo_url, branch)
        return await self._delete(cache_key)

    async def _delete(self, cache_key: str) -> bool:
        """Delete a cache entry by key.

        Args:
            cache_key: Cache key

        Returns:
            True if deleted, False if not found
        """
        result = await self._session.execute(
            delete(RepoAnalysisCache).where(RepoAnalysisCache.cache_key == cache_key)
        )
        await self._session.commit()

        deleted = result.rowcount > 0

        if deleted:
            self._log.debug("cache_deleted", cache_key=cache_key[:8])

        return deleted

    async def cleanup_expired(self) -> int:
        """Remove all expired cache entries.

        Returns:
            Number of entries removed
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=CACHE_TTL_DAYS)

        result = await self._session.execute(
            delete(RepoAnalysisCache).where(RepoAnalysisCache.cached_at < cutoff)
        )
        await self._session.commit()

        count = result.rowcount
        if count > 0:
            self._log.info("cache_cleanup", removed_count=count)

        return count
