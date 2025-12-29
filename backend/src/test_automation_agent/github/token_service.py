"""Service for managing GitHub tokens."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import structlog
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from test_automation_agent.db.models import GitHubToken
from test_automation_agent.github.client import GitHubAuthError, GitHubClient
from test_automation_agent.utils.encryption import decrypt_token, encrypt_token

logger = structlog.get_logger(__name__)


@dataclass
class TokenInfo:
    """Token information for API responses."""

    id: int
    name: str
    owner: str | None
    scopes: list[str]
    created_at: datetime
    last_used_at: datetime | None
    is_valid: bool


class TokenServiceError(Exception):
    """Base exception for token service errors."""

    pass


class TokenNotFoundError(TokenServiceError):
    """Token not found error."""

    pass


class TokenValidationError(TokenServiceError):
    """Token validation error."""

    pass


class DuplicateTokenError(TokenServiceError):
    """Duplicate token error."""

    pass


class TokenService:
    """Service for managing GitHub tokens."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize token service.

        Args:
            session: Database session
        """
        self._session = session
        self._log = logger.bind(component="token_service")

    async def add_token(
        self,
        name: str,
        token: str,
        validate: bool = True,
    ) -> TokenInfo:
        """Add a new GitHub token.

        Args:
            name: Display name for the token
            token: GitHub personal access token
            validate: Whether to validate the token with GitHub

        Returns:
            Token information

        Raises:
            TokenValidationError: If token validation fails
            DuplicateTokenError: If a token with the same name exists
        """
        # Check for duplicate name
        existing = await self._session.execute(
            select(GitHubToken).where(GitHubToken.name == name)
        )
        if existing.scalar_one_or_none():
            raise DuplicateTokenError(f"Token with name '{name}' already exists")

        # Validate token if requested
        owner = None
        scopes: list[str] = []

        if validate:
            try:
                client = GitHubClient(token)
                user_info = client.validate_token()
                owner = user_info.get("login")
                scopes = user_info.get("scopes", [])
                client.close()
            except GitHubAuthError as e:
                raise TokenValidationError(f"Invalid GitHub token: {e}") from e

        # Encrypt and store token
        encrypted = encrypt_token(token)

        db_token = GitHubToken(
            name=name,
            encrypted_token=encrypted,
            owner=owner,
            scopes=scopes,
            is_valid=True,
        )

        self._session.add(db_token)
        await self._session.commit()
        await self._session.refresh(db_token)

        self._log.info(
            "token_added",
            token_id=db_token.id,
            name=name,
            owner=owner,
        )

        return self._to_token_info(db_token)

    async def get_token(self, token_id: int) -> TokenInfo:
        """Get token information by ID.

        Args:
            token_id: Token ID

        Returns:
            Token information

        Raises:
            TokenNotFoundError: If token not found
        """
        result = await self._session.execute(
            select(GitHubToken).where(GitHubToken.id == token_id)
        )
        db_token = result.scalar_one_or_none()

        if not db_token:
            raise TokenNotFoundError(f"Token with ID {token_id} not found")

        return self._to_token_info(db_token)

    async def get_decrypted_token(self, token_id: int) -> str:
        """Get decrypted token value.

        Args:
            token_id: Token ID

        Returns:
            Decrypted token string

        Raises:
            TokenNotFoundError: If token not found
        """
        result = await self._session.execute(
            select(GitHubToken).where(GitHubToken.id == token_id)
        )
        db_token = result.scalar_one_or_none()

        if not db_token:
            raise TokenNotFoundError(f"Token with ID {token_id} not found")

        # Update last used timestamp
        db_token.last_used_at = datetime.now(timezone.utc)
        await self._session.commit()

        return decrypt_token(db_token.encrypted_token)

    async def list_tokens(self) -> list[TokenInfo]:
        """List all stored tokens.

        Returns:
            List of token information
        """
        result = await self._session.execute(
            select(GitHubToken).order_by(GitHubToken.created_at.desc())
        )
        db_tokens = result.scalars().all()

        return [self._to_token_info(t) for t in db_tokens]

    async def delete_token(self, token_id: int) -> bool:
        """Delete a token.

        Args:
            token_id: Token ID

        Returns:
            True if deleted, False if not found
        """
        result = await self._session.execute(
            delete(GitHubToken).where(GitHubToken.id == token_id)
        )
        await self._session.commit()

        deleted = result.rowcount > 0

        if deleted:
            self._log.info("token_deleted", token_id=token_id)

        return deleted

    async def validate_token(self, token_id: int) -> dict[str, Any]:
        """Validate a stored token with GitHub.

        Args:
            token_id: Token ID

        Returns:
            Validation result with user info

        Raises:
            TokenNotFoundError: If token not found
        """
        result = await self._session.execute(
            select(GitHubToken).where(GitHubToken.id == token_id)
        )
        db_token = result.scalar_one_or_none()

        if not db_token:
            raise TokenNotFoundError(f"Token with ID {token_id} not found")

        decrypted = decrypt_token(db_token.encrypted_token)
        client = GitHubClient(decrypted)

        try:
            user_info = client.validate_token()

            # Update token info
            db_token.owner = user_info.get("login")
            db_token.scopes = user_info.get("scopes", [])
            db_token.is_valid = True
            db_token.last_used_at = datetime.now(timezone.utc)
            await self._session.commit()

            self._log.info(
                "token_validated",
                token_id=token_id,
                valid=True,
            )

            return {
                "valid": True,
                "user": user_info,
            }

        except GitHubAuthError:
            db_token.is_valid = False
            await self._session.commit()

            self._log.info(
                "token_validated",
                token_id=token_id,
                valid=False,
            )

            return {
                "valid": False,
                "error": "Token is invalid or expired",
            }

        finally:
            client.close()

    async def get_client(self, token_id: int) -> GitHubClient:
        """Get a GitHub client for a stored token.

        Args:
            token_id: Token ID

        Returns:
            Configured GitHub client

        Raises:
            TokenNotFoundError: If token not found
        """
        decrypted = await self.get_decrypted_token(token_id)
        return GitHubClient(decrypted)

    def _to_token_info(self, db_token: GitHubToken) -> TokenInfo:
        """Convert database token to TokenInfo."""
        return TokenInfo(
            id=db_token.id,
            name=db_token.name,
            owner=db_token.owner,
            scopes=db_token.scopes or [],
            created_at=db_token.created_at,
            last_used_at=db_token.last_used_at,
            is_valid=db_token.is_valid,
        )
