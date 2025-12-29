"""Test specification generator."""

import re
from typing import Any

import structlog

from test_automation_agent.generator.models import (
    ChangeType,
    GeneratedFile,
    GeneratedFileType,
    GenerationContext,
    TestCaseInput,
    TestSpecSpec,
)
from test_automation_agent.llm.anthropic_client import AnthropicClient
from test_automation_agent.prompts.code_generation import (
    TEST_SPEC_EXTEND_PROMPT,
    TEST_SPEC_PROMPT,
    TEST_SPEC_SYSTEM,
    format_page_objects_for_prompt,
    format_test_cases_for_prompt,
)

logger = structlog.get_logger(__name__)


class TestSpecGeneratorError(Exception):
    """Base exception for test spec generator errors."""

    pass


class TestSpecGenerator:
    """Generates test specification files using LLM."""

    def __init__(self, llm_client: AnthropicClient) -> None:
        """Initialize the test spec generator.

        Args:
            llm_client: LLM client for code generation
        """
        self._llm = llm_client
        self._log = logger.bind(component="test_spec_generator")

    def _clean_code_response(self, response: str) -> str:
        """Clean LLM response to extract pure code.

        Args:
            response: Raw LLM response

        Returns:
            Cleaned code string
        """
        content = response.strip()

        # Remove markdown code blocks if present
        code_block_match = re.search(
            r"```(?:typescript|javascript|ts|js)?\s*([\s\S]*?)\s*```",
            content,
        )
        if code_block_match:
            content = code_block_match.group(1)

        return content.strip()

    def _generate_file_path(
        self,
        name: str,
        context: GenerationContext,
    ) -> str:
        """Generate file path for a test spec.

        Args:
            name: Test name (e.g., "login")
            context: Generation context

        Returns:
            File path relative to repo root
        """
        # Determine extension
        ext = ".spec.ts" if context.language == "typescript" else ".spec.js"

        # Apply naming convention
        if context.file_naming == "PascalCase":
            parts = name.split("-")
            filename = "".join(p.capitalize() for p in parts)
        else:
            filename = name

        # Build path
        tests_dir = context.tests_dir or "tests"
        return f"{tests_dir}/{filename}{ext}"

    def _generate_test_name(self, title: str) -> str:
        """Generate a test name from title.

        Args:
            title: Test case title

        Returns:
            Kebab-case test name
        """
        # Convert to lowercase and replace spaces/special chars
        name = title.lower()
        name = re.sub(r"[^a-z0-9]+", "-", name)
        name = name.strip("-")
        return name

    async def generate(
        self,
        spec: TestSpecSpec,
        context: GenerationContext,
    ) -> tuple[GeneratedFile, int]:
        """Generate a test specification file.

        Args:
            spec: Test spec specification
            context: Generation context

        Returns:
            Tuple of (GeneratedFile, tokens_used)

        Raises:
            TestSpecGeneratorError: If generation fails
        """
        self._log.info(
            "generating_test_spec",
            name=spec.name,
            test_count=len(spec.test_cases),
            extend=spec.extend_existing,
        )

        try:
            # Format test cases for prompt
            test_cases_formatted = format_test_cases_for_prompt(
                [tc.to_dict() for tc in spec.test_cases]
            )

            # Format page objects
            page_objects_formatted = "\n".join(
                f"- {po}" for po in spec.page_objects
            ) if spec.page_objects else "No page objects specified"

            # Format imports
            imports_formatted = "\n".join(spec.imports) if spec.imports else ""

            if spec.extend_existing and spec.existing_content:
                # Extend existing test spec
                prompt = TEST_SPEC_EXTEND_PROMPT.format(
                    framework=context.framework,
                    language=context.language,
                    test_naming=context.test_naming,
                    existing_content=spec.existing_content,
                    test_cases=test_cases_formatted,
                    imports=imports_formatted,
                )
                change_type = ChangeType.MODIFIED
            else:
                # Generate new test spec
                prompt = TEST_SPEC_PROMPT.format(
                    framework=context.framework,
                    language=context.language,
                    test_naming=context.test_naming,
                    import_style=context.import_style,
                    sample_test_spec=context.sample_test_spec or self._get_default_sample(context),
                    page_objects=page_objects_formatted,
                    test_cases=test_cases_formatted,
                    imports=imports_formatted,
                )
                change_type = ChangeType.NEW

            response = await self._llm.complete(
                prompt=prompt,
                system=TEST_SPEC_SYSTEM,
                max_tokens=8192,
                temperature=0.0,
            )

            content = self._clean_code_response(response.content)

            generated_file = GeneratedFile(
                path=spec.file_path,
                content=content,
                file_type=GeneratedFileType.TEST_SPEC,
                change_type=change_type,
                description=f"Test specification for {spec.name}",
            )

            self._log.info(
                "test_spec_generated",
                name=spec.name,
                path=spec.file_path,
                tokens=response.tokens_used,
            )

            return generated_file, response.tokens_used

        except Exception as e:
            self._log.error("test_spec_generation_failed", name=spec.name, error=str(e))
            raise TestSpecGeneratorError(f"Failed to generate test spec: {e}") from e

    def _get_default_sample(self, context: GenerationContext) -> str:
        """Get a default sample test spec if none provided.

        Args:
            context: Generation context

        Returns:
            Sample test spec code
        """
        if context.test_naming == "describe-it":
            if context.language == "typescript":
                return '''import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/login-page';

test.describe('Login', () => {
    let loginPage: LoginPage;

    test.beforeEach(async ({ page }) => {
        loginPage = new LoginPage(page);
        await loginPage.navigate();
    });

    test('should login with valid credentials', async ({ page }) => {
        await loginPage.fillUsername('testuser');
        await loginPage.fillPassword('password123');
        await loginPage.submit();

        await expect(page).toHaveURL(/dashboard/);
    });

    test('should show error for invalid credentials', async ({ page }) => {
        await loginPage.fillUsername('invalid');
        await loginPage.fillPassword('wrong');
        await loginPage.submit();

        await expect(loginPage.errorMessage).toBeVisible();
    });
});'''
            else:
                return '''const { test, expect } = require('@playwright/test');
const { LoginPage } = require('../pages/login-page');

test.describe('Login', () => {
    let loginPage;

    test.beforeEach(async ({ page }) => {
        loginPage = new LoginPage(page);
        await loginPage.navigate();
    });

    test('should login with valid credentials', async ({ page }) => {
        await loginPage.fillUsername('testuser');
        await loginPage.fillPassword('password123');
        await loginPage.submit();

        await expect(page).toHaveURL(/dashboard/);
    });
});'''
        else:
            if context.language == "typescript":
                return '''import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/login-page';

test('should login with valid credentials', async ({ page }) => {
    const loginPage = new LoginPage(page);
    await loginPage.navigate();
    await loginPage.fillUsername('testuser');
    await loginPage.fillPassword('password123');
    await loginPage.submit();

    await expect(page).toHaveURL(/dashboard/);
});

test('should show error for invalid credentials', async ({ page }) => {
    const loginPage = new LoginPage(page);
    await loginPage.navigate();
    await loginPage.fillUsername('invalid');
    await loginPage.fillPassword('wrong');
    await loginPage.submit();

    await expect(loginPage.errorMessage).toBeVisible();
});'''
            else:
                return '''const { test, expect } = require('@playwright/test');
const { LoginPage } = require('../pages/login-page');

test('should login with valid credentials', async ({ page }) => {
    const loginPage = new LoginPage(page);
    await loginPage.navigate();
    await loginPage.fillUsername('testuser');
    await loginPage.fillPassword('password123');
    await loginPage.submit();

    await expect(page).toHaveURL(/dashboard/);
});'''

    async def generate_multiple(
        self,
        specs: list[TestSpecSpec],
        context: GenerationContext,
    ) -> tuple[list[GeneratedFile], int]:
        """Generate multiple test specs.

        Args:
            specs: List of test spec specifications
            context: Generation context

        Returns:
            Tuple of (list of GeneratedFiles, total tokens used)
        """
        files = []
        total_tokens = 0

        for spec in specs:
            try:
                file, tokens = await self.generate(spec, context)
                files.append(file)
                total_tokens += tokens
            except TestSpecGeneratorError as e:
                self._log.warning(
                    "test_spec_generation_skipped",
                    name=spec.name,
                    error=str(e),
                )

        return files, total_tokens

    def create_spec_from_test_cases(
        self,
        test_cases: list[TestCaseInput],
        context: GenerationContext,
        page_objects: list[str] | None = None,
    ) -> TestSpecSpec:
        """Create a TestSpecSpec from test cases.

        Args:
            test_cases: List of test case inputs
            context: Generation context
            page_objects: Optional list of page objects to import

        Returns:
            TestSpecSpec for generation
        """
        if not test_cases:
            raise ValueError("At least one test case is required")

        # Use first test case title for naming
        first_title = test_cases[0].title
        name = self._generate_test_name(first_title)
        file_path = self._generate_file_path(name, context)

        return TestSpecSpec(
            name=name,
            file_path=file_path,
            test_cases=test_cases,
            page_objects=page_objects or [],
        )
