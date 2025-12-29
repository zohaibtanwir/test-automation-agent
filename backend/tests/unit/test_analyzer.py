"""Tests for repository analyzer."""

import json
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from test_automation_agent.analyzer.models import (
    CodeSamples,
    Conventions,
    DirectoryStructure,
    Language,
    PackageManager,
    PageObjectInfo,
    RepositoryAnalysis,
    SelectorStrategy,
    TestFramework,
)
from test_automation_agent.analyzer.repo_analyzer import RepoAnalyzer


class TestRepositoryAnalysisModels:
    """Tests for analysis data models."""

    def test_repository_analysis_to_dict(self):
        """Test converting RepositoryAnalysis to dict."""
        analysis = RepositoryAnalysis(
            repo_url="https://github.com/test/repo",
            branch="main",
            commit_sha="abc123",
            analyzed_at=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
            framework=TestFramework.PLAYWRIGHT,
            language=Language.TYPESCRIPT,
            package_manager=PackageManager.NPM,
            structure=DirectoryStructure(
                root_dir="",
                pages_dir="pages",
                tests_dir="tests",
                fixtures_dir="fixtures",
                utils_dir="utils",
            ),
            page_objects=[
                PageObjectInfo(
                    name="login-page",
                    path="pages/login-page.ts",
                    class_name="LoginPage",
                    selectors=["[data-testid='username']"],
                    methods=["login", "logout"],
                )
            ],
            conventions=Conventions(
                selector_strategy=SelectorStrategy.DATA_TESTID,
                page_object_pattern="class",
                import_style="esm",
                file_naming="kebab-case",
                test_naming="describe-it",
            ),
            samples=CodeSamples(
                page_object="class LoginPage {}",
                test_spec="describe('Login', () => {})",
                fixture='{"user": "test"}',
            ),
        )

        result = analysis.to_dict()

        assert result["repo_url"] == "https://github.com/test/repo"
        assert result["branch"] == "main"
        assert result["framework"] == "playwright"
        assert result["language"] == "typescript"
        assert len(result["page_objects"]) == 1
        assert result["page_objects"][0]["class_name"] == "LoginPage"

    def test_repository_analysis_from_dict(self):
        """Test creating RepositoryAnalysis from dict."""
        data = {
            "repo_url": "https://github.com/test/repo",
            "branch": "main",
            "commit_sha": "abc123",
            "analyzed_at": "2024-01-01T12:00:00+00:00",
            "framework": "playwright",
            "language": "typescript",
            "package_manager": "npm",
            "structure": {
                "root_dir": "",
                "pages_dir": "pages",
                "tests_dir": "tests",
                "fixtures_dir": "fixtures",
                "utils_dir": "utils",
                "config_files": [],
            },
            "page_objects": [
                {
                    "name": "login-page",
                    "path": "pages/login-page.ts",
                    "class_name": "LoginPage",
                    "selectors": ["[data-testid='username']"],
                    "methods": ["login"],
                }
            ],
            "conventions": {
                "selector_strategy": "data-testid",
                "page_object_pattern": "class",
                "import_style": "esm",
                "file_naming": "kebab-case",
                "test_naming": "describe-it",
            },
            "samples": {
                "page_object": "class LoginPage {}",
                "test_spec": "",
                "fixture": "",
            },
        }

        analysis = RepositoryAnalysis.from_dict(data)

        assert analysis.repo_url == "https://github.com/test/repo"
        assert analysis.framework == TestFramework.PLAYWRIGHT
        assert analysis.language == Language.TYPESCRIPT
        assert len(analysis.page_objects) == 1

    def test_selector_strategy_enum(self):
        """Test SelectorStrategy enum values."""
        assert SelectorStrategy.DATA_TESTID.value == "data-testid"
        assert SelectorStrategy.ROLE.value == "role"
        assert SelectorStrategy.CSS.value == "css"
        assert SelectorStrategy.MIXED.value == "mixed"

    def test_page_object_info_defaults(self):
        """Test PageObjectInfo default values."""
        po = PageObjectInfo(
            name="test",
            path="pages/test.ts",
            class_name="TestPage",
        )

        assert po.selectors == []
        assert po.methods == []
        assert po.imports == []


