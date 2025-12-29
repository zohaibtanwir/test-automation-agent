"""Tests for GitHub token service."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from test_automation_agent.db.models import GitHubToken
from test_automation_agent.github.token_service import (
    DuplicateTokenError,
    TokenInfo,
    TokenNotFoundError,
    TokenService,
    TokenValidationError,
)


class TestTokenService:
    """Test token service functionality."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        session.close = AsyncMock()
        return session

    @pytest.fixture
    def token_service(self, mock_session):
        """Create a token service with mocked session."""
        return TokenService(mock_session)

    @pytest.fixture
    def mock_db_token(self):
        """Create a mock database token."""
        token = MagicMock(spec=GitHubToken)
        token.id = 1
        token.name = "test-token"
        token.owner = "testuser"
        token.scopes = ["repo", "user"]
        token.created_at = datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        token.last_used_at = None
        token.is_valid = True
        token.encrypted_token = b"encrypted_data"
        return token

    @patch("test_automation_agent.github.token_service.encrypt_token")
    @patch("test_automation_agent.github.token_service.GitHubClient")
    async def test_add_token_success(
        self, mock_client_class, mock_encrypt, mock_session, token_service
    ):
        """Test successfully adding a token."""
        # Mock encryption
        mock_encrypt.return_value = b"encrypted_token"

        # Mock GitHub client validation
        mock_client = MagicMock()
        mock_client.validate_token.return_value = {
            "login": "testuser",
            "scopes": ["repo", "user"],
        }
        mock_client_class.return_value = mock_client

        # Mock no existing token with same name
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Mock the refresh to set the id
        async def mock_refresh(token):
            token.id = 1
            token.created_at = datetime.now(timezone.utc)

        mock_session.refresh = mock_refresh

        result = await token_service.add_token("test-token", "ghp_test123")

        assert result.id == 1
        assert result.name == "test-token"
        mock_encrypt.assert_called_once_with("ghp_test123")
        mock_session.add.assert_called_once()

    @patch("test_automation_agent.github.token_service.GitHubClient")
    async def test_add_token_duplicate_name(
        self, mock_client_class, mock_session, token_service, mock_db_token
    ):
        """Test adding a token with duplicate name."""
        # Mock existing token found
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_db_token
        mock_session.execute.return_value = mock_result

        with pytest.raises(DuplicateTokenError) as exc_info:
            await token_service.add_token("test-token", "ghp_test123")

        assert "already exists" in str(exc_info.value)

    @patch("test_automation_agent.github.token_service.GitHubClient")
    async def test_add_token_validation_failure(
        self, mock_client_class, mock_session, token_service
    ):
        """Test adding an invalid token."""
        from test_automation_agent.github.client import GitHubAuthError

        # Mock no existing token
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Mock GitHub client validation failure
        mock_client = MagicMock()
        mock_client.validate_token.side_effect = GitHubAuthError("Invalid token")
        mock_client_class.return_value = mock_client

        with pytest.raises(TokenValidationError):
            await token_service.add_token("test-token", "invalid_token")

    async def test_get_token_success(
        self, mock_session, token_service, mock_db_token
    ):
        """Test getting a token by ID."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_db_token
        mock_session.execute.return_value = mock_result

        result = await token_service.get_token(1)

        assert result.id == 1
        assert result.name == "test-token"
        assert result.owner == "testuser"

    async def test_get_token_not_found(self, mock_session, token_service):
        """Test getting a non-existent token."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        with pytest.raises(TokenNotFoundError):
            await token_service.get_token(999)

    @patch("test_automation_agent.github.token_service.decrypt_token")
    async def test_get_decrypted_token(
        self, mock_decrypt, mock_session, token_service, mock_db_token
    ):
        """Test getting a decrypted token."""
        mock_decrypt.return_value = "ghp_decrypted_token"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_db_token
        mock_session.execute.return_value = mock_result

        result = await token_service.get_decrypted_token(1)

        assert result == "ghp_decrypted_token"
        mock_decrypt.assert_called_once_with(mock_db_token.encrypted_token)

    async def test_list_tokens(self, mock_session, token_service, mock_db_token):
        """Test listing all tokens."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_db_token]
        mock_session.execute.return_value = mock_result

        result = await token_service.list_tokens()

        assert len(result) == 1
        assert result[0].name == "test-token"

    async def test_delete_token_success(self, mock_session, token_service):
        """Test deleting a token."""
        mock_result = MagicMock()
        mock_result.rowcount = 1
        mock_session.execute.return_value = mock_result

        result = await token_service.delete_token(1)

        assert result is True
        mock_session.commit.assert_called_once()

    async def test_delete_token_not_found(self, mock_session, token_service):
        """Test deleting a non-existent token."""
        mock_result = MagicMock()
        mock_result.rowcount = 0
        mock_session.execute.return_value = mock_result

        result = await token_service.delete_token(999)

        assert result is False

    @patch("test_automation_agent.github.token_service.decrypt_token")
    @patch("test_automation_agent.github.token_service.GitHubClient")
    async def test_validate_token_valid(
        self, mock_client_class, mock_decrypt, mock_session, token_service, mock_db_token
    ):
        """Test validating a valid token."""
        mock_decrypt.return_value = "ghp_valid_token"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_db_token
        mock_session.execute.return_value = mock_result

        # Mock GitHub client validation
        mock_client = MagicMock()
        mock_client.validate_token.return_value = {
            "login": "testuser",
            "scopes": ["repo"],
        }
        mock_client_class.return_value = mock_client

        result = await token_service.validate_token(1)

        assert result["valid"] is True
        assert result["user"]["login"] == "testuser"

    @patch("test_automation_agent.github.token_service.decrypt_token")
    @patch("test_automation_agent.github.token_service.GitHubClient")
    async def test_validate_token_invalid(
        self, mock_client_class, mock_decrypt, mock_session, token_service, mock_db_token
    ):
        """Test validating an invalid token."""
        from test_automation_agent.github.client import GitHubAuthError

        mock_decrypt.return_value = "ghp_invalid_token"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_db_token
        mock_session.execute.return_value = mock_result

        # Mock GitHub client validation failure
        mock_client = MagicMock()
        mock_client.validate_token.side_effect = GitHubAuthError("Invalid token")
        mock_client_class.return_value = mock_client

        result = await token_service.validate_token(1)

        assert result["valid"] is False
        assert "invalid" in result["error"].lower() or "expired" in result["error"].lower()

    @patch("test_automation_agent.github.token_service.decrypt_token")
    async def test_get_client(
        self, mock_decrypt, mock_session, token_service, mock_db_token
    ):
        """Test getting a GitHub client for a token."""
        mock_decrypt.return_value = "ghp_test_token"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_db_token
        mock_session.execute.return_value = mock_result

        with patch("test_automation_agent.github.token_service.GitHubClient") as mock_client_class:
            client = await token_service.get_client(1)

            mock_client_class.assert_called_once_with("ghp_test_token")


class TestTokenInfo:
    """Test TokenInfo dataclass."""

    def test_token_info_creation(self):
        """Test creating a TokenInfo instance."""
        now = datetime.now(timezone.utc)
        info = TokenInfo(
            id=1,
            name="test-token",
            owner="testuser",
            scopes=["repo", "user"],
            created_at=now,
            last_used_at=None,
            is_valid=True,
        )

        assert info.id == 1
        assert info.name == "test-token"
        assert info.owner == "testuser"
        assert info.scopes == ["repo", "user"]
        assert info.created_at == now
        assert info.last_used_at is None
        assert info.is_valid is True
