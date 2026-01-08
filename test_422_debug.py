"""
Debug 422 errors for /stories/create endpoint
"""

import httpx
import json

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0XzczMDM5NSIsImV4cCI6MTc2ODMyMjYwNn0.Rds0RjqyWAqPdIJsy8a7gMxG0LKG1WoAWnt2OjfO_-4"
BASE_URL = "http://localhost:8000"

def test_422_scenarios():
    """Test various scenarios that might cause 422"""
    print("=" * 60)
    print("Testing 422 Validation Errors")
    print("=" * 60)
    print()
    
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
    
    # Test 1: Missing prompt
    print("Test 1: Missing 'prompt' field...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers=headers,
            json={},
            timeout=5.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 422:
            error = response.json()
            print(f"✅ Got 422 as expected")
            print(f"Error: {json.dumps(error, indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Test 2: Empty prompt string
    print("Test 2: Empty prompt string...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers=headers,
            json={"prompt": ""},
            timeout=5.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 422:
            error = response.json()
            print(f"✅ Got 422 as expected")
            print(f"Error: {json.dumps(error, indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Test 3: Whitespace-only prompt
    print("Test 3: Whitespace-only prompt...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers=headers,
            json={"prompt": "   "},
            timeout=5.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 422:
            error = response.json()
            print(f"✅ Got 422 as expected")
            print(f"Error: {json.dumps(error, indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Test 4: Wrong type for prompt
    print("Test 4: Wrong type for prompt (number instead of string)...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers=headers,
            json={"prompt": 123},
            timeout=5.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 422:
            error = response.json()
            print(f"✅ Got 422 as expected")
            print(f"Error: {json.dumps(error, indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Test 5: Wrong type for conversation_id
    print("Test 5: Wrong type for conversation_id (string instead of int)...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers=headers,
            json={"prompt": "Tell me a story", "conversation_id": "abc"},
            timeout=5.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 422:
            error = response.json()
            print(f"✅ Got 422 as expected")
            print(f"Error: {json.dumps(error, indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Test 6: Valid request (should work)
    print("Test 6: Valid request (should return 200 or timeout)...")
    try:
        response = httpx.post(
            f"{BASE_URL}/stories/create",
            headers=headers,
            json={"prompt": "Tell me a short story"},
            timeout=10.0  # Short timeout to see if it validates
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("✅ Valid request accepted!")
        elif response.status_code == 422:
            error = response.json()
            print(f"❌ Got 422 for valid request!")
            print(f"Error: {json.dumps(error, indent=2)}")
        else:
            print(f"Response: {response.text[:200]}")
    except httpx.TimeoutException:
        print("⚠️  Request timed out (endpoint is processing, validation passed)")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    print("=" * 60)
    print("Expected Valid Request Format:")
    print("=" * 60)
    print("""
{
  "prompt": "Tell me a story",           // Required: string, min 1 char
  "conversation_id": 123                 // Optional: integer or null
}
    """)
    print("=" * 60)

if __name__ == "__main__":
    test_422_scenarios()






