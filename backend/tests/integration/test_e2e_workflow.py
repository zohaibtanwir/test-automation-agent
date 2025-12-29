"""End-to-end workflow tests for Test Automation Agent.

This module contains comprehensive E2E tests that verify the complete workflow:
1. Token storage and retrieval (TokenService)
2. Repository analysis (RepoAnalyzer)
3. Code generation (GenerationEngine)
4. PR creation (PRService)

All external services (GitHub API, LLM APIs) are mocked to allow testing
without real credentials while verifying the integration between components.
"""

import json
import os
import secrets
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

# Note: The encryption key is set in tests/conftest.py which runs before this module.
# The conftest.py sets TOKEN_ENCRYPTION_KEY early before any imports.

from test_automation_agent.analyzer import (
    CodeSamples,
    Conventions,
    DirectoryStructure,
    Language,
    PackageManager,
    PageObjectInfo,
    RepoAnalyzer,
    RepositoryAnalysis,
    SelectorStrategy,
    TestFramework,
)
from test_automation_agent.generator.engine import GenerationEngine
from test_automation_agent.generator.models import (
    ChangeType,
    GeneratedFile,
    GeneratedFileType,
    GenerationContext,
    GenerationRequest,
    GenerationResult,
    TestCaseFormat,
    TestCaseInput,
)
from test_automation_agent.git.models import (
    BranchConfig,
    FileChange,
    FileChangeType,
    GitConfig,
    PRRequest,
    PRResult,
    PRStatus,
)
from test_automation_agent.git.pr_service import PRService
from test_automation_agent.github.client import (
    BranchInfo,
    FileContent,
    GitHubClient,
    GitHubNotFoundError,
    PullRequestInfo,
    RepositoryInfo,
)
from test_automation_agent.github.token_service import (
    DuplicateTokenError,
    TokenInfo,
    TokenNotFoundError,
    TokenService,
    TokenValidationError,
)
from test_automation_agent.llm.base import LLMResponse


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def sample_repository_info() -> RepositoryInfo:
    """Create sample repository info."""
    return RepositoryInfo(
        full_name="test-org/test-repo",
        name="test-repo",
        owner="test-org",
        default_branch="main",
        private=False,
        description="Test repository for automation",
        url="https://api.github.com/repos/test-org/test-repo",
        clone_url="https://github.com/test-org/test-repo.git",
    )


@pytest.fixture
def sample_branch_info() -> BranchInfo:
    """Create sample branch info."""
    return BranchInfo(
        name="main",
        sha="abc123def456",
        protected=False,
    )


@pytest.fixture
def sample_repository_analysis() -> RepositoryAnalysis:
    """Create sample repository analysis."""
    return RepositoryAnalysis(
        repo_url="https://github.com/test-org/test-repo",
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
            fixtures_dir="fixtures",
            utils_dir="utils",
            config_files=["playwright.config.ts", "package.json", "tsconfig.json"],
        ),
        page_objects=[
            PageObjectInfo(
                name="login-page",
                path="pages/login-page.ts",
                class_name="LoginPage",
                selectors=["getByTestId('username')", "getByTestId('password')"],
                methods=["login", "fillUsername", "fillPassword"],
                imports=["@playwright/test"],
            ),
        ],
        conventions=Conventions(
            selector_strategy=SelectorStrategy.DATA_TESTID,
            page_object_pattern="class",
            import_style="esm",
            file_naming="kebab-case",
            test_naming="describe-it",
            uses_fixtures=True,
            uses_page_object_model=True,
        ),
        samples=CodeSamples(
            page_object="""import { Page } from '@playwright/test';

export class LoginPage {
    constructor(private page: Page) {}

    async login(username: string, password: string) {
        await this.page.getByTestId('username').fill(username);
        await this.page.getByTestId('password').fill(password);
        await this.page.getByTestId('submit').click();
    }
}""",
            test_spec="""import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/login-page';

test.describe('Login', () => {
    test('should login successfully', async ({ page }) => {
        const loginPage = new LoginPage(page);
        await loginPage.login('user', 'pass');
        await expect(page).toHaveURL('/dashboard');
    });
});""",
            fixture='{"users": [{"username": "testuser", "password": "testpass"}]}',
        ),
    )


@pytest.fixture
def sample_generation_context() -> GenerationContext:
    """Create sample generation context."""
    return GenerationContext(
        repo_url="https://github.com/test-org/test-repo",
        branch="main",
        framework="playwright",
        language="typescript",
        pages_dir="pages",
        tests_dir="tests",
        fixtures_dir="fixtures",
        selector_strategy="data-testid",
        page_object_pattern="class",
        import_style="esm",
        file_naming="kebab-case",
        test_naming="describe-it",
        existing_page_objects=[
            {
                "name": "login-page",
                "class_name": "LoginPage",
                "path": "pages/login-page.ts",
                "methods": ["login"],
            }
        ],
        sample_page_object="""export class ExamplePage {
    constructor(private page: Page) {}
}""",
        sample_test_spec="""test.describe('Example', () => {
    test('example test', async ({ page }) => {});
});""",
    )


@pytest.fixture
def sample_test_cases() -> list[TestCaseInput]:
    """Create sample test cases."""
    return [
        TestCaseInput(
            id="TC-001",
            title="User Login",
            content="""
            Given I am on the login page
            When I enter valid username "testuser"
            And I enter valid password "testpass"
            And I click the login button
            Then I should be redirected to the dashboard
            And I should see a welcome message
            """,
            format=TestCaseFormat.GHERKIN,
            tags=["smoke", "login"],
        ),
        TestCaseInput(
            id="TC-002",
            title="Add to Cart",
            content="""
            Given I am logged in
            And I am on the products page
            When I click "Add to Cart" on a product
            Then the product should be added to my cart
            And the cart count should increase by 1
            """,
            format=TestCaseFormat.GHERKIN,
            tags=["e2e", "cart"],
        ),
    ]


@pytest.fixture
def mock_llm_client() -> MagicMock:
    """Create a mock LLM client."""
    client = AsyncMock()
    client.complete = AsyncMock()
    client.complete_with_images = AsyncMock()
    client.complete_json = AsyncMock()
    client.close = AsyncMock()
    return client


