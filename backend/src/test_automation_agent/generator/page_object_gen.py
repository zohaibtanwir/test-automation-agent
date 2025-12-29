"""Page object generator."""

import re
from typing import Any

import structlog

from test_automation_agent.generator.models import (
    ChangeType,
    GeneratedFile,
    GeneratedFileType,
    GenerationContext,
    PageObjectSpec,
)
from test_automation_agent.llm.anthropic_client import AnthropicClient
from test_automation_agent.prompts.code_generation import (
    PAGE_OBJECT_EXTEND_PROMPT,
    PAGE_OBJECT_PROMPT,
    PAGE_OBJECT_SYSTEM,
    format_elements_for_prompt,
    format_methods_for_prompt,
    format_page_objects_for_prompt,
)

logger = structlog.get_logger(__name__)


class PageObjectGeneratorError(Exception):
    """Base exception for page object generator errors."""

    pass


class PageObjectGenerator:
    """Generates page object files using LLM."""

    def __init__(self, llm_client: AnthropicClient) -> None:
        """Initialize the page object generator.

        Args:
            llm_client: LLM client for code generation
        """
        self._llm = llm_client
        self._log = logger.bind(component="page_object_generator")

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
        """Generate file path for a page object.

        Args:
            name: Page name (e.g., "login-page")
            context: Generation context

        Returns:
            File path relative to repo root
        """
        # Determine extension
        ext = ".ts" if context.language == "typescript" else ".js"

        # Apply naming convention
        if context.file_naming == "PascalCase":
            # Convert kebab-case to PascalCase
            parts = name.split("-")
            filename = "".join(p.capitalize() for p in parts)
        else:
            # Keep kebab-case
            filename = name

        # Build path
        pages_dir = context.pages_dir or "pages"
        return f"{pages_dir}/{filename}{ext}"

    def _generate_class_name(self, name: str) -> str:
        """Generate class name from page name.

        Args:
            name: Page name (e.g., "login-page")

        Returns:
            Class name (e.g., "LoginPage")
        """
        parts = name.replace("_", "-").split("-")
        return "".join(p.capitalize() for p in parts)

    async def generate(
        self,
        spec: PageObjectSpec,
        context: GenerationContext,
    ) -> tuple[GeneratedFile, int]:
        """Generate a page object file.

        Args:
            spec: Page object specification
            context: Generation context

        Returns:
            Tuple of (GeneratedFile, tokens_used)

        Raises:
            PageObjectGeneratorError: If generation fails
        """
        self._log.info(
            "generating_page_object",
            name=spec.name,
            extend=spec.extend_existing,
        )

        try:
            if spec.extend_existing and spec.existing_content:
                # Extend existing page object
                prompt = PAGE_OBJECT_EXTEND_PROMPT.format(
                    framework=context.framework,
                    language=context.language,
                    selector_strategy=context.selector_strategy,
                    existing_content=spec.existing_content,
                    elements=format_elements_for_prompt(spec.elements),
                    methods=format_methods_for_prompt(spec.methods),
                )
                change_type = ChangeType.MODIFIED
            else:
                # Generate new page object
                prompt = PAGE_OBJECT_PROMPT.format(
                    framework=context.framework,
                    language=context.language,
                    selector_strategy=context.selector_strategy,
                    page_object_pattern=context.page_object_pattern,
                    import_style=context.import_style,
                    file_naming=context.file_naming,
                    sample_page_object=context.sample_page_object or self._get_default_sample(context),
                    existing_page_objects=format_page_objects_for_prompt(
                        context.existing_page_objects
                    ),
                    page_name=spec.name,
                    file_path=spec.file_path,
                    class_name=spec.class_name,
                    elements=format_elements_for_prompt(spec.elements),
                    methods=format_methods_for_prompt(spec.methods),
                )
                change_type = ChangeType.NEW

            response = await self._llm.complete(
                prompt=prompt,
                system=PAGE_OBJECT_SYSTEM,
                max_tokens=4096,
                temperature=0.0,
            )

            content = self._clean_code_response(response.content)

            generated_file = GeneratedFile(
                path=spec.file_path,
                content=content,
                file_type=GeneratedFileType.PAGE_OBJECT,
                change_type=change_type,
                description=f"Page object for {spec.name}",
            )

            self._log.info(
                "page_object_generated",
                name=spec.name,
                path=spec.file_path,
                tokens=response.tokens_used,
            )

            return generated_file, response.tokens_used

        except Exception as e:
            self._log.error("page_object_generation_failed", name=spec.name, error=str(e))
            raise PageObjectGeneratorError(f"Failed to generate page object: {e}") from e

    def _get_default_sample(self, context: GenerationContext) -> str:
        """Get a default sample page object if none provided.

        Args:
            context: Generation context

        Returns:
            Sample page object code
        """
        if context.language == "typescript":
            if context.page_object_pattern == "class":
                return '''import { Page, Locator } from '@playwright/test';

export class ExamplePage {
    readonly page: Page;
    readonly submitButton: Locator;
    readonly emailInput: Locator;

    constructor(page: Page) {
        this.page = page;
        this.submitButton = page.getByTestId('submit-button');
        this.emailInput = page.getByTestId('email-input');
    }

    async navigate() {
        await this.page.goto('/example');
    }

    async fillEmail(email: string) {
        await this.emailInput.fill(email);
    }

    async submit() {
        await this.submitButton.click();
    }
}'''
            else:
                return '''import { Page } from '@playwright/test';

export async function navigateToExample(page: Page) {
    await page.goto('/example');
}

export async function fillEmail(page: Page, email: string) {
    await page.getByTestId('email-input').fill(email);
}

export async function submit(page: Page) {
    await page.getByTestId('submit-button').click();
}'''
        else:
            return '''const { Page } = require('@playwright/test');

class ExamplePage {
    constructor(page) {
        this.page = page;
        this.submitButton = page.getByTestId('submit-button');
        this.emailInput = page.getByTestId('email-input');
    }

    async navigate() {
        await this.page.goto('/example');
    }

    async fillEmail(email) {
        await this.emailInput.fill(email);
    }

    async submit() {
        await this.submitButton.click();
    }
}

module.exports = { ExamplePage };'''

    async def generate_multiple(
        self,
        specs: list[PageObjectSpec],
        context: GenerationContext,
    ) -> tuple[list[GeneratedFile], int]:
        """Generate multiple page objects.

        Args:
            specs: List of page object specifications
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
            except PageObjectGeneratorError as e:
                self._log.warning(
                    "page_object_generation_skipped",
                    name=spec.name,
                    error=str(e),
                )

        return files, total_tokens

    def create_spec_from_analysis(
        self,
        page_info: dict[str, Any],
        context: GenerationContext,
    ) -> PageObjectSpec:
        """Create a PageObjectSpec from test case analysis.

        Args:
            page_info: Page information from analysis
            context: Generation context

        Returns:
            PageObjectSpec for generation
        """
        name = page_info.get("name", "unknown-page")
        class_name = page_info.get("class_name") or self._generate_class_name(name)
        file_path = page_info.get("existing_path") or self._generate_file_path(name, context)

        return PageObjectSpec(
            name=name,
            file_path=file_path,
            class_name=class_name,
            elements=page_info.get("elements", []),
            methods=page_info.get("methods", []),
            extend_existing=not page_info.get("is_new", True),
            existing_content=page_info.get("existing_content", ""),
        )
