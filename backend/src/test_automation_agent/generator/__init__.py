"""Code generation module."""

from test_automation_agent.generator.engine import (
    GenerationEngine,
    GenerationEngineError,
)
from test_automation_agent.generator.fixture_gen import (
    FixtureGenerator,
    FixtureGeneratorError,
)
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
from test_automation_agent.generator.page_object_gen import (
    PageObjectGenerator,
    PageObjectGeneratorError,
)
from test_automation_agent.generator.test_spec_gen import (
    TestSpecGenerator,
    TestSpecGeneratorError,
)

__all__ = [
    # Engine
    "GenerationEngine",
    "GenerationEngineError",
    # Models
    "ChangeType",
    "GeneratedFileType",
    "TestCaseFormat",
    "GeneratedFile",
    "PageObjectSpec",
    "TestSpecSpec",
    "FixtureSpec",
    "GenerationContext",
    "GenerationRequest",
    "GenerationResult",
    "TestCaseInput",
    # Generators
    "PageObjectGenerator",
    "PageObjectGeneratorError",
    "TestSpecGenerator",
    "TestSpecGeneratorError",
    "FixtureGenerator",
    "FixtureGeneratorError",
]
