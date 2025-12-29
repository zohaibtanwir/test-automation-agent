# Test Automation Agent

Generate Playwright test scripts from test cases automatically. This agent transforms human-readable test cases into production-ready, executable automation code that fits seamlessly into existing codebases.

## Features

- **Test Case to Code**: Convert Gherkin or traditional test cases to Playwright tests
- **Repository Analysis**: Automatically detect existing patterns and conventions
- **Page Object Generation**: Create or extend page objects matching your codebase style
- **Screenshot Analysis**: Use Claude Vision AI to identify UI elements and suggest selectors
- **Git Integration**: Create branches and pull requests automatically via GitHub API
- **Multiple Interfaces**: REST API, gRPC, CLI, and Web UI
- **Test Data Integration**: Connect to QA Platform's Test Data Agent for fixtures

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- Docker (optional, for containerized deployment)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/zohaibtanwir/test-automation-agent.git
   cd test-automation-agent
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```

3. **Configure required variables in `.env`**:
   ```env
   # Required: Anthropic API key for LLM
   ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxx

   # Required: 32-byte hex key for token encryption
   TOKEN_ENCRYPTION_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
   ```

### Option A: Local Development

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e ".[dev]"
python -m test_automation_agent.main
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Option B: Docker

```bash
docker-compose up
```

### Access the Application

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| REST API | http://localhost:8000/api |
| API Docs (Swagger) | http://localhost:8000/api/docs |
| API Docs (ReDoc) | http://localhost:8000/api/redoc |
| gRPC | localhost:50051 |

## CLI Usage

The Test Automation Agent includes a CLI for command-line operations:

```bash
# Activate virtual environment
cd backend && source venv/bin/activate

# Token management
taa token add --name "my-token" --token "ghp_xxxx"
taa token list
taa token validate 1

# Repository operations
taa repo list --token-id 1
taa repo analyze --token-id 1 --url https://github.com/owner/repo

# Generate test code
taa generate --token-id 1 \
  --repo https://github.com/owner/repo \
  --test-case "User can log in with valid credentials"

# Create a pull request
taa pr create --token-id 1 \
  --repo https://github.com/owner/repo \
  --title "Add login tests" \
  --files generated_tests.json
```

## Project Structure

```
test-automation-agent/
├── backend/                 # Python backend service
│   ├── src/test_automation_agent/
│   │   ├── api/            # FastAPI REST endpoints
│   │   ├── server/         # gRPC server
│   │   ├── cli/            # Click CLI application
│   │   ├── github/         # GitHub API integration
│   │   ├── analyzer/       # Repository analysis
│   │   ├── generator/      # Code generation engine
│   │   ├── screenshot/     # Screenshot analysis with Claude Vision
│   │   ├── llm/            # LLM client abstractions
│   │   ├── prompts/        # LLM prompt templates
│   │   ├── git/            # Git operations & PR service
│   │   ├── db/             # SQLite database & models
│   │   └── utils/          # Utilities (encryption, logging)
│   └── tests/              # Backend tests (unit, integration, e2e)
├── frontend/               # Next.js 14 frontend
│   ├── src/app/           # App Router pages
│   ├── src/components/    # React components
│   ├── src/hooks/         # React Query hooks
│   ├── src/stores/        # Zustand stores
│   └── tests/             # Jest + React Testing Library tests
├── protos/                # Protocol Buffer definitions
├── .github/workflows/     # CI/CD workflows
├── scripts/               # Helper scripts
└── docs/                  # Documentation
    ├── API.md            # REST API documentation
    ├── GRPC.md           # gRPC API documentation
    ├── PRD.md            # Product Requirements
    └── UI_PRD.md         # UI Design Specifications
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Anthropic API key for LLM | **Required** |
| `TOKEN_ENCRYPTION_KEY` | 32-byte hex key for token encryption | **Required** |
| `ENVIRONMENT` | Environment name | `development` |
| `DEBUG` | Enable debug mode | `false` |
| `HTTP_PORT` | HTTP/REST server port | `8000` |
| `GRPC_PORT` | gRPC server port | `50051` |
| `DATABASE_URL` | Database connection URL | `sqlite+aiosqlite:///./data/test_automation.db` |
| `DEFAULT_LLM_MODEL` | Default LLM model | `claude-sonnet-4-20250514` |
| `CORS_ORIGINS` | Allowed CORS origins | `["http://localhost:3000"]` |
| `TEST_DATA_AGENT_HOST` | Test Data Agent host | `localhost` |
| `TEST_DATA_AGENT_PORT` | Test Data Agent port | `9091` |

## Development

### Running Tests

**Backend:**
```bash
cd backend
source venv/bin/activate

# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test types
pytest tests/unit/           # Unit tests only
pytest tests/integration/    # Integration tests
pytest tests/e2e/           # End-to-end tests
```

**Frontend:**
```bash
cd frontend

# Run tests
npm test

# Run with coverage
npm run test:coverage

# Watch mode
npm run test:watch
```

### Code Quality

**Backend:**
```bash
cd backend

# Linting
ruff check src/ tests/

# Formatting
ruff format src/ tests/

# Type checking (if configured)
mypy src
```

**Frontend:**
```bash
cd frontend

# ESLint
npm run lint

# TypeScript check
npm run typecheck
```

### Generate Proto Files

```bash
./scripts/generate_protos.sh
```

## API Documentation

Detailed API documentation is available in the `docs/` directory:

- **[REST API Documentation](docs/API.md)** - Complete REST endpoint reference with examples
- **[gRPC API Documentation](docs/GRPC.md)** - gRPC service definitions and client examples

### Quick API Overview

**REST Endpoints:**
- `POST /api/tokens` - Add GitHub token
- `GET /api/repos` - List repositories
- `POST /api/repos/analyze` - Analyze repository structure
- `POST /api/generate` - Generate test automation code
- `POST /api/pr` - Create pull request

**gRPC Services:**
- `GenerateAutomation` - Generate test scripts from test cases
- `AnalyzeRepository` - Analyze repository structure and conventions
- `AnalyzeScreenshots` - Analyze UI screenshots with Claude Vision
- `CreatePullRequest` - Create PR with generated code

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     TEST AUTOMATION AGENT                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  INPUTS                                                          │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌────────────┐ │
│  │ Test Cases  │ │ Screenshots │ │ GitHub Token│ │ Repo+Branch│ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └────────────┘ │
│         │              │               │               │         │
│         └──────────────┴───────────────┴───────────────┘         │
│                               │                                   │
│                               ▼                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Repository Connector → Code Analyzer → Screenshot Analyzer │ │
│  │                    ↓                                       │ │
│  │  Code Generator (Page Objects, Test Specs, Fixtures)      │ │
│  │                    ↓                                       │ │
│  │  Code Validator → Commit Manager → Pull Request            │ │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  INTERFACES                                                      │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐               │
│  │ Web UI  │ │ REST API│ │  gRPC   │ │   CLI   │               │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Integration with QA Platform

This agent can connect to running QA Platform agents for enhanced functionality:

1. Start QA Platform: `cd /path/to/qa_platform && docker-compose up`
2. Configure connection in `.env`:
   ```env
   TEST_DATA_AGENT_HOST=localhost
   TEST_DATA_AGENT_PORT=9091
   USE_REAL_AGENTS=true
   ```

## License

MIT

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

Quick start:
1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes and add tests
4. Run tests (`pytest` for backend, `npm test` for frontend)
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request
