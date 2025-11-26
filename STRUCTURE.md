# Project Structure

This document describes the FastAPI application structure following best practices.

## Directory Structure

```
mcp-app/
├── app.py                      # Main FastAPI application (minimal)
├── config.py                   # Configuration settings
├── database.py                 # Database models and setup
├── auth.py                     # Authentication utilities
│
├── routers/                    # API route handlers
│   ├── __init__.py
│   ├── auth.py                 # Authentication routes
│   ├── stories.py               # Story and conversation routes
│   └── llm.py                  # LLM/MCP query routes
│
├── models/                     # Pydantic schemas
│   ├── __init__.py
│   └── schemas.py              # Request/response models
│
├── services/                    # Business logic
│   ├── __init__.py
│   ├── story_service.py        # Story generation logic
│   ├── conversation_service.py # Conversation management
│   └── llm_service.py          # LLM interaction logic
│
├── tests/                      # Test files
│   ├── test_auth.py
│   ├── test_stories.py
│   └── test_client.py
│
└── requirements.txt            # Dependencies
```

## File Responsibilities

### Core Files

- **`app.py`**: Main FastAPI application
  - Creates FastAPI instance
  - Includes all routers
  - Health check endpoints
  - Database initialization

- **`config.py`**: Configuration
  - Environment variables
  - Ollama settings
  - Application constants

- **`database.py`**: Database layer
  - SQLAlchemy models (User, Conversation, Message)
  - Database engine setup
  - Session management

- **`auth.py`**: Authentication
  - Password hashing
  - JWT token creation/validation
  - User authentication

### Routers (`routers/`)

- **`auth.py`**: Authentication endpoints
  - `POST /auth/signup` - User registration
  - `POST /auth/signin` - User login
  - `GET /auth/me` - Get current user

- **`stories.py`**: Story and conversation endpoints
  - `POST /stories/create` - Create personalized story
  - `GET /conversations` - List conversations
  - `GET /conversations/{id}/messages` - Get messages
  - `DELETE /conversations/{id}` - Delete conversation

- **`llm.py`**: LLM query endpoints
  - `POST /v1/chat/completions` - OpenAI-compatible chat
  - `POST /mcp/query` - MCP query with history
  - `GET /mcp/tools` - List MCP tools

### Models (`models/`)

- **`schemas.py`**: Pydantic models for:
  - Request validation (UserSignup, StoryRequest, etc.)
  - Response serialization (UserResponse, ConversationResponse, etc.)

### Services (`services/`)

- **`story_service.py`**: Story generation
  - Personalized prompt creation
  - Story generation from LLM

- **`conversation_service.py`**: Conversation management
  - Create/get conversations
  - Message storage/retrieval
  - Conversation operations

- **`llm_service.py`**: LLM interactions
  - Chat completion requests
  - Query handling
  - Error handling

## Design Principles

1. **Separation of Concerns**: Routes handle HTTP, services handle business logic
2. **Dependency Injection**: Database sessions and auth passed via FastAPI Depends
3. **Single Responsibility**: Each file has a clear, focused purpose
4. **Reusability**: Services can be used across different routes
5. **Testability**: Services can be easily mocked for testing

## Benefits of This Structure

✅ **Maintainability**: Easy to find and modify code
✅ **Scalability**: Easy to add new features
✅ **Testability**: Services can be tested independently
✅ **Readability**: Clear organization and responsibilities
✅ **Best Practices**: Follows FastAPI and Python conventions

