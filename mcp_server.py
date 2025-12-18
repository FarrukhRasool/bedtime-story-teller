"""
MCP Server for Bedtime Story Teller Application
Implements Model Context Protocol for AI agent interactions
"""

import asyncio
import json
import signal
import sys
from typing import Any, Sequence
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, Resource, Prompt

from database import get_db, User, Conversation, Message, Base, engine
from services.story_service import StoryService
from services.conversation_service import ConversationService
from services.llm_service import LLMService
from auth import get_password_hash, authenticate_user, create_access_token
from config import OLLAMA_MODEL

# Initialize MCP server
server = Server("bedtime-story-teller")


# Initialize database on startup
@server.list_resources()
async def list_resources() -> list[Resource]:
    """
    List available resources (user data, conversations)
    """
    return [
        Resource(
            uri="user://profile",
            name="User Profile",
            description="Current user's profile information",
            mimeType="application/json"
        ),
        Resource(
            uri="conversations://list",
            name="Conversations List",
            description="List of all user conversations",
            mimeType="application/json"
        ),
    ]


@server.read_resource()
async def read_resource(uri: str) -> str:
    """
    Read a resource (user profile, conversations)
    """
    # This would need user context - for now return placeholder
    if uri == "user://profile":
        return json.dumps({"message": "User profile resource - requires authentication"})
    elif uri == "conversations://list":
        return json.dumps({"message": "Conversations list - requires authentication"})
    else:
        raise ValueError(f"Unknown resource: {uri}")


