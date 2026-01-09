"""
Test script for Gutenberg Tool
"""

import asyncio
import sys
import os

# Add parent directories to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from services.gutenberg_tool import GutenbergTool


async def test_gutenberg_tool():
    """Test Gutenberg Tool functionality"""
    print("=" * 60)
    print("Testing Gutenberg Tool")
    print("=" * 60)
    print()
    
    tool = GutenbergTool()
    
    try:
        # Test 1: Search for books
        print("Test 1: Searching for 'Alice in Wonderland'...")
        results = await tool.search_stories("Alice in Wonderland", language="en", limit=3)
        print(f"✅ Found {len(results)} results")
        for i, book in enumerate(results, 1):
            print(f"   {i}. {book['title']} by {', '.join(book['authors'])} (ID: {book['id']})")
        print()
        
        if not results:
            print("❌ No results found. Skipping further tests.")
            return
        
        # Test 2: Fetch text
        book_id = results[0]['id']
        print(f"Test 2: Fetching text for book ID {book_id}...")
        raw_text = await tool.fetch_story_text(book_id)
        print(f"✅ Fetched {len(raw_text)} characters of raw text")
        print(f"   Preview: {raw_text[:200]}...")
        print()
        
        # Test 3: Clean text
        print("Test 3: Cleaning text...")
        clean_text = await tool.clean_and_extract_story(raw_text)
        print(f"✅ Cleaned text: {len(clean_text)} characters")
        print(f"   Preview: {clean_text[:200]}...")
        print()
        
        # Test 4: Search and fetch story (convenience method)
        print("Test 4: Search and fetch story for 'fairy tale'...")
        story = await tool.search_and_fetch_story("fairy tale", language="en", max_length=1000)
        if story:
            print(f"✅ Found story: {story['title']}")
            print(f"   Authors: {', '.join(story['authors'])}")
            print(f"   Length: {story['length']} characters")
            print(f"   Preview: {story['text'][:200]}...")
        else:
            print("❌ No story found")
        print()
        
        print("=" * 60)
        print("✅ All Gutenberg Tool tests completed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await tool.close()


if __name__ == "__main__":
    asyncio.run(test_gutenberg_tool())






