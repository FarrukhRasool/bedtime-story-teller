#!/bin/bash
# Run the MCP server

echo "Starting MCP Server for Bedtime Story Teller..."
echo ""

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✅ Virtual environment activated"
else
    echo "⚠️  No virtual environment found. Make sure MCP SDK is installed."
fi

# Check if MCP is installed
python -c "from mcp.server import Server" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ MCP SDK not found!"
    echo ""
    echo "Installing MCP SDK..."
    pip install git+https://github.com/modelcontextprotocol/python-sdk.git
    echo ""
fi

# Run the MCP server
echo "🚀 Starting MCP server..."
echo ""
echo "⚠️  NOTE: The server will appear to 'hang' - this is NORMAL!"
echo "    It's waiting for MCP client connections via stdio."
echo "    Press Ctrl+C to stop the server."
echo ""
echo "    To test, use: python mcp_client_example.py"
echo ""
python mcp_server.py

