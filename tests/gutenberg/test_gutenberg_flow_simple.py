"""
Simple integration test for Gutenberg story generation
Tests the Gutenberg methods and decision flow
"""

import asyncio
import sys
import os
import importlib.util

# Import Gutenberg tool directly
spec = importlib.util.spec_from_file_location(
    "gutenberg_tool", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "gutenberg_tool.py")
)
gutenberg_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gutenberg_tool)

GutenbergTool = gutenberg_tool.GutenbergTool

# Import decision policy
spec = importlib.util.spec_from_file_location(
    "decision_policy", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "decision_policy.py")
)
decision_policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decision_policy)

decide_story_source = decision_policy.decide_story_source


async def test_gutenberg_methods():
    """Test Gutenberg Tool methods"""
    print("=" * 60)
    print("Testing Gutenberg Tool Methods")
    print("=" * 60)
    print()
    
    gutenberg = GutenbergTool(timeout=30)
    all_tests_passed = True
    
    try:
        # Test 1: search_stories
        print("Test 1: search_stories()...")
        try:
            results = await gutenberg.search_stories("fairy tale", language="en", limit=5)
            if results:
                print(f"✅ search_stories() working! Found {len(results)} results")
                for i, book in enumerate(results[:3], 1):
                    print(f"   {i}. {book['title']} (ID: {book['id']})")
                book_id = results[0]['id']
            else:
                print("❌ search_stories() returned no results")
                all_tests_passed = False
                return
        except Exception as e:
            print(f"❌ search_stories() failed: {e}")
            all_tests_passed = False
            return
        print()
        
        # Test 2: fetch_story_text
        print("Test 2: fetch_story_text()...")
        try:
            raw_text = await gutenberg.fetch_story_text(book_id)
            if raw_text:
                print(f"✅ fetch_story_text() working! Retrieved {len(raw_text)} characters")
                print(f"   Preview: {raw_text[:150]}...")
            else:
                print("❌ fetch_story_text() returned empty")
                all_tests_passed = False
        except Exception as e:
            print(f"❌ fetch_story_text() failed: {e}")
            all_tests_passed = False
        print()
        
        # Test 3: clean_and_extract_story
        print("Test 3: clean_and_extract_story()...")
        try:
            clean_text = await gutenberg.clean_and_extract_story(raw_text)
            if clean_text:
                print(f"✅ clean_and_extract_story() working! Cleaned to {len(clean_text)} characters")
                print(f"   Preview: {clean_text[:150]}...")
                
                # Verify headers were removed
                if "START OF THE PROJECT GUTENBERG" not in clean_text:
                    print("   ✅ Headers successfully removed")
                else:
                    print("   ⚠️  Headers may still be present")
            else:
                print("❌ clean_and_extract_story() returned empty")
                all_tests_passed = False
        except Exception as e:
            print(f"❌ clean_and_extract_story() failed: {e}")
            all_tests_passed = False
        print()
        
        # Test 4: Test with a classic story request
        print("Test 4: Testing with 'classic fairy tale' query...")
        try:
            classic_results = await gutenberg.search_stories("classic fairy tale", language="en", limit=3)
            if classic_results:
                print(f"✅ Found {len(classic_results)} classic stories")
                for book in classic_results:
                    print(f"   - {book['title']} (ID: {book['id']})")
            else:
                print("⚠️  No classic stories found")
        except Exception as e:
            print(f"❌ Classic story search failed: {e}")
        print()
        
        print("=" * 60)
        if all_tests_passed:
            print("✅ All Gutenberg method tests passed!")
        else:
            print("⚠️  Some tests had issues")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await gutenberg.close()


async def test_decision_policy_scenarios():
    """Test decision policy with different scenarios"""
    print("=" * 60)
    print("Testing Decision Policy Scenarios")
    print("=" * 60)
    print()
    
    # Scenario 1: Famous story → GUTENBERG
    intent1 = {
        "requiresFamousStory": True,
        "personalization": {"enabled": True},
        "favorite_themes": ["adventure"],
        "story_type": None
    }
    source1 = decide_story_source(intent1)
    print(f"Scenario 1: Famous story request")
    print(f"   Intent: requiresFamousStory=True")
    print(f"   Result: {source1} {'✅' if source1 == 'GUTENBERG' else '❌'}")
    print()
    
    # Scenario 2: Personalized → AI
    intent2 = {
        "requiresFamousStory": False,
        "personalization": {"enabled": True},
        "favorite_themes": ["adventure", "magic"],
        "story_type": None
    }
    source2 = decide_story_source(intent2)
    print(f"Scenario 2: Personalized story request")
    print(f"   Intent: personalization enabled")
    print(f"   Result: {source2} {'✅' if source2 == 'AI' else '❌'}")
    print()
    
    # Scenario 3: Themes + Story Type → HYBRID
    intent3 = {
        "requiresFamousStory": False,
        "personalization": None,
        "favorite_themes": ["adventure", "magic"],
        "story_type": "bedtime"
    }
    source3 = decide_story_source(intent3)
    print(f"Scenario 3: Themes + Story Type")
    print(f"   Intent: themes=['adventure', 'magic'], story_type='bedtime'")
    print(f"   Result: {source3} {'✅' if source3 == 'HYBRID' else '❌'}")
    print()
    
    # Scenario 4: Default → AI
    intent4 = {
        "requiresFamousStory": False,
        "personalization": None,
        "favorite_themes": [],
        "story_type": None
    }
    source4 = decide_story_source(intent4)
    print(f"Scenario 4: Default case")
    print(f"   Intent: no special conditions")
    print(f"   Result: {source4} {'✅' if source4 == 'AI' else '❌'}")
    print()
    
    print("=" * 60)
    print("✅ Decision Policy tests completed!")
    print("=" * 60)
    print()


async def test_full_gutenberg_flow():
    """Test the full flow: search → fetch → clean"""
    print("=" * 60)
    print("Testing Full Gutenberg Flow")
    print("=" * 60)
    print()
    
    gutenberg = GutenbergTool(timeout=30)
    
    try:
        # Simulate a user request for a classic story
        user_query = "Tell me a classic fairy tale"
        print(f"User Query: '{user_query}'")
        print()
        
        # Step 1: Search
        print("Step 1: Searching Gutenberg...")
        results = await gutenberg.search_stories(user_query, language="en", limit=5)
        if not results:
            print("❌ No results found")
            return
        
        print(f"✅ Found {len(results)} results")
        print(f"   Selected: {results[0]['title']} (ID: {results[0]['id']})")
        print()
        
        # Step 2: Fetch
        print("Step 2: Fetching story text...")
        raw_text = await gutenberg.fetch_story_text(results[0]['id'])
        print(f"✅ Fetched {len(raw_text)} characters")
        print()
        
        # Step 3: Clean
        print("Step 3: Cleaning and extracting story...")
        clean_story = await gutenberg.clean_and_extract_story(raw_text)
        
        # Limit for bedtime story
        if len(clean_story) > 5000:
            clean_story = clean_story[:5000] + "..."
        
        print(f"✅ Cleaned story: {len(clean_story)} characters")
        print()
        print("Story Preview:")
        print("-" * 60)
        print(clean_story[:500])
        print("-" * 60)
        print()
        
        print("=" * 60)
        print("✅ Full Gutenberg flow test completed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await gutenberg.close()


async def main():
    """Run all tests"""
    await test_gutenberg_methods()
    print()
    await test_decision_policy_scenarios()
    print()
    await test_full_gutenberg_flow()


if __name__ == "__main__":
    asyncio.run(main())