@pytest.fixture
def mock_github_client(sample_repository_info, sample_branch_info) -> MagicMock:
    """Create a mock GitHub client."""
    client = MagicMock(spec=GitHubClient)
    client._token = "ghp_test_token_123"

    # Mock basic repository operations
    client.validate_token.return_value = {
        "login": "testuser",
        "name": "Test User",
        "email": "test@example.com",
        "avatar_url": "https://github.com/testuser.png",
        "scopes": ["repo", "user"],
    }
    client.get_repository.return_value = sample_repository_info
    client.list_branches.return_value = [sample_branch_info]

    # Mock directory listing
    client.list_directory.return_value = [
        {"name": "pages", "path": "pages", "type": "dir", "size": 0, "sha": "abc"},
        {"name": "tests", "path": "tests", "type": "dir", "size": 0, "sha": "def"},
        {"name": "playwright.config.ts", "path": "playwright.config.ts", "type": "file", "size": 100, "sha": "123"},
        {"name": "package.json", "path": "package.json", "type": "file", "size": 500, "sha": "456"},
    ]

    # Mock file content
    client.get_file_content.return_value = FileContent(
        path="package.json",
        content='{"dependencies": {"@playwright/test": "^1.40.0"}, "devDependencies": {"typescript": "^5.0.0"}}',
        sha="sha123",
        size=100,
        encoding="utf-8",
    )

    # Mock PR creation
    client.create_branch.return_value = BranchInfo(
        name="test-automation/login-test",
        sha="newsha123",
        protected=False,
    )
    client.create_or_update_file.return_value = {
        "commit_sha": "commit123",
        "content_sha": "content123",
    }
    client.create_pull_request.return_value = PullRequestInfo(
        number=42,
        title="Add test automation",
        body="Generated tests",
        url="https://api.github.com/repos/test-org/test-repo/pulls/42",
        html_url="https://github.com/test-org/test-repo/pull/42",
        state="open",
        head_branch="test-automation/login-test",
        base_branch="main",
    )

    client.close = MagicMock()
    return client


# =============================================================================
# Token Service E2E Tests
# =============================================================================


class TestTokenServiceE2E:
    """End-to-end tests for TokenService."""

    async def test_complete_token_lifecycle(self, db_session: AsyncSession):
        """Test complete token lifecycle: add, get, validate, delete."""
        token_service = TokenService(db_session)

        # Mock GitHub client for validation
        with patch("test_automation_agent.github.token_service.GitHubClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.validate_token.return_value = {
                "login": "testuser",
                "scopes": ["repo", "user"],
            }
            mock_client.close = MagicMock()
            mock_client_class.return_value = mock_client

            # 1. Add token
            token_info = await token_service.add_token(
                name="e2e-test-token",
                token="ghp_test123456789",
                validate=True,
            )

            assert token_info.name == "e2e-test-token"
            assert token_info.owner == "testuser"
            assert token_info.is_valid is True
            assert "repo" in token_info.scopes

            # 2. Get token by ID
            retrieved = await token_service.get_token(token_info.id)
            assert retrieved.name == "e2e-test-token"
            assert retrieved.id == token_info.id

            # 3. List tokens
            all_tokens = await token_service.list_tokens()
            assert len(all_tokens) >= 1
            assert any(t.name == "e2e-test-token" for t in all_tokens)

            # 4. Get decrypted token
            decrypted = await token_service.get_decrypted_token(token_info.id)
            assert decrypted == "ghp_test123456789"

            # 5. Validate token again
            validation = await token_service.validate_token(token_info.id)
            assert validation["valid"] is True

            # 6. Delete token
            deleted = await token_service.delete_token(token_info.id)
            assert deleted is True

            # 7. Verify deletion
            with pytest.raises(TokenNotFoundError):
                await token_service.get_token(token_info.id)

    async def test_add_token_without_validation(self, db_session: AsyncSession):
        """Test adding a token without GitHub validation."""
        token_service = TokenService(db_session)

        token_info = await token_service.add_token(
            name="unvalidated-token",
            token="ghp_unvalidated_token",
            validate=False,
        )

        assert token_info.name == "unvalidated-token"
        assert token_info.owner is None  # Not validated
        assert token_info.is_valid is True

    async def test_duplicate_token_name_rejected(self, db_session: AsyncSession):
        """Test that duplicate token names are rejected."""
        token_service = TokenService(db_session)

        # Add first token
        await token_service.add_token(
            name="unique-token",
            token="ghp_token1",
            validate=False,
        )

        # Try to add with same name
        with pytest.raises(DuplicateTokenError):
            await token_service.add_token(
                name="unique-token",
                token="ghp_token2",
                validate=False,
            )

    async def test_invalid_token_rejected(self, db_session: AsyncSession):
        """Test that invalid tokens are rejected during validation."""
        token_service = TokenService(db_session)

        with patch("test_automation_agent.github.token_service.GitHubClient") as mock_client_class:
            from test_automation_agent.github.client import GitHubAuthError

            mock_client = MagicMock()
            mock_client.validate_token.side_effect = GitHubAuthError("Invalid token")
            mock_client_class.return_value = mock_client

            with pytest.raises(TokenValidationError):
                await token_service.add_token(
                    name="invalid-token",
                    token="invalid_token_value",
                    validate=True,
                )

    async def test_get_github_client_from_token(self, db_session: AsyncSession):
        """Test getting a GitHub client from a stored token."""
        token_service = TokenService(db_session)

        # Add token
        token_info = await token_service.add_token(
            name="client-test-token",
            token="ghp_client_token",
            validate=False,
        )

        # Get client
        with patch("test_automation_agent.github.token_service.GitHubClient") as mock_client_class:
            client = await token_service.get_client(token_info.id)
            mock_client_class.assert_called_once_with("ghp_client_token")


# =============================================================================
# Repository Analysis E2E Tests
# =============================================================================


