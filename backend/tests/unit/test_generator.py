"""Tests for code generator."""

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from test_automation_agent.generator.engine import GenerationEngine
from test_automation_agent.generator.fixture_gen import FixtureGenerator
from test_automation_agent.generator.models import (
    ChangeType,
    FixtureSpec,
    GeneratedFile,
    GeneratedFileType,
    GenerationContext,
    GenerationRequest,
    GenerationResult,
    PageObjectSpec,
    TestCaseFormat,
    TestCaseInput,
    TestSpecSpec,
)
from test_automation_agent.generator.page_object_gen import PageObjectGenerator
from test_automation_agent.generator.test_spec_gen import TestSpecGenerator
from test_automation_agent.llm.base import LLMResponse


class TestGeneratorModels:
    """Tests for generator data models."""

    def test_test_case_input_to_dict(self):
        """Test TestCaseInput serialization."""
        tc = TestCaseInput(
            id="TC-001",
            title="Login Test",
            content="Given I am on login page\nWhen I enter credentials",
            format=TestCaseFormat.GHERKIN,
            tags=["smoke", "login"],
        )

        result = tc.to_dict()

        assert result["id"] == "TC-001"
        assert result["title"] == "Login Test"
        assert result["format"] == "gherkin"
        assert "smoke" in result["tags"]

    def test_test_case_input_from_dict(self):
        """Test TestCaseInput deserialization."""
        data = {
            "id": "TC-002",
            "title": "Checkout Test",
            "content": "Test steps here",
            "format": "traditional",
            "tags": ["checkout"],
        }

        tc = TestCaseInput.from_dict(data)

        assert tc.id == "TC-002"
        assert tc.format == TestCaseFormat.TRADITIONAL

    def test_generated_file_to_dict(self):
        """Test GeneratedFile serialization."""
        gf = GeneratedFile(
            path="pages/login-page.ts",
            content="export class LoginPage {}",
            file_type=GeneratedFileType.PAGE_OBJECT,
            change_type=ChangeType.NEW,
            description="Login page object",
        )

        result = gf.to_dict()

        assert result["path"] == "pages/login-page.ts"
        assert result["file_type"] == "page_object"
        assert result["change_type"] == "new"

    def test_generated_file_from_dict(self):
        """Test GeneratedFile deserialization."""
        data = {
            "path": "tests/login.spec.ts",
            "content": "test('login', async () => {});",
            "file_type": "test_spec",
            "change_type": "modified",
            "description": "Updated login test",
        }

        gf = GeneratedFile.from_dict(data)

        assert gf.path == "tests/login.spec.ts"
        assert gf.file_type == GeneratedFileType.TEST_SPEC
        assert gf.change_type == ChangeType.MODIFIED

    def test_generation_context_to_dict(self):
        """Test GenerationContext serialization."""
        ctx = GenerationContext(
            repo_url="https://github.com/test/repo",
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
        )

        result = ctx.to_dict()

        assert result["framework"] == "playwright"
        assert result["language"] == "typescript"
        assert result["selector_strategy"] == "data-testid"

    def test_generation_result_properties(self):
        """Test GenerationResult computed properties."""
        result = GenerationResult(
            request_id="req-1",
            success=True,
            files=[
                GeneratedFile(
                    path="pages/login.ts",
                    content="",
                    file_type=GeneratedFileType.PAGE_OBJECT,
                ),
                GeneratedFile(
                    path="tests/login.spec.ts",
                    content="",
                    file_type=GeneratedFileType.TEST_SPEC,
                ),
                GeneratedFile(
                    path="tests/checkout.spec.ts",
                    content="",
                    file_type=GeneratedFileType.TEST_SPEC,
                ),
            ],
        )

        assert result.total_files == 3

        files_by_type = result.files_by_type
        assert len(files_by_type[GeneratedFileType.PAGE_OBJECT]) == 1
        assert len(files_by_type[GeneratedFileType.TEST_SPEC]) == 2


