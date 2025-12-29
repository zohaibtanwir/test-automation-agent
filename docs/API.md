# Test Automation Agent - REST API Documentation

## Overview

The Test Automation Agent provides a REST API for generating Playwright test automation code from test cases. The API uses FastAPI and includes built-in OpenAPI documentation.

### Base URL

```
http://localhost:8000/api
```

### Interactive Documentation

- **Swagger UI**: `http://localhost:8000/api/docs`
- **ReDoc**: `http://localhost:8000/api/redoc`
- **OpenAPI Spec**: `http://localhost:8000/api/openapi.json`

## Authentication

Most endpoints require a GitHub token ID to be passed in the `X-Token-ID` header. Tokens are managed through the `/api/tokens` endpoints.

```bash
curl -X GET "http://localhost:8000/api/repos" \
  -H "X-Token-ID: 1"
```

## Endpoints

### Health

#### GET /api/health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "components": {
    "database": "connected",
    "github": "available"
  }
}
```

---

### Tokens

Manage GitHub personal access tokens for repository access.

#### POST /api/tokens

Create a new GitHub token.

**Request Body:**
```json
{
  "name": "my-token",
  "token": "ghp_xxxxxxxxxxxxxxxxxxxx",
  "validate_token": true
}
```

**Response (201 Created):**
```json
{
  "id": 1,
  "name": "my-token",
  "scopes": ["repo", "read:org"],
  "created_at": "2025-01-15T10:30:00Z",
  "last_used_at": null
}
```

**Errors:**
- `400 Bad Request`: Invalid token
- `409 Conflict`: Token with this name already exists

---

#### GET /api/tokens

List all stored tokens.

**Response:**
```json
[
  {
    "id": 1,
    "name": "my-token",
    "scopes": ["repo", "read:org"],
    "created_at": "2025-01-15T10:30:00Z",
    "last_used_at": "2025-01-15T11:00:00Z"
  }
]
```

---

#### GET /api/tokens/{token_id}

Get a specific token by ID.

**Response:**
```json
{
  "id": 1,
  "name": "my-token",
  "scopes": ["repo", "read:org"],
  "created_at": "2025-01-15T10:30:00Z",
  "last_used_at": "2025-01-15T11:00:00Z"
}
```

**Errors:**
- `404 Not Found`: Token not found

---

#### DELETE /api/tokens/{token_id}

Delete a token.

**Response:** `204 No Content`

**Errors:**
- `404 Not Found`: Token not found

---

#### POST /api/tokens/{token_id}/validate

Validate a token with GitHub.

**Response:**
```json
{
  "valid": true,
  "owner": "username",
  "scopes": ["repo", "read:org"]
}
```

Or if invalid:
```json
{
  "valid": false,
  "error": "Token is expired or invalid"
}
```

---

### Repositories

Access GitHub repositories using stored tokens.

#### GET /api/repos

List repositories accessible with the token.

**Headers:**
- `X-Token-ID` (required): GitHub token ID

**Query Parameters:**
- `visibility` (optional): Filter by visibility (`public` or `private`)
- `limit` (optional): Maximum repositories to return (1-500, default: 100)

**Response:**
```json
[
  {
    "full_name": "owner/repo-name",
    "name": "repo-name",
    "owner": "owner",
    "default_branch": "main",
    "private": false,
    "description": "Repository description",
    "clone_url": "https://github.com/owner/repo-name.git"
  }
]
```

---

#### GET /api/repos/{owner}/{repo}

Get information about a specific repository.

**Headers:**
- `X-Token-ID` (required): GitHub token ID

**Response:**
```json
{
  "full_name": "owner/repo-name",
  "name": "repo-name",
  "owner": "owner",
  "default_branch": "main",
  "private": false,
  "description": "Repository description",
  "clone_url": "https://github.com/owner/repo-name.git"
}
```

---

#### GET /api/repos/{owner}/{repo}/branches

List branches in a repository.

**Headers:**
- `X-Token-ID` (required): GitHub token ID

**Query Parameters:**
- `limit` (optional): Maximum branches to return (1-500, default: 100)

**Response:**
```json
[
  {
    "name": "main",
    "sha": "abc123...",
    "is_default": true,
    "protected": true
  },
  {
    "name": "develop",
    "sha": "def456...",
    "is_default": false,
    "protected": false
  }
]
```

---

#### POST /api/repos/analyze

Analyze a repository's test automation structure.

**Headers:**
- `X-Token-ID` (required): GitHub token ID

**Request Body:**
```json
{
  "repository_url": "https://github.com/owner/repo",
  "branch": "main",
  "force_refresh": false
}
```

**Response:**
```json
{
  "repo_url": "https://github.com/owner/repo",
  "branch": "main",
  "commit_sha": "abc123...",
  "analyzed_at": "2025-01-15T10:30:00Z",
  "framework": "playwright",
  "language": "typescript",
  "structure": {
    "root_dir": "e2e",
    "pages_dir": "e2e/pages",
    "tests_dir": "e2e/tests",
    "fixtures_dir": "e2e/fixtures",
    "utils_dir": "e2e/utils"
  },
  "conventions": {
    "selector_strategy": "data-testid",
    "page_object_pattern": "class",
    "import_style": "named",
    "file_naming": "kebab-case",
    "test_naming": "describe-it"
  },
  "page_objects": [
    {
      "name": "LoginPage",
      "path": "e2e/pages/login.page.ts",
      "class_name": "LoginPage",
      "selectors": ["usernameInput", "passwordInput", "submitButton"],
      "methods": ["login", "getErrorMessage"]
    }
  ],
  "from_cache": false
}
```

---

### Generation

Generate test automation code from test cases.

#### POST /api/generate

Generate test automation code.

**Headers:**
- `X-Token-ID` (required): GitHub token ID

**Request Body:**
```json
{
  "repository_url": "https://github.com/owner/repo",
  "branch": "main",
  "test_cases": [
    {
      "id": "TC001",
      "title": "User Login",
      "content": "Given a user on the login page\nWhen they enter valid credentials\nThen they should be logged in",
      "format": "gherkin",
      "tags": ["authentication", "smoke"]
    }
  ]
}
```

**Test Case Formats:**
- `traditional`: Step-by-step format
- `gherkin`: Given/When/Then format
- `bdd`: Behavior-driven format

**Response:**
```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "success": true,
  "files": [
    {
      "path": "e2e/tests/user-login.spec.ts",
      "content": "import { test, expect } from '@playwright/test';\n...",
      "file_type": "test_spec",
      "change_type": "added",
      "description": "Test spec for user login"
    },
    {
      "path": "e2e/pages/login.page.ts",
      "content": "export class LoginPage {\n...",
      "file_type": "page_object",
      "change_type": "modified",
      "description": "Added login methods"
    }
  ],
  "page_objects_created": 0,
  "page_objects_modified": 1,
  "test_specs_created": 1,
  "test_specs_modified": 0,
  "fixtures_created": 0,
  "tokens_used": 1500,
  "generation_time_ms": 3500.5
}
```

**Errors:**
- `400 Bad Request`: Invalid request
- `404 Not Found`: Token or repository not found
- `500 Internal Server Error`: Generation failed

---

### Pull Requests

Create and manage pull requests for generated code.

#### POST /api/pr

Create a pull request with files.

**Headers:**
- `X-Token-ID` (required): GitHub token ID

**Request Body:**
```json
{
  "repository_url": "https://github.com/owner/repo",
  "base_branch": "main",
  "title": "Add test automation for user login",
  "description": "Generated Playwright tests for user login functionality",
  "files": [
    {
      "path": "e2e/tests/user-login.spec.ts",
      "content": "import { test, expect } from '@playwright/test';\n...",
      "change_type": "added"
    }
  ],
  "branch_name": "feature/add-login-tests",
  "draft": false
}
```

**Response:**
```json
{
  "success": true,
  "pr_number": 42,
  "pr_url": "https://github.com/owner/repo/pull/42",
  "branch_name": "feature/add-login-tests",
  "files_committed": 1
}
```

---

#### GET /api/pr/{owner}/{repo}

List pull requests in a repository.

**Headers:**
- `X-Token-ID` (required): GitHub token ID

**Query Parameters:**
- `state` (optional): PR state (`open`, `closed`, `all`; default: `open`)
- `limit` (optional): Maximum PRs to return (1-100, default: 30)

**Response:**
```json
[
  {
    "number": 42,
    "title": "Add test automation for user login",
    "url": "https://github.com/owner/repo/pull/42",
    "state": "open",
    "head_branch": "feature/add-login-tests",
    "base_branch": "main"
  }
]
```

---

#### GET /api/pr/{owner}/{repo}/{pr_number}

Get a specific pull request.

**Headers:**
- `X-Token-ID` (required): GitHub token ID

**Response:**
```json
{
  "number": 42,
  "title": "Add test automation for user login",
  "url": "https://github.com/owner/repo/pull/42",
  "state": "open",
  "head_branch": "feature/add-login-tests",
  "base_branch": "main"
}
```

---

## Error Handling

All errors follow a consistent format:

```json
{
  "detail": "Error message describing what went wrong",
  "code": "ERROR_CODE"
}
```

### Common HTTP Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 204 | No Content (successful deletion) |
| 400 | Bad Request - Invalid input |
| 404 | Not Found - Resource doesn't exist |
| 409 | Conflict - Resource already exists |
| 500 | Internal Server Error |

---

## Rate Limiting

The API inherits GitHub's rate limiting:
- **Authenticated requests**: 5,000 requests per hour
- **Search API**: 30 requests per minute

---

## Examples

### Complete Workflow Example

```bash
# 1. Add a GitHub token
curl -X POST "http://localhost:8000/api/tokens" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-automation-token",
    "token": "ghp_xxxxxxxxxxxxxxxxxxxx",
    "validate_token": true
  }'

