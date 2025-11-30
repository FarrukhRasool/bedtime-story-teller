"""
Test script for story and conversation endpoints
"""

import httpx
import json


def test_create_story(token: str):
    """Test creating a personalized story"""
    print("Testing create story...")
    try:
        response = httpx.post(
            "http://localhost:8000/stories/create",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "prompt": "Tell me a story about a brave little knight"
            },
            timeout=120.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Story created successfully!")
            print(f"   Conversation ID: {result.get('conversation_id')}")
            print(f"   Title: {result.get('title')}")
            print(f"   Story preview: {result.get('story', '')[:100]}...")
            return result.get('conversation_id')
        else:
            print(f"❌ Error: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def test_continue_story(token: str, conversation_id: int):
    """Test continuing a story"""
    print("\nTesting continue story...")
    try:
        response = httpx.post(
            "http://localhost:8000/stories/create",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "prompt": "Continue the story",
                "conversation_id": conversation_id
            },
            timeout=120.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Story continued successfully!")
            print(f"   Story preview: {result.get('story', '')[:100]}...")
            return True
        else:
            print(f"❌ Error: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_list_conversations(token: str):
    """Test listing conversations"""
    print("\nTesting list conversations...")
    try:
        response = httpx.get(
            "http://localhost:8000/conversations",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Found {len(result)} conversations")
            for conv in result:
                print(f"   - ID: {conv.get('id')}, Title: {conv.get('title')}, Messages: {conv.get('message_count')}")
            return True
        else:
            print(f"❌ Error: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_get_messages(token: str, conversation_id: int):
    """Test getting conversation messages"""
    print("\nTesting get conversation messages...")
    try:
        response = httpx.get(
            f"http://localhost:8000/conversations/{conversation_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Found {len(result)} messages")
            for msg in result[-3:]:  # Show last 3 messages
                print(f"   [{msg.get('role')}]: {msg.get('content', '')[:80]}...")
            return True
        else:
            print(f"❌ Error: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_mcp_query_with_history(token: str):
    """Test MCP query with conversation history"""
    print("\nTesting MCP query with conversation history...")
    try:
        # First query
        response1 = httpx.post(
            "http://localhost:8000/mcp/query",
            headers={"Authorization": f"Bearer {token}"},
            json={"query": "What is 2+2?"},
            timeout=60.0
        )
        if response1.status_code == 200:
            conv_id = response1.json().get('conversation_id')
            print(f"✅ First query successful, conversation ID: {conv_id}")
            
            # Second query in same conversation
            response2 = httpx.post(
                "http://localhost:8000/mcp/query",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "query": "What about 5+5?",
                    "conversation_id": conv_id
                },
                timeout=60.0
            )
            if response2.status_code == 200:
                print(f"✅ Second query successful (with history)")
                return True
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Story and Conversation Tests")
    print("=" * 60)
    
    # First, get a token (you need to sign in first)
    print("\n⚠️  Note: You need to sign in first to get a token")
    print("   Run: python test_auth.py to get a token")
    print("   Or use curl to sign in and get a token\n")
    
    # For testing, you can manually set a token here
    # token = "YOUR_TOKEN_HERE"
    
    # For now, let's try to sign in automatically
    try:
        signin_response = httpx.post(
            "http://localhost:8000/auth/signin",
            data={
                "username": "test_512946",  # Use a test username
                "password": "mystory123"
            },
            timeout=10.0
        )
        if signin_response.status_code == 200:
            token = signin_response.json().get('access_token')
            print(f"✅ Signed in successfully\n")
        else:
            print("❌ Could not sign in. Please run test_auth.py first or sign in manually.")
            exit(1)
    except Exception as e:
        print(f"❌ Could not connect to server: {e}")
        print("   Make sure the server is running: ./run.sh")
        exit(1)
    
    # Test creating a story
    conversation_id = test_create_story(token)
    if not conversation_id:
        print("\n❌ Story creation failed.")
        exit(1)
    
    # Test continuing the story
    test_continue_story(token, conversation_id)
    
    # Test listing conversations
    test_list_conversations(token)
    
    # Test getting messages
    test_get_messages(token, conversation_id)
    
    # Test MCP query with history
    test_mcp_query_with_history(token)
    
    print("\n" + "=" * 60)
    print("✅ All story tests completed!")
    print("=" * 60)

