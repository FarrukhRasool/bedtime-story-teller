"""
Test client to verify MCP server is working with local LLM
Tests MCP tools via stdio protocol
"""

import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from database import SessionLocal, User


async def test_list_conversations(username: str, password: str, include_preview: bool = False):
    """
    Test listing all conversations/chats for a user
    
    Args:
        username: Username for authentication
        password: Password for authentication
        include_preview: Whether to include message previews
    """
    print("\n" + "=" * 60)
    print("Testing: List User Chats/Conversations")
    print("=" * 60)
    
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"]
    )
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                print(f"✅ Connected to MCP server")
                print(f"📝 Testing with user: {username}")
                
                # Prepare arguments
                args = {
                    "username": username,
                    "password": password
                }
                
                if include_preview:
                    args["include_preview"] = True
                    print("📋 Including message previews")
                
                # Call the list_conversations tool
                print("\n🔍 Calling list_conversations tool...")
                result = await session.call_tool("list_conversations", args)
                
                if result.content:
                    data = json.loads(result.content[0].text)
                    
                    if "error" in data:
                        print(f"❌ Error: {data['error']}")
                        return False
                    
                    if data.get("status") == "success":
                        conversations = data.get("conversations", [])
                        total = data.get("total_conversations", 0)
                        
                        print(f"\n✅ Success! Found {total} conversation(s)")
                        print("\n📚 Conversation Details:")
                        print("-" * 60)
                        
                        if not conversations:
                            print("   No conversations found.")
                        else:
                            for i, conv in enumerate(conversations, 1):
                                print(f"\n{i}. Conversation ID: {conv['id']}")
                                print(f"   Title: {conv.get('title', 'No title')}")
                                print(f"   Messages: {conv['message_count']}")
                                print(f"   Created: {conv['created_at'][:19]}")
                                print(f"   Updated: {conv['updated_at'][:19]}")
                                
                                if include_preview:
                                    if "first_message_preview" in conv:
                                        print(f"   First message ({conv.get('first_message_role', 'unknown')}):")
                                        print(f"      {conv['first_message_preview']}")
                                    
                                    if "last_message_preview" in conv:
                                        print(f"   Last message ({conv.get('last_message_role', 'unknown')}):")
                                        print(f"      {conv['last_message_preview']}")
                        
                        print("-" * 60)
                        return True
                    else:
                        print(f"❌ Unexpected response: {data}")
                        return False
                else:
                    print("❌ No content in response")
                    return False
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_list_conversations_with_limit(username: str, password: str, limit: int = 5):
    """
    Test listing conversations with a limit
    
    Args:
        username: Username for authentication
        password: Password for authentication
        limit: Maximum number of conversations to return
    """
    print("\n" + "=" * 60)
    print(f"Testing: List User Chats (Limited to {limit})")
    print("=" * 60)
    
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"]
    )
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                print(f"✅ Connected to MCP server")
                
                args = {
                    "username": username,
                    "password": password,
                    "limit": limit
                }
                
                print(f"\n🔍 Calling list_conversations tool with limit={limit}...")
                result = await session.call_tool("list_conversations", args)
                
                if result.content:
                    data = json.loads(result.content[0].text)
                    
                    if "error" in data:
                        print(f"❌ Error: {data['error']}")
                        return False
                    
                    if data.get("status") == "success":
                        conversations = data.get("conversations", [])
                        total = data.get("total_conversations", 0)
                        
                        print(f"\n✅ Success! Returned {len(conversations)} of {total} conversation(s)")
                        print(f"   (Limited to {limit})")
                        return True
                    else:
                        print(f"❌ Unexpected response: {data}")
                        return False
                else:
                    print("❌ No content in response")
                    return False
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def run_all_tests():
    """Run all tests"""
    # Test user credentials (update these or create user via create_user.py)
    test_username = "princess_luna"
    test_password = "mystory123"
    
    print("=" * 60)
    print("MCP Server Test Client - List User Chats")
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
    except Exception as e:
        print(f"❌ Error checking database: {e}")
        return
    finally:
        db.close()
    
    # Run tests
    results = []
    
    # Test 1: List all conversations
    result1 = await test_list_conversations(test_username, test_password, include_preview=False)
    results.append(("List conversations (basic)", result1))
    
    # Test 2: List conversations with previews
    result2 = await test_list_conversations(test_username, test_password, include_preview=True)
    results.append(("List conversations (with previews)", result2))
    
    # Test 3: List conversations with limit
    result3 = await test_list_conversations_with_limit(test_username, test_password, limit=5)
    results.append(("List conversations (with limit)", result3))
    
    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(result for _, result in results)
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed")
    print("=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(run_all_tests())
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

