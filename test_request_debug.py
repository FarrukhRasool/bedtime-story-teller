#!/usr/bin/env python3
"""
Debug script to test create_story API and see detailed error messages
"""

import httpx
import json

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0XzczMDM5NSIsImV4cCI6MTc2ODMyMjYwNn0.Rds0RjqyWAqPdIJsy8a7gMxG0LKG1WoAWnt2OjfO_-4"

def test_request():
    """Test the create_story endpoint with proper request"""
    print("=" * 60)
    print("Testing create_story API Request")
    print("=" * 60)
    
    # Correct request format
    correct_request = {
        "prompt": "Tell me a bedtime story about a brave knight"
    }
    
    print("\n✅ CORRECT Request Format:")
    print(json.dumps(correct_request, indent=2))
    
    try:
        response = httpx.post(
            "http://localhost:8000/stories/create",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Content-Type": "application/json"
            },
            json=correct_request,
            timeout=120.0
        )
        
        print(f"\nStatus Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            print("\n✅ SUCCESS!")
            result = response.json()
            print(json.dumps(result, indent=2))
        elif response.status_code == 422:
            print("\n❌ 422 Validation Error - Request body doesn't match schema")
            try:
                error_detail = response.json()
                print("\nError Details:")
                print(json.dumps(error_detail, indent=2))
            except:
                print(f"\nRaw Error Response: {response.text}")
            
            print("\n" + "=" * 60)
            print("Common Issues:")
            print("=" * 60)
            print("1. Missing 'prompt' field (required)")
            print("2. Wrong Content-Type header (must be 'application/json')")
            print("3. Malformed JSON in request body")
            print("4. Wrong data types:")
            print("   - 'prompt' must be a string")
            print("   - 'conversation_id' must be an integer (if provided)")
            print("5. Using form-data instead of JSON")
            print("\n" + "=" * 60)
            print("Expected Request Schema:")
            print("=" * 60)
            print("""
{
  "prompt": "string (required)",
  "conversation_id": integer (optional)
}
            """)
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
    
    except httpx.RequestError as e:
        print(f"\n❌ Connection Error: {e}")
        print("Make sure the server is running: ./run.sh")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_request()