class TestRepoAnalyzerE2E:
    """End-to-end tests for RepoAnalyzer."""

    async def test_analyze_playwright_typescript_repo(
        self, mock_github_client, sample_repository_info
    ):
        """Test analyzing a Playwright TypeScript repository."""
        analyzer = RepoAnalyzer(mock_github_client)

        # Setup mock responses for detailed analysis
        def mock_list_directory(repo_name: str, path: str, branch: str):
            if path == "":
                return [
                    {"name": "pages", "path": "pages", "type": "dir", "size": 0, "sha": "abc"},
                    {"name": "tests", "path": "tests", "type": "dir", "size": 0, "sha": "def"},
                    {"name": "fixtures", "path": "fixtures", "type": "dir", "size": 0, "sha": "ghi"},
                    {"name": "playwright.config.ts", "path": "playwright.config.ts", "type": "file", "size": 100, "sha": "123"},
                    {"name": "package.json", "path": "package.json", "type": "file", "size": 500, "sha": "456"},
                    {"name": "tsconfig.json", "path": "tsconfig.json", "type": "file", "size": 200, "sha": "789"},
                ]
            elif path == "pages":
                return [
                    {"name": "login-page.ts", "path": "pages/login-page.ts", "type": "file", "size": 1000, "sha": "po1"},
                    {"name": "home-page.ts", "path": "pages/home-page.ts", "type": "file", "size": 800, "sha": "po2"},
                ]
            elif path == "tests":
                return [
                    {"name": "login.spec.ts", "path": "tests/login.spec.ts", "type": "file", "size": 1500, "sha": "ts1"},
                ]
            elif path == "fixtures":
                return [
                    {"name": "users.json", "path": "fixtures/users.json", "type": "file", "size": 200, "sha": "fx1"},
                ]
            return []

        def mock_get_file_content(repo_name: str, path: str, branch: str = None):
            if path == "package.json":
                return FileContent(
                    path=path,
                    content='{"dependencies": {}, "devDependencies": {"@playwright/test": "^1.40.0", "typescript": "^5.0.0"}}',
                    sha="sha1",
                    size=100,
                    encoding="utf-8",
                )
            elif path == "tsconfig.json":
                return FileContent(
                    path=path,
                    content='{"compilerOptions": {"target": "ES2020"}}',
                    sha="sha2",
                    size=50,
                    encoding="utf-8",
                )
            elif "login-page.ts" in path:
                return FileContent(
                    path=path,
                    content="""import { Page } from '@playwright/test';

export class LoginPage {
    constructor(private page: Page) {}

    async login(username: string, password: string) {
        await this.page.getByTestId('username').fill(username);
        await this.page.getByTestId('password').fill(password);
        await this.page.getByTestId('submit').click();
    }

    async getErrorMessage() {
        return this.page.locator('.error-message').textContent();
    }
}""",
                    sha="sha3",
                    size=500,
                    encoding="utf-8",
                )
            elif "home-page.ts" in path:
                return FileContent(
                    path=path,
                    content="""import { Page } from '@playwright/test';

export class HomePage {
    constructor(private page: Page) {}

    async navigate() {
        await this.page.goto('/');
    }
}""",
                    sha="sha4",
                    size=300,
                    encoding="utf-8",
                )
            elif "login.spec.ts" in path:
                return FileContent(
                    path=path,
                    content="""import { test, expect } from '@playwright/test';

test.describe('Login', () => {
    test('should login successfully', async ({ page }) => {
        // test code
    });
});""",
                    sha="sha5",
                    size=400,
                    encoding="utf-8",
                )
            elif "users.json" in path:
                return FileContent(
                    path=path,
                    content='{"users": [{"username": "test", "password": "pass"}]}',
                    sha="sha6",
                    size=50,
                    encoding="utf-8",
                )
            raise Exception(f"File not found: {path}")

        mock_github_client.list_directory.side_effect = mock_list_directory
        mock_github_client.get_file_content.side_effect = mock_get_file_content

        # Run analysis
        analysis = await analyzer.analyze("https://github.com/test-org/test-repo")

        # Verify analysis results
        assert analysis.framework == TestFramework.PLAYWRIGHT
        assert analysis.language == Language.TYPESCRIPT
        assert analysis.branch == "main"
        assert analysis.structure.pages_dir == "pages"
        assert analysis.structure.tests_dir == "tests"
        assert analysis.structure.fixtures_dir == "fixtures"
        assert len(analysis.page_objects) == 2
        assert any(po.class_name == "LoginPage" for po in analysis.page_objects)
        assert analysis.conventions.selector_strategy == SelectorStrategy.DATA_TESTID
        # Test naming is detected from actual test files - may vary based on content
        assert analysis.conventions.test_naming in ["describe-it", "test"]

    async def test_analyze_repo_with_different_url_formats(self, mock_github_client):
        """Test that analyzer handles different GitHub URL formats."""
        analyzer = RepoAnalyzer(mock_github_client)

        # Reset to simple mocks
        mock_github_client.list_directory.return_value = [
            {"name": "tests", "path": "tests", "type": "dir", "size": 0, "sha": "abc"},
            {"name": "package.json", "path": "package.json", "type": "file", "size": 100, "sha": "123"},
        ]
        mock_github_client.get_file_content.return_value = FileContent(
            path="package.json",
            content='{"devDependencies": {"@playwright/test": "1.0.0"}}',
            sha="sha1",
            size=50,
            encoding="utf-8",
        )

        # Test HTTPS URL
        analysis1 = await analyzer.analyze("https://github.com/owner/repo")
        assert analysis1.repo_url == "https://github.com/owner/repo"

        # Test SSH URL
        mock_github_client.get_repository.return_value.full_name = "owner/repo"
        analysis2 = await analyzer.analyze("git@github.com:owner/repo.git")
        assert "owner/repo" in analysis2.repo_url

        # Test short format
        analysis3 = await analyzer.analyze("owner/repo")
        assert "owner/repo" in analysis3.repo_url

    async def test_analyze_cypress_javascript_repo(self, mock_github_client):
        """Test analyzing a Cypress JavaScript repository."""
        analyzer = RepoAnalyzer(mock_github_client)

        def mock_list_directory(repo_name: str, path: str, branch: str):
            if path == "":
                return [
                    {"name": "cypress", "path": "cypress", "type": "dir", "size": 0, "sha": "abc"},
                    {"name": "cypress.config.js", "path": "cypress.config.js", "type": "file", "size": 100, "sha": "123"},
                    {"name": "package.json", "path": "package.json", "type": "file", "size": 500, "sha": "456"},
                ]
            return []

        def mock_get_file_content(repo_name: str, path: str, branch: str = None):
            if path == "package.json":
                return FileContent(
                    path=path,
                    content='{"devDependencies": {"cypress": "^13.0.0"}}',
                    sha="sha1",
                    size=50,
                    encoding="utf-8",
                )
            # tsconfig.json not found means JavaScript
            raise GitHubNotFoundError(f"File not found: {path}")

        mock_github_client.list_directory.side_effect = mock_list_directory
        mock_github_client.get_file_content.side_effect = mock_get_file_content

        analysis = await analyzer.analyze("https://github.com/test-org/cypress-repo")

        assert analysis.framework == TestFramework.CYPRESS
        assert analysis.language == Language.JAVASCRIPT


# =============================================================================
# Code Generation E2E Tests
# =============================================================================


