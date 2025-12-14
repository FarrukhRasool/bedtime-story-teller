#!/usr/bin/env python3
"""
Script to list all chats/conversations for a specific user via MCP
"""

import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def list_user_chats(username: str, password: str, include_preview: bool = False, limit: int = None):
    """
    List all conversations/chats for a user using MCP
    
    Args:
        username: Username for authentication
        password: Password for authentication
        include_preview: Whether to include message previews
        limit: Maximum number of conversations to return
    """
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"]
    )
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Prepare arguments
                args = {
                    "username": username,
                    "password": password
                }
                
                if include_preview:
                    args["include_preview"] = True
                
                if limit:
                    args["limit"] = limit
                
                # Call the list_conversations tool
                result = await session.call_tool("list_conversations", args)
                
                if result.content:
                    data = json.loads(result.content[0].text)
                    return data
                else:
                    return {"error": "No content in response"}
    
    except Exception as e:
        return {"error": str(e)}


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="List all chats/conversations for a user",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List all conversations
  python list_user_chats.py username password
  
  # List with message previews
  python list_user_chats.py username password --preview
  
  # List only first 10 conversations
  python list_user_chats.py username password --limit 10
  
  # Interactive mode
  python list_user_chats.py
        """
    )
    
    parser.add_argument("username", nargs="?", help="Username for authentication")
    parser.add_argument("password", nargs="?", help="Password for authentication")
    parser.add_argument("--preview", action="store_true", help="Include message previews")
    parser.add_argument("--limit", type=int, help="Maximum number of conversations to return")
    parser.add_argument("--json", action="store_true", help="Output as JSON only")
    
    args = parser.parse_args()
    
    # Interactive mode if no arguments provided
    if not args.username or not args.password:
        print("=" * 60)
        print("List User Chats - Interactive Mode")
        print("=" * 60)
        print()
        
        username = input("Username: ").strip()
        if not username:
            print("❌ Username is required", file=sys.stderr)
            sys.exit(1)
        
        import getpass
        password = getpass.getpass("Password: ")
        if not password:
            print("❌ Password is required", file=sys.stderr)
            sys.exit(1)
    else:
        username = args.username
        password = args.password
    
    # Call the async function
    try:
        result = asyncio.run(list_user_chats(
            username,
            password,
            include_preview=args.preview,
            limit=args.limit
        ))
        
        if args.json:
            # JSON output only
            print(json.dumps(result, indent=2))
        else:
            # Formatted output
            if "error" in result:
                print(f"❌ Error: {result['error']}", file=sys.stderr)
                sys.exit(1)
            
            if result.get("status") == "success":
                conversations = result.get("conversations", [])
                total = result.get("total_conversations", 0)
                
                print("=" * 60)
                print(f"Chats/Conversations for user: {username}")
                print("=" * 60)
                print(f"\n📚 Total conversations: {total}\n")
                
                if not conversations:
                    print("   No conversations found.")
                else:
                    for i, conv in enumerate(conversations, 1):
                        print(f"{i}. Conversation ID: {conv['id']}")
                        print(f"   Title: {conv.get('title', 'No title')}")
                        print(f"   Messages: {conv['message_count']}")
                        print(f"   Created: {conv['created_at'][:19]}")
                        print(f"   Updated: {conv['updated_at'][:19]}")
                        
                        if args.preview:
                            if "first_message_preview" in conv:
                                print(f"   First message ({conv.get('first_message_role', 'unknown')}):")
                                print(f"      {conv['first_message_preview']}")
                            
                            if "last_message_preview" in conv:
                                print(f"   Last message ({conv.get('last_message_role', 'unknown')}):")
                                print(f"      {conv['last_message_preview']}")
                        
                        print()
                
                print("=" * 60)
            else:
                print(f"❌ Error: {result.get('error', 'Unknown error')}", file=sys.stderr)
                sys.exit(1)
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()


