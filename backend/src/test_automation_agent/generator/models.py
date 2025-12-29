"""Data models for code generation."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class GeneratedFileType(str, Enum):
    """Types of generated files."""

    PAGE_OBJECT = "page_object"
    TEST_SPEC = "test_spec"
    FIXTURE = "fixture"
    HELPER = "helper"


class ChangeType(str, Enum):
    """Types of file changes."""

    NEW = "new"
    MODIFIED = "modified"


class TestCaseFormat(str, Enum):
    """Format of test case input."""

    GHERKIN = "gherkin"
    TRADITIONAL = "traditional"
    STEPS = "steps"


@dataclass
class TestCaseInput:
    """Input test case for generation."""

    id: str
    title: str
    content: str
    format: TestCaseFormat = TestCaseFormat.TRADITIONAL
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "format": self.format.value,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TestCaseInput":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            title=data["title"],
            content=data["content"],
            format=TestCaseFormat(data.get("format", "traditional")),
            tags=data.get("tags", []),
        )


@dataclass
class GeneratedFile:
    """A generated code file."""

    path: str
    content: str
    file_type: GeneratedFileType
    change_type: ChangeType = ChangeType.NEW
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "path": self.path,
            "content": self.content,
            "file_type": self.file_type.value,
            "change_type": self.change_type.value,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GeneratedFile":
        """Create from dictionary."""
        return cls(
            path=data["path"],
            content=data["content"],
            file_type=GeneratedFileType(data["file_type"]),
            change_type=ChangeType(data.get("change_type", "new")),
            description=data.get("description", ""),
        )


@dataclass
class PageObjectSpec:
    """Specification for a page object to generate."""

    name: str
    file_path: str
    class_name: str
    elements: list[dict[str, Any]] = field(default_factory=list)
    methods: list[dict[str, Any]] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    extend_existing: bool = False
    existing_content: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "file_path": self.file_path,
            "class_name": self.class_name,
            "elements": self.elements,
            "methods": self.methods,
            "imports": self.imports,
            "extend_existing": self.extend_existing,
            "existing_content": self.existing_content,
        }


@dataclass
class TestSpecSpec:
    """Specification for a test spec to generate."""

    name: str
    file_path: str
    test_cases: list[TestCaseInput] = field(default_factory=list)
    page_objects: list[str] = field(default_factory=list)
    fixtures: list[str] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    extend_existing: bool = False
    existing_content: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "file_path": self.file_path,
            "test_cases": [tc.to_dict() for tc in self.test_cases],
            "page_objects": self.page_objects,
            "fixtures": self.fixtures,
            "imports": self.imports,
            "extend_existing": self.extend_existing,
            "existing_content": self.existing_content,
        }


@dataclass
class FixtureSpec:
    """Specification for a fixture to generate."""

    name: str
    file_path: str
    data_requirements: list[dict[str, Any]] = field(default_factory=list)
    extend_existing: bool = False
    existing_content: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "file_path": self.file_path,
            "data_requirements": self.data_requirements,
            "extend_existing": self.extend_existing,
            "existing_content": self.existing_content,
        }


@dataclass
class GenerationContext:
    """Context for code generation including repository analysis."""

    repo_url: str
    branch: str
    framework: str  # playwright, cypress
    language: str  # typescript, javascript
    pages_dir: str
    tests_dir: str
    fixtures_dir: str
    selector_strategy: str
    page_object_pattern: str  # class, function
    import_style: str  # esm, commonjs
    file_naming: str  # kebab-case, PascalCase
    test_naming: str  # describe-it, test
    existing_page_objects: list[dict[str, Any]] = field(default_factory=list)
    sample_page_object: str = ""
    sample_test_spec: str = ""
    sample_fixture: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "repo_url": self.repo_url,
            "branch": self.branch,
            "framework": self.framework,
            "language": self.language,
            "pages_dir": self.pages_dir,
            "tests_dir": self.tests_dir,
            "fixtures_dir": self.fixtures_dir,
            "selector_strategy": self.selector_strategy,
            "page_object_pattern": self.page_object_pattern,
            "import_style": self.import_style,
            "file_naming": self.file_naming,
            "test_naming": self.test_naming,
            "existing_page_objects": self.existing_page_objects,
            "sample_page_object": self.sample_page_object,
            "sample_test_spec": self.sample_test_spec,
            "sample_fixture": self.sample_fixture,
        }


@dataclass
class GenerationRequest:
    """Request for code generation."""

    request_id: str
    test_cases: list[TestCaseInput]
    context: GenerationContext
    screenshots: list[dict[str, Any]] = field(default_factory=list)
    screenshot_analysis: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "request_id": self.request_id,
            "test_cases": [tc.to_dict() for tc in self.test_cases],
            "context": self.context.to_dict(),
            "screenshots": self.screenshots,
            "screenshot_analysis": self.screenshot_analysis,
        }


@dataclass
class GenerationResult:
    """Result of code generation."""

    request_id: str
    success: bool
    files: list[GeneratedFile] = field(default_factory=list)
    page_objects_created: int = 0
    page_objects_modified: int = 0
    test_specs_created: int = 0
    test_specs_modified: int = 0
    fixtures_created: int = 0
    tokens_used: int = 0
    generation_time_ms: float = 0.0
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "request_id": self.request_id,
            "success": self.success,
            "files": [f.to_dict() for f in self.files],
            "page_objects_created": self.page_objects_created,
            "page_objects_modified": self.page_objects_modified,
            "test_specs_created": self.test_specs_created,
            "test_specs_modified": self.test_specs_modified,
            "fixtures_created": self.fixtures_created,
            "tokens_used": self.tokens_used,
            "generation_time_ms": self.generation_time_ms,
            "error": self.error,
        }

    @property
    def total_files(self) -> int:
        """Get total number of files."""
        return len(self.files)

    @property
    def files_by_type(self) -> dict[GeneratedFileType, list[GeneratedFile]]:
        """Group files by type."""
        result: dict[GeneratedFileType, list[GeneratedFile]] = {}
        for f in self.files:
            if f.file_type not in result:
                result[f.file_type] = []
            result[f.file_type].append(f)
        return result
