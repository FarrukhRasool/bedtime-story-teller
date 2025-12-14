# MCP Architecture Guide

## What is MCP?

Model Context Protocol (MCP) is a standardized protocol for connecting AI applications to external tools, data sources, and services. It uses **stdio** (standard input/output) communication instead of HTTP.

## Architecture Overview

```
AI Application (Host)
    ↓
MCP Client
    ↓ (stdio/JSON-RPC)
MCP Server (this application)
    ↓
Tools, Resources, Prompts
```

## MCP Server Implementation

This project now includes a proper MCP server implementation in `mcp_server.py` that:

- **Communicates via stdio** (not HTTP)
- **Exposes Tools** for story generation and conversation management
- **Provides Resources** for user data and conversations
- **Offers Prompts** for story generation templates

## MCP Tools Available

1. **`create_story`** - Create personalized bedtime story
2. **`continue_story`** - Continue an existing story
3. **`list_conversations`** - List user's conversations
4. **`get_conversation_messages`** - Get messages from a conversation
5. **`query_llm`** - Query LLM with conversation history

## Running the MCP Server

The MCP server runs via stdio and is typically invoked by an MCP client:

```bash
python mcp_server.py
```

The server communicates via standard input/output using JSON-RPC 2.0 protocol.

## Using with MCP Clients

MCP clients (like Claude Desktop, Cursor, etc.) can connect to this server by configuring it in their MCP settings.

### Example Configuration

```json
{
  "mcpServers": {
    "bedtime-story-teller": {
      "command": "python",
      "args": ["/path/to/mcp_server.py"]
    }
  }
}
```

## MCP vs REST API

### Current Setup: Both Available

- **MCP Server** (`mcp_server.py`) - For AI agent integration via stdio
- **REST API** (`app.py`) - For web/HTTP clients

You can use either or both depending on your needs.

## Testing the MCP Server

Use the example client:

```bash
python mcp_client_example.py
```

This demonstrates how to connect to and use the MCP server.

## Key Differences from REST API

| Aspect | REST API | MCP Server |
|--------|----------|------------|
| Communication | HTTP | stdio (JSON-RPC) |
| Protocol | REST | MCP Protocol |
| Use Case | Web apps, mobile | AI agents, IDEs |
| Authentication | JWT tokens | Username/password in tool calls |
| Discovery | OpenAPI/Swagger | MCP tool/resource listing |

## Migration Notes

The REST API (`app.py`) is still available for backward compatibility. The MCP server (`mcp_server.py`) provides the same functionality but through the MCP protocol for AI agent integration.






