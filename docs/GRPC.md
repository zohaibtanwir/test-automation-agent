# Test Automation Agent - gRPC API Documentation

## Overview

The Test Automation Agent provides a gRPC API for generating Playwright test automation code. This is the primary API used by the frontend application for real-time communication.

### Server Configuration

- **Default Port**: 50051
- **Protocol**: HTTP/2 (gRPC native)
- **Proto Package**: `testautomation.v1`

### Proto Definition Location

```
protos/test_automation.proto
```

## Service Definition

```protobuf
service TestAutomationService {
  // Core operations
  rpc GenerateAutomation(GenerateAutomationRequest) returns (GenerateAutomationResponse);
  rpc ScaffoldProject(ScaffoldProjectRequest) returns (ScaffoldProjectResponse);
  rpc AnalyzeRepository(AnalyzeRepositoryRequest) returns (AnalyzeRepositoryResponse);
  rpc ListBranches(ListBranchesRequest) returns (ListBranchesResponse);
  rpc CreatePullRequest(CreatePullRequestRequest) returns (CreatePullRequestResponse);
  rpc GetHistory(GetHistoryRequest) returns (GetHistoryResponse);

  // Token management
  rpc AddGitHubToken(AddTokenRequest) returns (AddTokenResponse);
  rpc ListGitHubTokens(ListTokensRequest) returns (ListTokensResponse);
  rpc DeleteGitHubToken(DeleteTokenRequest) returns (DeleteTokenResponse);
  rpc ValidateGitHubToken(ValidateTokenRequest) returns (ValidateTokenResponse);

  // Repository operations
  rpc ListRepositories(ListRepositoriesRequest) returns (ListRepositoriesResponse);

  // Screenshot analysis
  rpc AnalyzeScreenshots(AnalyzeScreenshotsRequest) returns (AnalyzeScreenshotsResponse);

  // Health check
  rpc HealthCheck(HealthCheckRequest) returns (HealthCheckResponse);
}
```

## RPC Methods

### GenerateAutomation

Generate Playwright test automation code from test cases.

**Request:**
```protobuf
message GenerateAutomationRequest {
  string request_id = 1;                    // Unique request identifier
  repeated TestCase test_cases = 2;         // Test cases to generate code for
  string test_case_source_id = 3;           // Optional source ID
  string github_token_id = 4;               // GitHub token ID for repository access
  string repository_url = 5;                // Target repository URL
  string base_branch = 6;                   // Base branch name
  string feature_branch = 7;                // Feature branch for PR
  bool create_new_branch = 8;               // Whether to create a new branch
  repeated Screenshot screenshots = 9;      // Optional screenshots for UI analysis
  GenerationOptions options = 10;           // Generation options
}
```

**Response:**
```protobuf
message GenerateAutomationResponse {
  string request_id = 1;
  bool success = 2;
  repeated GeneratedFile files = 3;         // Generated files
  ValidationResult validation = 4;          // Code validation results
  PullRequestInfo pull_request = 5;         // PR info if created
  string zip_download_url = 6;              // Download URL for zip
  string history_id = 7;                    // History entry ID
  GenerationMetadata metadata = 8;          // Generation metrics
  string error = 9;                         // Error message if failed
}
```

**Example (Python):**
```python
import grpc
from protos import test_automation_pb2, test_automation_pb2_grpc

async with grpc.aio.insecure_channel('localhost:50051') as channel:
    stub = test_automation_pb2_grpc.TestAutomationServiceStub(channel)

    request = test_automation_pb2.GenerateAutomationRequest(
        request_id="gen-001",
        github_token_id="1",
        repository_url="https://github.com/owner/repo",
        base_branch="main",
        test_cases=[
            test_automation_pb2.TestCase(
                id="TC001",
                title="User Login Test",
                format="gherkin",
                content="Given a user on login page\nWhen they enter credentials\nThen they are logged in",
                tags=["auth", "smoke"]
            )
        ],
        options=test_automation_pb2.GenerationOptions(
            use_test_data_agent=False,
            create_pr=True,
            selector_strategy="data-testid"
        )
    )

    response = await stub.GenerateAutomation(request)
    print(f"Generated {len(response.files)} files")
```

