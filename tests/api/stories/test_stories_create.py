"""
Test script for /stories/create endpoint
Tests request validation and endpoint functionality
"""

import httpx
import json

# Test token (replace with a valid token)
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0XzczMDM5NSIsImV4cCI6MTc2ODMyMjYwNn0.Rds0RjqyWAqPdIJsy8a7gMxG0LKG1WoAWnt2OjfO_-4"

BASE_URL = "http://localhost:8000"


def test_stories_create():
    """Test the /stories/create endpoint"""
    print("=" * 60)
    print("Testing /stories/create Endpoint")
    print("=" * 60)
    print()
    
    # Test 1: Valid request without conversation_id
    print("Test 1: Valid request (new conversation)...")
    print("   Note: This may take 2-5 minutes (Ollama is slow)...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": "Tell me a bedtime story about a brave knight"
            },
            timeout=360.0  # 6 minutes - Ollama can be very slow
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text[:200]}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Success! Conversation ID: {result.get('conversation_id')}")
            print(f"   Story Source: {result.get('story_source')}")
        elif response.status_code == 422:
            print("❌ Validation Error (422)")
            try:
                error_detail = response.json()
                print(f"   Error details: {json.dumps(error_detail, indent=2)}")
            except:
                print(f"   Error text: {response.text}")
        else:
            print(f"❌ Error: {response.text[:200]}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    print()
    
    # Test 2: Request with conversation_id
    print("Test 2: Valid request (continue conversation)...")
    print("   Note: This may take 2-5 minutes (Ollama is slow)...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": "Continue the story",
                "conversation_id": 1
            },
            timeout=360.0  # 6 minutes - Ollama can be very slow
        )
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print("✅ Success!")
        elif response.status_code == 422:
            print("❌ Validation Error (422)")
            try:
                error_detail = response.json()
                print(f"   Error details: {json.dumps(error_detail, indent=2)}")
            except:
                print(f"   Error text: {response.text}")
        else:
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    print()
    
    # Test 3: Invalid request (missing prompt)
    print("Test 3: Invalid request (missing prompt)...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json={},
            timeout=10.0
        )
        print(f"Status Code: {response.status_code}")
        if response.status_code == 422:
            print("✅ Correctly returned 422 for invalid request")
            try:
                error_detail = response.json()
                print(f"   Error details: {json.dumps(error_detail, indent=2)}")
            except:
                print(f"   Error text: {response.text}")
        else:
            print(f"   Unexpected status: {response.status_code}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    print()
    
    # Test 4: Request with null conversation_id
    print("Test 4: Request with null conversation_id...")
    print("   Note: This may take 2-5 minutes (Ollama is slow)...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": "Tell me a story",
                "conversation_id": None
            },
            timeout=360.0  # 6 minutes - Ollama can be very slow
        )
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print("✅ Success!")
        elif response.status_code == 422:
            print("❌ Validation Error (422)")
            try:
                error_detail = response.json()
                print(f"   Error details: {json.dumps(error_detail, indent=2)}")
            except:
                print(f"   Error text: {response.text}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    print()
    
    print("=" * 60)
    print("Test completed!")
    print("=" * 60)


if __name__ == "__main__":
    test_stories_create()