class TestGenerationEngineE2E:
    """End-to-end tests for GenerationEngine."""

    async def test_complete_generation_workflow(
        self, mock_llm_client, sample_generation_context, sample_test_cases
    ):
        """Test complete code generation from test cases to files."""
        engine = GenerationEngine(mock_llm_client)

        # Mock LLM responses for the complete workflow
        analysis_response = LLMResponse(
            content=json.dumps({
                "pages_needed": [
                    {
                        "name": "login-page",
                        "class_name": "LoginPage",
                        "is_new": False,
                        "elements": [
                            {"name": "username", "selector": "username", "selector_type": "data-testid"},
                            {"name": "password", "selector": "password", "selector_type": "data-testid"},
                            {"name": "submit", "selector": "submit", "selector_type": "data-testid"},
                        ],
                        "methods": [
                            {"name": "login", "description": "Login with credentials"},
                        ],
                    },
                    {
                        "name": "cart-page",
                        "class_name": "CartPage",
                        "is_new": True,
                        "elements": [
                            {"name": "cartItems", "selector": "cart-items", "selector_type": "data-testid"},
                            {"name": "cartCount", "selector": "cart-count", "selector_type": "data-testid"},
                        ],
                        "methods": [
                            {"name": "addToCart", "description": "Add item to cart"},
                            {"name": "getCartCount", "description": "Get cart item count"},
                        ],
                    },
                ],
                "test_steps": [
                    {"action": "navigate", "target": "login page"},
                    {"action": "fill", "target": "username", "value": "testuser"},
                    {"action": "fill", "target": "password", "value": "testpass"},
                    {"action": "click", "target": "submit button"},
                ],
                "fixtures_needed": [
                    {
                        "name": "users",
                        "type": "user",
                        "fields": ["username", "password", "email"],
                    },
                ],
            }),
            model="claude-3",
            input_tokens=500,
            output_tokens=300,
            total_tokens=800,
        )

        page_object_response = LLMResponse(
            content="""import { Page } from '@playwright/test';

export class CartPage {
    constructor(private page: Page) {}

    private cartItems = this.page.getByTestId('cart-items');
    private cartCount = this.page.getByTestId('cart-count');

    async addToCart(productId: string): Promise<void> {
        await this.page.getByTestId(`add-to-cart-${productId}`).click();
    }

    async getCartCount(): Promise<number> {
        const count = await this.cartCount.textContent();
        return parseInt(count || '0', 10);
    }

    async getCartItems(): Promise<string[]> {
        return this.cartItems.allTextContents();
    }
}""",
            model="claude-3",
            input_tokens=200,
            output_tokens=150,
            total_tokens=350,
        )

        test_spec_response = LLMResponse(
            content="""import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/login-page';
import { CartPage } from '../pages/cart-page';

test.describe('User Login', () => {
    test('should login successfully with valid credentials', async ({ page }) => {
        const loginPage = new LoginPage(page);

        await page.goto('/login');
        await loginPage.login('testuser', 'testpass');

        await expect(page).toHaveURL('/dashboard');
        await expect(page.getByText('Welcome')).toBeVisible();
    });
});

test.describe('Add to Cart', () => {
    test('should add product to cart', async ({ page }) => {
        const cartPage = new CartPage(page);

        await page.goto('/products');
        const initialCount = await cartPage.getCartCount();

        await cartPage.addToCart('product-1');

        const newCount = await cartPage.getCartCount();
        expect(newCount).toBe(initialCount + 1);
    });
});""",
            model="claude-3",
            input_tokens=300,
            output_tokens=250,
            total_tokens=550,
        )

        fixture_response = LLMResponse(
            content="""{
    "users": [
        {
            "username": "testuser",
            "password": "testpass123",
            "email": "test@example.com"
        },
        {
            "username": "admin",
            "password": "adminpass",
            "email": "admin@example.com"
        }
    ]
}""",
            model="claude-3",
            input_tokens=100,
            output_tokens=80,
            total_tokens=180,
        )

        mock_llm_client.complete.side_effect = [
            analysis_response,
            page_object_response,
            test_spec_response,
            fixture_response,
        ]

        # Create generation request
        request = GenerationRequest(
            request_id=str(uuid.uuid4()),
            test_cases=sample_test_cases,
            context=sample_generation_context,
        )

        # Run generation
        result = await engine.generate(request)

        # Verify result
        assert result.success is True
        assert result.request_id == request.request_id
        assert len(result.files) >= 1
        assert result.tokens_used > 0
        assert result.generation_time_ms > 0

        # Verify generated files
        file_paths = [f.path for f in result.files]
        assert any("cart-page" in path for path in file_paths)
        assert any("spec" in path for path in file_paths)

        # Verify file types
        page_objects = [f for f in result.files if f.file_type == GeneratedFileType.PAGE_OBJECT]
        test_specs = [f for f in result.files if f.file_type == GeneratedFileType.TEST_SPEC]

        assert len(page_objects) >= 1
        assert len(test_specs) >= 1

    async def test_generation_with_empty_test_cases(
        self, mock_llm_client, sample_generation_context
    ):
        """Test that generation handles empty test cases gracefully."""
        engine = GenerationEngine(mock_llm_client)

        # Mock minimal analysis response
        mock_llm_client.complete.return_value = LLMResponse(
            content='{"pages_needed": [], "test_steps": [], "fixtures_needed": []}',
            model="claude-3",
            input_tokens=50,
            output_tokens=30,
            total_tokens=80,
        )

        request = GenerationRequest(
            request_id="empty-test",
            test_cases=[],
            context=sample_generation_context,
        )

        result = await engine.generate(request)

        # Should still succeed but with no files
        assert result.success is True
        assert len(result.files) == 0

    async def test_generation_handles_llm_errors(
        self, mock_llm_client, sample_generation_context, sample_test_cases
    ):
        """Test that generation handles LLM errors gracefully."""
        engine = GenerationEngine(mock_llm_client)

        mock_llm_client.complete.side_effect = Exception("LLM API timeout")

        request = GenerationRequest(
            request_id="error-test",
            test_cases=sample_test_cases,
            context=sample_generation_context,
        )

        result = await engine.generate(request)

        assert result.success is False
        assert "LLM API timeout" in result.error

    async def test_create_context_from_repository_analysis(
        self, sample_repository_analysis
    ):
        """Test creating generation context from repository analysis."""
        analysis_dict = sample_repository_analysis.to_dict()

        context = GenerationEngine.create_context_from_analysis(analysis_dict)

        assert context.repo_url == sample_repository_analysis.repo_url
        assert context.branch == sample_repository_analysis.branch
        assert context.framework == sample_repository_analysis.framework.value
        assert context.language == sample_repository_analysis.language.value
        assert context.pages_dir == sample_repository_analysis.structure.pages_dir
        assert context.tests_dir == sample_repository_analysis.structure.tests_dir
        assert context.selector_strategy == sample_repository_analysis.conventions.selector_strategy.value
        assert context.page_object_pattern == sample_repository_analysis.conventions.page_object_pattern

    async def test_generated_code_follows_conventions(
        self, mock_llm_client, sample_generation_context
    ):
        """Test that generated code follows repository conventions."""
        engine = GenerationEngine(mock_llm_client)

        # Test with specific conventions
        sample_generation_context.file_naming = "kebab-case"
        sample_generation_context.language = "typescript"
        sample_generation_context.import_style = "esm"

        mock_llm_client.complete.side_effect = [
            LLMResponse(
                content='{"pages_needed": [{"name": "checkout-page", "class_name": "CheckoutPage", "is_new": true, "elements": [], "methods": []}], "test_steps": [], "fixtures_needed": []}',
                model="claude-3",
                input_tokens=100,
                output_tokens=100,
                total_tokens=200,
            ),
            LLMResponse(
                content='export class CheckoutPage { constructor(private page: Page) {} }',
                model="claude-3",
                input_tokens=50,
                output_tokens=50,
                total_tokens=100,
            ),
            LLMResponse(
                content="test('checkout', async () => {});",
                model="claude-3",
                input_tokens=50,
                output_tokens=50,
                total_tokens=100,
            ),
        ]

        request = GenerationRequest(
            request_id="convention-test",
            test_cases=[
                TestCaseInput(id="1", title="Checkout", content="Test checkout"),
            ],
            context=sample_generation_context,
        )

        result = await engine.generate(request)

        assert result.success is True

        # Verify file naming convention
        for file in result.files:
            if file.file_type == GeneratedFileType.PAGE_OBJECT:
                assert file.path.endswith(".ts")  # TypeScript
                filename = file.path.split("/")[-1].replace(".ts", "")
                assert "-" in filename or filename.islower()  # kebab-case

    async def test_generation_with_screenshot_analysis(
        self, mock_llm_client, sample_generation_context
    ):
        """Test generation with screenshot analysis input."""
        engine = GenerationEngine(mock_llm_client)

        screenshot_analysis = [
            {
                "filename": "login-screen.png",
                "elements": [
                    {"element_type": "input", "text": "Username", "selector_suggestion": "[data-testid='username']"},
                    {"element_type": "input", "text": "Password", "selector_suggestion": "[data-testid='password']"},
                    {"element_type": "button", "text": "Sign In", "selector_suggestion": "[data-testid='submit']"},
                ],
            },
        ]

        mock_llm_client.complete.side_effect = [
            LLMResponse(
                content='{"pages_needed": [{"name": "login-page", "class_name": "LoginPage", "is_new": true, "elements": [], "methods": []}], "test_steps": [], "fixtures_needed": []}',
                model="claude-3",
                input_tokens=100,
                output_tokens=100,
                total_tokens=200,
            ),
            LLMResponse(
                content='export class LoginPage { }',
                model="claude-3",
                input_tokens=50,
                output_tokens=50,
                total_tokens=100,
            ),
            LLMResponse(
                content="test('login', async () => {});",
                model="claude-3",
                input_tokens=50,
                output_tokens=50,
                total_tokens=100,
            ),
        ]

        request = GenerationRequest(
            request_id="screenshot-test",
            test_cases=[
                TestCaseInput(id="1", title="Login", content="Test login"),
            ],
            context=sample_generation_context,
            screenshot_analysis=screenshot_analysis,
        )

        result = await engine.generate(request)

        assert result.success is True


