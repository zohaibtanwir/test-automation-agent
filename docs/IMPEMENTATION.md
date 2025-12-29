# Test Automation Agent - Claude Code Implementation Prompt

## Project Overview

You are building the **Test Automation Agent** - a standalone service that generates Playwright test scripts from test cases. This is being developed separately from the main QA Platform to avoid disrupting ongoing demos.

## Important Documents

Read these PRDs carefully before starting:
- **Backend PRD**: `test_automation_agent_prd_standalone.md`
- **UI PRD**: `test_automation_agent_ui_prd_standalone.md`

These documents contain the complete specifications including:
- Architecture and component design
- gRPC service definitions (proto file)
- Database schema (SQLite)
- Frontend components, hooks, and stores
- API routes (BFF pattern)
- TypeScript types and Zod validation schemas
- Dummy data for development

## Project Location

```
/Users/zohaibtanwir/projects/test-automation-agent/
```

## GitHub Repository

```
zohaibtanwir/test-automation-agent
```

---

## Beads Task Tracking

**CRITICAL**: Use Beads (`bd` command) to track ALL tasks and issues throughout development.

### Beads Commands Reference

```bash
# Initialize Beads in the project
bd init

# Add a new task
bd add "Task description" --priority high|medium|low --tags "tag1,tag2"

# List all tasks
bd list

# List tasks by status
bd list --status todo|in-progress|done|blocked

# Start working on a task (marks as in-progress)
bd start <task-id>

# Complete a task
bd done <task-id>

# Add notes to a task
bd note <task-id> "Note content"

# Block a task with reason
bd block <task-id> "Blocking reason"

# View task details
bd show <task-id>

# Search tasks
bd search "keyword"
```

### Beads Workflow Requirements

1. **Before starting any work**: Create a task with `bd add`
2. **When starting work**: Mark task as in-progress with `bd start`
3. **Add notes**: Document decisions, issues, or progress with `bd note`
4. **After completing**: Mark done with `bd done`
5. **If blocked**: Use `bd block` with clear reason
6. **For bugs/issues**: Create new task with `--tags "bug"`

---

## Implementation Phases

### Phase 0: Project Setup & Beads Initialization

```bash
# Create project directory
mkdir -p /Users/zohaibtanwir/projects/test-automation-agent
cd /Users/zohaibtanwir/projects/test-automation-agent

# Initialize git
git init

# Initialize Beads
bd init

# Add initial setup tasks
bd add "Create project folder structure" --priority high --tags "setup"
bd add "Initialize backend Python project with pyproject.toml" --priority high --tags "setup,backend"
bd add "Initialize frontend Next.js project" --priority high --tags "setup,frontend"
bd add "Copy protos from qa-platform" --priority high --tags "setup,proto"
bd add "Create .env.example files" --priority medium --tags "setup,config"
bd add "Create docker-compose.yml" --priority medium --tags "setup,docker"
bd add "Create README.md" --priority low --tags "setup,docs"
```

### Phase 1: Backend Foundation

Create tasks for each backend component:

```bash
bd add "Set up gRPC server skeleton" --priority high --tags "backend,grpc"
bd add "Implement health check endpoints" --priority high --tags "backend,health"
bd add "Set up SQLite database with SQLAlchemy" --priority high --tags "backend,database"
bd add "Create database models (tokens, cache, history)" --priority high --tags "backend,database"
bd add "Implement token encryption utility" --priority high --tags "backend,security"
bd add "Write unit tests for database models" --priority high --tags "backend,testing"
bd add "Write unit tests for encryption utility" --priority high --tags "backend,testing"
```

### Phase 2: GitHub Integration

```bash
bd add "Implement GitHub API client" --priority high --tags "backend,github"
bd add "Implement token manager (CRUD operations)" --priority high --tags "backend,github"
bd add "Implement repository connector (clone, fetch)" --priority high --tags "backend,github"
bd add "Implement branch operations (list, create)" --priority high --tags "backend,github"
bd add "Write unit tests for GitHub client" --priority high --tags "backend,testing"
bd add "Write integration tests for GitHub operations" --priority medium --tags "backend,testing"
```