class TestRepoAnalyzer:
    """Tests for RepoAnalyzer."""

    @pytest.fixture
    def mock_client(self):
        """Create a mock GitHub client."""
        client = MagicMock()
        return client

    @pytest.fixture
    def analyzer(self, mock_client):
        """Create analyzer with mock client."""
        return RepoAnalyzer(mock_client)

    def test_extract_repo_name_https(self, analyzer):
        """Test extracting repo name from HTTPS URL."""
        result = analyzer._extract_repo_name("https://github.com/owner/repo")
        assert result == "owner/repo"

    def test_extract_repo_name_ssh(self, analyzer):
        """Test extracting repo name from SSH URL."""
        result = analyzer._extract_repo_name("git@github.com:owner/repo.git")
        assert result == "owner/repo"

    def test_extract_selectors_testid(self, analyzer):
        """Test extracting data-testid selectors."""
        content = '''
        page.locator('[data-testid="submit-button"]')
        page.getByTestId('username-input')
        '''
        selectors = analyzer._extract_selectors(content)

        assert any("submit-button" in s for s in selectors)
        assert any("username-input" in s for s in selectors)

    def test_extract_selectors_role(self, analyzer):
        """Test extracting role selectors."""
        content = '''
        page.getByRole('button', { name: 'Submit' })
        page.getByRole('textbox')
        '''
        selectors = analyzer._extract_selectors(content)

        assert any("button" in s for s in selectors)
        assert any("textbox" in s for s in selectors)

    def test_extract_methods(self, analyzer):
        """Test extracting class methods."""
        content = '''
        class LoginPage {
            constructor(page) { }

            async login(username, password) { }

            async logout() { }

            getTitle() { }
        }
        '''
        methods = analyzer._extract_methods(content, "LoginPage")

        assert "login" in methods
        assert "logout" in methods
        assert "getTitle" in methods
        assert "constructor" not in methods

    def test_extract_function_names(self, analyzer):
        """Test extracting function names."""
        content = '''
        export function login(page) { }
        export async function logout(page) { }
        const validateForm = async () => { }
        '''
        functions = analyzer._extract_function_names(content)

        assert "login" in functions
        assert "logout" in functions
        assert "validateForm" in functions

    def test_extract_imports_esm(self, analyzer):
        """Test extracting ESM imports."""
        content = '''
        import { Page } from '@playwright/test';
        import { LoginPage } from '../pages/login-page';
        '''
        imports = analyzer._extract_imports(content)

        assert "@playwright/test" in imports
        assert "../pages/login-page" in imports

    def test_extract_imports_commonjs(self, analyzer):
        """Test extracting CommonJS requires."""
        content = '''
        const { Page } = require('@playwright/test');
        const LoginPage = require('../pages/login-page');
        '''
        imports = analyzer._extract_imports(content)

        assert "@playwright/test" in imports
        assert "../pages/login-page" in imports

    def test_detect_selector_strategy_testid(self, analyzer):
        """Test detecting data-testid strategy."""
        selectors = [
            "[data-testid='btn1']",
            "[data-testid='btn2']",
            "getByTestId('input')",
        ]
        result = analyzer._detect_selector_strategy(selectors)
        assert result == SelectorStrategy.DATA_TESTID

    def test_detect_selector_strategy_role(self, analyzer):
        """Test detecting role strategy."""
        selectors = [
            "getByRole('button')",
            "getByRole('textbox')",
            "getByRole('heading')",
        ]
        result = analyzer._detect_selector_strategy(selectors)
        assert result == SelectorStrategy.ROLE

    def test_detect_selector_strategy_mixed(self, analyzer):
        """Test detecting mixed strategy."""
        selectors = [
            "[data-testid='btn']",
            "getByRole('button')",
            "locator('.submit')",
        ]
        result = analyzer._detect_selector_strategy(selectors)
        assert result == SelectorStrategy.MIXED

    def test_detect_naming_convention_kebab(self, analyzer):
        """Test detecting kebab-case naming."""
        filenames = ["login-page.ts", "home-page.ts", "user-profile.ts"]
        result = analyzer._detect_naming_convention(filenames)
        assert result == "kebab-case"

    def test_detect_naming_convention_pascal(self, analyzer):
        """Test detecting PascalCase naming."""
        filenames = ["LoginPage.ts", "HomePage.ts", "UserProfile.ts"]
        result = analyzer._detect_naming_convention(filenames)
        assert result == "PascalCase"

    def test_detect_test_naming_describe(self, analyzer):
        """Test detecting describe-it pattern."""
        content = '''
        describe('Login', () => {
            it('should login successfully', async () => { });
            it('should show error', async () => { });
        });
        '''
        result = analyzer._detect_test_naming(content)
        assert result == "describe-it"

    def test_detect_test_naming_test(self, analyzer):
        """Test detecting test() pattern."""
        content = '''
        test('should login successfully', async () => { });
        test('should show error', async () => { });
        '''
        result = analyzer._detect_test_naming(content)
        assert result == "test"

    def test_parse_page_object_class(self, analyzer):
        """Test parsing class-based page object."""
        content = '''
        import { Page } from '@playwright/test';

        export class LoginPage {
            constructor(private page: Page) {}

            async login(username: string, password: string) {
                await this.page.getByTestId('username').fill(username);
            }

            async logout() { }
        }
        '''
        result = analyzer._parse_page_object("login-page.ts", "pages/login-page.ts", content)

        assert result is not None
        assert result.class_name == "LoginPage"
        assert "login" in result.methods
        assert "logout" in result.methods
        assert any("username" in s for s in result.selectors)

    def test_parse_page_object_function(self, analyzer):
        """Test parsing function-based page object."""
        content = '''
        import { Page } from '@playwright/test';

        export async function login(page: Page, username: string) {
            await page.getByTestId('username').fill(username);
        }
        '''
        result = analyzer._parse_page_object("login.ts", "pages/login.ts", content)

        assert result is not None
        assert result.class_name == "login"

    @pytest.mark.asyncio
    async def test_analyze_structure(self, analyzer, mock_client):
        """Test analyzing repository structure."""
        mock_client.list_directory.return_value = [
            {"name": "pages", "type": "dir", "path": "pages"},
            {"name": "tests", "type": "dir", "path": "tests"},
            {"name": "fixtures", "type": "dir", "path": "fixtures"},
            {"name": "playwright.config.ts", "type": "file", "path": "playwright.config.ts"},
            {"name": "package.json", "type": "file", "path": "package.json"},
        ]

        result = await analyzer._analyze_structure("owner/repo", "main")

        assert result.pages_dir == "pages"
        assert result.tests_dir == "tests"
        assert result.fixtures_dir == "fixtures"
        assert "playwright.config.ts" in result.config_files

    @pytest.mark.asyncio
    async def test_detect_framework_playwright(self, analyzer, mock_client):
        """Test detecting Playwright framework."""
        structure = DirectoryStructure(
            config_files=["playwright.config.ts", "package.json"]
        )

        result = await analyzer._detect_framework("owner/repo", "main", structure)

        assert result == TestFramework.PLAYWRIGHT

    @pytest.mark.asyncio
    async def test_detect_framework_from_package_json(self, analyzer, mock_client):
        """Test detecting framework from package.json."""
        structure = DirectoryStructure(config_files=["package.json"])

        mock_file = MagicMock()
        mock_file.content = json.dumps({
            "devDependencies": {
                "@playwright/test": "^1.40.0"
            }
        })
        mock_client.get_file_content.return_value = mock_file

        result = await analyzer._detect_framework("owner/repo", "main", structure)

        assert result == TestFramework.PLAYWRIGHT

    @pytest.mark.asyncio
    async def test_detect_language_typescript(self, analyzer, mock_client):
        """Test detecting TypeScript language."""
        mock_file = MagicMock()
        mock_client.get_file_content.return_value = mock_file

        result = await analyzer._detect_language("owner/repo", "main")

        assert result == Language.TYPESCRIPT

    @pytest.mark.asyncio
    async def test_detect_package_manager(self, analyzer, mock_client):
        """Test detecting package manager."""
        mock_client.list_directory.return_value = [
            {"name": "package.json", "type": "file", "path": "package.json"},
            {"name": "pnpm-lock.yaml", "type": "file", "path": "pnpm-lock.yaml"},
        ]

        result = await analyzer._detect_package_manager("owner/repo", "main")

        assert result == PackageManager.PNPM
