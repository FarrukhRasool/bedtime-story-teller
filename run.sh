#!/bin/bash
# Run the FastAPI MCP server

echo "Starting MCP Server for Local LLM..."
echo "Make sure Ollama is running on http://localhost:11434"
echo ""

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run the server
uvicorn app:app --host 0.0.0.0 --port 8000 --reload