### Phase 3: Repository Analysis

```bash
bd add "Implement code parser for TypeScript files" --priority high --tags "backend,analyzer"
bd add "Implement framework detector (Playwright/Cypress)" --priority high --tags "backend,analyzer"
bd add "Implement page object extractor" --priority high --tags "backend,analyzer"
bd add "Implement convention detector" --priority high --tags "backend,analyzer"
bd add "Implement analysis caching" --priority high --tags "backend,analyzer"
bd add "Write unit tests for code parser" --priority high --tags "backend,testing"
bd add "Write unit tests for analyzers" --priority high --tags "backend,testing"
```

### Phase 4: Code Generation

```bash
bd add "Implement LLM client abstraction" --priority high --tags "backend,llm"
bd add "Implement Anthropic client" --priority high --tags "backend,llm"
bd add "Create page object generation prompts" --priority high --tags "backend,prompts"
bd add "Create test spec generation prompts" --priority high --tags "backend,prompts"
bd add "Implement page object generator" --priority high --tags "backend,generator"
bd add "Implement test spec generator" --priority high --tags "backend,generator"
bd add "Implement fixture generator" --priority high --tags "backend,generator"
bd add "Write unit tests for generators" --priority high --tags "backend,testing"
```

### Phase 5: Code Validation

```bash
bd add "Implement TypeScript compilation checker" --priority high --tags "backend,validator"
bd add "Implement ESLint validator" --priority high --tags "backend,validator"
bd add "Implement import resolution checker" --priority high --tags "backend,validator"
bd add "Write unit tests for validators" --priority high --tags "backend,testing"
```

### Phase 6: PR & Commit Management

```bash
bd add "Implement commit manager" --priority high --tags "backend,git"
bd add "Implement PR creation" --priority high --tags "backend,github"
bd add "Implement ZIP fallback download" --priority high --tags "backend,fallback"
bd add "Write unit tests for commit manager" --priority high --tags "backend,testing"
```

### Phase 7: Screenshot Analysis

```bash
bd add "Implement screenshot analyzer with Vision model" --priority high --tags "backend,vision"
bd add "Create screenshot analysis prompts" --priority high --tags "backend,prompts"
bd add "Write unit tests for screenshot analyzer" --priority high --tags "backend,testing"
```

### Phase 8: Agent Integration

```bash
bd add "Implement Test Data Agent gRPC client" --priority high --tags "backend,integration"
bd add "Implement Domain Agent gRPC client" --priority medium --tags "backend,integration"
bd add "Write integration tests for agent communication" --priority high --tags "backend,testing"
```

### Phase 9: gRPC Service Implementation

```bash
bd add "Implement GenerateAutomation RPC" --priority high --tags "backend,grpc"
bd add "Implement AnalyzeRepository RPC" --priority high --tags "backend,grpc"
bd add "Implement ListBranches RPC" --priority high --tags "backend,grpc"
bd add "Implement CreatePullRequest RPC" --priority high --tags "backend,grpc"
bd add "Implement token management RPCs" --priority high --tags "backend,grpc"
bd add "Implement GetHistory RPC" --priority high --tags "backend,grpc"
bd add "Implement ScaffoldProject RPC" --priority medium --tags "backend,grpc"
bd add "Write integration tests for all RPCs" --priority high --tags "backend,testing"
```

### Phase 10: Frontend Setup

```bash
bd add "Initialize Next.js 14 project" --priority high --tags "frontend,setup"
bd add "Configure Tailwind CSS with Macy's theme" --priority high --tags "frontend,setup"
bd add "Set up React Query provider" --priority high --tags "frontend,setup"
bd add "Create root layout with header" --priority high --tags "frontend,layout"
bd add "Create shared UI components (Button, Input, Modal)" --priority high --tags "frontend,components"
```

### Phase 11: Frontend - Token Management

