"""Code generation engine - main orchestrator."""

import json
import re
import time
from typing import Any

import structlog

from test_automation_agent.generator.fixture_gen import FixtureGenerator
from test_automation_agent.generator.models import (
    GeneratedFile,
    GeneratedFileType,
    GenerationContext,
    GenerationRequest,
    GenerationResult,
    PageObjectSpec,
    TestCaseInput,
    TestSpecSpec,
)
from test_automation_agent.generator.page_object_gen import PageObjectGenerator
from test_automation_agent.generator.test_spec_gen import TestSpecGenerator
from test_automation_agent.llm.anthropic_client import AnthropicClient
from test_automation_agent.prompts.code_generation import (
    ANALYZE_TEST_CASE_PROMPT,
    format_page_objects_for_prompt,
)

logger = structlog.get_logger(__name__)


class GenerationEngineError(Exception):
    """Base exception for generation engine errors."""

    pass


class GenerationEngine:
    """Main code generation engine that orchestrates all generators."""

    def __init__(self, llm_client: AnthropicClient) -> None:
        """Initialize the generation engine.

        Args:
            llm_client: LLM client for code generation
        """
        self._llm = llm_client
        self._page_object_gen = PageObjectGenerator(llm_client)
        self._test_spec_gen = TestSpecGenerator(llm_client)
        self._fixture_gen = FixtureGenerator(llm_client)
        self._log = logger.bind(component="generation_engine")

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        """Generate code for the given request.

        Args:
            request: Generation request with test cases and context

        Returns:
            GenerationResult with generated files
        """
        start_time = time.time()
        self._log.info(
            "generation_started",
            request_id=request.request_id,
            test_case_count=len(request.test_cases),
        )

        try:
            total_tokens = 0
            all_files: list[GeneratedFile] = []

            # Step 1: Analyze test cases to determine what to generate
            analysis, analysis_tokens = await self._analyze_test_cases(
                request.test_cases,
                request.context,
                request.screenshot_analysis,
            )
            total_tokens += analysis_tokens

            # Step 2: Generate page objects
            page_objects, po_tokens = await self._generate_page_objects(
                analysis.get("pages_needed", []),
                request.context,
            )
            all_files.extend(page_objects)
            total_tokens += po_tokens

            # Step 3: Generate test specs
            test_specs, ts_tokens = await self._generate_test_specs(
                request.test_cases,
                analysis,
                request.context,
            )
            all_files.extend(test_specs)
            total_tokens += ts_tokens

            # Step 4: Generate fixtures if needed
            fixtures, fx_tokens = await self._generate_fixtures(
                analysis.get("fixtures_needed", []),
                request.context,
            )
            all_files.extend(fixtures)
            total_tokens += fx_tokens

            # Calculate metrics
            generation_time = (time.time() - start_time) * 1000

            po_new = sum(
                1 for f in all_files
                if f.file_type == GeneratedFileType.PAGE_OBJECT and f.change_type.value == "new"
            )
            po_mod = sum(
                1 for f in all_files
                if f.file_type == GeneratedFileType.PAGE_OBJECT and f.change_type.value == "modified"
            )
            ts_new = sum(
                1 for f in all_files
                if f.file_type == GeneratedFileType.TEST_SPEC and f.change_type.value == "new"
            )
            ts_mod = sum(
                1 for f in all_files
                if f.file_type == GeneratedFileType.TEST_SPEC and f.change_type.value == "modified"
            )
            fx_new = sum(
                1 for f in all_files
                if f.file_type == GeneratedFileType.FIXTURE
            )

            result = GenerationResult(
                request_id=request.request_id,
                success=True,
                files=all_files,
                page_objects_created=po_new,
                page_objects_modified=po_mod,
                test_specs_created=ts_new,
                test_specs_modified=ts_mod,
                fixtures_created=fx_new,
                tokens_used=total_tokens,
                generation_time_ms=generation_time,
            )

            self._log.info(
                "generation_completed",
                request_id=request.request_id,
                total_files=len(all_files),
                tokens_used=total_tokens,
                time_ms=generation_time,
            )

            return result

        except Exception as e:
            self._log.error(
                "generation_failed",
                request_id=request.request_id,
                error=str(e),
            )
            return GenerationResult(
                request_id=request.request_id,
                success=False,
                error=str(e),
                generation_time_ms=(time.time() - start_time) * 1000,
            )

    async def _analyze_test_cases(
        self,
        test_cases: list[TestCaseInput],
        context: GenerationContext,
        screenshot_analysis: list[dict[str, Any]] | None = None,
    ) -> tuple[dict[str, Any], int]:
        """Analyze test cases to determine generation requirements.

        Args:
            test_cases: Test cases to analyze
            context: Generation context
            screenshot_analysis: Optional screenshot analysis results

        Returns:
            Tuple of (analysis dict, tokens used)
        """
        self._log.debug("analyzing_test_cases", count=len(test_cases))

        # Combine all test cases for analysis
        combined_content = ""
        for tc in test_cases:
            combined_content += f"\n### {tc.title}\n{tc.content}\n"

        # Format screenshot analysis if available
        screenshot_info = ""
        if screenshot_analysis:
            for sa in screenshot_analysis:
                elements = sa.get("elements", [])
                element_summary = ", ".join(
                    f"{e.get('element_type', 'unknown')}: {e.get('text', 'N/A')}"
                    for e in elements[:10]
                )
                screenshot_info += f"- {sa.get('filename', 'screenshot')}: {element_summary}\n"

        prompt = ANALYZE_TEST_CASE_PROMPT.format(
            title="Combined Test Cases",
            format="multiple",
            content=combined_content,
            existing_page_objects=format_page_objects_for_prompt(
                context.existing_page_objects
            ),
            screenshot_analysis=screenshot_info or "No screenshot analysis available",
        )

        try:
            response = await self._llm.complete(
                prompt=prompt,
                system="You are a test automation architect. Analyze test cases and determine the page objects, elements, and actions needed.",
                max_tokens=4096,
                temperature=0.0,
            )

            # Parse JSON response
            content = response.content.strip()
            json_match = re.search(r"\{[\s\S]*\}", content)
            if json_match:
                analysis = json.loads(json_match.group())
            else:
                analysis = {"pages_needed": [], "test_steps": [], "fixtures_needed": []}

            return analysis, response.tokens_used

        except json.JSONDecodeError as e:
            self._log.warning("analysis_parse_error", error=str(e))
            return {"pages_needed": [], "test_steps": [], "fixtures_needed": []}, 0

    async def _generate_page_objects(
        self,
        pages_needed: list[dict[str, Any]],
        context: GenerationContext,
    ) -> tuple[list[GeneratedFile], int]:
        """Generate page objects based on analysis.

        Args:
            pages_needed: List of pages from analysis
            context: Generation context

        Returns:
            Tuple of (generated files, tokens used)
        """
        if not pages_needed:
            return [], 0

        self._log.debug("generating_page_objects", count=len(pages_needed))

        specs = []
        for page_info in pages_needed:
            spec = self._page_object_gen.create_spec_from_analysis(page_info, context)
            specs.append(spec)

        return await self._page_object_gen.generate_multiple(specs, context)

    async def _generate_test_specs(
        self,
        test_cases: list[TestCaseInput],
        analysis: dict[str, Any],
        context: GenerationContext,
    ) -> tuple[list[GeneratedFile], int]:
        """Generate test specs based on test cases and analysis.

        Args:
            test_cases: Original test cases
            analysis: Analysis results
            context: Generation context

        Returns:
            Tuple of (generated files, tokens used)
        """
        if not test_cases:
            return [], 0

        self._log.debug("generating_test_specs", count=len(test_cases))

        # Extract page object names for imports
        page_objects = [
            p.get("class_name", p.get("name", ""))
            for p in analysis.get("pages_needed", [])
        ]

        # Create a single test spec for all test cases
        # In a more complex implementation, you might group by feature
        spec = self._test_spec_gen.create_spec_from_test_cases(
            test_cases, context, page_objects
        )

        file, tokens = await self._test_spec_gen.generate(spec, context)
        return [file], tokens

    async def _generate_fixtures(
        self,
        fixtures_needed: list[dict[str, Any]],
        context: GenerationContext,
    ) -> tuple[list[GeneratedFile], int]:
        """Generate fixtures based on analysis.

        Args:
            fixtures_needed: List of fixtures from analysis
            context: Generation context

        Returns:
            Tuple of (generated files, tokens used)
        """
        if not fixtures_needed:
            return [], 0

        self._log.debug("generating_fixtures", count=len(fixtures_needed))

        specs = []
        for fixture_info in fixtures_needed:
            spec = self._fixture_gen.create_spec_from_requirements(fixture_info, context)
            specs.append(spec)

        return await self._fixture_gen.generate_multiple(specs, context)

    @staticmethod
    def create_context_from_analysis(
        repo_analysis: dict[str, Any],
    ) -> GenerationContext:
        """Create a GenerationContext from repository analysis.

        Args:
            repo_analysis: Repository analysis dict

        Returns:
            GenerationContext for generation
        """
        structure = repo_analysis.get("structure", {})
        conventions = repo_analysis.get("conventions", {})
        samples = repo_analysis.get("samples", {})

        return GenerationContext(
            repo_url=repo_analysis.get("repo_url", ""),
            branch=repo_analysis.get("branch", "main"),
            framework=repo_analysis.get("framework", "playwright"),
            language=repo_analysis.get("language", "typescript"),
            pages_dir=structure.get("pages_dir", "pages"),
            tests_dir=structure.get("tests_dir", "tests"),
            fixtures_dir=structure.get("fixtures_dir", "fixtures"),
            selector_strategy=conventions.get("selector_strategy", "data-testid"),
            page_object_pattern=conventions.get("page_object_pattern", "class"),
            import_style=conventions.get("import_style", "esm"),
            file_naming=conventions.get("file_naming", "kebab-case"),
            test_naming=conventions.get("test_naming", "describe-it"),
            existing_page_objects=repo_analysis.get("page_objects", []),
            sample_page_object=samples.get("page_object", ""),
            sample_test_spec=samples.get("test_spec", ""),
            sample_fixture=samples.get("fixture", ""),
        )
