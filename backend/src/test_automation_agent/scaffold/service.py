"""Scaffold service for creating new Playwright projects."""

import structlog
from dataclasses import dataclass

from test_automation_agent.github.client import GitHubClient
from test_automation_agent.scaffold.templates import ProjectTemplates

logger = structlog.get_logger(__name__)


@dataclass
class ScaffoldResult:
    """Result of scaffolding operation."""

    success: bool
    files_created: int = 0
    branch_name: str = ""
    pr_url: str | None = None
    pr_number: int | None = None
    error: str | None = None


@dataclass
class ScaffoldConfig:
    """Configuration for scaffolding."""

    project_name: str
    base_url: str
    package_manager: str = "npm"
    include_ci: bool = True
    include_sample_tests: bool = True
    include_docker: bool = False


class ScaffoldService:
    """Service for scaffolding new Playwright projects."""

    def __init__(self, github_client: GitHubClient):
        self.client = github_client
        self.templates = ProjectTemplates()

    def scaffold(
        self,
        repository_url: str,
        config: ScaffoldConfig,
        branch_name: str = "main",
        create_pr: bool = False,
    ) -> ScaffoldResult:
        """Scaffold a new Playwright project in the repository.

        Args:
            repository_url: GitHub repository URL
            config: Scaffold configuration
            branch_name: Branch to push to
            create_pr: Whether to create a PR instead of pushing directly

        Returns:
            ScaffoldResult with operation details
        """
        try:
            # Parse repository URL
            full_name = self._parse_repo_url(repository_url)
            logger.info(
                "Scaffolding project",
                repo=full_name,
                project_name=config.project_name,
            )

            # Generate all files
            files = self._generate_files(config)
            logger.info("Generated scaffold files", count=len(files))

            # Get repo info
            repo_info = self.client.get_repository(full_name)
            default_branch = repo_info.default_branch

            # Determine target branch
            target_branch = branch_name if branch_name else default_branch
            feature_branch = f"scaffold/{config.project_name}" if create_pr else target_branch

            # Create branch if needed for PR
            if create_pr and feature_branch != default_branch:
                try:
                    self.client.create_branch(full_name, feature_branch, default_branch)
                    logger.info("Created feature branch", branch=feature_branch)
                except Exception as e:
                    # Branch might already exist, try to continue
                    logger.warning("Could not create branch, may already exist", error=str(e))

            # Commit files one by one (files is now a list of tuples)
            files_created = 0
            failed_files = []
            for file_path, content in files:
                try:
                    self.client.create_or_update_file(
                        full_name=full_name,
                        path=file_path,
                        content=content,
                        message=f"Add {file_path}",
                        branch=feature_branch,
                    )
                    files_created += 1
                    logger.debug("Created file", path=file_path)
                except Exception as e:
                    logger.warning("Failed to create file, continuing", path=file_path, error=str(e))
                    failed_files.append(file_path)

            result = ScaffoldResult(
                success=True,
                files_created=files_created,
                branch_name=feature_branch,
            )

            # Create PR if requested
            if create_pr:
                pr_info = self.client.create_pull_request(
                    full_name=full_name,
                    title=f"Scaffold Playwright project: {config.project_name}",
                    body=self._generate_pr_description(config, files),
                    head=feature_branch,
                    base=default_branch,
                )
                result.pr_url = pr_info.html_url
                result.pr_number = pr_info.number
                logger.info("Created PR", pr_number=result.pr_number)

            logger.info(
                "Scaffold complete",
                files_created=files_created,
                branch=feature_branch,
            )

            return result

        except Exception as e:
            logger.error("Scaffold failed", error=str(e))
            return ScaffoldResult(
                success=False,
                error=str(e),
            )

    def _parse_repo_url(self, url: str) -> str:
        """Parse full_name (owner/repo) from GitHub URL."""
        url = url.rstrip("/")
        if url.endswith(".git"):
            url = url[:-4]

        if "github.com" in url:
            parts = url.split("github.com/")[-1].split("/")
            if len(parts) >= 2:
                return f"{parts[0]}/{parts[1]}"

        raise ValueError(f"Invalid GitHub repository URL: {url}")

    def _generate_files(self, config: ScaffoldConfig) -> list[tuple[str, str]]:
        """Generate all scaffold files in correct order.

        Returns files as a list of tuples to maintain ordering.
        Root files first, then nested directories.
        """
        files = []

        # Root config files first (no directories needed)
        files.append(("package.json", self.templates.package_json(
            config.project_name, config.package_manager
        )))
        files.append(("playwright.config.ts", self.templates.playwright_config(config.base_url)))
        files.append(("tsconfig.json", self.templates.tsconfig()))
        files.append(("eslint.config.mjs", self.templates.eslint_config()))
        files.append((".prettierrc", self.templates.prettier_config()))
        files.append((".gitignore", self.templates.gitignore()))
        files.append(("README.md", self.templates.readme(config.project_name, config.base_url)))

        # src/utils first (creates src directory)
        files.append(("src/utils/.gitkeep", ""))

        # src/pages (directory already exists after utils)
        files.append(("src/pages/BasePage.ts", self.templates.base_page()))
        files.append(("src/pages/index.ts", self.templates.pages_index()))

        # src/fixtures
        files.append(("src/fixtures/auth.fixture.ts", self.templates.auth_fixture()))

        if config.include_sample_tests:
            files.append(("src/pages/LoginPage.ts", self.templates.sample_login_page(config.base_url)))
            files.append(("src/pages/HomePage.ts", self.templates.sample_home_page()))
            files.append(("tests/login.spec.ts", self.templates.sample_login_test()))
            files.append(("tests/home.spec.ts", self.templates.sample_home_test()))

        # GitHub Actions - create .github directory first
        if config.include_ci:
            # Create a placeholder to ensure .github directory exists
            files.append((".github/.gitkeep", ""))
            files.append((".github/workflows/playwright.yml", self.templates.github_actions_workflow(
                config.package_manager
            )))

        if config.include_docker:
            files.append(("Dockerfile", self.templates.dockerfile()))
            files.append(("docker-compose.yml", self.templates.docker_compose()))

        return files

    def _generate_pr_description(self, config: ScaffoldConfig, files: list[tuple[str, str]]) -> str:
        """Generate PR description."""
        file_list = "\n".join(f"- `{f[0]}`" for f in sorted(files, key=lambda x: x[0]))

        features = []
        if config.include_sample_tests:
            features.append("Sample page objects and tests")
        if config.include_ci:
            features.append("GitHub Actions CI workflow")
        if config.include_docker:
            features.append("Docker support")

        features_text = "\n".join(f"- {f}" for f in features) if features else "- Base configuration only"

        return f"""## Scaffold Playwright Project

This PR sets up a new Playwright E2E test automation project.

### Configuration
- **Project Name:** {config.project_name}
- **Base URL:** {config.base_url}
- **Package Manager:** {config.package_manager}

### Features Included
{features_text}

### Files Created
{file_list}

### Getting Started

```bash
# Install dependencies
{config.package_manager} install

# Install browsers
npx playwright install

# Run tests
{config.package_manager} test
```

---
Generated with Test Automation Agent
"""