class TestPageObjectGenerator:
    """Tests for PageObjectGenerator."""

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.complete = AsyncMock()
        client.close = AsyncMock()
        return client

    @pytest.fixture
    def generator(self, mock_llm_client):
        """Create generator with mock client."""
        return PageObjectGenerator(mock_llm_client)

    @pytest.fixture
    def sample_context(self):
        """Create sample generation context."""
        return GenerationContext(
            repo_url="https://github.com/test/repo",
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
        )

    def test_generate_file_path_kebab(self, generator, sample_context):
        """Test file path generation with kebab-case."""
        path = generator._generate_file_path("login-page", sample_context)
        assert path == "pages/login-page.ts"

    def test_generate_file_path_pascal(self, generator, sample_context):
        """Test file path generation with PascalCase."""
        sample_context.file_naming = "PascalCase"
        path = generator._generate_file_path("login-page", sample_context)
        assert path == "pages/LoginPage.ts"

    def test_generate_class_name(self, generator):
        """Test class name generation."""
        assert generator._generate_class_name("login-page") == "LoginPage"
        assert generator._generate_class_name("user_profile") == "UserProfile"
        assert generator._generate_class_name("checkout") == "Checkout"

    def test_clean_code_response(self, generator):
        """Test cleaning LLM response."""
        response = """```typescript
export class LoginPage {
    constructor() {}
}
```"""
        cleaned = generator._clean_code_response(response)
        assert cleaned.startswith("export class LoginPage")
        assert "```" not in cleaned

    def test_clean_code_response_no_markdown(self, generator):
        """Test cleaning response without markdown."""
        response = "export class LoginPage {}"
        cleaned = generator._clean_code_response(response)
        assert cleaned == "export class LoginPage {}"

    async def test_generate_new_page_object(self, generator, mock_llm_client, sample_context):
        """Test generating a new page object."""
        mock_llm_client.complete.return_value = LLMResponse(
            content="""import { Page } from '@playwright/test';

export class LoginPage {
    constructor(private page: Page) {}

    async login(username: string, password: string) {
        await this.page.getByTestId('username').fill(username);
        await this.page.getByTestId('password').fill(password);
        await this.page.getByTestId('submit').click();
    }
}""",
            model="claude-3",
            input_tokens=100,
            output_tokens=50,
            total_tokens=150,
        )

        spec = PageObjectSpec(
            name="login-page",
            file_path="pages/login-page.ts",
            class_name="LoginPage",
            elements=[{"name": "username", "selector": "username", "selector_type": "data-testid"}],
            methods=[{"name": "login", "description": "Login method"}],
        )

        file, tokens = await generator.generate(spec, sample_context)

        assert file.path == "pages/login-page.ts"
        assert file.file_type == GeneratedFileType.PAGE_OBJECT
        assert file.change_type == ChangeType.NEW
        assert "LoginPage" in file.content
        assert tokens == 150

    async def test_generate_extend_page_object(self, generator, mock_llm_client, sample_context):
        """Test extending an existing page object."""
        mock_llm_client.complete.return_value = LLMResponse(
            content="export class LoginPage { /* extended */ }",
            model="claude-3",
            input_tokens=100,
            output_tokens=50,
            total_tokens=150,
        )

        spec = PageObjectSpec(
            name="login-page",
            file_path="pages/login-page.ts",
            class_name="LoginPage",
            extend_existing=True,
            existing_content="export class LoginPage {}",
            methods=[{"name": "newMethod", "description": "New method to add"}],
        )

        file, tokens = await generator.generate(spec, sample_context)

        assert file.change_type == ChangeType.MODIFIED

    def test_get_default_sample_typescript_class(self, generator, sample_context):
        """Test default sample for TypeScript class pattern."""
        sample = generator._get_default_sample(sample_context)
        assert "export class ExamplePage" in sample
        assert "Page" in sample

    def test_get_default_sample_typescript_function(self, generator, sample_context):
        """Test default sample for TypeScript function pattern."""
        sample_context.page_object_pattern = "function"
        sample = generator._get_default_sample(sample_context)
        assert "export async function" in sample

    def test_get_default_sample_javascript(self, generator, sample_context):
        """Test default sample for JavaScript."""
        sample_context.language = "javascript"
        sample = generator._get_default_sample(sample_context)
        assert "class ExamplePage" in sample
        assert "module.exports" in sample

    def test_create_spec_from_analysis(self, generator, sample_context):
        """Test creating spec from analysis."""
        page_info = {
            "name": "checkout-page",
            "class_name": "CheckoutPage",
            "is_new": True,
            "elements": [{"name": "total", "selector": "total", "selector_type": "data-testid"}],
            "methods": [{"name": "getTotal", "description": "Get total"}],
        }

        spec = generator.create_spec_from_analysis(page_info, sample_context)

        assert spec.name == "checkout-page"
        assert spec.class_name == "CheckoutPage"
        assert spec.file_path == "pages/checkout-page.ts"
        assert not spec.extend_existing


