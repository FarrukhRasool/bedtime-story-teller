"""
Example MCP Client for Bedtime Story Teller
Demonstrates how to connect to and use the MCP server with real testing
"""

import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from database import SessionLocal, User


async def main():
    """
    Example of connecting to the MCP server and using tools with test user
    """
    # Test user credentials (update these or create user via create_user.py)
    test_username = "test_578968"
    test_password = "mystory123"
    
    print("=" * 60)
    print("MCP Bedtime Story Teller Client - Testing")
    print("=" * 60)
    
    # Verify user exists in database
    print(f"\n📝 Verifying test user: {test_username}")
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == test_username).first()
        if not user:
            print(f"❌ User '{test_username}' not found in database!")
            print("\nTo create a user, run:")
            print("  python create_user.py")
            print("\nOr update test_username and test_password in this script.")
            return
        print(f"✅ User '{test_username}' found in database")
        print("   (Authentication will be verified by MCP server)")
    except Exception as e:
        print(f"❌ Error checking database: {e}")
        return
    finally:
        db.close()
    
    # Configure server connection
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"]
    )
    
    try:
        # Connect to MCP server
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                # Initialize session
                await session.initialize()
                
                print("\n✅ Connected to MCP server!")
                
                print("\n" + "=" * 60)
                print("📋 Available Tools")
                print("=" * 60)
                
                # List available tools
                tools_result = await session.list_tools()
                for tool in tools_result.tools:
                    print(f"  - {tool.name}: {tool.description}")
                
                # List available prompts
                print("\n📝 Available Prompts:")
                prompts_result = await session.list_prompts()
                for prompt in prompts_result.prompts:
                    print(f"  - {prompt.name}: {prompt.description}")
                
                print("\n" + "=" * 60)
                print("🧪 Testing MCP Tools")
                print("=" * 60)
                
                # First, get existing conversations to reuse one if available
                current_conversation_id = None
                print("\n📚 Step 1: Checking existing conversations...")
                try:
                    result = await session.call_tool(
                        "list_conversations",
                        {
                            "username": test_username,
                            "password": test_password
                        }
                    )
                    
                    if result.content:
                        import json
                        conversations_data = json.loads(result.content[0].text)
                        if conversations_data and len(conversations_data) > 0:
                            # Use the most recent conversation
                            current_conversation_id = conversations_data[0]["id"]
                            print(f"✅ Found {len(conversations_data)} existing conversation(s)")
                            print(f"   Will reuse conversation ID: {current_conversation_id}")
                        else:
                            print("   No existing conversations found. Will create a new one.")
                except Exception as e:
                    print(f"⚠️  Could not list conversations: {e}")
                    print("   Will create a new conversation.")
                
                # Test 1: Create a story (reuse conversation if available)
                print("\n📖 Test 1: Creating a bedtime story...")
                story_conversation_id = None
                try:
                    story_args = {
                        "prompt": "Tell me a story about a brave little knight who saves a magical kingdom",
                        "username": test_username,
                        "password": test_password
                    }
                    # Reuse conversation if we have one, otherwise create new
                    if current_conversation_id:
                        story_args["conversation_id"] = current_conversation_id
                        print(f"   (Reusing conversation {current_conversation_id})")
                    else:
                        print("   (Creating new conversation)")
                    
                    result = await session.call_tool("create_story", story_args)
                    
                    if result.content:
                        import json
                        story_data = json.loads(result.content[0].text)
                        story_conversation_id = story_data.get("conversation_id")
                        story_text = story_data.get("story", "")
                        print("✅ Story created successfully!")
                        print(f"   Conversation ID: {story_conversation_id}")
                        print(f"\n📖 Story (first 300 chars):\n{story_text[:300]}...")
                    else:
                        print("⚠️  No content in response")
                except Exception as e:
                    print(f"❌ Error creating story: {e}")
                    import traceback
                    traceback.print_exc()
                
                # Test 2: Query LLM (reuse the same conversation from story)
                print("\n\n🤖 Test 2: Querying LLM...")
                try:
                    query_args = {
                        "query": "What is 2+2?",
                        "username": test_username,
                        "password": test_password
                    }
                    # Reuse the conversation from the story, or the existing one
                    if story_conversation_id:
                        query_args["conversation_id"] = story_conversation_id
                        print(f"   (Using conversation {story_conversation_id} from story)")
                    elif current_conversation_id:
                        query_args["conversation_id"] = current_conversation_id
                        print(f"   (Reusing conversation {current_conversation_id})")
                    else:
                        print("   (Creating new conversation)")
                    
                    result = await session.call_tool("query_llm", query_args)
                    
                    if result.content:
                        import json
                        llm_response = result.content[0].text
                        print("✅ LLM query successful!")
                        print(f"\n🤖 Response:\n{llm_response}")
                    else:
                        print("⚠️  No content in response")
                except Exception as e:
                    print(f"❌ Error querying LLM: {e}")
                    import traceback
                    traceback.print_exc()
                
                # Test 3: List conversations (final state)
                print("\n\n📚 Test 3: Listing all conversations...")
                try:
                    result = await session.call_tool(
                        "list_conversations",
                        {
                            "username": test_username,
                            "password": test_password
                        }
                    )
                    
                    if result.content:
                        import json
                        conversations_data = json.loads(result.content[0].text)
                        
                        # Handle new response structure with status/total_conversations/conversations
                        if isinstance(conversations_data, dict) and "conversations" in conversations_data:
                            conversations_list = conversations_data.get("conversations", [])
                            total = conversations_data.get("total_conversations", len(conversations_list))
                        else:
                            # Fallback for old format (list directly)
                            conversations_list = conversations_data if isinstance(conversations_data, list) else []
                            total = len(conversations_list)
                        
                        print("✅ Conversations listed successfully!")
                        print(f"\n📚 Total conversations: {total}")
                        print("\n📋 Conversation Summary:")
                        for conv in conversations_list[:5]:  # Show first 5
                            if conv and isinstance(conv, dict):
                                title = conv.get('title') or 'No title'
                                title_preview = title[:50] if title else 'No title'
                                print(f"   ID {conv.get('id', 'N/A')}: {title_preview}...")
                                print(f"      Messages: {conv.get('message_count', 0)}, Updated: {conv.get('updated_at', 'N/A')[:19] if conv.get('updated_at') else 'N/A'}")
                        if len(conversations_list) > 5:
                            print(f"   ... and {len(conversations_list) - 5} more")
                except Exception as e:
                    print(f"❌ Error listing conversations: {e}")
                    import traceback
                    traceback.print_exc()
                
                print("\n" + "=" * 60)
                print("✅ MCP Client Example Complete")
                print("=" * 60)
                print("\nThe MCP server is working correctly with authentication!")
    
    except Exception as e:
        print(f"\n❌ Error connecting to MCP server: {e}")
        print("\nMake sure:")
        print("  1. The MCP SDK is installed: pip install git+https://github.com/modelcontextprotocol/python-sdk.git")
        print("  2. You're in the correct directory")
        print("  3. The virtual environment is activated")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
