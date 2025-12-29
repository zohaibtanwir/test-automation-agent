"""SQLAlchemy database models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Integer, LargeBinary, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def generate_uuid() -> str:
    """Generate a UUID string."""
    return str(uuid.uuid4())


def utcnow() -> datetime:
    """Get current UTC time."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Base class for all models."""

    pass


class GitHubToken(Base):
    """Encrypted GitHub token storage."""

    __tablename__ = "github_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, default="default")
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    encrypted_token: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    owner: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scopes: Mapped[list | None] = mapped_column(JSON, nullable=True)  # JSON array
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    def __repr__(self) -> str:
        return f"<GitHubToken(id={self.id}, name={self.name})>"


class RepoAnalysisCache(Base):
    """Repository analysis cache."""

    __tablename__ = "repo_analysis_cache"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    cache_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    repo_url: Mapped[str] = mapped_column(String(500), nullable=False)
    branch: Mapped[str] = mapped_column(String(255), nullable=False)
    commit_sha: Mapped[str] = mapped_column(String(40), nullable=False)
    analysis_json: Mapped[str] = mapped_column(Text, nullable=False)  # JSON string
    cached_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    def __repr__(self) -> str:
        return f"<RepoAnalysisCache(repo_url={self.repo_url}, branch={self.branch})>"


class AutomationHistory(Base):
    """Generation history and audit trail."""

    __tablename__ = "automation_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, default="default", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)

    # Input
    test_cases_json: Mapped[str] = mapped_column(Text, nullable=False)
    test_case_source_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    screenshots_count: Mapped[int] = mapped_column(Integer, default=0)

    # Repository
    repo_url: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    base_branch: Mapped[str] = mapped_column(String(255), nullable=False)
    feature_branch: Mapped[str] = mapped_column(String(255), nullable=False)

    # Output
    status: Mapped[str] = mapped_column(String(50), nullable=False)  # pr_created, zip_downloaded, failed
    files_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # Generated files info
    validation_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # Validation results

    # PR Info
    pr_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    pr_number: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Metadata
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    generation_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    test_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<AutomationHistory(id={self.id}, status={self.status})>"