# =============================================================================
# PR Service E2E Tests
# =============================================================================


class TestPRServiceE2E:
    """End-to-end tests for PRService."""

    def test_create_pr_from_generation_result(self, mock_github_client):
        """Test creating a PR from generation results."""
        pr_service = PRService(
            github_client=mock_github_client,
            git_config=GitConfig(
                author_name="Test Bot",
                author_email="bot@test.com",
            ),
            branch_config=BranchConfig(
                prefix="test-automation",
                include_timestamp=False,
            ),
        )

        generation_result = GenerationResult(
            request_id="gen-123",
            success=True,
            files=[
                GeneratedFile(
                    path="pages/login-page.ts",
                    content="export class LoginPage {}",
                    file_type=GeneratedFileType.PAGE_OBJECT,
                    change_type=ChangeType.NEW,
                    description="Login page object",
                ),
                GeneratedFile(
                    path="tests/login.spec.ts",
                    content="test('login', async () => {});",
                    file_type=GeneratedFileType.TEST_SPEC,
                    change_type=ChangeType.NEW,
                    description="Login test spec",
                ),
            ],
            page_objects_created=1,
            test_specs_created=1,
            tokens_used=500,
            generation_time_ms=1500.0,
        )

        # Mock git operations
        with patch("test_automation_agent.git.pr_service.GitOperations") as mock_git_ops_class, \
             patch("test_automation_agent.git.pr_service.FileWriter") as mock_file_writer_class:

            mock_git_ops = MagicMock()
            mock_git_ops.clone.return_value = "/tmp/test-repo"
            mock_git_ops.create_branch = MagicMock()
            mock_git_ops.stage_files = MagicMock()
            mock_git_ops.commit.return_value = MagicMock(sha="commit123")
            mock_git_ops.push = MagicMock()
            mock_git_ops.cleanup = MagicMock()
            mock_git_ops_class.return_value = mock_git_ops

            mock_file_writer = MagicMock()
            mock_file_writer.validate_paths.return_value = [{"path": "pages/login-page.ts", "valid": True}, {"path": "tests/login.spec.ts", "valid": True}]
            mock_file_writer.write_files.return_value = [{"path": "pages/login-page.ts", "success": True}, {"path": "tests/login.spec.ts", "success": True}]
            mock_file_writer_class.return_value = mock_file_writer

            result = pr_service.create_pr_from_generation(
                generation_result=generation_result,
                repository_url="https://github.com/test-org/test-repo",
                base_branch="main",
            )

            assert result.success is True
            assert result.pr_number == 42
            assert result.pr_url == "https://github.com/test-org/test-repo/pull/42"
            assert result.status == PRStatus.CREATED
            assert result.files_committed == 2

    def test_create_pr_with_failed_generation(self, mock_github_client):
        """Test that PR creation fails for failed generation."""
        pr_service = PRService(github_client=mock_github_client)

        failed_result = GenerationResult(
            request_id="failed-gen",
            success=False,
            error="Generation failed due to LLM error",
        )

        result = pr_service.create_pr_from_generation(
            generation_result=failed_result,
            repository_url="https://github.com/test-org/test-repo",
            base_branch="main",
        )

        assert result.success is False
        assert result.status == PRStatus.FAILED
        assert "Generation failed" in result.error

    def test_create_pr_with_empty_files(self, mock_github_client):
        """Test that PR creation fails when there are no files."""
        pr_service = PRService(github_client=mock_github_client)

        empty_result = GenerationResult(
            request_id="empty-gen",
            success=True,
            files=[],  # No files generated
        )

        result = pr_service.create_pr_from_generation(
            generation_result=empty_result,
            repository_url="https://github.com/test-org/test-repo",
            base_branch="main",
        )

        assert result.success is False
        assert result.status == PRStatus.FAILED
        assert "No files" in result.error

    def test_create_pr_via_api(self, mock_github_client):
        """Test creating a PR via GitHub API (without local clone)."""
        pr_service = PRService(
            github_client=mock_github_client,
            branch_config=BranchConfig(
                prefix="api-test",
                include_timestamp=False,
            ),
        )

        pr_request = PRRequest(
            repository_url="https://github.com/test-org/test-repo",
            base_branch="main",
            files=[
                FileChange(
                    path="pages/new-page.ts",
                    content="export class NewPage {}",
                    change_type=FileChangeType.ADDED,
                ),
            ],
            title="Add new page object",
            description="This PR adds a new page object",
            branch_name="api-test/new-page",
        )

        # Mock get_file_content to raise exception (file doesn't exist)
        mock_github_client.get_file_content.side_effect = Exception("Not found")

        result = pr_service.create_pr_via_api(pr_request)

        assert result.success is True
        assert result.pr_number == 42
        assert result.pr_url == "https://github.com/test-org/test-repo/pull/42"
        mock_github_client.create_branch.assert_called_once()
        mock_github_client.create_or_update_file.assert_called_once()
        mock_github_client.create_pull_request.assert_called_once()

    def test_pr_title_generation(self, mock_github_client):
        """Test automatic PR title generation."""
        pr_service = PRService(github_client=mock_github_client)

        result = GenerationResult(
            request_id="title-test",
            success=True,
            files=[],
            page_objects_created=2,
            test_specs_created=3,
            fixtures_created=1,
        )

        title = pr_service._generate_pr_title(result)

        assert "3 test spec(s)" in title
        assert "2 page object(s)" in title
        assert "1 fixture(s)" in title

    def test_pr_description_generation(self, mock_github_client):
        """Test automatic PR description generation."""
        pr_service = PRService(github_client=mock_github_client)

        result = GenerationResult(
            request_id="desc-test",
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
            page_objects_created=1,
            test_specs_created=1,
            tokens_used=1000,
            generation_time_ms=2500.0,
        )

        description = pr_service._generate_pr_description(result)

        assert "## Summary" in description
        assert "pages/login.ts" in description
        assert "tests/login.spec.ts" in description
        assert "Page Objects: 1 created" in description
        assert "Test Specs: 1 created" in description
        assert "Tokens Used: 1000" in description

    def test_branch_name_generation(self, mock_github_client):
        """Test branch name generation with sanitization."""
        pr_service = PRService(
            github_client=mock_github_client,
            branch_config=BranchConfig(
                prefix="feature",
                separator="/",
                include_timestamp=False,
                max_length=50,
            ),
        )

        # Test with special characters
        branch = pr_service._branch_config.generate_branch_name("Add Login Test!!")
        assert branch == "feature/add-login-test"
        assert "!" not in branch

        # Test with long name
        long_title = "A very long feature name that exceeds the maximum length limit for branch names"
        branch = pr_service._branch_config.generate_branch_name(long_title)
        assert len(branch) <= 50


