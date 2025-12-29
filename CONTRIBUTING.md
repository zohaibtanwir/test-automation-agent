# Contributing to Test Automation Agent

Thank you for your interest in contributing to the Test Automation Agent! This document provides guidelines and information to help you contribute effectively.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Code Style](#code-style)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)
- [Issue Guidelines](#issue-guidelines)

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment. Please be kind and constructive in all interactions.

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 20+
- Git

### Fork and Clone

1. Fork the repository on GitHub
2. Clone your fork locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/test-automation-agent.git
   cd test-automation-agent
   ```
3. Add the upstream remote:
   ```bash
   git remote add upstream https://github.com/zohaibtanwir/test-automation-agent.git
   ```

## Development Setup

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e ".[dev]"
```

Create a `.env` file with required variables:
```env
ANTHROPIC_API_KEY=your-api-key
TOKEN_ENCRYPTION_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
DEBUG=true
```

### Frontend Setup

```bash
cd frontend
npm install
```

### Verify Setup

Run tests to ensure everything is configured correctly:

```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
```

## Making Changes

### Branch Naming

Use descriptive branch names:
- `feature/add-screenshot-analysis` - New features
- `fix/token-validation-error` - Bug fixes
- `docs/update-api-reference` - Documentation
- `refactor/simplify-generator` - Code refactoring
- `test/add-integration-tests` - Test additions

### Workflow

1. Create a new branch from `main`:
   ```bash
   git checkout main
   git pull upstream main
   git checkout -b feature/your-feature-name
   ```

2. Make your changes in small, focused commits

3. Keep your branch up to date:
   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

4. Push your branch and create a PR

## Code Style

### Python (Backend)

We use [Ruff](https://docs.astral.sh/ruff/) for linting and formatting:

```bash
cd backend

# Check linting
ruff check src/ tests/

# Fix auto-fixable issues
ruff check --fix src/ tests/

# Format code
ruff format src/ tests/
```

**Style Guidelines:**
- Use type hints for all function signatures
- Use docstrings for public functions and classes (Google style)
- Maximum line length: 100 characters
- Use `async`/`await` for I/O operations
- Use `structlog` for logging

**Example:**
```python
async def analyze_repository(
    client: GitHubClient,
    repo_url: str,
    branch: str | None = None,
) -> RepositoryAnalysis:
    """Analyze a repository's test automation structure.

    Args:
        client: GitHub client for API access
        repo_url: Full repository URL
        branch: Target branch (defaults to default branch)

    Returns:
        Analysis results containing framework, conventions, and structure

    Raises:
        GitHubNotFoundError: If repository doesn't exist
        AnalysisError: If analysis fails
    """
    logger.info("analyzing_repository", repo_url=repo_url, branch=branch)
    # Implementation...
```

### TypeScript/JavaScript (Frontend)

We use ESLint and Prettier for code quality:

```bash
cd frontend

# Check linting
npm run lint

# Type check
npm run typecheck
```

**Style Guidelines:**
- Use TypeScript for all new code
- Use functional components with hooks
- Use React Query for server state
- Use Zustand for client state
- Prefer named exports over default exports

**Example:**
```typescript
interface Props {
  tokenId: string;
  onSelect: (repo: Repository) => void;
}

export function RepoSelector({ tokenId, onSelect }: Props) {
  const { data: repos, isLoading } = useRepositories(tokenId);

  if (isLoading) {
    return <Skeleton />;
  }

  return (
    <Select onValueChange={(url) => onSelect(repos?.find(r => r.url === url)!)}>
      {repos?.map((repo) => (
        <SelectItem key={repo.url} value={repo.url}>
          {repo.fullName}
        </SelectItem>
      ))}
    </Select>
  );
}
```

## Testing

### Backend Testing

```bash
cd backend
source venv/bin/activate

# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html --cov-report=term-missing

# Run specific test file
pytest tests/unit/test_github_client.py

# Run tests matching pattern
pytest -k "test_token"

# Run with verbose output
pytest -v
```

**Test Structure:**
```
backend/tests/
├── unit/              # Unit tests (fast, isolated)
├── integration/       # Integration tests (may use mocks)
└── e2e/              # End-to-end tests (full workflows)
```

**Writing Tests:**
- Use `pytest` fixtures for setup/teardown
- Mock external services (GitHub, Anthropic API)
- Use `respx` for HTTP mocking, but note PyGithub uses `requests`
- Aim for high coverage on business logic

**Example:**
```python
import pytest
from unittest.mock import MagicMock, patch

@pytest.mark.asyncio
async def test_add_token_validates_with_github(token_service, mock_db_session):
    """Test that adding a token validates it with GitHub."""
    with patch("test_automation_agent.github.token_service.GitHubClient") as mock_client:
        mock_instance = MagicMock()
        mock_instance.validate_token.return_value = {
            "login": "testuser",
            "scopes": ["repo"]
        }
        mock_client.return_value = mock_instance

        result = await token_service.add_token(
            name="test-token",
            token="ghp_xxxx",
            validate=True
        )

        assert result.name == "test-token"
        mock_instance.validate_token.assert_called_once()
```

### Frontend Testing

```bash
cd frontend

# Run tests
npm test

# Run with coverage
npm run test:coverage

# Watch mode for development
npm run test:watch
```

**Writing Tests:**
- Use React Testing Library
- Test user interactions, not implementation details
- Mock hooks and external dependencies
- Use `jest.mock()` for module mocking

**Example:**
```typescript
import { render, screen, fireEvent } from '@testing-library/react';
import { TokenSelector } from '@/components/automation/TokenSelector';

jest.mock('@/hooks/automation/useGitHubTokens', () => ({
  useGitHubTokens: jest.fn(),
}));

describe('TokenSelector', () => {
  it('calls onChange when token is selected', () => {
    const mockOnChange = jest.fn();
    (useGitHubTokens as jest.Mock).mockReturnValue({
      tokens: [{ id: '1', name: 'test-token' }],
      isLoading: false,
    });

    render(<TokenSelector value={null} onChange={mockOnChange} />);

    fireEvent.change(screen.getByRole('combobox'), { target: { value: '1' } });

    expect(mockOnChange).toHaveBeenCalledWith('1');
  });
});
```

## Submitting Changes

### Pull Request Process

1. **Ensure tests pass:**
   ```bash
   # Backend
   cd backend && pytest

   # Frontend
   cd frontend && npm test
   ```

2. **Ensure code quality:**
   ```bash
   # Backend
   cd backend && ruff check src/ tests/ && ruff format --check src/ tests/

   # Frontend
   cd frontend && npm run lint && npm run typecheck
   ```

3. **Create a PR with:**
   - Clear title describing the change
   - Description of what and why
   - Link to related issues
   - Screenshots for UI changes

### PR Title Format

Use conventional commit style:
- `feat: add screenshot analysis feature`
- `fix: resolve token validation timeout`
- `docs: update API documentation`
- `test: add integration tests for PR creation`
- `refactor: simplify code generator`
- `chore: update dependencies`

### PR Description Template

```markdown
## Summary
Brief description of the changes.

## Changes
- List of specific changes made
- Another change

## Testing
- How the changes were tested
- New tests added

## Related Issues
Fixes #123
```

## Issue Guidelines

### Bug Reports

Include:
- Clear description of the issue
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python/Node version)
- Error messages or logs

### Feature Requests

Include:
- Clear description of the feature
- Use case / motivation
- Proposed implementation (optional)
- Alternatives considered

### Labels

- `bug` - Something isn't working
- `enhancement` - New feature request
- `documentation` - Documentation improvements
- `good first issue` - Good for newcomers
- `help wanted` - Extra attention needed

## Questions?

If you have questions about contributing, feel free to:
- Open a GitHub Discussion
- Create an issue with the `question` label

Thank you for contributing!
