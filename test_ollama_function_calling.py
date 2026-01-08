"""
Test Ollama function calling for Gutenberg tools
"""

import asyncio
import sys
import os
import importlib.util

# Import modules directly
spec = importlib.util.spec_from_file_location(
    "ollama_tools", 
    os.path.join(os.path.dirname(__file__), "services", "ollama_tools.py")
)
ollama_tools = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ollama_tools)

OllamaTools = ollama_tools.OllamaTools


async def test_gutenberg_tools_definition():
    """Test that Gutenberg tools are properly defined"""
    print("=" * 60)
    print("Testing Ollama Function Calling Tools")
    print("=" * 60)
    print()
    
    # Test 1: Get tool definitions
    print("Test 1: Getting Gutenberg tool definitions...")
    tools = OllamaTools.get_gutenberg_tools()
    
    print(f"✅ Found {len(tools)} tools:")
    for tool in tools:
        func = tool.get("function", {})
        print(f"   - {func.get('name')}: {func.get('description', '')[:60]}...")
    print()
    
    # Test 2: Verify tool structure
    print("Test 2: Verifying tool structure...")
    for tool in tools:
        assert "type" in tool, "Tool missing 'type'"
        assert tool["type"] == "function", "Tool type should be 'function'"
        assert "function" in tool, "Tool missing 'function'"
        func = tool["function"]
        assert "name" in func, "Function missing 'name'"
        assert "description" in func, "Function missing 'description'"
        assert "parameters" in func, "Function missing 'parameters'"
        print(f"   ✅ {func['name']} structure valid")
    print()
    
    # Test 3: Test tool execution - search
    print("Test 3: Testing tool execution - search_stories...")
    try:
        result = await OllamaTools.execute_tool_call(
            tool_name="gutenberg_search_stories",
            arguments={"query": "fairy tale", "limit": 3}
        )
        
        if "error" in result:
            print(f"   ❌ Error: {result['error']}")
        else:
            print(f"   ✅ Search successful!")
            print(f"      Found {result.get('count', 0)} results")
            if result.get('result'):
                print(f"      First result: {result['result'][0].get('title', 'Unknown')}")
    except Exception as e:
        print(f"   ❌ Exception: {e}")
    print()
    
    # Test 4: Test tool execution - fetch
    print("Test 4: Testing tool execution - fetch_story_text...")
    try:
        result = await OllamaTools.execute_tool_call(
            tool_name="gutenberg_fetch_story_text",
            arguments={"book_id": 11}  # Alice in Wonderland
        )
        
        if "error" in result:
            print(f"   ❌ Error: {result['error']}")
        else:
            print(f"   ✅ Fetch successful!")
            print(f"      Book ID: {result.get('book_id')}")
            print(f"      Text length: {result.get('text_length', 0)} characters")
            print(f"      Preview: {result.get('text_preview', '')[:100]}...")
    except Exception as e:
        print(f"   ❌ Exception: {e}")
    print()
    
    # Test 5: Test invalid tool
    print("Test 5: Testing invalid tool name...")
    try:
        result = await OllamaTools.execute_tool_call(
            tool_name="invalid_tool",
            arguments={}
        )
        if "error" in result:
            print(f"   ✅ Correctly handled invalid tool: {result['error']}")
        else:
            print(f"   ⚠️  Invalid tool didn't return error")
    except Exception as e:
        print(f"   ❌ Exception: {e}")
    print()
    
    # Test 6: Format tool result for LLM
    print("Test 6: Testing tool result formatting for LLM...")
    try:
        search_result = {
            "tool": "gutenberg_search_stories",
            "result": [
                {
                    "id": 11,
                    "title": "Alice's Adventures in Wonderland",
                    "authors": ["Carroll, Lewis"]
                }
            ],
            "count": 1
        }
        formatted = OllamaTools.format_tool_result_for_llm(search_result)
        print(f"   ✅ Formatted result:")
        print(f"      {formatted[:150]}...")
    except Exception as e:
        print(f"   ❌ Exception: {e}")
    print()
    
    print("=" * 60)
    print("✅ Ollama function calling tools tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_gutenberg_tools_definition())