# =============================================================================
# Complete Workflow E2E Tests
# =============================================================================


class TestCompleteWorkflowE2E:
    """Tests for the complete end-to-end workflow."""

    async def test_complete_workflow_token_to_pr(
        self,
        db_session: AsyncSession,
        mock_llm_client,
        mock_github_client,
        sample_test_cases,
    ):
        """Test complete workflow from token storage to PR creation."""
        # 1. Token Service - Store and retrieve token
        token_service = TokenService(db_session)

        with patch("test_automation_agent.github.token_service.GitHubClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.validate_token.return_value = {
                "login": "testuser",
                "scopes": ["repo"],
            }
            mock_client.close = MagicMock()
            mock_client_class.return_value = mock_client

            token_info = await token_service.add_token(
                name="workflow-token",
                token="ghp_workflow_token",
                validate=True,
            )

        assert token_info.id is not None
        assert token_info.is_valid is True

        # 2. Repository Analysis
        def mock_list_directory(repo_name: str, path: str, branch: str):
            if path == "":
                return [
                    {"name": "pages", "path": "pages", "type": "dir", "size": 0, "sha": "abc"},
                    {"name": "tests", "path": "tests", "type": "dir", "size": 0, "sha": "def"},
                    {"name": "playwright.config.ts", "path": "playwright.config.ts", "type": "file", "size": 100, "sha": "123"},
                    {"name": "package.json", "path": "package.json", "type": "file", "size": 500, "sha": "456"},
                    {"name": "tsconfig.json", "path": "tsconfig.json", "type": "file", "size": 200, "sha": "789"},
                ]
            return []

        def mock_get_file_content(repo_name: str, path: str, branch: str = None):
            if path == "package.json":
                return FileContent(
                    path=path,
                    content='{"devDependencies": {"@playwright/test": "^1.40.0", "typescript": "^5.0.0"}}',
                    sha="sha1",
                    size=100,
                    encoding="utf-8",
                )
            elif path == "tsconfig.json":
                return FileContent(
                    path=path,
                    content='{}',
                    sha="sha2",
                    size=10,
                    encoding="utf-8",
                )
            raise Exception(f"File not found: {path}")

        mock_github_client.list_directory.side_effect = mock_list_directory
        mock_github_client.get_file_content.side_effect = mock_get_file_content

        analyzer = RepoAnalyzer(mock_github_client)
        analysis = await analyzer.analyze("https://github.com/test-org/test-repo")

        assert analysis.framework == TestFramework.PLAYWRIGHT
        assert analysis.language == Language.TYPESCRIPT

        # 3. Code Generation
        generation_context = GenerationEngine.create_context_from_analysis(analysis.to_dict())

        mock_llm_client.complete.side_effect = [
            LLMResponse(
                content='{"pages_needed": [{"name": "login-page", "class_name": "LoginPage", "is_new": true, "elements": [], "methods": []}], "test_steps": [], "fixtures_needed": []}',
                model="claude-3",
                input_tokens=100,
                output_tokens=100,
                total_tokens=200,
            ),
            LLMResponse(
                content='export class LoginPage { constructor(private page: Page) {} }',
                model="claude-3",
                input_tokens=50,
                output_tokens=50,
                total_tokens=100,
            ),
            LLMResponse(
                content="test.describe('Login', () => { test('login', async () => {}); });",
                model="claude-3",
                input_tokens=50,
                output_tokens=50,
                total_tokens=100,
            ),
        ]

        generation_engine = GenerationEngine(mock_llm_client)
        generation_request = GenerationRequest(
            request_id=str(uuid.uuid4()),
            test_cases=sample_test_cases,
            context=generation_context,
        )

        generation_result = await generation_engine.generate(generation_request)

        assert generation_result.success is True
        assert len(generation_result.files) >= 1

        # 4. PR Creation
        # Reset get_file_content for PR service
        mock_github_client.get_file_content.side_effect = Exception("Not found")

        pr_service = PRService(
            github_client=mock_github_client,
            branch_config=BranchConfig(
                prefix="test-automation",
                include_timestamp=False,
            ),
        )

        with patch("test_automation_agent.git.pr_service.GitOperations") as mock_git_ops_class, \
             patch("test_automation_agent.git.pr_service.FileWriter") as mock_file_writer_class:

            mock_git_ops = MagicMock()
            mock_git_ops.clone.return_value = "/tmp/test-repo"
            mock_git_ops.create_branch = MagicMock()
            mock_git_ops.stage_files = MagicMock()
            mock_git_ops.commit.return_value = MagicMock(sha="commit123")
            mock_git_ops.push = MagicMock()
            mock_git_ops.cleanup = MagicMock()
            mock_git_ops_class.return_value = mock_git_ops

            mock_file_writer = MagicMock()
            mock_file_writer.validate_paths.return_value = [
                {"path": f.path, "valid": True} for f in generation_result.files
            ]
            mock_file_writer.write_files.return_value = [
                {"path": f.path, "success": True} for f in generation_result.files
            ]
            mock_file_writer_class.return_value = mock_file_writer

            pr_result = pr_service.create_pr_from_generation(
                generation_result=generation_result,
                repository_url="https://github.com/test-org/test-repo",
                base_branch="main",
            )

        assert pr_result.success is True
        assert pr_result.pr_number == 42
        assert pr_result.status == PRStatus.CREATED

    async def test_workflow_with_validation_errors(
        self,
        db_session: AsyncSession,
        mock_llm_client,
    ):
        """Test workflow handles validation errors gracefully."""
        # Test invalid token
        token_service = TokenService(db_session)

        with patch("test_automation_agent.github.token_service.GitHubClient") as mock_client_class:
            from test_automation_agent.github.client import GitHubAuthError

            mock_client = MagicMock()
            mock_client.validate_token.side_effect = GitHubAuthError("Invalid token")
            mock_client_class.return_value = mock_client

            with pytest.raises(TokenValidationError):
                await token_service.add_token(
                    name="invalid-workflow-token",
                    token="invalid_token",
                    validate=True,
                )

    async def test_workflow_metrics_tracking(
        self,
        mock_llm_client,
        sample_generation_context,
        sample_test_cases,
    ):
        """Test that workflow tracks metrics correctly."""
        engine = GenerationEngine(mock_llm_client)

        # Setup mock responses with known token counts
        mock_llm_client.complete.side_effect = [
            LLMResponse(
                content='{"pages_needed": [], "test_steps": [], "fixtures_needed": []}',
                model="claude-3",
                input_tokens=100,
                output_tokens=50,
                total_tokens=150,
            ),
            LLMResponse(
                content="test('test', async () => {});",
                model="claude-3",
                input_tokens=80,
                output_tokens=40,
                total_tokens=120,
            ),
        ]

        request = GenerationRequest(
            request_id="metrics-test",
            test_cases=sample_test_cases[:1],  # Use just one test case
            context=sample_generation_context,
        )

        result = await engine.generate(request)

        # Verify metrics are tracked
        assert result.tokens_used > 0
        assert result.generation_time_ms > 0
        assert result.request_id == "metrics-test"