# Response: {"id": 1, ...}

# 2. Analyze the repository
curl -X POST "http://localhost:8000/api/repos/analyze" \
  -H "Content-Type: application/json" \
  -H "X-Token-ID: 1" \
  -d '{
    "repository_url": "https://github.com/myorg/myrepo",
    "branch": "main"
  }'

# 3. Generate test code
curl -X POST "http://localhost:8000/api/generate" \
  -H "Content-Type: application/json" \
  -H "X-Token-ID: 1" \
  -d '{
    "repository_url": "https://github.com/myorg/myrepo",
    "branch": "main",
    "test_cases": [
      {
        "title": "User can log in successfully",
        "content": "1. Navigate to login page\n2. Enter username\n3. Enter password\n4. Click login\n5. Verify dashboard is displayed",
        "format": "traditional"
      }
    ]
  }'

# 4. Create a pull request with generated files
curl -X POST "http://localhost:8000/api/pr" \
  -H "Content-Type: application/json" \
  -H "X-Token-ID: 1" \
  -d '{
    "repository_url": "https://github.com/myorg/myrepo",
    "base_branch": "main",
    "title": "Add login test automation",
    "description": "Generated Playwright tests for login functionality",
    "files": [...],
    "draft": false
  }'
```

### Python Client Example

```python
import httpx