---

### AnalyzeRepository

Analyze a repository's test automation structure and conventions.

**Request:**
```protobuf
message AnalyzeRepositoryRequest {
  string request_id = 1;
  string github_token_id = 2;
  string repository_url = 3;
  string branch = 4;                        // Optional branch (defaults to default branch)
  bool force_refresh = 5;                   // Force re-analysis (bypass cache)
}
```

**Response:**
```protobuf
message AnalyzeRepositoryResponse {
  string request_id = 1;
  bool success = 2;
  bool from_cache = 3;                      // Whether result was from cache
  RepositoryAnalysis analysis = 4;
  string error = 5;
}
```

**RepositoryAnalysis Structure:**
```protobuf
message RepositoryAnalysis {
  string repo_url = 1;
  string branch = 2;
  string commit_sha = 3;
  string analyzed_at = 4;
  string framework = 5;                     // 'playwright', 'cypress', 'unknown'
  string language = 6;                      // 'typescript', 'javascript'
  DirectoryStructure structure = 7;
  repeated PageObjectInfo page_objects = 8;
  Conventions conventions = 9;
  CodeSamples samples = 10;
}
```

**Example:**
```python
request = test_automation_pb2.AnalyzeRepositoryRequest(
    request_id="analyze-001",
    github_token_id="1",
    repository_url="https://github.com/owner/repo",
    branch="main",
    force_refresh=False
)

response = await stub.AnalyzeRepository(request)
if response.success:
    print(f"Framework: {response.analysis.framework}")
    print(f"Language: {response.analysis.language}")
    print(f"Page Objects: {len(response.analysis.page_objects)}")
```

---

### ListBranches

List branches for a repository.

**Request:**
```protobuf
message ListBranchesRequest {
  string github_token_id = 1;
  string repository_url = 2;
}
```

**Response:**
```protobuf
message ListBranchesResponse {
  repeated BranchInfo branches = 1;
  string error = 2;
}

message BranchInfo {
  string name = 1;
  string commit_sha = 2;
  bool is_default = 3;
  bool has_cached_analysis = 4;
}
```

---

### CreatePullRequest

Create a pull request with generated files.

**Request:**
```protobuf
message CreatePullRequestRequest {
  string request_id = 1;
  string github_token_id = 2;
  string repository_url = 3;
  string base_branch = 4;
  string feature_branch = 5;
  string title = 6;
  string description = 7;
  repeated GeneratedFile files = 8;
}
```

**Response:**
```protobuf
message CreatePullRequestResponse {
  bool success = 1;
  PullRequestInfo pull_request = 2;
  string zip_download_url = 3;
  string error = 4;
}

message PullRequestInfo {
  bool created = 1;
  string url = 2;
  int32 number = 3;
  string branch = 4;
  string error = 5;
}
```

---

### Token Management

#### AddGitHubToken

**Request:**
```protobuf
message AddTokenRequest {
  string name = 1;
  string token = 2;                         // GitHub personal access token
}
```

**Response:**
```protobuf
message AddTokenResponse {
  bool success = 1;
  string token_id = 2;
  repeated string scopes = 3;
  string error = 4;
}
```

#### ListGitHubTokens

**Request:** Empty message

**Response:**
```protobuf
message ListTokensResponse {
  repeated TokenInfo tokens = 1;
}

message TokenInfo {
  string id = 1;
  string name = 2;
  repeated string scopes = 3;
  string created_at = 4;
  string last_used_at = 5;
}
```

#### DeleteGitHubToken

**Request:**
```protobuf
message DeleteTokenRequest {
  string token_id = 1;
}
```

**Response:**
```protobuf
message DeleteTokenResponse {
  bool success = 1;
  string error = 2;
}
```

