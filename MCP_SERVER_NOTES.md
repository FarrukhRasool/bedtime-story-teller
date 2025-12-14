# MCP Server - Important Notes

## Expected Behavior

**When you run `python mcp_server.py`, the program will appear to "hang" or "get stuck" - THIS IS NORMAL!**

### Why?

MCP servers communicate via **stdio** (standard input/output). The server:
1. Starts and waits for input from an MCP client
2. Reads JSON-RPC messages from stdin
3. Processes requests and writes responses to stdout
4. Continues running until terminated

### This is NOT a bug - it's how MCP works!

## How to Use the MCP Server

### Option 1: With an MCP Client (Recommended)

The server is designed to be invoked by MCP clients like:
- Claude Desktop
- Cursor IDE
- Other MCP-compatible applications

The client will:
1. Start the server process
2. Connect via stdio
3. Send requests and receive responses

### Option 2: Test with Example Client

Use the provided example client:

```bash
python mcp_client_example.py
```

This will:
1. Start the MCP server as a subprocess
2. Connect to it via stdio
3. Demonstrate tool usage

### Option 3: Manual Testing (Advanced)

If you want to test manually, you can send JSON-RPC messages via stdin:

```bash
python mcp_server.py
# Then type JSON-RPC messages (not recommended for beginners)
```

## Stopping the Server

**To stop the server gracefully:**
- Press `Ctrl+C` (SIGINT)
- The server will handle the signal and shut down cleanly

**If it doesn't respond:**
- Press `Ctrl+C` again
- Or use `kill -9 <pid>` as a last resort

## Troubleshooting

### "ModuleNotFoundError: No module named 'mcp'"

**Solution:**
```bash
source venv/bin/activate
pip install git+https://github.com/modelcontextprotocol/python-sdk.git
```

### "Server appears stuck"

**This is normal!** The server is waiting for MCP client input via stdio.

### "Error when terminating"

The updated version now includes proper signal handling. If you still see errors:
1. Make sure you're using the latest version
2. Press Ctrl+C once and wait a moment
3. The server should shut down gracefully

## Understanding MCP Architecture

```
MCP Client (e.g., Claude Desktop)
    ↓
    Starts: python mcp_server.py
    ↓
    Communicates via stdin/stdout (stdio)
    ↓
MCP Server (your application)
    ↓
    Processes requests
    ↓
    Returns responses via stdout
```

The server doesn't have a "web interface" - it's a protocol server that communicates via standard input/output streams.






