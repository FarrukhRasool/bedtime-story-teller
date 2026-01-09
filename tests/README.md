# Test Suite Organization

This directory contains all test files organized by category.

## Directory Structure

```
tests/
├── gutenberg/          # Gutenberg-related tests
├── api/               # API endpoint tests
│   ├── auth/         # Authentication endpoint tests
│   └── stories/      # Story endpoint tests
├── services/          # Service/business logic tests
└── debug/            # Debug and utility scripts
```

## Test Categories

### 📚 Gutenberg Tests (`tests/gutenberg/`)

Tests for Project Gutenberg integration:

- **`test_gutenberg_tool.py`** - Basic Gutenberg tool functionality tests
- **`test_gutenberg_integration.py`** - Integration tests with real Gutenberg API
- **`test_gutenberg_flow_simple.py`** - Simple end-to-end flow tests
- **`test_gutenberg_integration_flow.py`** - Full integration flow from request to story
- **`test_gutenberg_cleaning.py`** - Text cleaning and extraction tests

### 🌐 API Tests (`tests/api/`)

Tests for HTTP API endpoints:

#### Authentication (`tests/api/auth/`)
- **`test_auth.py`** - User signup, login, and authentication tests

#### Stories (`tests/api/stories/`)
- **`test_stories.py`** - Story and conversation endpoint tests
- **`test_stories_create.py`** - Story creation endpoint validation and functionality

#### General API
- **`test_client.py`** - Client/server connectivity and health checks

### ⚙️ Service Tests (`tests/services/`)

Tests for business logic and service layer:

- **`test_decision_policy.py`** - Story source decision policy logic
- **`test_llm_reasoning.py`** - LLM reasoning for story planning
- **`test_story_adaptation.py`** - Story adaptation functionality

### 🐛 Debug Scripts (`tests/debug/`)

Debug and utility scripts:

- **`test_422_debug.py`** - Debug HTTP 422 validation errors
- **`test_request_debug.py`** - Request debugging utilities

## Running Tests

### Run all tests in a category:
```bash
# Gutenberg tests
python -m pytest tests/gutenberg/

# API tests
python -m pytest tests/api/

# Service tests
python -m pytest tests/services/
```

### Run a specific test file:
```bash
# From project root
python tests/gutenberg/test_gutenberg_tool.py
python tests/api/auth/test_auth.py
python tests/services/test_decision_policy.py
```

### Run with virtual environment:
```bash
source venv/bin/activate
python tests/gutenberg/test_gutenberg_integration.py
```

## Test Types

- **Unit Tests**: Isolated tests with mocks (e.g., `test_decision_policy.py`)
- **Integration Tests**: Tests with real API calls (e.g., `test_gutenberg_integration.py`)
- **End-to-End Tests**: Full flow tests (e.g., `test_gutenberg_integration_flow.py`)
- **Debug Scripts**: Manual testing and debugging tools

## Notes

- All test files use relative imports to access the `services/` directory
- Integration tests require:
  - FastAPI server running on `localhost:8000`
  - Ollama running (for LLM tests)
  - Network access (for Gutenberg API tests)
- Debug scripts may contain hardcoded tokens that may expire


