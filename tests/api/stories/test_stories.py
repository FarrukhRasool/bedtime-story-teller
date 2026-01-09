"""
Test script for story and conversation endpoints
"""

import httpx
import json

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0XzczMDM5NSIsImV4cCI6MTc2ODMyMjYwNn0.Rds0RjqyWAqPdIJsy8a7gMxG0LKG1WoAWnt2OjfO_-4"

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
                story_source = conv.get('story_source', 'MISSING')
                print(f"   - ID: {conv.get('id')}, Title: {conv.get('title')}, Messages: {conv.get('message_count')}, Story Source: {story_source}")
            
            # Verify story_source is present in all conversations
            all_have_source = all('story_source' in conv for conv in result)
            if all_have_source:
                print(f"✅ All conversations include 'story_source' field")
            else:
                print(f"⚠️  Some conversations are missing 'story_source' field")
            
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


def test_conversation_limit(token: str):
    """Test that only 10 conversations are kept per user"""
    print("\nTesting conversation limit (max 10 conversations)...")
    try:
        # Get initial conversation count
        response = httpx.get(
            "http://localhost:8000/conversations",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10.0
        )
        if response.status_code != 200:
            print(f"❌ Error getting conversations: {response.text}")
            return False
        
        initial_conversations = response.json()
        initial_count = len(initial_conversations)
        print(f"   Initial conversation count: {initial_count}")
        
        # Create 5 new conversations to test the limit
        print(f"   Creating 5 new conversations...")
        new_conversation_ids = []
        for i in range(5):
            response = httpx.post(
                "http://localhost:8000/mcp/query",
                headers={"Authorization": f"Bearer {token}"},
                json={"query": f"Test conversation {i+1}"},
                timeout=60.0
            )
            if response.status_code == 200:
                conv_id = response.json().get('conversation_id')
                new_conversation_ids.append(conv_id)
                print(f"   ✅ Created conversation {i+1} (ID: {conv_id})")
            else:
                print(f"   ❌ Failed to create conversation {i+1}: {response.text}")
        
        # Check final conversation count
        response = httpx.get(
            "http://localhost:8000/conversations",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10.0
        )
        if response.status_code != 200:
            print(f"❌ Error getting conversations: {response.text}")
            return False
        
        final_conversations = response.json()
        final_count = len(final_conversations)
        print(f"   Final conversation count: {final_count}")
        
        # Verify we have exactly 10 conversations
        if final_count == 10:
            print(f"✅ Conversation limit working correctly! Exactly 10 conversations kept.")
            print(f"   Conversation IDs (newest to oldest): {[c.get('id') for c in final_conversations]}")
            return True
        else:
            print(f"❌ Expected 10 conversations, but found {final_count}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Story and Conversation Tests")
    print("=" * 60)
    
    # Use the token defined at the top of the file
    token = TOKEN
    print(f"\n✅ Using token for user: test_730395 (Farrukh Rasool)\n")
    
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
    
    # Test conversation limit (10 conversations max)
    test_conversation_limit(token)
    
    print("\n" + "=" * 60)
    print("✅ All story tests completed!")
    print("=" * 60)

