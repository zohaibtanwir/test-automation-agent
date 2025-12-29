"""Data models for repository analysis."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class TestFramework(str, Enum):
    """Supported testing frameworks."""

    __test__ = False  # Prevent pytest from collecting this as a test class

    PLAYWRIGHT = "playwright"
    CYPRESS = "cypress"
    UNKNOWN = "unknown"


class Language(str, Enum):
    """Supported programming languages."""

    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    UNKNOWN = "unknown"


class PackageManager(str, Enum):
    """Supported package managers."""

    NPM = "npm"
    YARN = "yarn"
    PNPM = "pnpm"
    UNKNOWN = "unknown"


class SelectorStrategy(str, Enum):
    """Selector strategies used in tests."""

    DATA_TESTID = "data-testid"
    ROLE = "role"
    TEXT = "text"
    CSS = "css"
    XPATH = "xpath"
    MIXED = "mixed"


@dataclass
class DirectoryStructure:
    """Repository directory structure."""

    root_dir: str = ""
    pages_dir: str = ""
    tests_dir: str = ""
    fixtures_dir: str = ""
    utils_dir: str = ""
    config_files: list[str] = field(default_factory=list)


@dataclass
class PageObjectInfo:
    """Information about a page object."""

    name: str
    path: str
    class_name: str
    selectors: list[str] = field(default_factory=list)
    methods: list[str] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)


@dataclass
class Conventions:
    """Detected coding conventions."""

    selector_strategy: SelectorStrategy = SelectorStrategy.MIXED
    page_object_pattern: str = "class"  # 'class', 'function', 'object'
    import_style: str = "esm"  # 'esm', 'commonjs'
    file_naming: str = "kebab-case"  # 'kebab-case', 'camelCase', 'PascalCase'
    test_naming: str = "describe-it"  # 'describe-it', 'test'
    uses_fixtures: bool = False
    uses_page_object_model: bool = False


@dataclass
class CodeSamples:
    """Sample code from the repository."""

    page_object: str = ""
    test_spec: str = ""
    fixture: str = ""


@dataclass
class RepositoryAnalysis:
    """Complete repository analysis result."""

    repo_url: str
    branch: str
    commit_sha: str
    analyzed_at: datetime
    framework: TestFramework
    language: Language
    package_manager: PackageManager
    structure: DirectoryStructure
    page_objects: list[PageObjectInfo] = field(default_factory=list)
    conventions: Conventions = field(default_factory=Conventions)
    samples: CodeSamples = field(default_factory=CodeSamples)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "repo_url": self.repo_url,
            "branch": self.branch,
            "commit_sha": self.commit_sha,
            "analyzed_at": self.analyzed_at.isoformat(),
            "framework": self.framework.value,
            "language": self.language.value,
            "package_manager": self.package_manager.value,
            "structure": {
                "root_dir": self.structure.root_dir,
                "pages_dir": self.structure.pages_dir,
                "tests_dir": self.structure.tests_dir,
                "fixtures_dir": self.structure.fixtures_dir,
                "utils_dir": self.structure.utils_dir,
                "config_files": self.structure.config_files,
            },
            "page_objects": [
                {
                    "name": po.name,
                    "path": po.path,
                    "class_name": po.class_name,
                    "selectors": po.selectors,
                    "methods": po.methods,
                    "imports": po.imports,
                }
                for po in self.page_objects
            ],
            "conventions": {
                "selector_strategy": self.conventions.selector_strategy.value,
                "page_object_pattern": self.conventions.page_object_pattern,
                "import_style": self.conventions.import_style,
                "file_naming": self.conventions.file_naming,
                "test_naming": self.conventions.test_naming,
                "uses_fixtures": self.conventions.uses_fixtures,
                "uses_page_object_model": self.conventions.uses_page_object_model,
            },
            "samples": {
                "page_object": self.samples.page_object,
                "test_spec": self.samples.test_spec,
                "fixture": self.samples.fixture,
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RepositoryAnalysis":
        """Create from dictionary."""
        return cls(
            repo_url=data["repo_url"],
            branch=data["branch"],
            commit_sha=data["commit_sha"],
            analyzed_at=datetime.fromisoformat(data["analyzed_at"]),
            framework=TestFramework(data["framework"]),
            language=Language(data["language"]),
            package_manager=PackageManager(data.get("package_manager", "unknown")),
            structure=DirectoryStructure(
                root_dir=data["structure"]["root_dir"],
                pages_dir=data["structure"]["pages_dir"],
                tests_dir=data["structure"]["tests_dir"],
                fixtures_dir=data["structure"]["fixtures_dir"],
                utils_dir=data["structure"]["utils_dir"],
                config_files=data["structure"].get("config_files", []),
            ),
            page_objects=[
                PageObjectInfo(
                    name=po["name"],
                    path=po["path"],
                    class_name=po["class_name"],
                    selectors=po.get("selectors", []),
                    methods=po.get("methods", []),
                    imports=po.get("imports", []),
                )
                for po in data.get("page_objects", [])
            ],
            conventions=Conventions(
                selector_strategy=SelectorStrategy(
                    data["conventions"].get("selector_strategy", "mixed")
                ),
                page_object_pattern=data["conventions"].get("page_object_pattern", "class"),
                import_style=data["conventions"].get("import_style", "esm"),
                file_naming=data["conventions"].get("file_naming", "kebab-case"),
                test_naming=data["conventions"].get("test_naming", "describe-it"),
                uses_fixtures=data["conventions"].get("uses_fixtures", False),
                uses_page_object_model=data["conventions"].get("uses_page_object_model", False),
            ),
            samples=CodeSamples(
                page_object=data["samples"].get("page_object", ""),
                test_spec=data["samples"].get("test_spec", ""),
                fixture=data["samples"].get("fixture", ""),
            ),
        )
