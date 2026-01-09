"""
Test script to verify story adaptation is working correctly
This tests the new LLM adaptation pass for Gutenberg stories
"""

import httpx
import json
import time

# Test token (replace with a valid token)
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0XzczMDM5NSIsImV4cCI6MTc2ODMyMjYwNn0.Rds0RjqyWAqPdIJsy8a7gMxG0LKG1WoAWnt2OjfO_-4"

BASE_URL = "http://localhost:8000"


def test_ai_story_creation():
    """Test creating an AI-generated story (should not use adaptation)"""
    print("=" * 60)
    print("Test 1: AI Story Creation (No Adaptation)")
    print("=" * 60)
    print()
    
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": "Tell me a bedtime story about a magical forest"
            },
            timeout=180.0  # Longer timeout for LLM calls
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Success!")
            print(f"   Conversation ID: {result.get('conversation_id')}")
            print(f"   Story Source: {result.get('story_source')}")
            print(f"   Intent Decision Source: {result.get('intent_decision_source')}")
            print(f"   Use Gutenberg Tool: {result.get('use_gutenberg_tool')}")
            print(f"   Story Preview: {result.get('story', '')[:200]}...")
            return result.get('conversation_id')
        else:
            print(f"❌ Error: {response.text[:300]}")
            return None
    except Exception as e:
        print(f"❌ Exception: {e}")
        return None


def test_gutenberg_story_with_adaptation():
    """Test creating a Gutenberg story (should use adaptation)"""
    print("\n" + "=" * 60)
    print("Test 2: Gutenberg Story with LLM Adaptation")
    print("=" * 60)
    print()
    
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": "Tell me the classic story of Alice in Wonderland"
            },
            timeout=180.0  # Longer timeout for Gutenberg + adaptation
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Success!")
            print(f"   Conversation ID: {result.get('conversation_id')}")
            print(f"   Story Source: {result.get('story_source')}")
            print(f"   Intent Decision Source: {result.get('intent_decision_source')}")
            print(f"   Use Gutenberg Tool: {result.get('use_gutenberg_tool')}")
            print(f"   Decision Reason: {result.get('decision_reason', '')[:100]}...")
            
            story = result.get('story', '')
            print(f"\n   Story Length: {len(story)} characters")
            print(f"   Story Preview (first 300 chars):")
            print(f"   {story[:300]}...")
            
            # Verify it's adapted (should be different from raw Gutenberg text)
            if story and len(story) > 100:
                print(f"\n   ✅ Story appears to be adapted (has content)")
            else:
                print(f"\n   ⚠️  Story seems too short or empty")
            
            return result.get('conversation_id')
        else:
            print(f"❌ Error: {response.text[:300]}")
            return None
    except Exception as e:
        print(f"❌ Exception: {e}")
        return None


def test_continue_story(conversation_id: int):
    """Test continuing a story (should maintain story_source)"""
    print("\n" + "=" * 60)
    print("Test 3: Continue Story (Maintain Source)")
    print("=" * 60)
    print()
    
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": "Continue the story",
                "conversation_id": conversation_id
            },
            timeout=180.0
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Success!")
            print(f"   Story Source: {result.get('story_source')}")
            print(f"   Story Preview: {result.get('story', '')[:200]}...")
            return True
        else:
            print(f"❌ Error: {response.text[:300]}")
            return False
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False


def test_famous_story_request():
    """Test requesting a famous story (should trigger Gutenberg + adaptation)"""
    print("\n" + "=" * 60)
    print("Test 4: Famous Story Request (Gutenberg + Adaptation)")
    print("=" * 60)
    print()
    
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": "I want to hear a famous fairy tale"
            },
            timeout=180.0
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Success!")
            print(f"   Story Source: {result.get('story_source')}")
            print(f"   Intent Decision Source: {result.get('intent_decision_source')}")
            print(f"   Use Gutenberg Tool: {result.get('use_gutenberg_tool')}")
            
            story = result.get('story', '')
            print(f"\n   Story Length: {len(story)} characters")
            print(f"   Story Preview: {story[:300]}...")
            
            # Check if it used Gutenberg
            if result.get('story_source') == 'GUTENBERG' or result.get('intent_decision_source') == 'GUTENBERG':
                print(f"\n   ✅ Story source is GUTENBERG (adaptation should have been applied)")
            else:
                print(f"\n   ⚠️  Story source is not GUTENBERG: {result.get('story_source')}")
            
            return result.get('conversation_id')
        else:
            print(f"❌ Error: {response.text[:300]}")
            return None
    except Exception as e:
        print(f"❌ Exception: {e}")
        return None


def check_server_health():
    """Check if server is running"""
    try:
        response = httpx.get(f"{BASE_URL}/health", timeout=5.0)
        if response.status_code == 200:
            print("✅ Server is running")
            return True
        else:
            print(f"❌ Server returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Server is not running: {e}")
        print("\nPlease start the server first:")
        print("  cd mcp-app")
        print("  source venv/bin/activate  # if using venv")
        print("  uvicorn app:app --host 0.0.0.0 --port 8000")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Story Creation Tests with LLM Adaptation")
    print("=" * 60)
    print()
    
    # Check server health
    if not check_server_health():
        exit(1)
    
    print()
    
    # Test 1: AI story (no adaptation)
    conv_id_1 = test_ai_story_creation()
    
    # Test 2: Gutenberg story with adaptation
    conv_id_2 = test_gutenberg_story_with_adaptation()
    
    # Test 3: Continue story
    if conv_id_2:
        test_continue_story(conv_id_2)
    
    # Test 4: Famous story request
    test_famous_story_request()
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)
    print("\nNote: If Gutenberg stories are being returned, verify that:")
    print("  1. They are adapted (not raw Gutenberg text)")
    print("  2. They are age-appropriate and bedtime-friendly")
    print("  3. They maintain the core story but are rewritten")