BASE_URL = "http://localhost:8000/api"

async def main():
    async with httpx.AsyncClient() as client:
        # Add token
        resp = await client.post(f"{BASE_URL}/tokens", json={
            "name": "my-token",
            "token": "ghp_xxx",
            "validate_token": True
        })
        token_id = resp.json()["id"]

        # Generate code
        resp = await client.post(
            f"{BASE_URL}/generate",
            headers={"X-Token-ID": str(token_id)},
            json={
                "repository_url": "https://github.com/owner/repo",
                "test_cases": [{
                    "title": "Login test",
                    "content": "User logs in with valid credentials",
                    "format": "traditional"
                }]
            }
        )
        result = resp.json()
        print(f"Generated {len(result['files'])} files")
```

---

## Configuration

The API is configured via environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DEBUG` | Enable debug mode | `false` |
| `ENVIRONMENT` | Environment name | `development` |
| `DATABASE_URL` | Database connection URL | `sqlite+aiosqlite:///./data/test_automation.db` |
| `ANTHROPIC_API_KEY` | Anthropic API key for LLM | Required for generation |
| `DEFAULT_LLM_MODEL` | LLM model to use | `claude-sonnet-4-20250514` |
| `CORS_ORIGINS` | Allowed CORS origins | `["http://localhost:3000"]` |
| `ENCRYPTION_KEY` | Key for token encryption | Auto-generated |
