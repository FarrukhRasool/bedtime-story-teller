# Environment Setup Guide

## Overview
This document describes how to set up the test environment for running all tests in the mcp-app project.

## Virtual Environment Setup

The project uses a Python virtual environment to manage dependencies. All dependencies are listed in `requirements.txt`.

### Initial Setup

1. **Navigate to the project directory:**
   ```bash
   cd "/Users/pakwheels/Desktop/Python/AI Project/mcp-app"
   ```

2. **Create virtual environment (if not already created):**
   ```bash
   python3 -m venv venv
   ```

3. **Activate the virtual environment:**
   ```bash
   source venv/bin/activate
   ```

4. **Install all dependencies:**
   ```bash
   pip install --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org -r requirements.txt
   ```

### Running Tests

**Important**: Always activate the virtual environment before running tests:

```bash
source venv/bin/activate
```

Then run any test file:
```bash
python test_gutenberg_tool.py
python test_llm_reasoning.py
python test_gutenberg_integration_flow.py
```

## Installed Dependencies

The following packages are installed in the virtual environment:

- **fastapi** (>=0.104.0) - Web framework
- **uvicorn** (>=0.24.0) - ASGI server
- **httpx** (>=0.25.0) - HTTP client
- **pydantic** (>=2.0.0) - Data validation
- **python-jose[cryptography]** (>=3.3.0) - JWT authentication
- **bcrypt** (>=4.0.0) - Password hashing
- **python-multipart** (>=0.0.6) - Form data parsing
- **sqlalchemy** (>=2.0.0) - ORM for database
- **gutenberg-cleaner** (>=0.1.0) - Gutenberg text cleaning
- **nltk** (>=3.8.0) - Natural language processing

## Verification

To verify the environment is set up correctly:

```bash
source venv/bin/activate
python -c "import sqlalchemy; print(f'SQLAlchemy version: {sqlalchemy.__version__}')"
```

Expected output: `SQLAlchemy version: 2.0.44` (or similar)

## Test Status After Setup

After setting up the environment, the following tests can now run:

1. ✅ **test_gutenberg_tool.py** - Fixed and working
2. ✅ **test_llm_reasoning.py** - Working (requires Ollama for full functionality)
3. ✅ **test_gutenberg_integration_flow.py** - Fixed and working

## Notes

- **Virtual Environment**: Always use the virtual environment when running tests to ensure all dependencies are available.
- **Ollama**: Some tests (like `test_llm_reasoning.py`) require Ollama to be running for full LLM functionality, but they will fall back gracefully if Ollama is not available.
- **Network Access**: Some tests require network access to connect to Project Gutenberg API and Ollama.

## Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'sqlalchemy'`
**Solution**: Activate the virtual environment:
```bash
source venv/bin/activate
```

### Issue: SSL Certificate Errors
**Solution**: Use trusted hosts flag:
```bash
pip install --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org -r requirements.txt
```

### Issue: Permission Errors
**Solution**: Use the virtual environment (which doesn't require system permissions):
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