@server.list_tools()
async def list_tools() -> list[Tool]:
    """
    List available MCP tools for story generation
    """
    return [
        Tool(
            name="create_story",
            description="Create a personalized bedtime story for a child based on their age and favorite themes",
            inputSchema={
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "Story prompt or request from the child"
                    },
                    "username": {
                        "type": "string",
                        "description": "Username for authentication"
                    },
                    "password": {
                        "type": "string",
                        "description": "Password for authentication"
                    },
                    "conversation_id": {
                        "type": "integer",
                        "description": "Optional: Continue existing conversation"
                    }
                },
                "required": ["prompt", "username", "password"]
            }
        ),
        Tool(
            name="continue_story",
            description="Continue an existing bedtime story conversation",
            inputSchema={
                "type": "object",
                "properties": {
                    "conversation_id": {
                        "type": "integer",
                        "description": "ID of the conversation to continue"
                    },
                    "prompt": {
                        "type": "string",
                        "description": "What to add or continue in the story"
                    },
                    "username": {
                        "type": "string",
                        "description": "Username for authentication"
                    },
                    "password": {
                        "type": "string",
                        "description": "Password for authentication"
                    }
                },
                "required": ["conversation_id", "prompt", "username", "password"]
            }
        ),
        Tool(
            name="list_conversations",
            description="List all conversations for a user",
            inputSchema={
                "type": "object",
                "properties": {
                    "username": {
                        "type": "string",
                        "description": "Username for authentication"
                    },
                    "password": {
                        "type": "string",
                        "description": "Password for authentication"
                    }
                },
                "required": ["username", "password"]
            }
        ),
        Tool(
            name="get_conversation_messages",
            description="Get all messages from a specific conversation",
            inputSchema={
                "type": "object",
                "properties": {
                    "conversation_id": {
                        "type": "integer",
                        "description": "ID of the conversation"
                    },
                    "username": {
                        "type": "string",
                        "description": "Username for authentication"
                    },
                    "password": {
                        "type": "string",
                        "description": "Password for authentication"
                    }
                },
                "required": ["conversation_id", "username", "password"]
            }
        ),
        Tool(
            name="query_llm",
            description="Query the local LLM with a question (uses conversation history if conversation_id provided)",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The question or query to send to the LLM"
                    },
                    "username": {
                        "type": "string",
                        "description": "Username for authentication"
                    },
                    "password": {
                        "type": "string",
                        "description": "Password for authentication"
                    },
                    "conversation_id": {
                        "type": "integer",
                        "description": "Optional: Use existing conversation for context"
                    }
                },
                "required": ["query", "username", "password"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """
    Execute MCP tools
    """
    from sqlalchemy.orm import Session
    from database import SessionLocal
    
    db = SessionLocal()
    
    try:
        # Authenticate user for all tools
        username = arguments.get("username")
        password = arguments.get("password")
        
        if not username or not password:
            return [TextContent(
                type="text",
                text=json.dumps({"error": "Username and password required"})
            )]
        
        user = authenticate_user(db, username, password)
        if not user:
            return [TextContent(
                type="text",
                text=json.dumps({"error": "Authentication failed"})
            )]
        
        if name == "create_story":
            prompt = arguments.get("prompt", "")
            conversation_id = arguments.get("conversation_id")
            
            # Create structured StoryIntent from user data and raw prompt
            story_intent = StoryService.create_story_intent(user=user, raw_prompt=prompt)
            
            # Determine story source using decision policy (only for new conversations)
            story_source = None
            if not conversation_id:
                # New conversation - decide story source based on intent
                story_source = StoryService.determine_story_source(story_intent)
            
            # Get or create conversation (with story_source for new conversations)
            conversation = ConversationService.get_or_create_conversation(
                db, user.id, conversation_id, story_source
            )
            
            # Convert StoryIntent to LLM prompt
            personalized_prompt = StoryService.intent_to_prompt(story_intent)
            
            # Load conversation history
            messages = ConversationService.get_conversation_messages(db, conversation.id)
            messages.append({"role": "user", "content": personalized_prompt})
            
            # Save user message
            ConversationService.save_message(db, conversation.id, "user", prompt)
            
            # Generate story based on story_source
            story_content = await StoryService.generate_story(
                messages, 
                timeout=120,
                story_source=conversation.story_source
            )
            
            # Save assistant response
            ConversationService.save_message(db, conversation.id, "assistant", story_content)
            
            # Update conversation
            ConversationService.update_conversation_timestamp(db, conversation)
            ConversationService.auto_generate_title(db, conversation, story_content)
            
            return [TextContent(
                type="text",
                text=json.dumps({
                    "status": "success",
                    "conversation_id": conversation.id,
                    "title": conversation.title,
                    "story": story_content
                }, indent=2)
            )]
        
        elif name == "continue_story":
            conversation_id = arguments.get("conversation_id")
            prompt = arguments.get("prompt", "")
            
            # Verify conversation belongs to user
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id
            ).first()
            
            if not conversation:
                return [TextContent(
                    type="text",
                    text=json.dumps({"error": "Conversation not found or access denied"})
                )]
            
            # Create structured StoryIntent from user data and raw prompt
            story_intent = StoryService.create_story_intent(user=user, raw_prompt=prompt)
            
            # Convert StoryIntent to LLM prompt
            personalized_prompt = StoryService.intent_to_prompt(story_intent)
            
            # Load conversation history
            messages = ConversationService.get_conversation_messages(db, conversation.id)
            messages.append({"role": "user", "content": personalized_prompt})
            
            # Save user message
            ConversationService.save_message(db, conversation.id, "user", prompt)
            
            # Generate continuation
            story_content = await StoryService.generate_story(messages, timeout=120)
            
            # Save assistant response
            ConversationService.save_message(db, conversation.id, "assistant", story_content)
            
            # Update conversation
            ConversationService.update_conversation_timestamp(db, conversation)
            
            return [TextContent(
                type="text",
                text=json.dumps({
                    "status": "success",
                    "conversation_id": conversation.id,
                    "story_continuation": story_content
                }, indent=2)
            )]
        
        elif name == "list_conversations":
            conversations = ConversationService.get_user_conversations(db, user.id)
            
            result = []
            for conv in conversations:
                message_count = db.query(Message).filter(
                    Message.conversation_id == conv.id
                ).count()
                
                result.append({
                    "id": conv.id,
                    "title": conv.title,
                    "created_at": conv.created_at.isoformat(),
                    "updated_at": conv.updated_at.isoformat(),
                    "message_count": message_count
                })
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "get_conversation_messages":
            conversation_id = arguments.get("conversation_id")
            
            # Verify conversation belongs to user
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id
            ).first()
            
            if not conversation:
                return [TextContent(
                    type="text",
                    text=json.dumps({"error": "Conversation not found or access denied"})
                )]
            
            messages = ConversationService.get_conversation_messages_list(db, conversation_id)
            
            result = [
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat()
                }
                for msg in messages
            ]
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "query_llm":
            query = arguments.get("query", "")
            conversation_id = arguments.get("conversation_id")
            
            # Get or create conversation (no story_source needed for LLM queries)
            conversation = ConversationService.get_or_create_conversation(
                db, user.id, conversation_id, None
            )
            
            # Load conversation history
            messages = ConversationService.get_conversation_messages(db, conversation.id)
            messages.append({"role": "user", "content": query})
            
            # Save user message
            ConversationService.save_message(db, conversation.id, "user", query)
            
            # Get response from LLM
            ollama_response = await LLMService.chat_completion(messages)
            assistant_content = ollama_response.get("message", {}).get("content", "")
            
            # Save assistant response
            ConversationService.save_message(db, conversation.id, "assistant", assistant_content)
            
            # Update conversation timestamp
            ConversationService.update_conversation_timestamp(db, conversation)
            
            return [TextContent(
                type="text",
                text=json.dumps({
                    "status": "success",
                    "conversation_id": conversation.id,
                    "query": query,
                    "response": assistant_content
                }, indent=2)
            )]
        
        else:
            return [TextContent(
                type="text",
                text=json.dumps({"error": f"Unknown tool: {name}"})
            )]
    
    except Exception as e:
        return [TextContent(
            type="text",
            text=json.dumps({"error": str(e)})
        )]
    finally:
        db.close()


