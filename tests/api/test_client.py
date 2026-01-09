"""
Simple test client to verify MCP server is working with local LLM
"""

import httpx
import json


def test_health():
    """Test if the server is running and Ollama is connected"""
    print("Testing server health...")
    try:
        response = httpx.get("http://localhost:8000/health", timeout=5.0)
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False


def test_mcp_query():
    """Test the MCP query endpoint"""
    print("\nTesting MCP query endpoint...")
    try:
        response = httpx.post(
            "http://localhost:8000/mcp/query",
            json={"query": "Hello! Can you tell me what 2+2 equals?"},
            timeout=60.0
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        print(f"Query: {result.get('query')}")
        print(f"Response: {result.get('response')}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False


def test_chat_completions():
    """Test the OpenAI-compatible chat completions endpoint"""
    print("\nTesting chat completions endpoint...")
    try:
        response = httpx.post(
            "http://localhost:8000/v1/chat/completions",
            json={
                "model": "mistral:latest",
                "messages": [
                    {"role": "user", "content": "What is the capital of Germany?"}
                ]
            },
            timeout=60.0
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        print(f"Model: {result.get('model')}")
        if result.get("choices"):
            print(f"Response: {result['choices'][0]['message']['content']}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("MCP Server Test Client")
    print("=" * 50)
    
    # Test health
    if not test_health():
        print("\n❌ Health check failed. Make sure the server is running.")
        exit(1)
    
    # Test MCP query
    test_mcp_query()
    
    # Test chat completions
    test_chat_completions()
    
    print("\n" + "=" * 50)
    print("Tests completed!")