#### ValidateGitHubToken

**Request:**
```protobuf
message ValidateTokenRequest {
  string token_id = 1;
}
```

**Response:**
```protobuf
message ValidateTokenResponse {
  bool success = 1;
  bool valid = 2;
  string owner = 3;
  repeated string scopes = 4;
  string error = 5;
}
```

---

### ListRepositories

List repositories accessible with a token.

**Request:**
```protobuf
message ListRepositoriesRequest {
  string github_token_id = 1;
  string visibility = 2;                    // 'all', 'public', 'private'
  int32 limit = 3;                          // Default: 100
}
```

**Response:**
```protobuf
message ListRepositoriesResponse {
  repeated RepositoryInfo repositories = 1;
  string error = 2;
}

message RepositoryInfo {
  string full_name = 1;
  string name = 2;
  string owner = 3;
  string default_branch = 4;
  bool private = 5;
  string description = 6;
  string url = 7;
  string clone_url = 8;
}
```

---

### AnalyzeScreenshots

Analyze screenshots using Claude Vision for UI element detection.

**Request:**
```protobuf
message AnalyzeScreenshotsRequest {
  string request_id = 1;
  repeated Screenshot screenshots = 2;
  repeated string test_steps = 3;           // Optional test steps to map to elements
}

message Screenshot {
  string filename = 1;
  bytes image_data = 2;                     // Raw image bytes
  string description = 3;
}
```

**Response:**
```protobuf
message AnalyzeScreenshotsResponse {
  string request_id = 1;
  bool success = 2;
  repeated ScreenshotAnalysisResult results = 3;
  int32 total_tokens_used = 4;
  string error = 5;
}

message ScreenshotAnalysisResult {
  string filename = 1;
  int32 width = 2;
  int32 height = 3;
  string page_title = 4;
  string page_description = 5;
  string detected_page_type = 6;
  repeated UIElementInfo elements = 7;
  repeated TestStepMappingInfo step_mappings = 8;
  string analysis_notes = 9;
  int32 tokens_used = 10;
}
```

**UIElementInfo:**
```protobuf
message UIElementInfo {
  string element_type = 1;                  // button, input, link, etc.
  string text = 2;
  string placeholder = 3;
  string aria_label = 4;
  string description = 5;
  bool is_interactive = 6;
  string state = 7;                         // enabled, disabled, checked, etc.
  repeated SuggestedSelectorInfo selectors = 8;
}

message SuggestedSelectorInfo {
  string selector_type = 1;                 // data-testid, role, text, label, css
  string value = 2;
  float confidence = 3;                     // 0.0 - 1.0
  string playwright_code = 4;               // e.g., "page.getByRole('button', { name: 'Submit' })"
}
```

---

### HealthCheck

Check service health.

**Request:** Empty message

**Response:**
```protobuf
message HealthCheckResponse {
  string status = 1;                        // "healthy" or "unhealthy"
  map<string, string> components = 2;       // Component statuses
}
```

---

## Message Types Reference

### TestCase
```protobuf
message TestCase {
  string id = 1;
  string title = 2;
  string format = 3;                        // 'gherkin' or 'traditional'
  string content = 4;
  repeated string tags = 5;
}
```

### GeneratedFile
```protobuf
message GeneratedFile {
  string path = 1;
  string content = 2;
  string change_type = 3;                   // 'new' or 'modified'
  string description = 4;
}
```

### GenerationOptions
```protobuf
message GenerationOptions {
  bool use_test_data_agent = 1;
  bool create_pr = 2;
  string selector_strategy = 3;             // 'data-testid', 'role', 'text'
}
```

### GenerationMetadata
```protobuf
message GenerationMetadata {
  string llm_provider = 1;                  // e.g., "anthropic"
  int32 tokens_used = 2;
  float generation_time_ms = 3;
  int32 test_count = 4;
  int32 files_created = 5;
  int32 files_modified = 6;
}
```

