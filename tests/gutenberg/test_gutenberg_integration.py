"""
Integration tests for Gutenberg Tool
Tests actual API calls to verify everything works with real Gutenberg API
"""

import asyncio
import sys
import os
import importlib.util

# Import the module directly to avoid dependency issues
spec = importlib.util.spec_from_file_location(
    "gutenberg_tool", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "gutenberg_tool.py")
)
gutenberg_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gutenberg_tool)

GutenbergTool = gutenberg_tool.GutenbergTool


async def test_real_api():
    """Test Gutenberg Tool with real API calls"""
    print("=" * 60)
    print("Integration Tests for Gutenberg Tool (Real API)")
    print("=" * 60)
    print()
    
    tool = GutenbergTool(timeout=30)
    all_tests_passed = True
    
    try:
        # Test 1: Search for a well-known book
        print("Test 1: Searching for 'Alice in Wonderland'...")
        try:
            results = await tool.search_stories("Alice in Wonderland", language="en", limit=5)
            if results:
                print(f"✅ Search successful! Found {len(results)} results")
                print(f"   First result: {results[0]['title']} by {', '.join(results[0]['authors'])}")
                print(f"   Book ID: {results[0]['id']}")
            else:
                print("❌ Search returned no results")
                all_tests_passed = False
        except Exception as e:
            print(f"❌ Search failed: {e}")
            all_tests_passed = False
        print()
        
        if not results:
            print("⚠️  Skipping remaining tests (no search results)")
            return
        
        # Test 2: Fetch text for a known book (Alice in Wonderland - ID 11)
        print("Test 2: Fetching text for book ID 11 (Alice in Wonderland)...")
        raw_text = None
        try:
            raw_text = await tool.fetch_story_text(11)
            if raw_text:
                print(f"✅ Fetch successful! Retrieved {len(raw_text)} characters")
                print(f"   Preview: {raw_text[:150]}...")
            else:
                print("❌ Fetch returned empty text")
                all_tests_passed = False
        except Exception as e:
            print(f"❌ Fetch failed: {e}")
            all_tests_passed = False
        print()
        
        # Test 3: Clean text
        if raw_text:
            print("Test 3: Cleaning fetched text...")
            try:
                clean_text = await tool.clean_and_extract_story(raw_text)
                if clean_text:
                    print(f"✅ Clean successful! Cleaned text: {len(clean_text)} characters")
                    print(f"   Preview: {clean_text[:150]}...")
                    
                    # Verify headers were removed
                    if "START OF THE PROJECT GUTENBERG" not in clean_text:
                        print("   ✅ Headers successfully removed")
                    else:
                        print("   ⚠️  Headers may still be present")
                    
                    # Verify content is preserved
                    if "Alice" in clean_text or "alice" in clean_text.lower():
                        print("   ✅ Story content preserved")
                    else:
                        print("   ⚠️  Story content may be missing")
                else:
                    print("❌ Clean returned empty text")
                    all_tests_passed = False
            except Exception as e:
                print(f"❌ Clean failed: {e}")
                all_tests_passed = False
            print()
        
        # Test 4: Search for another book
        print("Test 4: Searching for 'Pride and Prejudice'...")
        try:
            results2 = await tool.search_stories("Pride and Prejudice", language="en", limit=3)
            if results2:
                print(f"✅ Search successful! Found {len(results2)} results")
                for i, book in enumerate(results2, 1):
                    print(f"   {i}. {book['title']} (ID: {book['id']})")
            else:
                print("❌ Search returned no results")
                all_tests_passed = False
        except Exception as e:
            print(f"❌ Search failed: {e}")
            all_tests_passed = False
        print()
        
        # Test 5: Search and fetch story (convenience method)
        print("Test 5: Using search_and_fetch_story convenience method...")
        try:
            story = await tool.search_and_fetch_story("fairy tale", language="en", max_length=2000)
            if story:
                print(f"✅ Search and fetch successful!")
                print(f"   Title: {story['title']}")
                print(f"   Authors: {', '.join(story['authors'])}")
                print(f"   Length: {story['length']} characters")
                print(f"   Preview: {story['text'][:150]}...")
            else:
                print("⚠️  No suitable story found (this is okay)")
        except Exception as e:
            print(f"❌ Search and fetch failed: {e}")
            all_tests_passed = False
        print()
        
        # Test 6: Test with different language
        print("Test 6: Searching with language filter...")
        try:
            results3 = await tool.search_stories("adventure", language="en", limit=3)
            if results3:
                print(f"✅ Language filter working! Found {len(results3)} English results")
            else:
                print("⚠️  No results found (this is okay)")
        except Exception as e:
            print(f"❌ Language filter test failed: {e}")
            all_tests_passed = False
        print()
        
        # Test 7: Test error handling - invalid book ID
        print("Test 7: Testing error handling with invalid book ID...")
        try:
            await tool.fetch_story_text(999999999)  # Non-existent book ID
            print("⚠️  Expected error but none was raised")
        except Exception as e:
            print(f"✅ Error handling working: {str(e)[:100]}")
        print()
        
        print("=" * 60)
        if all_tests_passed:
            print("✅ All integration tests completed successfully!")
        else:
            print("⚠️  Some tests had issues (see above)")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await tool.close()


if __name__ == "__main__":
    asyncio.run(test_real_api())