class TestTestSpecGenerator:
    """Tests for TestSpecGenerator."""

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.complete = AsyncMock()
        client.close = AsyncMock()
        return client

    @pytest.fixture
    def generator(self, mock_llm_client):
        """Create generator with mock client."""
        return TestSpecGenerator(mock_llm_client)

    @pytest.fixture
    def sample_context(self):
        """Create sample generation context."""
        return GenerationContext(
            repo_url="https://github.com/test/repo",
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
        )

    def test_generate_file_path(self, generator, sample_context):
        """Test file path generation."""
        path = generator._generate_file_path("login", sample_context)
        assert path == "tests/login.spec.ts"

    def test_generate_test_name(self, generator):
        """Test test name generation from title."""
        assert generator._generate_test_name("Login Test") == "login-test"
        assert generator._generate_test_name("User can checkout!") == "user-can-checkout"
        assert generator._generate_test_name("Test #1: Basic Flow") == "test-1-basic-flow"

    async def test_generate_new_test_spec(self, generator, mock_llm_client, sample_context):
        """Test generating a new test spec."""
        mock_llm_client.complete.return_value = LLMResponse(
            content="""import { test, expect } from '@playwright/test';

test.describe('Login', () => {
    test('should login successfully', async ({ page }) => {
        // test implementation
    });
});""",
            model="claude-3",
            input_tokens=100,
            output_tokens=100,
            total_tokens=200,
        )

        spec = TestSpecSpec(
            name="login",
            file_path="tests/login.spec.ts",
            test_cases=[
                TestCaseInput(
                    id="TC-1",
                    title="Login Test",
                    content="Test successful login",
                )
            ],
            page_objects=["LoginPage"],
        )

        file, tokens = await generator.generate(spec, sample_context)

        assert file.path == "tests/login.spec.ts"
        assert file.file_type == GeneratedFileType.TEST_SPEC
        assert file.change_type == ChangeType.NEW
        assert tokens == 200

    def test_get_default_sample_describe_it(self, generator, sample_context):
        """Test default sample for describe-it pattern."""
        sample = generator._get_default_sample(sample_context)
        assert "test.describe" in sample
        assert "test(" in sample

    def test_get_default_sample_test_pattern(self, generator, sample_context):
        """Test default sample for test() pattern."""
        sample_context.test_naming = "test"
        sample = generator._get_default_sample(sample_context)
        assert "test(" in sample
        # Should not have describe block
        assert sample.count("test.describe") == 0

    def test_create_spec_from_test_cases(self, generator, sample_context):
        """Test creating spec from test cases."""
        test_cases = [
            TestCaseInput(id="1", title="Login Test", content="Steps"),
            TestCaseInput(id="2", title="Login Error", content="Error steps"),
        ]

        spec = generator.create_spec_from_test_cases(
            test_cases, sample_context, page_objects=["LoginPage"]
        )

        assert spec.name == "login-test"
        assert len(spec.test_cases) == 2
        assert "LoginPage" in spec.page_objects

    def test_create_spec_empty_raises(self, generator, sample_context):
        """Test that empty test cases raises error."""
        with pytest.raises(ValueError, match="At least one test case"):
            generator.create_spec_from_test_cases([], sample_context)


class TestFixtureGenerator:
    """Tests for FixtureGenerator."""

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.complete = AsyncMock()
        client.close = AsyncMock()
        return client

    @pytest.fixture
    def generator(self, mock_llm_client):
        """Create generator with mock client."""
        return FixtureGenerator(mock_llm_client)

    @pytest.fixture
    def sample_context(self):
        """Create sample generation context."""
        return GenerationContext(
            repo_url="https://github.com/test/repo",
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
        )

    def test_generate_file_path(self, generator, sample_context):
        """Test file path generation."""
        path = generator._generate_file_path("users", sample_context)
        assert path == "fixtures/users.json"

    async def test_generate_fixture(self, generator, mock_llm_client, sample_context):
        """Test generating a fixture."""
        mock_llm_client.complete.return_value = LLMResponse(
            content="""{
    "users": [
        {"username": "testuser", "password": "test123"}
    ]
}""",
            model="claude-3",
            input_tokens=50,
            output_tokens=30,
            total_tokens=80,
        )

        spec = FixtureSpec(
            name="users",
            file_path="fixtures/users.json",
            data_requirements=[{"name": "users", "fields": ["username", "password"]}],
        )

        file, tokens = await generator.generate(spec, sample_context)

        assert file.path == "fixtures/users.json"
        assert file.file_type == GeneratedFileType.FIXTURE
        assert tokens == 80

    def test_get_default_sample(self, generator):
        """Test default fixture sample."""
        sample = generator._get_default_sample()
        assert "users" in sample
        assert "products" in sample

    def test_create_spec_from_requirements(self, generator, sample_context):
        """Test creating spec from requirements."""
        fixture_info = {
            "name": "products",
            "type": "product",
            "fields": ["name", "price", "quantity"],
        }

        spec = generator.create_spec_from_requirements(fixture_info, sample_context)

        assert spec.name == "products"
        assert spec.file_path == "fixtures/products.json"


