"""Fixture generator."""

import re
from typing import Any

import structlog

from test_automation_agent.generator.models import (
    ChangeType,
    FixtureSpec,
    GeneratedFile,
    GeneratedFileType,
    GenerationContext,
)
from test_automation_agent.llm.anthropic_client import AnthropicClient
from test_automation_agent.prompts.code_generation import (
    FIXTURE_PROMPT,
    FIXTURE_SYSTEM,
    format_data_requirements_for_prompt,
)

logger = structlog.get_logger(__name__)


class FixtureGeneratorError(Exception):
    """Base exception for fixture generator errors."""

    pass


class FixtureGenerator:
    """Generates fixture files using LLM."""

    def __init__(self, llm_client: AnthropicClient) -> None:
        """Initialize the fixture generator.

        Args:
            llm_client: LLM client for code generation
        """
        self._llm = llm_client
        self._log = logger.bind(component="fixture_generator")

    def _clean_code_response(self, response: str) -> str:
        """Clean LLM response to extract pure code/data.

        Args:
            response: Raw LLM response

        Returns:
            Cleaned code/data string
        """
        content = response.strip()

        # Remove markdown code blocks if present
        code_block_match = re.search(
            r"```(?:typescript|javascript|json|ts|js)?\s*([\s\S]*?)\s*```",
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
        """Generate file path for a fixture.

        Args:
            name: Fixture name (e.g., "users")
            context: Generation context

        Returns:
            File path relative to repo root
        """
        # Fixtures can be JSON or TS/JS
        ext = ".json"  # Default to JSON for data fixtures

        # Build path
        fixtures_dir = context.fixtures_dir or "fixtures"
        return f"{fixtures_dir}/{name}{ext}"

    async def generate(
        self,
        spec: FixtureSpec,
        context: GenerationContext,
    ) -> tuple[GeneratedFile, int]:
        """Generate a fixture file.

        Args:
            spec: Fixture specification
            context: Generation context

        Returns:
            Tuple of (GeneratedFile, tokens_used)

        Raises:
            FixtureGeneratorError: If generation fails
        """
        self._log.info(
            "generating_fixture",
            name=spec.name,
            extend=spec.extend_existing,
        )

        try:
            prompt = FIXTURE_PROMPT.format(
                framework=context.framework,
                language=context.language,
                sample_fixture=context.sample_fixture or self._get_default_sample(),
                fixture_name=spec.name,
                file_path=spec.file_path,
                data_requirements=format_data_requirements_for_prompt(spec.data_requirements),
            )

            response = await self._llm.complete(
                prompt=prompt,
                system=FIXTURE_SYSTEM,
                max_tokens=4096,
                temperature=0.2,  # Slightly higher for more varied test data
            )

            content = self._clean_code_response(response.content)

            change_type = ChangeType.MODIFIED if spec.extend_existing else ChangeType.NEW

            generated_file = GeneratedFile(
                path=spec.file_path,
                content=content,
                file_type=GeneratedFileType.FIXTURE,
                change_type=change_type,
                description=f"Test data fixture for {spec.name}",
            )

            self._log.info(
                "fixture_generated",
                name=spec.name,
                path=spec.file_path,
                tokens=response.tokens_used,
            )

            return generated_file, response.tokens_used

        except Exception as e:
            self._log.error("fixture_generation_failed", name=spec.name, error=str(e))
            raise FixtureGeneratorError(f"Failed to generate fixture: {e}") from e

    def _get_default_sample(self) -> str:
        """Get a default sample fixture.

        Returns:
            Sample fixture data
        """
        return '''{
    "users": [
        {
            "id": "user-1",
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123!",
            "role": "user"
        },
        {
            "id": "admin-1",
            "username": "admin",
            "email": "admin@example.com",
            "password": "AdminPassword123!",
            "role": "admin"
        }
    ],
    "products": [
        {
            "id": "prod-1",
            "name": "Test Product",
            "price": 29.99,
            "quantity": 100
        }
    ]
}'''

    async def generate_multiple(
        self,
        specs: list[FixtureSpec],
        context: GenerationContext,
    ) -> tuple[list[GeneratedFile], int]:
        """Generate multiple fixtures.

        Args:
            specs: List of fixture specifications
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
            except FixtureGeneratorError as e:
                self._log.warning(
                    "fixture_generation_skipped",
                    name=spec.name,
                    error=str(e),
                )

        return files, total_tokens

    def create_spec_from_requirements(
        self,
        fixture_info: dict[str, Any],
        context: GenerationContext,
    ) -> FixtureSpec:
        """Create a FixtureSpec from requirements.

        Args:
            fixture_info: Fixture information from analysis
            context: Generation context

        Returns:
            FixtureSpec for generation
        """
        name = fixture_info.get("name", "test-data")
        file_path = self._generate_file_path(name, context)

        return FixtureSpec(
            name=name,
            file_path=file_path,
            data_requirements=[
                {
                    "name": fixture_info.get("type", "data"),
                    "fields": fixture_info.get("fields", []),
                }
            ],
        )