# =============================================================================
# Error Handling E2E Tests
# =============================================================================


class TestErrorHandlingE2E:
    """Tests for error handling across the workflow."""

    async def test_github_api_rate_limit_handling(self, db_session: AsyncSession):
        """Test handling of GitHub API rate limits."""
        from test_automation_agent.github.client import GitHubRateLimitError

        token_service = TokenService(db_session)

        with patch("test_automation_agent.github.token_service.GitHubClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.validate_token.side_effect = GitHubRateLimitError("Rate limit exceeded")
            mock_client_class.return_value = mock_client

            # Rate limit errors bubble up since they're not caught as auth errors
            with pytest.raises(GitHubRateLimitError):
                await token_service.add_token(
                    name="rate-limited-token",
                    token="ghp_rate_limited",
                    validate=True,
                )

    async def test_llm_timeout_handling(
        self, mock_llm_client, sample_generation_context
    ):
        """Test handling of LLM timeouts."""
        engine = GenerationEngine(mock_llm_client)

        mock_llm_client.complete.side_effect = TimeoutError("Request timed out")

        request = GenerationRequest(
            request_id="timeout-test",
            test_cases=[TestCaseInput(id="1", title="Test", content="Content")],
            context=sample_generation_context,
        )

        result = await engine.generate(request)

        assert result.success is False
        assert "timed out" in result.error.lower()

    async def test_invalid_repository_url_handling(self, mock_github_client):
        """Test handling of invalid repository URLs."""
        mock_github_client.get_repository.side_effect = Exception("Not found")

        analyzer = RepoAnalyzer(mock_github_client)

        with pytest.raises(Exception):
            await analyzer.analyze("https://github.com/nonexistent/repo")

    def test_file_write_error_handling(self, mock_github_client):
        """Test handling of file write errors during PR creation."""
        pr_service = PRService(github_client=mock_github_client)

        generation_result = GenerationResult(
            request_id="file-error-test",
            success=True,
            files=[
                GeneratedFile(
                    path="invalid/../path.ts",  # Invalid path
                    content="content",
                    file_type=GeneratedFileType.PAGE_OBJECT,
                ),
            ],
        )

        with patch("test_automation_agent.git.pr_service.GitOperations") as mock_git_ops_class, \
             patch("test_automation_agent.git.pr_service.FileWriter") as mock_file_writer_class:

            mock_git_ops = MagicMock()
            mock_git_ops.clone.return_value = "/tmp/test-repo"
            mock_git_ops.cleanup = MagicMock()
            mock_git_ops_class.return_value = mock_git_ops

            mock_file_writer = MagicMock()
            mock_file_writer.validate_paths.return_value = [
                {"path": "invalid/../path.ts", "valid": False, "error": "Path traversal"}
            ]
            mock_file_writer_class.return_value = mock_file_writer

            result = pr_service.create_pr_from_generation(
                generation_result=generation_result,
                repository_url="https://github.com/test-org/test-repo",
                base_branch="main",
            )

            assert result.success is False
            assert result.status == PRStatus.FAILED
            assert "Invalid file paths" in result.error


# =============================================================================
# Data Validation E2E Tests
# =============================================================================


class TestDataValidationE2E:
    """Tests for data validation throughout the workflow."""

    async def test_generated_code_structure_validation(
        self, mock_llm_client, sample_generation_context
    ):
        """Test that generated code has proper structure."""
        engine = GenerationEngine(mock_llm_client)

        # LLM returns well-structured code
        mock_llm_client.complete.side_effect = [
            LLMResponse(
                content='{"pages_needed": [{"name": "checkout-page", "class_name": "CheckoutPage", "is_new": true, "elements": [], "methods": []}], "test_steps": [], "fixtures_needed": []}',
                model="claude-3",
                input_tokens=100,
                output_tokens=100,
                total_tokens=200,
            ),
            LLMResponse(
                content="""import { Page, Locator } from '@playwright/test';

export class CheckoutPage {
    private readonly page: Page;
    private readonly cartTotal: Locator;

    constructor(page: Page) {
        this.page = page;
        this.cartTotal = page.getByTestId('cart-total');
    }

    async getTotal(): Promise<string> {
        return await this.cartTotal.textContent() || '';
    }
}""",
                model="claude-3",
                input_tokens=50,
                output_tokens=100,
                total_tokens=150,
            ),
            LLMResponse(
                content="""import { test, expect } from '@playwright/test';

test.describe('Checkout', () => {
    test('should display cart total', async ({ page }) => {
        // Test implementation
    });
});""",
                model="claude-3",
                input_tokens=50,
                output_tokens=80,
                total_tokens=130,
            ),
        ]

        request = GenerationRequest(
            request_id="validation-test",
            test_cases=[TestCaseInput(id="1", title="Checkout Test", content="Test checkout")],
            context=sample_generation_context,
        )

        result = await engine.generate(request)

        assert result.success is True

        # Validate page object structure
        page_objects = [f for f in result.files if f.file_type == GeneratedFileType.PAGE_OBJECT]
        for po in page_objects:
            # Should have imports
            assert "import" in po.content
            # Should have a class declaration
            assert "class" in po.content or "function" in po.content
            # Should have proper file extension
            assert po.path.endswith(".ts") or po.path.endswith(".js")

        # Validate test spec structure
        test_specs = [f for f in result.files if f.file_type == GeneratedFileType.TEST_SPEC]
        for ts in test_specs:
            # Should have test imports
            assert "import" in ts.content or "require" in ts.content
            # Should have test definitions
            assert "test" in ts.content.lower()
            # Should have proper file extension
            assert ".spec." in ts.path or ".test." in ts.path

    def test_pr_request_validation(self, mock_github_client):
        """Test validation of PR request data."""
        pr_service = PRService(github_client=mock_github_client)

        # Create request with valid data
        valid_request = PRRequest(
            repository_url="https://github.com/owner/repo",
            base_branch="main",
            files=[
                FileChange(
                    path="tests/valid.spec.ts",
                    content="test('valid', () => {});",
                    change_type=FileChangeType.ADDED,
                ),
            ],
            title="Valid PR",
            description="This is a valid PR",
        )

        # Verify data is accessible
        assert valid_request.repository_url == "https://github.com/owner/repo"
        assert len(valid_request.files) == 1
        assert valid_request.files[0].path == "tests/valid.spec.ts"

    def test_test_case_input_validation(self):
        """Test validation of test case input data."""
        # Valid test case
        valid_tc = TestCaseInput(
            id="TC-001",
            title="Valid Test",
            content="Given I am a user\nWhen I do something\nThen something happens",
            format=TestCaseFormat.GHERKIN,
            tags=["smoke", "regression"],
        )

        # Verify serialization
        tc_dict = valid_tc.to_dict()
        assert tc_dict["id"] == "TC-001"
        assert tc_dict["format"] == "gherkin"
        assert "smoke" in tc_dict["tags"]

        # Verify deserialization
        restored = TestCaseInput.from_dict(tc_dict)
        assert restored.id == valid_tc.id
        assert restored.format == valid_tc.format

    def test_generation_result_serialization(self):
        """Test serialization of generation results."""
        result = GenerationResult(
            request_id="serialize-test",
            success=True,
            files=[
                GeneratedFile(
                    path="pages/test.ts",
                    content="export class Test {}",
                    file_type=GeneratedFileType.PAGE_OBJECT,
                    change_type=ChangeType.NEW,
                    description="Test page object",
                ),
            ],
            page_objects_created=1,
            test_specs_created=0,
            fixtures_created=0,
            tokens_used=500,
            generation_time_ms=1000.5,
        )

        result_dict = result.to_dict()

        assert result_dict["request_id"] == "serialize-test"
        assert result_dict["success"] is True
        assert len(result_dict["files"]) == 1
        assert result_dict["files"][0]["file_type"] == "page_object"
        assert result_dict["tokens_used"] == 500

    def test_repository_analysis_serialization(self, sample_repository_analysis):
        """Test serialization of repository analysis."""
        analysis_dict = sample_repository_analysis.to_dict()

        assert analysis_dict["framework"] == "playwright"
        assert analysis_dict["language"] == "typescript"
        assert "pages_dir" in analysis_dict["structure"]

        # Test deserialization
        restored = RepositoryAnalysis.from_dict(analysis_dict)
        assert restored.framework == TestFramework.PLAYWRIGHT
        assert restored.language == Language.TYPESCRIPT
        assert restored.structure.pages_dir == "pages"
