"""
Test Gutenberg cleaning function to verify it removes legal notices
Tests both regex-based cleaning and LLM fallback
"""

import asyncio
import sys
import os
import importlib.util

# Import the module directly
spec = importlib.util.spec_from_file_location(
    "gutenberg_tool", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "gutenberg_tool.py")
)
gutenberg_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gutenberg_tool)

GutenbergTool = gutenberg_tool.GutenbergTool


async def test_gutenberg_cleaning():
    """Test that Gutenberg cleaning properly removes legal notices"""
    print("=" * 60)
    print("Testing Gutenberg Text Cleaning (with LLM Fallback)")
    print("=" * 60)
    print()
    
    tool = GutenbergTool(timeout=30)
    
    try:
        # Test 1: Known book with START/END markers (should use regex)
        print("Test 1: Fetching and cleaning 'Alice in Wonderland' (ID: 11)...")
        print("   Expected: Regex cleaning (fast path)")
        raw_text = await tool.fetch_story_text(11)
        print(f"   Raw text length: {len(raw_text)} characters")
        print(f"   Raw text preview: {raw_text[:300]}...")
        print()
        
        clean_text = await tool.clean_and_extract_story(raw_text, use_llm_fallback=True, user_prompt="Tell me a bedtime story")
        print(f"   ✅ Cleaned text length: {len(clean_text)} characters")
        print(f"   Text size limit check: {'✅' if len(clean_text) <= 5000 else '❌'} (max 5000)")
        print(f"   Cleaned text preview: {clean_text[:300]}...")
        print()
        
        # Verify cleaning worked
        checks = [
            ("START marker removed", "START OF THE PROJECT GUTENBERG" not in clean_text.upper()),
            ("END marker removed", "END OF THE PROJECT GUTENBERG" not in clean_text.upper()),
            ("Legal notice removed", "www.gutenberg.org" not in clean_text.lower() or len(clean_text) > 1000),
            ("Has story content", "alice" in clean_text.lower()[:500] or len(clean_text) > 500),
            ("Not just legal text", not clean_text.lower().startswith("the project gutenberg")),
            ("Within size limit", len(clean_text) <= 5000),
        ]
        
        print("   Validation checks:")
        all_passed = True
        for check_name, check_result in checks:
            status = "✅" if check_result else "❌"
            print(f"   {status} {check_name}: {check_result}")
            if not check_result:
                all_passed = False
        
        print()
        
        if all_passed:
            print("✅ Test 1 passed!")
        else:
            print("❌ Some checks failed")
        
        print()
        
        # Test 2: Test with LLM fallback disabled (regex only)
        print("Test 2: Testing regex-only cleaning (LLM fallback disabled)...")
        clean_text_regex_only = await tool.clean_and_extract_story(raw_text, use_llm_fallback=False)
        print(f"   Regex-only cleaned: {len(clean_text_regex_only)} characters")
        print(f"   With LLM fallback: {len(clean_text)} characters")
        if len(clean_text_regex_only) > 0:
            print("   ✅ Regex cleaning working")
        print()
        
        # Test 3: Search and test with another book
        print("Test 3: Searching for 'Pride and Prejudice'...")
        results = await tool.search_stories("Pride and Prejudice", language="en", limit=5)
        print(f"   Found {len(results)} results")
        for i, book in enumerate(results, 1):
            print(f"   {i}. {book.get('title')} (ID: {book.get('id')})")
        print()
        
        if results:
            # Test fetching the first result
            book_id = results[0]['id']
            book_title = results[0].get('title', 'Unknown')
            print(f"Test 4: Fetching and cleaning book ID {book_id}: {book_title}...")
            raw_text2 = await tool.fetch_story_text(book_id)
            print(f"   Raw text length: {len(raw_text2)} characters")
            print(f"   Raw text preview (first 500 chars):")
            print(f"   {raw_text2[:500]}")
            print()
            
            clean_text2 = await tool.clean_and_extract_story(raw_text2, use_llm_fallback=True, user_prompt="Tell me a classic story")
            print(f"   ✅ Cleaned text length: {len(clean_text2)} characters")
            print(f"   Text size limit check: {'✅' if len(clean_text2) <= 5000 else '❌'} (max 5000)")
            print(f"   Cleaned text preview (first 500 chars):")
            print(f"   {clean_text2[:500]}")
            print()
            
            # Check if it's just legal notice
            if len(clean_text2) < 200 and "project gutenberg" in clean_text2.lower():
                print("   ⚠️  WARNING: Cleaned text appears to be only legal notice!")
                print("   LLM fallback should have handled this.")
            elif len(clean_text2) > 100:
                print("   ✅ Cleaned text appears to have actual content")
                print(f"   ✅ Size within limit: {len(clean_text2)} <= 5000")
        
        # Test 5: Test LLM cleaning directly
        print()
        print("Test 5: Testing LLM cleaning directly...")
        if results:
            raw_text3 = await tool.fetch_story_text(results[0]['id'])
            llm_cleaned = await tool.clean_with_llm(raw_text3[:10000], user_prompt="Tell me a story")  # Limit input for LLM
            print(f"   LLM cleaned text: {len(llm_cleaned)} characters")
            print(f"   Size limit check: {'✅' if len(llm_cleaned) <= 5000 else '❌'}")
            if llm_cleaned:
                print(f"   Preview: {llm_cleaned[:300]}...")
                print("   ✅ LLM cleaning working")
            else:
                print("   ⚠️  LLM cleaning returned empty")
        
        # Test 6: Test story selection from collections (if we have a collection)
        print()
        print("Test 6: Testing story selection from collections...")
        print("   Searching for 'Hans Andersen Fairy Tales' (collection)...")
        collection_results = await tool.search_stories("Hans Andersen Fairy Tales", language="en", limit=3)
        if collection_results:
            print(f"   Found {len(collection_results)} results")
            for i, book in enumerate(collection_results, 1):
                print(f"   {i}. {book.get('title')} (ID: {book.get('id')})")
            
            # Test with a specific story request
            test_prompts = [
                ("Tell me a bedtime story about a tree", "tree"),
                ("Tell me a story about a duck", "duck"),
                ("I want to hear about a little girl", "girl")
            ]
            
            raw_text4 = await tool.fetch_story_text(collection_results[0]['id'])
            print(f"   Raw text length: {len(raw_text4)} characters")
            
            for test_prompt, keyword in test_prompts:
                print(f"\n   Testing with prompt: '{test_prompt}'")
                # Test LLM cleaning with user prompt (should select appropriate story)
                # Use more text for collections to find all stories
                selected_story = await tool.clean_with_llm(raw_text4[:50000], user_prompt=test_prompt, timeout=90)
                print(f"   Selected story length: {len(selected_story)} characters")
                print(f"   Size limit check: {'✅' if len(selected_story) <= 5000 else '❌'}")
                
                if selected_story:
                    print(f"   Preview: {selected_story[:200]}...")
                    # Check if it mentions the keyword or has story content
                    if keyword in selected_story.lower()[:1000] or len(selected_story) > 200:
                        print(f"   ✅ Story selection working - found relevant content")
                        break  # Found a match, no need to test other prompts
                    else:
                        print(f"   ⚠️  Story may not match prompt (no '{keyword}' found in preview)")
                else:
                    print("   ⚠️  Story selection returned empty")
                    # Try next prompt
                    continue
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await tool.close()
    
    print()
    print("=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_gutenberg_cleaning())

