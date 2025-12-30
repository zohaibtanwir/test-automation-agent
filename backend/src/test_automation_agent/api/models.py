"""API request/response models."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# Token models
class TokenCreate(BaseModel):
    """Request to create a token."""

    name: str = Field(..., min_length=1, max_length=100, description="Token name")
    token: str = Field(..., min_length=10, description="GitHub personal access token")
    validate_token: bool = Field(True, description="Validate token with GitHub")


class TokenResponse(BaseModel):
    """Token information response."""

    id: int
    name: str
    scopes: list[str] = []
    created_at: datetime
    last_used_at: Optional[datetime] = None


class TokenValidation(BaseModel):
    """Token validation result."""

    valid: bool
    owner: Optional[str] = None
    scopes: list[str] = []
    error: Optional[str] = None


# Repository models
class RepositoryInfo(BaseModel):
    """Repository information."""

    full_name: str
    name: str
    owner: str
    default_branch: str
    private: bool
    description: Optional[str] = None
    clone_url: str


class BranchInfo(BaseModel):
    """Branch information."""

    name: str
    sha: str
    is_default: bool = False
    protected: bool = False


class AnalysisRequest(BaseModel):
    """Repository analysis request."""

    repository_url: str = Field(..., description="GitHub repository URL")
    branch: Optional[str] = Field(None, description="Branch to analyze")
    force_refresh: bool = Field(False, description="Force re-analysis")


class DirectoryStructure(BaseModel):
    """Directory structure info."""

    root_dir: str = ""
    pages_dir: str = ""
    tests_dir: str = ""
    fixtures_dir: str = ""
    utils_dir: str = ""


class Conventions(BaseModel):
    """Code conventions."""

    selector_strategy: str = ""
    page_object_pattern: str = ""
    import_style: str = ""
    file_naming: str = ""
    test_naming: str = ""


class PageObjectInfo(BaseModel):
    """Page object information."""

    name: str
    path: str
    class_name: str
    selectors: list[str] = []
    methods: list[str] = []


class AnalysisResponse(BaseModel):
    """Repository analysis response."""

    repo_url: str
    branch: str
    commit_sha: str
    analyzed_at: datetime
    framework: str
    language: str
    structure: DirectoryStructure
    conventions: Conventions
    page_objects: list[PageObjectInfo] = []
    from_cache: bool = False


# Generation models
class TestCaseInput(BaseModel):
    """Test case input for generation."""

    id: str = ""
    title: str
    content: str
    format: str = "traditional"
    tags: list[str] = []


class GenerationRequest(BaseModel):
    """Code generation request."""

    repository_url: str = Field(..., description="Target repository URL")
    branch: Optional[str] = Field(None, description="Target branch")
    test_cases: list[TestCaseInput] = Field(..., min_length=1, description="Test cases to generate")


class GeneratedFile(BaseModel):
    """Generated file information."""

    path: str
    content: str
    file_type: str
    change_type: str
    description: str = ""


class GenerationResponse(BaseModel):
    """Code generation response."""

    request_id: str
    success: bool
    files: list[GeneratedFile] = []
    page_objects_created: int = 0
    page_objects_modified: int = 0
    test_specs_created: int = 0
    test_specs_modified: int = 0
    fixtures_created: int = 0
    tokens_used: int = 0
    generation_time_ms: float = 0
    error: Optional[str] = None


# PR models
class FileToCommit(BaseModel):
    """File to commit in a PR."""

    path: str
    content: str
    change_type: str = "added"


class PRCreateRequest(BaseModel):
    """Pull request creation request."""

    repository_url: str = Field(..., description="Repository URL")
    base_branch: str = Field("main", description="Base branch for PR")
    title: str = Field(..., description="PR title")
    description: str = Field("", description="PR description")
    files: list[FileToCommit] = Field(..., min_length=1, description="Files to commit")
    branch_name: Optional[str] = Field(None, description="Feature branch name")
    draft: bool = Field(False, description="Create as draft PR")


class PRInfo(BaseModel):
    """Pull request information."""

    number: int
    title: str
    url: str
    state: str
    head_branch: str
    base_branch: str


class PRCreateResponse(BaseModel):
    """Pull request creation response."""

    success: bool
    pr_number: Optional[int] = None
    pr_url: Optional[str] = None
    branch_name: str = ""
    files_committed: int = 0
    error: Optional[str] = None


# Health models
class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    components: dict[str, str] = {}


# Scaffold models
class ScaffoldRequest(BaseModel):
    """Request to scaffold a new Playwright project."""

    project_name: str = Field(..., min_length=1, max_length=100, description="Project name")
    base_url: str = Field(..., description="Base URL for tests")
    package_manager: str = Field("npm", description="Package manager (npm, yarn, pnpm)")
    repository_url: str = Field(..., description="Target GitHub repository URL")
    branch_name: str = Field("main", description="Branch to push to")
    include_ci: bool = Field(True, description="Include GitHub Actions CI workflow")
    include_sample_tests: bool = Field(True, description="Include sample page objects and tests")
    include_docker: bool = Field(False, description="Include Docker support")


class ScaffoldResponse(BaseModel):
    """Scaffold operation response."""

    success: bool
    repository_url: Optional[str] = None
    branch_name: str = ""
    files_created: int = 0
    pr_url: Optional[str] = None
    pr_number: Optional[int] = None
    error: Optional[str] = None


# Error models
class ErrorResponse(BaseModel):
    """Error response."""

    detail: str
    code: Optional[str] = None
