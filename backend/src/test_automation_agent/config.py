"""Configuration management for Test Automation Agent."""

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Application environment",
    )
    debug: bool = Field(default=False, description="Enable debug mode")

    # Agent Settings
    grpc_port: int = Field(default=9005, description="gRPC server port")
    http_port: int = Field(default=8095, description="HTTP server port")
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: Literal["json", "console"] = Field(
        default="console",
        description="Log output format (json for production)",
    )

    # API Settings
    api_rate_limit: int = Field(
        default=100,
        description="API rate limit per minute per client",
    )
    api_timeout_seconds: int = Field(
        default=300,
        description="API request timeout in seconds",
    )
    cors_origins: list[str] = Field(
        default=["*"],
        description="Allowed CORS origins",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    # Database
    database_path: Path = Field(
        default=Path("./data/test_automation.db"),
        description="SQLite database path",
    )

    # Security
    token_encryption_key: str = Field(
        default="",
        description="32-byte encryption key for GitHub tokens (AES-256-GCM)",
    )

    # LLM Providers
    anthropic_api_key: str = Field(default="", description="Anthropic API key")
    openai_api_key: str = Field(default="", description="OpenAI API key")
    google_api_key: str = Field(default="", description="Google API key")

    default_llm_provider: Literal["anthropic", "openai", "google"] = Field(
        default="anthropic",
        description="Default LLM provider",
    )
    default_llm_model: str = Field(
        default="claude-sonnet-4-20250514",
        description="Default LLM model",
    )

    # QA Platform Integration
    test_data_agent_host: str = Field(
        default="localhost",
        description="Test Data Agent host",
    )
    test_data_agent_port: int = Field(
        default=9091,
        description="Test Data Agent gRPC port",
    )
    domain_agent_host: str = Field(
        default="localhost",
        description="Domain Agent host",
    )
    domain_agent_port: int = Field(
        default=9002,
        description="Domain Agent gRPC port",
    )
    use_real_agents: bool = Field(
        default=True,
        description="Use real agents or mock responses",
    )

    # GitHub
    github_api_base_url: str = Field(
        default="https://api.github.com",
        description="GitHub API base URL",
    )

    # Repository cache
    repo_cache_dir: Path = Field(
        default=Path("./data/repos"),
        description="Directory for cloned repositories",
    )
    cache_ttl_days: int = Field(
        default=7,
        description="Cache TTL in days",
    )

    @property
    def database_url(self) -> str:
        """Get SQLAlchemy database URL."""
        return f"sqlite+aiosqlite:///{self.database_path}"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"


# Global settings instance
settings = Settings()