@server.list_prompts()
async def list_prompts() -> list[Prompt]:
    """
    List available prompts for story generation
    """
    return [
        Prompt(
            name="bedtime_story",
            description="Generate a personalized bedtime story",
            arguments=[
                {
                    "name": "theme",
                    "description": "Story theme (e.g., adventure, magic, animals)",
                    "required": False
                },
                {
                    "name": "age",
                    "description": "Child's age (0-18)",
                    "required": True
                }
            ]
        )
    ]


# Global flag for graceful shutdown
shutdown_event = asyncio.Event()


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    print("\n🛑 Shutting down MCP server...", file=sys.stderr)
    shutdown_event.set()


async def main():
    """
    Main entry point for MCP server
    """
    # Set up signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Create database tables
        Base.metadata.create_all(bind=engine)
        
        print("🚀 MCP Server starting...", file=sys.stderr)
        print("📡 Waiting for MCP client connection via stdio...", file=sys.stderr)
        print("💡 Press Ctrl+C to stop the server", file=sys.stderr)
        print("", file=sys.stderr)
        print("ℹ️  NOTE: MCP servers are designed to be invoked by MCP clients.", file=sys.stderr)
        print("   When run directly, the server will exit if stdin closes.", file=sys.stderr)
        print("   To test properly, use: python mcp_client_example.py", file=sys.stderr)
        print("", file=sys.stderr)
        
        # Run MCP server over stdio
        try:
            async with stdio_server() as (read_stream, write_stream):
                # Create a task that monitors for shutdown
                async def run_server():
                    try:
                        await server.run(
                            read_stream,
                            write_stream,
                            server.create_initialization_options()
                        )
                    except asyncio.CancelledError:
                        pass
                    except EOFError:
                        # EOF is normal when stdin closes - client disconnected
                        raise
                    except Exception as e:
                        print(f"❌ Server error: {e}", file=sys.stderr)
                        import traceback
                        traceback.print_exc(file=sys.stderr)
                        raise
                
                # Run server until shutdown signal
                server_task = asyncio.create_task(run_server())
                
                # Wait for shutdown signal or server completion
                try:
                    await asyncio.wait_for(
                        asyncio.gather(server_task, return_exceptions=True),
                        timeout=None
                    )
                except KeyboardInterrupt:
                    print("\n🛑 Received interrupt signal", file=sys.stderr)
                    server_task.cancel()
                    try:
                        await server_task
                    except asyncio.CancelledError:
                        pass
        except EOFError:
            print("", file=sys.stderr)
            print("⚠️  Server stopped: stdin closed (no client connected)", file=sys.stderr)
            print("", file=sys.stderr)
            print("💡 This is expected when running directly without an MCP client.", file=sys.stderr)
            print("", file=sys.stderr)
            print("To use the server:", file=sys.stderr)
            print("  1. Configure it in an MCP client (Claude Desktop, Cursor, etc.)", file=sys.stderr)
            print("  2. Or test with: python mcp_client_example.py", file=sys.stderr)
            print("", file=sys.stderr)
        except Exception as e:
            print(f"❌ Error in stdio_server context: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise
    
    except Exception as e:
        print(f"❌ Fatal error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)
    finally:
        print("✅ MCP Server stopped", file=sys.stderr)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✅ Server shutdown complete", file=sys.stderr)
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)

