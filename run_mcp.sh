#!/bin/bash
# Run the MCP server

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR" || exit 1

echo "Starting MCP Server for Bedtime Story Teller..."
echo "Working directory: $(pwd)"
echo ""

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
    if [ $? -eq 0 ]; then
        echo "✅ Virtual environment activated"
    else
        echo "❌ Failed to activate virtual environment"
        exit 1
    fi
else
    echo "⚠️  No virtual environment found. Make sure MCP SDK is installed."
    echo "   Create one with: python -m venv venv"
    exit 1
fi

# Check if MCP is installed
echo "Checking MCP SDK installation..."
python -c "from mcp.server import Server" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ MCP SDK not found!"
    echo ""
    echo "Installing MCP SDK..."
    pip install git+https://github.com/modelcontextprotocol/python-sdk.git
    if [ $? -ne 0 ]; then
        echo "❌ Failed to install MCP SDK"
        exit 1
    fi
    echo "✅ MCP SDK installed"
else
    echo "✅ MCP SDK found"
fi

# Check if mcp_server.py exists
if [ ! -f "mcp_server.py" ]; then
    echo "❌ Error: mcp_server.py not found in current directory"
    exit 1
fi

# Run the MCP server
echo ""
echo "🚀 Starting MCP server..."
echo ""
echo "⚠️  NOTE: The server will appear to 'hang' - this is NORMAL!"
echo "    It's waiting for MCP client connections via stdio."
echo "    Press Ctrl+C to stop the server."
echo ""
echo "    To test, use: python mcp_client_example.py"
echo ""
python mcp_server.py

