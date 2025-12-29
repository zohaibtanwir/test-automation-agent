"""Unit tests for API module."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from test_automation_agent.api.app import create_app
from test_automation_agent.api.models import (
    AnalysisRequest,
    BranchInfo,
    Conventions,
    DirectoryStructure,
    ErrorResponse,
    FileToCommit,
    GeneratedFile,
    GenerationRequest,
    GenerationResponse,
    HealthResponse,
    PageObjectInfo,
    PRCreateRequest,
    PRCreateResponse,
    PRInfo,
    RepositoryInfo,
    TestCaseInput,
    TokenCreate,
    TokenResponse,
    TokenValidation,
)


@pytest.fixture
def app():
    """Create test app."""
    return create_app()


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_token_service():
    """Create mock token service."""
    service = AsyncMock()
    service.list_tokens = AsyncMock(return_value=[])
    service.get_token = AsyncMock(return_value=None)
    service.add_token = AsyncMock()
    service.delete_token = AsyncMock(return_value=False)
    service.validate_token = AsyncMock(return_value={"valid": False})
    service.get_client = AsyncMock()
    return service


@pytest.fixture
def mock_db_session():
    """Create mock database session."""
    session = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    return session


@pytest.fixture
def mock_github_client():
    """Create mock GitHub client."""
    client = MagicMock()
    client.list_repositories = MagicMock(return_value=[])
    client.get_repository = MagicMock()
    client.list_branches = MagicMock(return_value=[])
    client.close = MagicMock()
    return client


@pytest.fixture
def app_with_mocks(mock_token_service, mock_db_session, mock_github_client):
    """Create test app with mocked dependencies."""
    from test_automation_agent.api import deps

    app = create_app()

    async def override_get_db():
        yield mock_db_session

    async def override_get_token_service(db=None):
        return mock_token_service

    async def override_get_github_client_from_header(x_token_id=None, token_service=None):
        return mock_github_client

    app.dependency_overrides[deps.get_db] = override_get_db
    app.dependency_overrides[deps.get_token_service] = override_get_token_service
    app.dependency_overrides[deps.get_github_client_from_header] = override_get_github_client_from_header

    return app


@pytest.fixture
def client_with_mocks(app_with_mocks):
    """Create test client with mocked dependencies."""
    return TestClient(app_with_mocks)


class TestHealthEndpoints:
    """Tests for health endpoints."""

    def test_health_check(self, client: TestClient) -> None:
        """Test health check endpoint."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "components" in data

    def test_root_endpoint(self, client: TestClient) -> None:
        """Test root endpoint."""
        response = client.get("/api/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Automation Agent API"
        assert "version" in data
        assert data["docs"] == "/api/docs"


class TestAPIModels:
    """Tests for API models."""

    def test_token_create_model(self) -> None:
        """Test TokenCreate model."""
        token = TokenCreate(
            name="my-token",
            token="ghp_xxxxxxxxxxxx",
            validate_token=True,
        )
        assert token.name == "my-token"
        assert token.validate_token is True

    def test_token_response_model(self) -> None:
        """Test TokenResponse model."""
        token = TokenResponse(
            id=1,
            name="test-token",
            scopes=["repo", "workflow"],
            created_at=datetime.now(),
            last_used_at=None,
        )
        assert token.id == 1
        assert "repo" in token.scopes

    def test_repository_info_model(self) -> None:
        """Test RepositoryInfo model."""
        repo = RepositoryInfo(
            full_name="owner/repo",
            name="repo",
            owner="owner",
            default_branch="main",
            private=False,
            description="Test repo",
            clone_url="https://github.com/owner/repo.git",
        )
        assert repo.full_name == "owner/repo"
        assert repo.private is False

    def test_branch_info_model(self) -> None:
        """Test BranchInfo model."""
        branch = BranchInfo(
            name="main",
            sha="abc123",
            is_default=True,
            protected=True,
        )
        assert branch.name == "main"
        assert branch.is_default is True

    def test_test_case_input_model(self) -> None:
        """Test TestCaseInput model."""
        tc = TestCaseInput(
            id="tc-1",
            title="Login Test",
            content="1. Navigate to login\n2. Enter credentials",
            format="gherkin",
            tags=["smoke", "login"],
        )
        assert tc.title == "Login Test"
        assert "smoke" in tc.tags

    def test_generation_request_model(self) -> None:
        """Test GenerationRequest model."""
        request = GenerationRequest(
            repository_url="https://github.com/owner/repo",
            branch="main",
            test_cases=[
                TestCaseInput(
                    title="Test 1",
                    content="Step 1",
                )
            ],
        )
        assert len(request.test_cases) == 1

    def test_generated_file_model(self) -> None:
        """Test GeneratedFile model."""
        file = GeneratedFile(
            path="tests/login.spec.ts",
            content="test('login', () => {})",
            file_type="test_spec",
            change_type="new",
            description="Login test",
        )
        assert file.path == "tests/login.spec.ts"
        assert file.file_type == "test_spec"

    def test_generation_response_model(self) -> None:
        """Test GenerationResponse model."""
        response = GenerationResponse(
            request_id="123",
            success=True,
            files=[],
            page_objects_created=1,
            test_specs_created=2,
            tokens_used=1000,
            generation_time_ms=500,
        )
        assert response.success is True
        assert response.tokens_used == 1000

    def test_pr_create_request_model(self) -> None:
        """Test PRCreateRequest model."""
        request = PRCreateRequest(
            repository_url="https://github.com/owner/repo",
            base_branch="main",
            title="Add tests",
            description="Adding test automation",
            files=[
                FileToCommit(
                    path="tests/test.ts",
                    content="test content",
                    change_type="added",
                )
            ],
            draft=False,
        )
        assert len(request.files) == 1
        assert request.draft is False

    def test_pr_info_model(self) -> None:
        """Test PRInfo model."""
        pr = PRInfo(
            number=42,
            title="Add tests",
            url="https://github.com/owner/repo/pull/42",
            state="open",
            head_branch="feature/tests",
            base_branch="main",
        )
        assert pr.number == 42
        assert pr.state == "open"

    def test_health_response_model(self) -> None:
        """Test HealthResponse model."""
        health = HealthResponse(
            status="healthy",
            version="0.1.0",
            components={"api": "healthy", "db": "healthy"},
        )
        assert health.status == "healthy"
        assert len(health.components) == 2

    def test_error_response_model(self) -> None:
        """Test ErrorResponse model."""
        error = ErrorResponse(
            detail="Not found",
            code="NOT_FOUND",
        )
        assert error.detail == "Not found"
        assert error.code == "NOT_FOUND"


class TestTokenEndpoints:
    """Tests for token endpoints."""

    def test_create_token(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test token creation endpoint."""
        mock_token_info = MagicMock()
        mock_token_info.id = 1
        mock_token_info.name = "test-token"
        mock_token_info.scopes = ["repo"]
        mock_token_info.created_at = datetime.now()
        mock_token_info.last_used_at = None
        mock_token_service.add_token.return_value = mock_token_info

        response = client_with_mocks.post(
            "/api/tokens",
            json={
                "name": "test-token",
                "token": "ghp_xxxxxxxxxxxx",
                "validate_token": False,
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["id"] == 1
        assert data["name"] == "test-token"

    def test_list_tokens_empty(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test list tokens endpoint with no tokens."""
        mock_token_service.list_tokens.return_value = []

        response = client_with_mocks.get("/api/tokens")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_tokens_with_tokens(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test list tokens endpoint with tokens."""
        mock_token = MagicMock()
        mock_token.id = 1
        mock_token.name = "test-token"
        mock_token.scopes = ["repo"]
        mock_token.created_at = datetime.now()
        mock_token.last_used_at = None
        mock_token_service.list_tokens.return_value = [mock_token]

        response = client_with_mocks.get("/api/tokens")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "test-token"

    def test_get_token_not_found(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test get token endpoint when token doesn't exist."""
        mock_token_service.get_token.return_value = None

        response = client_with_mocks.get("/api/tokens/999")
        assert response.status_code == 404

    def test_get_token_exists(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test get token endpoint when token exists."""
        mock_token = MagicMock()
        mock_token.id = 1
        mock_token.name = "test-token"
        mock_token.scopes = ["repo"]
        mock_token.created_at = datetime.now()
        mock_token.last_used_at = None
        mock_token_service.get_token.return_value = mock_token

        response = client_with_mocks.get("/api/tokens/1")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1

    def test_delete_token_not_found(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test delete token endpoint when token doesn't exist."""
        mock_token_service.delete_token.return_value = False

        response = client_with_mocks.delete("/api/tokens/999")
        assert response.status_code == 404

    def test_delete_token_success(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test delete token endpoint success."""
        mock_token_service.delete_token.return_value = True

        response = client_with_mocks.delete("/api/tokens/1")
        assert response.status_code == 204

    def test_validate_token(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test validate token endpoint."""
        mock_token_service.validate_token.return_value = {
            "valid": True,
            "user": {"login": "testuser", "scopes": ["repo"]},
        }

        response = client_with_mocks.post("/api/tokens/1/validate")
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert data["owner"] == "testuser"


class TestRepoEndpoints:
    """Tests for repository endpoints."""

    def test_list_repos_requires_header(self, client: TestClient) -> None:
        """Test that list repos requires X-Token-ID header."""
        response = client.get("/api/repos")
        assert response.status_code == 422  # Missing header

    def test_list_repos_with_header(
        self, client_with_mocks: TestClient, mock_token_service: AsyncMock
    ) -> None:
        """Test list repos with header."""
        mock_client = MagicMock()
        mock_client.list_repositories.return_value = []
        mock_token_service.get_client.return_value = mock_client

        response = client_with_mocks.get(
            "/api/repos",
            headers={"X-Token-ID": "1"},
        )
        assert response.status_code == 200
        assert response.json() == []

    def test_get_repo_endpoint(
        self, client_with_mocks: TestClient, mock_github_client: MagicMock
    ) -> None:
        """Test get repo endpoint."""
        mock_repo = MagicMock()
        mock_repo.full_name = "owner/repo"
        mock_repo.name = "repo"
        mock_repo.owner = "owner"
        mock_repo.default_branch = "main"
        mock_repo.private = False
        mock_repo.description = "Test repo"
        mock_repo.clone_url = "https://github.com/owner/repo.git"

        mock_github_client.get_repository.return_value = mock_repo

        response = client_with_mocks.get(
            "/api/repos/owner/repo",
            headers={"X-Token-ID": "1"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "owner/repo"

    def test_list_branches_endpoint(
        self, client_with_mocks: TestClient, mock_github_client: MagicMock
    ) -> None:
        """Test list branches endpoint."""
        mock_branch = MagicMock()
        mock_branch.name = "main"
        mock_branch.sha = "abc123"
        mock_branch.protected = True

        mock_repo = MagicMock()
        mock_repo.default_branch = "main"

        mock_github_client.get_repository.return_value = mock_repo
        mock_github_client.list_branches.return_value = [mock_branch]

        response = client_with_mocks.get(
            "/api/repos/owner/repo/branches",
            headers={"X-Token-ID": "1"},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "main"


class TestGenerationEndpoints:
    """Tests for generation endpoints."""

    def test_generate_requires_header(self, client: TestClient) -> None:
        """Test that generate requires X-Token-ID header."""
        response = client.post(
            "/api/generate",
            json={
                "repository_url": "https://github.com/owner/repo",
                "test_cases": [{"title": "Test", "content": "Steps"}],
            },
        )
        assert response.status_code == 422  # Missing header

    def test_generate_validates_test_cases(self, client: TestClient) -> None:
        """Test that generate validates test cases."""
        response = client.post(
            "/api/generate",
            headers={"X-Token-ID": "1"},
            json={
                "repository_url": "https://github.com/owner/repo",
                "test_cases": [],  # Empty test cases
            },
        )
        # Should fail validation
        assert response.status_code == 422


class TestPREndpoints:
    """Tests for PR endpoints."""

    def test_create_pr_requires_header(self, client: TestClient) -> None:
        """Test that create PR requires X-Token-ID header."""
        response = client.post(
            "/api/pr",
            json={
                "repository_url": "https://github.com/owner/repo",
                "base_branch": "main",
                "title": "Test PR",
                "files": [{"path": "test.ts", "content": "content"}],
            },
        )
        assert response.status_code == 422  # Missing header

    def test_list_prs_requires_header(self, client: TestClient) -> None:
        """Test that list PRs requires X-Token-ID header."""
        response = client.get("/api/pr/owner/repo")
        assert response.status_code == 422  # Missing header

    def test_get_pr_requires_header(self, client: TestClient) -> None:
        """Test that get PR requires X-Token-ID header."""
        response = client.get("/api/pr/owner/repo/42")
        assert response.status_code == 422  # Missing header


class TestOpenAPI:
    """Tests for OpenAPI documentation."""

    def test_openapi_json_available(self, client: TestClient) -> None:
        """Test that OpenAPI JSON is available."""
        response = client.get("/api/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert data["info"]["title"] == "Test Automation Agent API"

    def test_docs_redirect(self, client: TestClient) -> None:
        """Test that docs page is available."""
        response = client.get("/api/docs")
        # Docs page returns HTML
        assert response.status_code == 200

    def test_redoc_available(self, client: TestClient) -> None:
        """Test that ReDoc is available."""
        response = client.get("/api/redoc")
        assert response.status_code == 200


class TestCORS:
    """Tests for CORS configuration."""

    def test_cors_headers(self, client: TestClient) -> None:
        """Test that CORS headers are present."""
        response = client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers


class TestAPIFactory:
    """Tests for API factory."""

    def test_create_app_returns_fastapi(self) -> None:
        """Test that create_app returns FastAPI instance."""
        from fastapi import FastAPI

        app = create_app()
        assert isinstance(app, FastAPI)

    def test_app_has_routers(self) -> None:
        """Test that app has all routers configured."""
        app = create_app()

        # Check routes exist
        routes = [r.path for r in app.routes]

        assert "/api/health" in routes
        assert "/api/" in routes