```bash
bd add "Create TokenSelector component" --priority high --tags "frontend,components"
bd add "Create TokenManager component" --priority high --tags "frontend,components"
bd add "Create AddTokenModal component" --priority high --tags "frontend,components"
bd add "Create useGitHubTokens hook" --priority high --tags "frontend,hooks"
bd add "Create /settings/github-tokens page" --priority high --tags "frontend,pages"
bd add "Create /api/github/tokens BFF route" --priority high --tags "frontend,api"
bd add "Write component tests for token management" --priority high --tags "frontend,testing"
```

### Phase 12: Frontend - Repository Selection

```bash
bd add "Create RepoSelector component" --priority high --tags "frontend,components"
bd add "Create BranchSelector component" --priority high --tags "frontend,components"
bd add "Create CacheStatus component" --priority high --tags "frontend,components"
bd add "Create useRepositories hook" --priority high --tags "frontend,hooks"
bd add "Create useBranches hook" --priority high --tags "frontend,hooks"
bd add "Create useRepoAnalysis hook" --priority high --tags "frontend,hooks"
bd add "Write component tests for repo selection" --priority high --tags "frontend,testing"
```

### Phase 13: Frontend - Main Generator Page

```bash
bd add "Create TestCaseInput component" --priority high --tags "frontend,components"
bd add "Create ScreenshotUploader component" --priority high --tags "frontend,components"
bd add "Create PageObjectsPreview component" --priority high --tags "frontend,components"
bd add "Create TestDataConfig component" --priority high --tags "frontend,components"
bd add "Create automationStore (Zustand)" --priority high --tags "frontend,state"
bd add "Create /automation page layout" --priority high --tags "frontend,pages"
bd add "Write component tests for generator inputs" --priority high --tags "frontend,testing"
```

### Phase 14: Frontend - Generation Flow

```bash
bd add "Create GenerationProgress component" --priority high --tags "frontend,components"
bd add "Create GenerationResults component" --priority high --tags "frontend,components"
bd add "Create FilePreview component" --priority high --tags "frontend,components"
bd add "Create ValidationStatus component" --priority high --tags "frontend,components"
bd add "Create useGenerateAutomation hook" --priority high --tags "frontend,hooks"
bd add "Create /api/automation/generate BFF route" --priority high --tags "frontend,api"
bd add "Write component tests for generation flow" --priority high --tags "frontend,testing"
```

### Phase 15: Frontend - PR Creation

```bash
bd add "Create PRConfirmation component" --priority high --tags "frontend,components"
bd add "Create PRFailureFallback component" --priority high --tags "frontend,components"
bd add "Create useCreatePR hook" --priority high --tags "frontend,hooks"
bd add "Create /api/automation/pr BFF route" --priority high --tags "frontend,api"
bd add "Write component tests for PR flow" --priority high --tags "frontend,testing"
```

### Phase 16: Frontend - History Page

```bash
bd add "Create HistoryList component" --priority high --tags "frontend,components"
bd add "Create HistoryFilters component" --priority high --tags "frontend,components"
bd add "Create HistoryEntry component" --priority high --tags "frontend,components"
bd add "Create useAutomationHistory hook" --priority high --tags "frontend,hooks"
bd add "Create /automation/history page" --priority high --tags "frontend,pages"
bd add "Create /api/automation/history BFF route" --priority high --tags "frontend,api"
bd add "Write component tests for history page" --priority high --tags "frontend,testing"
```

### Phase 17: Frontend - Scaffold Page

```bash
bd add "Create ScaffoldForm component" --priority medium --tags "frontend,components"
bd add "Create useScaffoldProject hook" --priority medium --tags "frontend,hooks"
bd add "Create /automation/scaffold page" --priority medium --tags "frontend,pages"
bd add "Create /api/automation/scaffold BFF route" --priority medium --tags "frontend,api"
bd add "Write component tests for scaffold page" --priority medium --tags "frontend,testing"
```

### Phase 18: Integration Testing

```bash
bd add "End-to-end test: Token management flow" --priority high --tags "testing,e2e"
bd add "End-to-end test: Repository analysis flow" --priority high --tags "testing,e2e"
bd add "End-to-end test: Code generation flow" --priority high --tags "testing,e2e"
bd add "End-to-end test: PR creation flow" --priority high --tags "testing,e2e"
bd add "Integration test: Backend with QA Platform agents" --priority high --tags "testing,integration"
```

