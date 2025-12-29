"""Repository analyzer service."""

import json
import re
from datetime import datetime, timezone
from typing import Any

import structlog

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
from test_automation_agent.github import GitHubClient, GitHubNotFoundError

logger = structlog.get_logger(__name__)


class RepoAnalyzerError(Exception):
    """Base exception for repository analyzer errors."""

    pass


class RepoAnalyzer:
    """Analyzes repository structure and coding conventions."""

    # Common directory patterns for test projects
    PAGE_DIR_PATTERNS = ["pages", "page-objects", "page_objects", "pageobjects", "pom"]
    TEST_DIR_PATTERNS = ["tests", "test", "specs", "spec", "e2e", "__tests__"]
    FIXTURE_DIR_PATTERNS = ["fixtures", "fixture", "data", "test-data"]
    UTILS_DIR_PATTERNS = ["utils", "helpers", "lib", "support", "common"]

    # Config file patterns
    PLAYWRIGHT_CONFIG_FILES = [
        "playwright.config.ts",
        "playwright.config.js",
        "playwright.config.mjs",
    ]
    CYPRESS_CONFIG_FILES = [
        "cypress.config.ts",
        "cypress.config.js",
        "cypress.json",
    ]

    def __init__(self, client: GitHubClient) -> None:
        """Initialize analyzer with GitHub client.

        Args:
            client: Authenticated GitHub client
        """
        self._client = client
        self._log = logger.bind(component="repo_analyzer")

    async def analyze(
        self,
        repo_url: str,
        branch: str | None = None,
    ) -> RepositoryAnalysis:
        """Analyze a repository's structure and conventions.

        Args:
            repo_url: GitHub repository URL or owner/repo
            branch: Branch to analyze (default: default branch)

        Returns:
            Complete repository analysis
        """
        # Extract repo name
        repo_name = self._extract_repo_name(repo_url)

        self._log.info("starting_analysis", repo=repo_name, branch=branch)

        # Get repository info
        repo_info = self._client.get_repository(repo_name)
        target_branch = branch or repo_info.default_branch

        # Get latest commit SHA
        branches = self._client.list_branches(repo_name)
        commit_sha = ""
        for b in branches:
            if b.name == target_branch:
                commit_sha = b.sha
                break

        # Analyze structure
        structure = await self._analyze_structure(repo_name, target_branch)

        # Detect framework and language
        framework = await self._detect_framework(repo_name, target_branch, structure)
        language = await self._detect_language(repo_name, target_branch)
        package_manager = await self._detect_package_manager(repo_name, target_branch)

        # Extract page objects
        page_objects = await self._extract_page_objects(
            repo_name, target_branch, structure, language
        )

        # Detect conventions
        conventions = await self._detect_conventions(
            repo_name, target_branch, structure, page_objects
        )

        # Get code samples
        samples = await self._get_code_samples(repo_name, target_branch, structure)

        analysis = RepositoryAnalysis(
            repo_url=repo_url,
            branch=target_branch,
            commit_sha=commit_sha,
            analyzed_at=datetime.now(timezone.utc),
            framework=framework,
            language=language,
            package_manager=package_manager,
            structure=structure,
            page_objects=page_objects,
            conventions=conventions,
            samples=samples,
        )

        self._log.info(
            "analysis_complete",
            repo=repo_name,
            framework=framework.value,
            page_objects_count=len(page_objects),
        )

        return analysis

    async def _analyze_structure(
        self,
        repo_name: str,
        branch: str,
    ) -> DirectoryStructure:
        """Analyze repository directory structure."""
        structure = DirectoryStructure(root_dir="")

        try:
            # List root directory
            root_contents = self._client.list_directory(repo_name, "", branch)
            root_dirs = [item["name"] for item in root_contents if item["type"] == "dir"]
            root_files = [item["name"] for item in root_contents if item["type"] == "file"]

            # Store config files
            structure.config_files = [
                f
                for f in root_files
                if f.endswith((".config.ts", ".config.js", ".json", ".yaml", ".yml"))
            ]

            # Find test-related directories
            for dir_name in root_dirs:
                lower_name = dir_name.lower()

                if any(p in lower_name for p in self.PAGE_DIR_PATTERNS):
                    structure.pages_dir = dir_name
                elif any(p in lower_name for p in self.TEST_DIR_PATTERNS):
                    structure.tests_dir = dir_name
                elif any(p in lower_name for p in self.FIXTURE_DIR_PATTERNS):
                    structure.fixtures_dir = dir_name
                elif any(p in lower_name for p in self.UTILS_DIR_PATTERNS):
                    structure.utils_dir = dir_name

            # Check for nested structures (e.g., src/pages, tests/pages)
            if structure.tests_dir and not structure.pages_dir:
                try:
                    test_contents = self._client.list_directory(
                        repo_name, structure.tests_dir, branch
                    )
                    for item in test_contents:
                        if item["type"] == "dir":
                            lower_name = item["name"].lower()
                            if any(p in lower_name for p in self.PAGE_DIR_PATTERNS):
                                structure.pages_dir = f"{structure.tests_dir}/{item['name']}"
                            elif any(p in lower_name for p in self.FIXTURE_DIR_PATTERNS):
                                structure.fixtures_dir = f"{structure.tests_dir}/{item['name']}"
                except GitHubNotFoundError:
                    pass

        except Exception as e:
            self._log.warning("structure_analysis_failed", error=str(e))

        return structure

    async def _detect_framework(
        self,
        repo_name: str,
        branch: str,
        structure: DirectoryStructure,
    ) -> TestFramework:
        """Detect the testing framework used."""
        config_files = structure.config_files

        # Check for Playwright
        for config in self.PLAYWRIGHT_CONFIG_FILES:
            if config in config_files:
                return TestFramework.PLAYWRIGHT

        # Check for Cypress
        for config in self.CYPRESS_CONFIG_FILES:
            if config in config_files:
                return TestFramework.CYPRESS

        # Check package.json for framework dependencies
        try:
            package_json = self._client.get_file_content(repo_name, "package.json", branch)
            pkg_data = json.loads(package_json.content)

            deps = {
                **pkg_data.get("dependencies", {}),
                **pkg_data.get("devDependencies", {}),
            }

            if "@playwright/test" in deps or "playwright" in deps:
                return TestFramework.PLAYWRIGHT
            if "cypress" in deps:
                return TestFramework.CYPRESS

        except (GitHubNotFoundError, json.JSONDecodeError):
            pass

        return TestFramework.UNKNOWN

    async def _detect_language(
        self,
        repo_name: str,
        branch: str,
    ) -> Language:
        """Detect the primary language (TypeScript or JavaScript)."""
        try:
            # Check for tsconfig.json
            self._client.get_file_content(repo_name, "tsconfig.json", branch)
            return Language.TYPESCRIPT
        except GitHubNotFoundError:
            pass

        try:
            # Check package.json for typescript
            package_json = self._client.get_file_content(repo_name, "package.json", branch)
            pkg_data = json.loads(package_json.content)

            deps = {
                **pkg_data.get("dependencies", {}),
                **pkg_data.get("devDependencies", {}),
            }

            if "typescript" in deps:
                return Language.TYPESCRIPT

        except (GitHubNotFoundError, json.JSONDecodeError):
            pass

        return Language.JAVASCRIPT

    async def _detect_package_manager(
        self,
        repo_name: str,
        branch: str,
    ) -> PackageManager:
        """Detect the package manager used."""
        try:
            # Check for lock files
            root_contents = self._client.list_directory(repo_name, "", branch)
            files = [item["name"] for item in root_contents if item["type"] == "file"]

            if "pnpm-lock.yaml" in files:
                return PackageManager.PNPM
            if "yarn.lock" in files:
                return PackageManager.YARN
            if "package-lock.json" in files:
                return PackageManager.NPM

        except Exception:
            pass

        return PackageManager.UNKNOWN

    async def _extract_page_objects(
        self,
        repo_name: str,
        branch: str,
        structure: DirectoryStructure,
        language: Language,
    ) -> list[PageObjectInfo]:
        """Extract page object information from the repository."""
        page_objects = []

        if not structure.pages_dir:
            return page_objects

        try:
            # List files in pages directory
            extension = ".ts" if language == Language.TYPESCRIPT else ".js"
            contents = self._client.list_directory(repo_name, structure.pages_dir, branch)

            for item in contents:
                if item["type"] == "file" and item["name"].endswith(extension):
                    try:
                        file_content = self._client.get_file_content(
                            repo_name,
                            f"{structure.pages_dir}/{item['name']}",
                            branch,
                        )

                        page_obj = self._parse_page_object(
                            item["name"],
                            f"{structure.pages_dir}/{item['name']}",
                            file_content.content,
                        )

                        if page_obj:
                            page_objects.append(page_obj)

                    except Exception as e:
                        self._log.debug("parse_page_object_failed", file=item["name"], error=str(e))

        except Exception as e:
            self._log.warning("extract_page_objects_failed", error=str(e))

        return page_objects

    def _parse_page_object(
        self,
        filename: str,
        filepath: str,
        content: str,
    ) -> PageObjectInfo | None:
        """Parse a single page object file."""
        # Extract class name
        class_match = re.search(r"class\s+(\w+)", content)
        if not class_match:
            # Try function pattern
            func_match = re.search(r"export\s+(?:async\s+)?function\s+(\w+)", content)
            if func_match:
                return PageObjectInfo(
                    name=filename.replace(".ts", "").replace(".js", ""),
                    path=filepath,
                    class_name=func_match.group(1),
                    selectors=self._extract_selectors(content),
                    methods=self._extract_function_names(content),
                    imports=self._extract_imports(content),
                )
            return None

        class_name = class_match.group(1)

        return PageObjectInfo(
            name=filename.replace(".ts", "").replace(".js", ""),
            path=filepath,
            class_name=class_name,
            selectors=self._extract_selectors(content),
            methods=self._extract_methods(content, class_name),
            imports=self._extract_imports(content),
        )

    def _extract_selectors(self, content: str) -> list[str]:
        """Extract selector strings from code."""
        selectors = []

        # data-testid selectors
        testid_matches = re.findall(r'\[data-testid=["\']([^"\']+)["\']\]', content)
        selectors.extend([f"[data-testid='{m}']" for m in testid_matches])

        # getByTestId
        getby_matches = re.findall(r'getByTestId\(["\']([^"\']+)["\']\)', content)
        selectors.extend([f"getByTestId('{m}')" for m in getby_matches])

        # getByRole
        role_matches = re.findall(r'getByRole\(["\']([^"\']+)["\']', content)
        selectors.extend([f"getByRole('{m}')" for m in role_matches])

        # locator with CSS
        locator_matches = re.findall(r'locator\(["\']([^"\']+)["\']\)', content)
        selectors.extend([f"locator('{m}')" for m in locator_matches[:5]])  # Limit to 5

        return list(set(selectors))[:10]  # Return unique, limited to 10

    def _extract_methods(self, content: str, class_name: str) -> list[str]:
        """Extract method names from a class."""
        methods = []

        # Match method definitions
        method_pattern = r"(?:async\s+)?(\w+)\s*\([^)]*\)\s*(?::\s*[^{]+)?\s*\{"
        matches = re.findall(method_pattern, content)

        for method in matches:
            if method not in ["constructor", "if", "for", "while", "switch", class_name]:
                methods.append(method)

        return list(set(methods))[:20]  # Return unique, limited to 20

    def _extract_function_names(self, content: str) -> list[str]:
        """Extract function names from code."""
        functions = []

        # Match function definitions
        pattern = r"(?:export\s+)?(?:async\s+)?function\s+(\w+)"
        matches = re.findall(pattern, content)
        functions.extend(matches)

        # Match arrow functions
        arrow_pattern = r"(?:export\s+)?(?:const|let)\s+(\w+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>"
        arrow_matches = re.findall(arrow_pattern, content)
        functions.extend(arrow_matches)

        return list(set(functions))[:20]

    def _extract_imports(self, content: str) -> list[str]:
        """Extract import statements."""
        imports = []

        # ES module imports
        esm_pattern = r"import\s+.*?from\s+['\"]([^'\"]+)['\"]"
        esm_matches = re.findall(esm_pattern, content)
        imports.extend(esm_matches)

        # CommonJS requires
        cjs_pattern = r"require\(['\"]([^'\"]+)['\"]\)"
        cjs_matches = re.findall(cjs_pattern, content)
        imports.extend(cjs_matches)

        return list(set(imports))[:15]

    async def _detect_conventions(
        self,
        repo_name: str,
        branch: str,
        structure: DirectoryStructure,
        page_objects: list[PageObjectInfo],
    ) -> Conventions:
        """Detect coding conventions from the codebase."""
        conventions = Conventions()

        # Detect selector strategy from page objects
        all_selectors = []
        for po in page_objects:
            all_selectors.extend(po.selectors)

        if all_selectors:
            conventions.selector_strategy = self._detect_selector_strategy(all_selectors)

        # Detect page object pattern
        if page_objects:
            conventions.uses_page_object_model = True
            # Check if classes or functions are used
            has_class = any("class" in po.class_name.lower() or po.class_name[0].isupper() for po in page_objects)
            conventions.page_object_pattern = "class" if has_class else "function"

        # Detect import style
        for po in page_objects:
            if any("require" in imp for imp in po.imports):
                conventions.import_style = "commonjs"
                break

        # Detect file naming convention
        if structure.pages_dir:
            try:
                contents = self._client.list_directory(repo_name, structure.pages_dir, branch)
                filenames = [item["name"] for item in contents if item["type"] == "file"]
                conventions.file_naming = self._detect_naming_convention(filenames)
            except Exception:
                pass

        # Detect test naming
        if structure.tests_dir:
            try:
                test_file = await self._find_test_file(repo_name, branch, structure.tests_dir)
                if test_file:
                    conventions.test_naming = self._detect_test_naming(test_file)
            except Exception:
                pass

        # Check for fixtures
        conventions.uses_fixtures = bool(structure.fixtures_dir)

        return conventions

    def _detect_selector_strategy(self, selectors: list[str]) -> SelectorStrategy:
        """Detect the primary selector strategy."""
        testid_count = sum(1 for s in selectors if "testid" in s.lower())
        role_count = sum(1 for s in selectors if "role" in s.lower())
        text_count = sum(1 for s in selectors if "text" in s.lower())
        css_count = sum(1 for s in selectors if "locator" in s.lower())

        counts = {
            SelectorStrategy.DATA_TESTID: testid_count,
            SelectorStrategy.ROLE: role_count,
            SelectorStrategy.TEXT: text_count,
            SelectorStrategy.CSS: css_count,
        }

        max_strategy = max(counts, key=counts.get)
        max_count = counts[max_strategy]

        if max_count == 0:
            return SelectorStrategy.MIXED

        # If multiple strategies are used significantly, return MIXED
        significant = sum(1 for c in counts.values() if c >= max_count * 0.5)
        if significant > 1:
            return SelectorStrategy.MIXED

        return max_strategy

    def _detect_naming_convention(self, filenames: list[str]) -> str:
        """Detect file naming convention."""
        kebab = sum(1 for f in filenames if "-" in f and "_" not in f)
        snake = sum(1 for f in filenames if "_" in f and "-" not in f)
        pascal = sum(1 for f in filenames if f[0].isupper() and "-" not in f and "_" not in f)
        camel = sum(1 for f in filenames if f[0].islower() and "-" not in f and "_" not in f)

        counts = {
            "kebab-case": kebab,
            "snake_case": snake,
            "PascalCase": pascal,
            "camelCase": camel,
        }

        return max(counts, key=counts.get)

    async def _find_test_file(
        self,
        repo_name: str,
        branch: str,
        tests_dir: str,
    ) -> str | None:
        """Find a test file to analyze."""
        try:
            contents = self._client.list_directory(repo_name, tests_dir, branch)

            for item in contents:
                if item["type"] == "file" and (
                    item["name"].endswith(".spec.ts")
                    or item["name"].endswith(".test.ts")
                    or item["name"].endswith(".spec.js")
                    or item["name"].endswith(".test.js")
                ):
                    file_content = self._client.get_file_content(
                        repo_name, f"{tests_dir}/{item['name']}", branch
                    )
                    return file_content.content

        except Exception:
            pass

        return None

    def _detect_test_naming(self, content: str) -> str:
        """Detect test naming pattern."""
        if "describe(" in content and "it(" in content:
            return "describe-it"
        if "test(" in content:
            return "test"
        return "describe-it"

    async def _get_code_samples(
        self,
        repo_name: str,
        branch: str,
        structure: DirectoryStructure,
    ) -> CodeSamples:
        """Get code samples from the repository."""
        samples = CodeSamples()

        # Get page object sample
        if structure.pages_dir:
            try:
                contents = self._client.list_directory(repo_name, structure.pages_dir, branch)
                for item in contents:
                    if item["type"] == "file" and (
                        item["name"].endswith(".ts") or item["name"].endswith(".js")
                    ):
                        file_content = self._client.get_file_content(
                            repo_name, f"{structure.pages_dir}/{item['name']}", branch
                        )
                        samples.page_object = file_content.content[:2000]  # Limit size
                        break
            except Exception:
                pass

        # Get test spec sample
        if structure.tests_dir:
            try:
                test_content = await self._find_test_file(repo_name, branch, structure.tests_dir)
                if test_content:
                    samples.test_spec = test_content[:2000]
            except Exception:
                pass

        # Get fixture sample
        if structure.fixtures_dir:
            try:
                contents = self._client.list_directory(repo_name, structure.fixtures_dir, branch)
                for item in contents:
                    if item["type"] == "file" and (
                        item["name"].endswith(".ts")
                        or item["name"].endswith(".js")
                        or item["name"].endswith(".json")
                    ):
                        file_content = self._client.get_file_content(
                            repo_name, f"{structure.fixtures_dir}/{item['name']}", branch
                        )
                        samples.fixture = file_content.content[:1000]
                        break
            except Exception:
                pass

        return samples

    def _extract_repo_name(self, url: str) -> str:
        """Extract repository full name from URL."""
        url = url.rstrip("/")

        if url.startswith("https://github.com/"):
            url = url[19:]
        elif url.startswith("git@github.com:"):
            url = url[15:]

        if url.endswith(".git"):
            url = url[:-4]

        return url
