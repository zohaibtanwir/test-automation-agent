# Test Automation Agent - PRD

## Overview

The Test Automation Agent generates executable Playwright test scripts from test cases. It integrates with existing Git repositories, analyzes code patterns, generates tests that match existing conventions, and creates pull requests with the generated code.

**Key Capability:** Transforms human-readable test cases into production-ready, executable automation code that fits seamlessly into existing codebases.

---

## Standalone Development Approach

> **⚠️ Important:** This agent is being developed as a **standalone project** to avoid disrupting ongoing demos of the QA Platform. After demos conclude, this will be merged into the main `qa-platform` monorepo.

| Aspect | Standalone (Now) | After Merge |
|--------|------------------|-------------|
| Location | `/Users/zohaibtanwir/projects/test-automation-agent/` | `qa-platform/agents/test-automation-agent/` |
| Repository | `zohaibtanwir/test-automation-agent` | `zohaibtanwir/agentic-qi` |
| Frontend | Separate Next.js app | Moved to `qa-platform/frontend/src/app/automation/` |
| Database | SQLite (local) | Shared PostgreSQL with other agents |
| Protos | Copied into project | Symlinked from `qa-platform/protos/` |
| Envoy | Not needed (direct calls) | Added to qa-platform Envoy config |

See [Merge Guide](#merge-guide) at the end of this document for detailed merge instructions.

---

## Project Info

| Item | Value |
|------|-------|
| Location | `/Users/zohaibtanwir/projects/test-automation-agent/` |
| GitHub Repo | `zohaibtanwir/test-automation-agent` |
| Language | Python 3.11+ |
| Framework | gRPC (grpcio) + FastAPI (health endpoints) |
| Frontend | Next.js 14 (separate app in `frontend/`) |
| Database | SQLite (standalone) → PostgreSQL (after merge) |
| Default LLM | Claude Sonnet 4 (`claude-sonnet-4-20250514`) |
| Vision Model | Claude Sonnet 4 (for screenshot analysis) |
| gRPC Port | 9005 |
| HTTP Port | 8095 |

---

## UI Implementation

> **Note:** This PRD covers backend architecture, gRPC service definition, and system design. 
> For detailed frontend specifications including components, state management, API routes, 
> TypeScript types, and dummy data, see: `test_automation_agent_ui_prd.md`
> 
> The UI mockups in this document are conceptual wireframes. The UI PRD contains 
> implementation-ready specifications.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       TEST AUTOMATION AGENT                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  INPUTS                                                                      │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐       │
│  │ Test Cases   │ │ Screenshots  │ │ GitHub Token │ │ Repo + Branch│       │
│  │ (Gherkin/    │ │ (Optional,   │ │ (from saved  │ │ (user        │       │
│  │ Traditional) │ │ multiple)    │ │ tokens)      │ │ selects)     │       │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────┘ └──────┬───────┘       │
│         │                │                │                │                │
│         └────────────────┴────────────────┴────────────────┘                │
│                                   │                                          │
│                                   ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      REPOSITORY CONNECTOR                              │  │
│  │                                                                        │  │
│  │  • Authenticate with GitHub API                                       │  │
│  │  • Clone/fetch repository (shallow)                                   │  │
│  │  • List branches                                                       │  │
│  │  • Create branches                                                     │  │
│  │  • Check cache validity (compare commit SHA)                          │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                   │                                          │
│                                   ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                        CODE ANALYZER                                   │  │
│  │                                                                        │  │
│  │  • Detect framework (Playwright/Cypress/etc)                          │  │
│  │  • Map directory structure                                            │  │
│  │  • Extract existing page objects (name, path, methods, selectors)    │  │
│  │  • Learn conventions (naming, imports, selector strategy)            │  │
│  │  • Cache analysis per repo+branch                                     │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                   │                                          │
│                                   ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      SCREENSHOT ANALYZER                               │  │
│  │                        (Vision Model)                                  │  │
│  │                                                                        │  │
│  │  • Identify UI elements (buttons, inputs, labels)                    │  │
│  │  • Extract text content and placeholders                             │  │
│  │  • Suggest selectors (data-testid, role, text)                       │  │
│  │  • Map elements to test case steps                                    │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                   │                                          │
│                                   ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    TEST DATA INTEGRATION                               │  │
│  │                    (Calls QA Platform Agent)                           │  │
│  │                                                                        │  │
│  │  • Query Test Data Agent for available schemas                        │  │
│  │  • Extract data requirements from test cases                          │  │
│  │  • Generate test data fixtures via Test Data Agent                    │  │
│  │  • Connects to: localhost:9091 (QA Platform must be running)         │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                   │                                          │
│                                   ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                       CODE GENERATOR                                   │  │
│  │                                                                        │  │
│  │  ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐      │  │
│  │  │ Page Object Gen  │ │ Test Spec Gen    │ │ Fixture Gen      │      │  │
│  │  │                  │ │                  │ │                  │      │  │
│  │  │ • New pages      │ │ • Test methods   │ │ • Test data      │      │  │
│  │  │ • Add to existing│ │ • Assertions     │ │ • Auth fixtures  │      │  │
│  │  │ • Match patterns │ │ • Setup/teardown │ │ • From TDA       │      │  │
│  │  └──────────────────┘ └──────────────────┘ └──────────────────┘      │  │
│  │                                                                        │  │
│  │  Decision Engine:                                                      │  │
│  │  • Does PageObject exist? → Reuse or extend                           │  │
│  │  • Does spec file exist? → Add test or create new                     │  │
│  │  • Match existing conventions automatically                           │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                   │                                          │
│                                   ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                       CODE VALIDATOR                                   │  │
│  │                                                                        │  │
│  │  • TypeScript compilation check                                       │  │
│  │  • ESLint validation                                                  │  │
│  │  • Import resolution verification                                     │  │
│  │  • Return errors with line numbers for fixing                        │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                   │                                          │
│                                   ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                       COMMIT MANAGER                                   │  │
│  │                                                                        │  │
│  │  • Create feature branch                                              │  │
│  │  • Apply file changes (add new, modify existing)                     │  │
│  │  • Commit with descriptive message                                    │  │
│  │  • Push to remote                                                     │  │
│  │  • Create Pull Request with description                              │  │
│  │  • Fallback: Generate ZIP if PR fails                                │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                   │                                          │
│                                   ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                       AUDIT LOGGER                                     │  │
│  │                                                                        │  │
│  │  • Track all generation requests                                      │  │
│  │  • Store: test cases used, files generated, PR created               │  │
│  │  • Timestamp and user association                                     │  │
│  │  • Enable history browsing                                            │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Integration with QA Platform Agents

This standalone agent connects to running QA Platform agents:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    STANDALONE ←→ QA PLATFORM INTEGRATION                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  STANDALONE PROJECT                      QA PLATFORM (must be running)      │
│  /projects/test-automation-agent/        /projects/qa_platform/             │
│                                                                              │
│  ┌─────────────────────────┐            ┌─────────────────────────┐        │
│  │  Test Automation Agent  │            │  Test Data Agent        │        │
│  │  :9005 (gRPC)           │───────────▶│  :9091 (gRPC)           │        │
│  │  :8095 (HTTP)           │            │  :8081 (HTTP)           │        │
│  │  :3000 (Frontend)       │            └─────────────────────────┘        │
│  └─────────────────────────┘                                                │
│            │                             ┌─────────────────────────┐        │
│            │                             │  eCommerce Domain Agent │        │
│            └────────────────────────────▶│  :9002 (gRPC)           │        │
│                 (optional)               │  :8082 (HTTP)           │        │
│                                          └─────────────────────────┘        │
│                                                                              │
│  Prerequisites:                                                             │
│  1. QA Platform agents must be running                                      │
│  2. Test Data Agent accessible at localhost:9091                           │
│  3. (Optional) eCommerce Domain Agent at localhost:9002                    │
│                                                                              │
│  Configuration (.env):                                                      │
│  TEST_DATA_AGENT_HOST=localhost                                            │
│  TEST_DATA_AGENT_PORT=9091                                                 │
│  DOMAIN_AGENT_HOST=localhost                                               │
│  DOMAIN_AGENT_PORT=9002                                                    │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Entry Points

The agent can be accessed in two ways:

### 1. Standalone Page (`/automation`)

Direct access to generate automation scripts with full configuration options.

### 2. From Test Cases Agent (After Merge)

Button on Test Cases output: **"Generate Automation Scripts"** - Pre-fills test cases.

> **Note:** This integration will be available after merging into QA Platform.

---

## Directory Structure (Standalone)

```
/Users/zohaibtanwir/projects/test-automation-agent/
├── README.md
├── docker-compose.yml              # Standalone services
├── .env.example
├── .gitignore
│
├── protos/                          # COPIED from qa-platform (not symlinked)
│   ├── test_automation.proto        # New - this agent's service
│   ├── test_data.proto              # Copied - for calling Test Data Agent
│   └── domain.proto                 # Copied - for calling Domain Agent
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── requirements.txt
│   │
│   └── src/
│       └── test_automation_agent/
│           ├── __init__.py
│           ├── main.py
│           ├── config.py
│           │
│           ├── proto/               # Generated protobuf code
│           │
│           ├── server/
│           │   ├── __init__.py
│           │   ├── grpc_server.py
│           │   └── health.py
│           │
│           ├── github/
│           │   ├── __init__.py
│           │   ├── client.py        # GitHub API client
│           │   ├── token_manager.py # Encrypted token storage
│           │   └── repository.py    # Clone, branch, push operations
│           │
│           ├── analyzer/
│           │   ├── __init__.py
│           │   ├── repo_analyzer.py # Analyze repo structure
│           │   ├── code_parser.py   # Parse TypeScript/JS files
│           │   ├── pattern_detector.py
│           │   └── cache.py         # Analysis caching
│           │
│           ├── screenshot/
│           │   ├── __init__.py
│           │   └── analyzer.py      # Vision model for screenshots
│           │
│           ├── generator/
│           │   ├── __init__.py
│           │   ├── engine.py        # Main generation orchestrator
│           │   ├── page_object_gen.py
│           │   ├── test_spec_gen.py
│           │   ├── fixture_gen.py
│           │   └── scaffold.py      # Scaffold new projects
│           │
│           ├── validator/
│           │   ├── __init__.py
│           │   ├── typescript.py    # TypeScript compilation
│           │   ├── eslint.py        # ESLint validation
│           │   └── imports.py       # Import resolution
│           │
│           ├── llm/
│           │   ├── __init__.py
│           │   ├── base.py
│           │   ├── router.py
│           │   ├── anthropic_client.py
│           │   ├── openai_client.py
│           │   └── gemini_client.py
│           │
│           ├── prompts/
│           │   ├── __init__.py
│           │   ├── page_object.py
│           │   ├── test_spec.py
│           │   ├── screenshot_analysis.py
│           │   └── data_extraction.py
│           │
│           ├── clients/
│           │   ├── __init__.py
│           │   ├── test_data_agent.py   # gRPC client to TDA
│           │   └── domain_agent.py      # gRPC client to Domain Agent
│           │
│           ├── db/
│           │   ├── __init__.py
│           │   ├── database.py      # SQLite connection
│           │   ├── models.py        # SQLAlchemy models
│           │   └── migrations/      # Alembic migrations
│           │
│           ├── audit/
│           │   ├── __init__.py
│           │   └── history.py       # History tracking
│           │
│           └── utils/
│               ├── __init__.py
│               ├── encryption.py    # Token encryption
│               └── logging.py
│
├── frontend/                        # Separate Next.js app
│   ├── Dockerfile
│   ├── package.json
│   ├── next.config.js
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   │
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx             # Redirects to /automation
│   │   │   ├── automation/
│   │   │   │   ├── page.tsx         # Main generator
│   │   │   │   ├── loading.tsx
│   │   │   │   ├── history/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── scaffold/
│   │   │   │       └── page.tsx
│   │   │   ├── settings/
│   │   │   │   └── github-tokens/
│   │   │   │       └── page.tsx
│   │   │   └── api/                 # BFF routes
│   │   │       ├── github/
│   │   │       │   ├── tokens/
│   │   │       │   ├── repos/
│   │   │       │   └── branches/
│   │   │       └── automation/
│   │   │           ├── generate/
│   │   │           ├── analyze/
│   │   │           ├── pr/
│   │   │           ├── history/
│   │   │           └── scaffold/
│   │   │
│   │   ├── components/
│   │   │   └── automation/          # All automation components
│   │   │
│   │   ├── hooks/
│   │   │   └── automation/          # React Query hooks
│   │   │
│   │   ├── stores/
│   │   │   └── automationStore.ts   # Zustand store
│   │   │
│   │   └── lib/
│   │       └── automation/
│   │           ├── types.ts
│   │           ├── dummy-data.ts
│   │           ├── validation.ts
│   │           └── utils.ts
│   │
│   └── public/
│
├── tests/
│   ├── backend/
│   │   ├── conftest.py
│   │   ├── unit/
│   │   └── integration/
│   └── frontend/
│       └── components/
│
├── scripts/
│   ├── generate_protos.sh           # Generate Python/TS from protos
│   ├── start_dev.sh                 # Start backend + frontend
│   └── prepare_merge.sh             # Prepare files for merge to qa-platform
│
└── docs/
    ├── PRD.md                       # This file
    ├── UI_PRD.md
    ├── TASKS.md
    └── MERGE_GUIDE.md
```

---

## Database (SQLite - Standalone)

### Why SQLite for Standalone

- Zero configuration
- Single file, easy to backup/move
- Sufficient for single-user development
- Easy migration to PostgreSQL later

### Database Location

```
/Users/zohaibtanwir/projects/test-automation-agent/data/
└── test_automation.db
```

### Schema

```sql
-- GitHub Tokens (encrypted)
CREATE TABLE github_tokens (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT 'default',
    name TEXT NOT NULL,
    token_encrypted BLOB NOT NULL,
    scopes TEXT,  -- JSON array
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used_at TIMESTAMP
);

-- Repository Analysis Cache
CREATE TABLE repo_analysis_cache (
    id TEXT PRIMARY KEY,
    cache_key TEXT UNIQUE NOT NULL,  -- hash(repo_url + branch)
    repo_url TEXT NOT NULL,
    branch TEXT NOT NULL,
    commit_sha TEXT NOT NULL,
    analysis_json TEXT NOT NULL,
    cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_cache_key ON repo_analysis_cache(cache_key);

-- Generation History
CREATE TABLE automation_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT 'default',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Input
    test_cases_json TEXT NOT NULL,
    test_case_source_id TEXT,
    screenshots_count INTEGER DEFAULT 0,
    
    -- Repository
    repo_url TEXT NOT NULL,
    base_branch TEXT NOT NULL,
    feature_branch TEXT NOT NULL,
    
    -- Output
    status TEXT NOT NULL,  -- 'pr_created', 'zip_downloaded', 'failed'
    files_json TEXT,       -- Generated files info
    validation_json TEXT,  -- Validation results
    
    -- PR Info
    pr_url TEXT,
    pr_number INTEGER,
    
    -- Metadata
    tokens_used INTEGER,
    generation_time_ms INTEGER,
    test_count INTEGER,
    error_message TEXT
);

CREATE INDEX idx_history_user ON automation_history(user_id);
CREATE INDEX idx_history_date ON automation_history(created_at);
CREATE INDEX idx_history_repo ON automation_history(repo_url);
```

### Migration to PostgreSQL (After Merge)

```python
# scripts/migrate_to_postgres.py

"""
Migration script to move SQLite data to PostgreSQL.
Run this after merging into qa-platform.

Usage:
    python scripts/migrate_to_postgres.py \
        --sqlite-path ./data/test_automation.db \
        --postgres-url postgresql://user:pass@localhost:5432/qa_platform
"""

import sqlite3
import psycopg2
from pathlib import Path

def migrate_tokens(sqlite_conn, pg_conn):
    # Migrate github_tokens table
    pass

def migrate_cache(sqlite_conn, pg_conn):
    # Migrate repo_analysis_cache table
    pass

def migrate_history(sqlite_conn, pg_conn):
    # Migrate automation_history table
    pass

def main():
    # Connect to both databases
    # Run migrations with transaction
    # Verify counts match
    pass
```

---

## Proto Handling

### Copied Protos

Since this is standalone, protos are **copied** (not symlinked) from qa-platform:

```bash
# One-time setup (or when qa-platform protos change)
cp /Users/zohaibtanwir/projects/qa_platform/protos/test_data.proto ./protos/
cp /Users/zohaibtanwir/projects/qa_platform/protos/domain.proto ./protos/
```

### New Proto: test_automation.proto

```protobuf
syntax = "proto3";

package testautomation.v1;

service TestAutomationService {
  // Generate automation scripts from test cases
  rpc GenerateAutomation(GenerateAutomationRequest) returns (GenerateAutomationResponse);
  
  // Scaffold a new automation project
  rpc ScaffoldProject(ScaffoldProjectRequest) returns (ScaffoldProjectResponse);
  
  // Analyze a repository's structure and conventions
  rpc AnalyzeRepository(AnalyzeRepositoryRequest) returns (AnalyzeRepositoryResponse);
  
  // List branches for a repository
  rpc ListBranches(ListBranchesRequest) returns (ListBranchesResponse);
  
  // Create a pull request with generated code
  rpc CreatePullRequest(CreatePullRequestRequest) returns (CreatePullRequestResponse);
  
  // Get generation history
  rpc GetHistory(GetHistoryRequest) returns (GetHistoryResponse);
  
  // Token management
  rpc AddGitHubToken(AddTokenRequest) returns (AddTokenResponse);
  rpc ListGitHubTokens(ListTokensRequest) returns (ListTokensResponse);
  rpc DeleteGitHubToken(DeleteTokenRequest) returns (DeleteTokenResponse);
  
  // Health check
  rpc HealthCheck(HealthCheckRequest) returns (HealthCheckResponse);
}

// ============ Generate Automation ============

message GenerateAutomationRequest {
  string request_id = 1;
  
  // Test cases input
  repeated TestCase test_cases = 2;
  string test_case_source_id = 3;
  
  // Repository configuration
  string github_token_id = 4;
  string repository_url = 5;
  string base_branch = 6;
  string feature_branch = 7;
  bool create_new_branch = 8;
  
  // Optional screenshots
  repeated Screenshot screenshots = 9;
  
  // Options
  GenerationOptions options = 10;
}

message TestCase {
  string id = 1;
  string title = 2;
  string format = 3;
  string content = 4;
  repeated string tags = 5;
}

message Screenshot {
  string filename = 1;
  bytes image_data = 2;
  string description = 3;
}

message GenerationOptions {
  bool use_test_data_agent = 1;
  bool create_pr = 2;
  string selector_strategy = 3;
}

message GenerateAutomationResponse {
  string request_id = 1;
  bool success = 2;
  repeated GeneratedFile files = 3;
  ValidationResult validation = 4;
  PullRequestInfo pull_request = 5;
  string zip_download_url = 6;
  string history_id = 7;
  GenerationMetadata metadata = 8;
  string error = 9;
}

message GeneratedFile {
  string path = 1;
  string content = 2;
  string change_type = 3;
  string description = 4;
}

message ValidationResult {
  bool passed = 1;
  bool typescript_ok = 2;
  bool eslint_ok = 3;
  bool imports_ok = 4;
  repeated ValidationError errors = 5;
}

message ValidationError {
  string file = 1;
  int32 line = 2;
  int32 column = 3;
  string message = 4;
  string severity = 5;
}

message PullRequestInfo {
  bool created = 1;
  string url = 2;
  int32 number = 3;
  string branch = 4;
  string error = 5;
}

message GenerationMetadata {
  string llm_provider = 1;
  int32 tokens_used = 2;
  float generation_time_ms = 3;
  int32 test_count = 4;
  int32 files_created = 5;
  int32 files_modified = 6;
}

// ============ Scaffold Project ============

message ScaffoldProjectRequest {
  string request_id = 1;
  string project_name = 2;
  string base_url = 3;
  string package_manager = 4;
  bool include_ci = 5;
  bool include_sample_tests = 6;
  string github_token_id = 7;
  string repository_url = 8;
}

message ScaffoldProjectResponse {
  string request_id = 1;
  bool success = 2;
  repeated GeneratedFile files = 3;
  string repository_url = 4;
  string error = 5;
}

// ============ Analyze Repository ============

message AnalyzeRepositoryRequest {
  string request_id = 1;
  string github_token_id = 2;
  string repository_url = 3;
  string branch = 4;
  bool force_refresh = 5;
}

message AnalyzeRepositoryResponse {
  string request_id = 1;
  bool success = 2;
  bool from_cache = 3;
  RepositoryAnalysis analysis = 4;
  string error = 5;
}

message RepositoryAnalysis {
  string repo_url = 1;
  string branch = 2;
  string commit_sha = 3;
  string analyzed_at = 4;
  string framework = 5;
  string language = 6;
  DirectoryStructure structure = 7;
  repeated PageObjectInfo page_objects = 8;
  Conventions conventions = 9;
  CodeSamples samples = 10;
}

message DirectoryStructure {
  string root_dir = 1;
  string pages_dir = 2;
  string tests_dir = 3;
  string fixtures_dir = 4;
  string utils_dir = 5;
}

message PageObjectInfo {
  string name = 1;
  string path = 2;
  string class_name = 3;
  repeated string selectors = 4;
  repeated string methods = 5;
}

message Conventions {
  string selector_strategy = 1;
  string page_object_pattern = 2;
  string import_style = 3;
  string file_naming = 4;
  string test_naming = 5;
}

message CodeSamples {
  string page_object = 1;
  string test_spec = 2;
  string fixture = 3;
}

// ============ List Branches ============

message ListBranchesRequest {
  string github_token_id = 1;
  string repository_url = 2;
}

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

// ============ Token Management ============

message AddTokenRequest {
  string name = 1;
  string token = 2;
}

message AddTokenResponse {
  bool success = 1;
  string token_id = 2;
  repeated string scopes = 3;
  string error = 4;
}

message ListTokensRequest {}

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

message DeleteTokenRequest {
  string token_id = 1;
}

message DeleteTokenResponse {
  bool success = 1;
  string error = 2;
}

// ============ History ============

message GetHistoryRequest {
  int32 limit = 1;
  int32 offset = 2;
  string repository_filter = 3;
  string date_from = 4;
  string date_to = 5;
}

message GetHistoryResponse {
  repeated HistoryEntry entries = 1;
  int32 total = 2;
}

message HistoryEntry {
  string id = 1;
  string created_at = 2;
  string title = 3;
  string repository_url = 4;
  string branch = 5;
  int32 test_count = 6;
  int32 file_count = 7;
  string status = 8;
  string pr_url = 9;
  string pr_number = 10;
}

// ============ Health ============

message HealthCheckRequest {}

message HealthCheckResponse {
  string status = 1;
  map<string, string> components = 2;
}
```

---

## Configuration

### Environment Variables (.env)

```bash
# .env.example

# ============ Agent Settings ============
GRPC_PORT=9005
HTTP_PORT=8095
LOG_LEVEL=INFO

# ============ Database ============
DATABASE_PATH=./data/test_automation.db

# ============ Security ============
TOKEN_ENCRYPTION_KEY=your-32-byte-encryption-key-here

# ============ LLM Providers ============
ANTHROPIC_API_KEY=sk-ant-xxx
OPENAI_API_KEY=sk-xxx
GOOGLE_API_KEY=xxx

DEFAULT_LLM_PROVIDER=anthropic
DEFAULT_LLM_MODEL=claude-sonnet-4-20250514

# ============ QA Platform Integration ============
# These point to running QA Platform agents
TEST_DATA_AGENT_HOST=localhost
TEST_DATA_AGENT_PORT=9091
DOMAIN_AGENT_HOST=localhost
DOMAIN_AGENT_PORT=9002

# Set to false to use mocked responses
USE_REAL_AGENTS=true

# ============ Frontend ============
NEXT_PUBLIC_API_URL=http://localhost:8095
NEXT_PUBLIC_GRPC_WEB_URL=http://localhost:9005
```

---

## Token Management

### Token Storage

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         TOKEN STORAGE                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  SQLite Table: github_tokens                                                │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │ id │ user_id │ name           │ token_encrypted │ scopes    │ created  │ │
│  ├────┼─────────┼────────────────┼─────────────────┼───────────┼──────────┤ │
│  │ 1  │ default │ acme-work      │ enc(ghp_xxx)    │ repo      │ 12/20/24 │ │
│  │ 2  │ default │ personal       │ enc(ghp_yyy)    │ repo      │ 12/15/24 │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
│  Encryption: AES-256-GCM (Fernet)                                           │
│  Key: From environment variable (TOKEN_ENCRYPTION_KEY)                      │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Repository Analysis & Caching

### Analysis Output

```typescript
interface RepoAnalysis {
  repoUrl: string;
  branch: string;
  commitSha: string;
  analyzedAt: string;
  framework: 'playwright' | 'cypress' | 'unknown';
  language: 'typescript' | 'javascript';
  packageManager: 'npm' | 'yarn' | 'pnpm';
  structure: {
    rootDir: string;
    pagesDir: string;
    testsDir: string;
    fixturesDir: string;
    utilsDir: string;
  };
  pageObjects: PageObjectInfo[];
  conventions: {
    selectorStrategy: string;
    pageObjectPattern: string;
    importStyle: string;
    fileNaming: string;
    testNaming: string;
  };
  samples: {
    pageObject: string;
    testSpec: string;
    fixture: string;
  };
}
```

### Caching Strategy

Cache key: `hash(repo_url + branch_name)`

Cache invalidation:
- Different commit SHA on branch
- User manually requests refresh  
- Cache older than 7 days (TTL)

---

## Screenshot Analysis

Uses Claude Vision to analyze UI screenshots:

1. Identify UI elements (buttons, inputs, labels)
2. Extract text content and placeholders
3. Suggest selectors (data-testid, role, text)
4. Map elements to test case steps

### Selector Strategy Priority

```typescript
// 1. BEST: Test IDs
page.getByTestId('coupon-input')

// 2. GOOD: Accessible roles
page.getByRole('button', { name: 'Apply' })

// 3. OK: Label text
page.getByLabel('Coupon Code')

// 4. AVOID: CSS selectors
page.locator('.coupon-input-field')
```

---

## Code Validation

### Validation Pipeline

1. **TypeScript Compilation** - Compile generated files
2. **ESLint Validation** - Check code style
3. **Import Resolution** - Verify all imports resolve

All validation is compile-only for V1 (no test execution).

---

## Pull Request Workflow

### PR Creation

1. Create branch: `test/TC-{id}-{slug}`
2. Commit files with descriptive message
3. Push to remote
4. Create PR with description template
5. Return PR URL to user

### Failure Fallback

If PR creation fails → Generate ZIP for download

---

## History & Audit Trail

All generations are tracked:

- Input: test cases, screenshots, source ID
- Repository: URL, branches
- Output: files generated, validation results
- PR: URL, number (if created)
- Metadata: tokens used, time, test count

---

## Port Summary

| Service | Port | Description |
|---------|------|-------------|
| Backend gRPC | 9005 | gRPC API |
| Backend HTTP | 8095 | Health checks, REST fallback |
| Frontend | 3000 | Next.js dev server |

---

## Development Workflow

### Prerequisites

1. QA Platform agents running (for Test Data Agent integration)
2. Node.js 18+
3. Python 3.11+
4. GitHub PAT with `repo` scope

### Starting Development

```bash
# Terminal 1: Start QA Platform (for agent integration)
cd /Users/zohaibtanwir/projects/qa_platform
docker-compose up

# Terminal 2: Start Test Automation Agent backend
cd /Users/zohaibtanwir/projects/test-automation-agent
source venv/bin/activate
python -m src.test_automation_agent.main

# Terminal 3: Start frontend
cd /Users/zohaibtanwir/projects/test-automation-agent/frontend
npm run dev
```

### Verify Integration

```bash
# Check Test Data Agent is accessible
grpcurl -plaintext localhost:9091 list

# Check Test Automation Agent is running
curl http://localhost:8095/health
```

---

## V2 Features (Noted for Future)

| Feature | Description |
|---------|-------------|
| **Monorepo Support** | Specify subdirectory as automation root |
| **Sandbox Execution** | Run tests against staging URL before commit |
| **Edit in UI** | Full code editor with syntax highlighting |
| **Email Notifications** | Notify when PR is created |
| **Cypress Support** | Second framework option |
| **Selenium Support** | Java/Python frameworks |
| **Configurable Naming** | User-defined file/branch naming patterns |
| **Screenshot Paste** | Cmd+V / Ctrl+V support in UI |
| **Auto-merge** | Option to auto-merge if CI passes |

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Generation time | < 60s for typical flow |
| Validation pass rate | > 95% (generated code compiles) |
| PR creation success | > 90% |
| Test Data Agent integration | Works for 100% of data-dependent tests |
| User satisfaction | Minimal manual edits needed |

---

## Merge Guide

### When to Merge

After all QA Platform demos are complete.

### Pre-Merge Checklist

- [ ] All standalone tests passing
- [ ] Integration with QA Platform agents verified
- [ ] Database migration script tested
- [ ] Frontend components reviewed for conflicts

### Merge Steps

#### 1. Backend Migration

```bash
# From qa-platform root
mkdir -p agents/test-automation-agent

# Copy backend code (excluding protos - already in qa-platform)
cp -r /Users/zohaibtanwir/projects/test-automation-agent/backend/src/* \
      agents/test-automation-agent/src/

cp /Users/zohaibtanwir/projects/test-automation-agent/backend/Dockerfile \
   agents/test-automation-agent/

cp /Users/zohaibtanwir/projects/test-automation-agent/backend/pyproject.toml \
   agents/test-automation-agent/
```

#### 2. Proto Migration

```bash
# Copy new proto to qa-platform protos folder
cp /Users/zohaibtanwir/projects/test-automation-agent/protos/test_automation.proto \
   protos/
```

#### 3. Frontend Migration

```bash
# Copy pages
cp -r /Users/zohaibtanwir/projects/test-automation-agent/frontend/src/app/automation \
      frontend/src/app/

cp -r /Users/zohaibtanwir/projects/test-automation-agent/frontend/src/app/settings/github-tokens \
      frontend/src/app/settings/

# Copy components
cp -r /Users/zohaibtanwir/projects/test-automation-agent/frontend/src/components/automation \
      frontend/src/components/

# Copy hooks
cp -r /Users/zohaibtanwir/projects/test-automation-agent/frontend/src/hooks/automation \
      frontend/src/hooks/

# Copy stores
cp /Users/zohaibtanwir/projects/test-automation-agent/frontend/src/stores/automationStore.ts \
   frontend/src/stores/

# Copy lib
cp -r /Users/zohaibtanwir/projects/test-automation-agent/frontend/src/lib/automation \
      frontend/src/lib/
```

#### 4. Database Migration

```bash
# Run migration script
python scripts/migrate_to_postgres.py \
    --sqlite-path /Users/zohaibtanwir/projects/test-automation-agent/data/test_automation.db \
    --postgres-url postgresql://user:pass@localhost:5432/qa_platform
```

#### 5. Update Envoy Configuration

Add to `envoy.yaml`:

```yaml
# Route
- match:
    prefix: "/testautomation.v1.TestAutomationService"
  route:
    cluster: test_automation_service
    timeout: 0s
    max_stream_duration:
      grpc_timeout_header_max: 300s

# Cluster
- name: test_automation_service
  connect_timeout: 0.25s
  type: logical_dns
  dns_lookup_family: V4_ONLY
  http2_protocol_options: {}
  lb_policy: round_robin
  load_assignment:
    cluster_name: test_automation_service
    endpoints:
      - lb_endpoints:
          - endpoint:
              address:
                socket_address:
                  address: host.docker.internal
                  port_value: 9005
```

#### 6. Update Docker Compose

Add test-automation-agent service to `docker-compose.yml`.

#### 7. Deduplication Check

Review these for potential conflicts/duplicates:

- [ ] Shared components (buttons, modals, form elements)
- [ ] Shared hooks (useToast, useAuth)
- [ ] Utility functions
- [ ] Type definitions

#### 8. Test Integration

```bash
# Run full test suite
cd qa-platform
npm run test
pytest
```

### Post-Merge

1. Archive standalone repo (or delete)
2. Update documentation
3. Announce to team