### Phase 19: Documentation & Polish

```bash
bd add "Write comprehensive README.md" --priority medium --tags "docs"
bd add "Document API endpoints" --priority medium --tags "docs"
bd add "Create MERGE_GUIDE.md" --priority medium --tags "docs"
bd add "Add error handling and edge cases" --priority high --tags "polish"
bd add "Add loading states and skeletons" --priority medium --tags "polish,frontend"
bd add "Add toast notifications for user feedback" --priority medium --tags "polish,frontend"
```

---

## Testing Requirements

### Unit Testing Standards

**Backend (Python - pytest)**:
```python
# Every module should have corresponding test file
# tests/unit/test_<module>.py

# Minimum coverage: 80%
# Mock external dependencies (GitHub API, LLM, etc.)
# Test edge cases and error conditions
```

**Frontend (Jest + React Testing Library)**:
```typescript
// Every component should have test file
// __tests__/<Component>.test.tsx

// Test user interactions
// Test loading/error states
// Test form validation
// Mock API calls
```

### Testing Workflow

1. **Before implementing any feature**:
   - Create task in Beads
   - Write failing tests first (TDD when possible)

2. **During implementation**:
   - Run tests frequently
   - Add notes to Beads task with test results

3. **After implementation**:
   - Ensure all tests pass
   - Check coverage meets minimum (80%)
   - Mark task as done in Beads

### Running Tests

```bash
# Backend
cd backend
pytest --cov=src --cov-report=html
pytest tests/unit/  # Unit tests only
pytest tests/integration/  # Integration tests

# Frontend
cd frontend
npm run test
npm run test:coverage
npm run test:watch  # During development
```

---

## Development Commands

### Start Development

```bash
# Terminal 1: QA Platform (required for agent integration)
cd /Users/zohaibtanwir/projects/qa_platform
docker-compose up

# Terminal 2: Backend
cd /Users/zohaibtanwir/projects/test-automation-agent/backend
source venv/bin/activate
python -m src.test_automation_agent.main

# Terminal 3: Frontend
cd /Users/zohaibtanwir/projects/test-automation-agent/frontend
npm run dev

# Terminal 4: Watch tests (optional)
cd /Users/zohaibtanwir/projects/test-automation-agent/backend
pytest --watch

# Or for frontend
cd /Users/zohaibtanwir/projects/test-automation-agent/frontend
npm run test:watch
```

### Useful Commands

```bash
# Generate proto files
./scripts/generate_protos.sh

# Run all tests
./scripts/run_tests.sh

# Check Beads status
bd list --status in-progress
bd list --status todo

# View today's completed tasks
bd list --status done --today
```

---

## Key Technical Decisions

1. **SQLite for standalone** - Zero config, easy migration later
2. **Copied protos** - Not symlinked, to maintain independence
3. **Direct gRPC calls** - No Envoy proxy in standalone mode
4. **BFF pattern** - Next.js API routes proxy to backend
5. **React Query** - Server state management
6. **Zustand** - Client state (form data, UI state)

---

## Quality Gates

Before marking any phase complete:

- [ ] All tasks in Beads marked as done
- [ ] All unit tests passing
- [ ] Coverage >= 80%
- [ ] No linting errors
- [ ] Code reviewed (self-review at minimum)
- [ ] Manual testing completed
- [ ] Notes added to Beads for any issues/decisions

---

## Getting Started

1. **Read the PRDs** - Understand the full scope
2. **Initialize project** - Create folder structure
3. **Set up Beads** - `bd init` and add Phase 0 tasks
4. **Start with Phase 0** - Project setup
5. **Work through phases** - One at a time, testing as you go
6. **Track everything** - Every task, issue, and decision in Beads

Begin by creating the project structure and initializing Beads. Then systematically work through each phase, ensuring tests pass before moving on.

**Good luck! 🚀**