### Conventions
```protobuf
message Conventions {
  string selector_strategy = 1;             // data-testid, role, text, css
  string page_object_pattern = 2;           // class, function
  string import_style = 3;                  // named, default
  string file_naming = 4;                   // kebab-case, camelCase, etc.
  string test_naming = 5;                   // describe-it, test
}
```

### DirectoryStructure
```protobuf
message DirectoryStructure {
  string root_dir = 1;                      // e.g., "e2e"
  string pages_dir = 2;                     // e.g., "e2e/pages"
  string tests_dir = 3;                     // e.g., "e2e/tests"
  string fixtures_dir = 4;                  // e.g., "e2e/fixtures"
  string utils_dir = 5;                     // e.g., "e2e/utils"
}
```

---

## Error Handling

All RPC methods return a response with `success` and `error` fields:

```protobuf
message SomeResponse {
  bool success = 1;
  // ... other fields
  string error = 9;
}
```

Common error scenarios:
- **Token not found**: Invalid or deleted github_token_id
- **Repository not found**: Invalid repository URL or insufficient permissions
- **API key not configured**: Missing ANTHROPIC_API_KEY environment variable
- **GitHub client error**: Rate limiting, network issues, or API errors

---

## Client Examples

### Python (grpcio)

```python
import asyncio
import grpc
from protos import test_automation_pb2, test_automation_pb2_grpc

async def main():
    async with grpc.aio.insecure_channel('localhost:50051') as channel:
        stub = test_automation_pb2_grpc.TestAutomationServiceStub(channel)

        # Health check
        health = await stub.HealthCheck(test_automation_pb2.HealthCheckRequest())
        print(f"Status: {health.status}")

        # Add token
        token_resp = await stub.AddGitHubToken(test_automation_pb2.AddTokenRequest(
            name="my-token",
            token="ghp_xxxxxxxxxxxx"
        ))
        print(f"Token ID: {token_resp.token_id}")

        # List repos
        repos_resp = await stub.ListRepositories(test_automation_pb2.ListRepositoriesRequest(
            github_token_id=token_resp.token_id,
            limit=10
        ))
        for repo in repos_resp.repositories:
            print(f"- {repo.full_name}")

asyncio.run(main())
```

### TypeScript (grpc-web)

```typescript
import { TestAutomationServiceClient } from './protos/test_automation_grpc_web_pb';
import * as pb from './protos/test_automation_pb';

const client = new TestAutomationServiceClient('http://localhost:8080');

// List tokens
const request = new pb.ListTokensRequest();
client.listGitHubTokens(request, {}, (err, response) => {
  if (err) {
    console.error(err);
    return;
  }
  response.getTokensList().forEach(token => {
    console.log(`Token: ${token.getName()} (${token.getId()})`);
  });
});
```

---

## Generating Client Code

### Python
```bash
pip install grpcio grpcio-tools
python -m grpc_tools.protoc \
  -I protos \
  --python_out=backend/src/test_automation_agent/proto \
  --grpc_python_out=backend/src/test_automation_agent/proto \
  protos/test_automation.proto
```

### TypeScript (grpc-web)
```bash
protoc \
  -I protos \
  --js_out=import_style=commonjs:frontend/src/protos \
  --grpc-web_out=import_style=typescript,mode=grpcwebtext:frontend/src/protos \
  protos/test_automation.proto
```

### Go
```bash
protoc \
  -I protos \
  --go_out=paths=source_relative:. \
  --go-grpc_out=paths=source_relative:. \
  protos/test_automation.proto
```

---

## Configuration

Environment variables for the gRPC server:

| Variable | Description | Default |
|----------|-------------|---------|
| `GRPC_PORT` | gRPC server port | `50051` |
| `ANTHROPIC_API_KEY` | Anthropic API key for LLM | Required |
| `DEFAULT_LLM_MODEL` | LLM model to use | `claude-sonnet-4-20250514` |
| `DATABASE_URL` | Database connection URL | `sqlite+aiosqlite:///./data/test_automation.db` |