class TestGenerationEngine:
    """Tests for GenerationEngine."""

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.complete = AsyncMock()
        client.close = AsyncMock()
        return client

    @pytest.fixture
    def engine(self, mock_llm_client):
        """Create engine with mock client."""
        return GenerationEngine(mock_llm_client)

    @pytest.fixture
    def sample_context(self):
        """Create sample generation context."""
        return GenerationContext(
            repo_url="https://github.com/test/repo",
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
        )

    def test_create_context_from_analysis(self):
        """Test creating context from repository analysis."""
        analysis = {
            "repo_url": "https://github.com/test/repo",
            "branch": "main",
            "framework": "playwright",
            "language": "typescript",
            "structure": {
                "pages_dir": "src/pages",
                "tests_dir": "e2e",
                "fixtures_dir": "data",
            },
            "conventions": {
                "selector_strategy": "role",
                "page_object_pattern": "function",
                "import_style": "commonjs",
                "file_naming": "PascalCase",
                "test_naming": "test",
            },
            "samples": {
                "page_object": "function sample() {}",
                "test_spec": "test('sample', () => {});",
            },
            "page_objects": [
                {"name": "login", "class_name": "LoginPage"}
            ],
        }

        context = GenerationEngine.create_context_from_analysis(analysis)

        assert context.repo_url == "https://github.com/test/repo"
        assert context.pages_dir == "src/pages"
        assert context.tests_dir == "e2e"
        assert context.selector_strategy == "role"
        assert context.page_object_pattern == "function"
        assert context.sample_page_object == "function sample() {}"

    async def test_analyze_test_cases(self, engine, mock_llm_client, sample_context):
        """Test test case analysis."""
        mock_llm_client.complete.return_value = LLMResponse(
            content="""{
    "pages_needed": [
        {
            "name": "login-page",
            "class_name": "LoginPage",
            "is_new": true,
            "elements": [],
            "methods": []
        }
    ],
    "test_steps": [],
    "fixtures_needed": []
}""",
            model="claude-3",
            input_tokens=100,
            output_tokens=50,
            total_tokens=150,
        )

        test_cases = [
            TestCaseInput(id="1", title="Login Test", content="Test login flow")
        ]

        analysis, tokens = await engine._analyze_test_cases(test_cases, sample_context)

        assert "pages_needed" in analysis
        assert len(analysis["pages_needed"]) == 1
        assert analysis["pages_needed"][0]["name"] == "login-page"

    async def test_generate_full_flow(self, engine, mock_llm_client, sample_context):
        """Test full generation flow."""
        # Mock for analysis
        analysis_response = LLMResponse(
            content=json.dumps({
                "pages_needed": [
                    {
                        "name": "login-page",
                        "class_name": "LoginPage",
                        "is_new": True,
                        "elements": [],
                        "methods": [],
                    }
                ],
                "test_steps": [],
                "fixtures_needed": [],
            }),
            model="claude-3",
            input_tokens=100,
            output_tokens=100,
            total_tokens=200,
        )

        # Mock for page object generation
        page_object_response = LLMResponse(
            content="export class LoginPage {}",
            model="claude-3",
            input_tokens=50,
            output_tokens=50,
            total_tokens=100,
        )

        # Mock for test spec generation
        test_spec_response = LLMResponse(
            content="test('login', async () => {});",
            model="claude-3",
            input_tokens=50,
            output_tokens=50,
            total_tokens=100,
        )

        mock_llm_client.complete.side_effect = [
            analysis_response,
            page_object_response,
            test_spec_response,
        ]

        request = GenerationRequest(
            request_id="test-req-1",
            test_cases=[
                TestCaseInput(id="1", title="Login Test", content="Test login")
            ],
            context=sample_context,
        )

        result = await engine.generate(request)

        assert result.success
        assert result.request_id == "test-req-1"
        assert len(result.files) >= 1
        assert result.tokens_used > 0
        assert result.generation_time_ms > 0

    async def test_generate_handles_error(self, engine, mock_llm_client, sample_context):
        """Test generation error handling."""
        mock_llm_client.complete.side_effect = Exception("API Error")

        request = GenerationRequest(
            request_id="test-req-error",
            test_cases=[
                TestCaseInput(id="1", title="Test", content="Content")
            ],
            context=sample_context,
        )

        result = await engine.generate(request)

        assert not result.success
        assert "API Error" in result.error
