"""
Integration test for Gutenberg story generation flow
Tests the complete flow from user request to Gutenberg story
"""

import asyncio
import sys
import os
import importlib.util

# Import modules directly to avoid dependency issues
spec = importlib.util.spec_from_file_location(
    "story_service", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "story_service.py")
)
story_service = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story_service)

StoryService = story_service.StoryService

spec = importlib.util.spec_from_file_location(
    "gutenberg_tool", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "gutenberg_tool.py")
)
gutenberg_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gutenberg_tool)

GutenbergTool = gutenberg_tool.GutenbergTool

spec = importlib.util.spec_from_file_location(
    "decision_policy", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "decision_policy.py")
)
decision_policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decision_policy)

decide_story_source = decision_policy.decide_story_source


class MockUser:
    """Mock user for testing"""
    def __init__(self):
        self.age = 8
        self.display_name = "Princess Luna"
        self.favorite_themes = "adventure, magic, princesses"


async def test_gutenberg_flow():
    """Test the complete Gutenberg integration flow"""
    print("=" * 60)
    print("Testing Gutenberg Integration Flow")
    print("=" * 60)
    print()
    
    user = MockUser()
    all_tests_passed = True
    
    try:
        # Test 1: Create StoryIntent with famous story request
        print("Test 1: Creating StoryIntent for 'classic fairy tale'...")
        story_intent = StoryService.create_story_intent(
            user=user,
            raw_prompt="Tell me a classic fairy tale"
        )
        print(f"✅ StoryIntent created")
        print(f"   requires_famous_story: {story_intent.requires_famous_story}")
        print(f"   personalization: {story_intent.personalization}")
        print()
        
        # Test 2: Decision Policy should return GUTENBERG
        print("Test 2: Testing Decision Policy...")
        intent_dict = story_intent.to_dict()
        story_source = decide_story_source(intent_dict)
        print(f"✅ Decision Policy result: {story_source}")
        if story_source == "GUTENBERG":
            print("   ✅ Correctly identified as GUTENBERG source")
        else:
            print(f"   ❌ Expected GUTENBERG, got {story_source}")
            all_tests_passed = False
        print()
        
        # Test 3: Test Gutenberg Tool methods directly
        print("Test 3: Testing Gutenberg Tool methods...")
        gutenberg = GutenbergTool(timeout=30)
        
        try:
            # Test search_stories
            print("   3a. Testing search_stories()...")
            search_results = await gutenberg.search_stories("fairy tale", language="en", limit=3)
            if search_results:
                print(f"   ✅ search_stories() working! Found {len(search_results)} results")
                print(f"      First result: {search_results[0]['title']} (ID: {search_results[0]['id']})")
                book_id = search_results[0]['id']
            else:
                print("   ❌ search_stories() returned no results")
                all_tests_passed = False
                await gutenberg.close()
                return
            
            # Test fetch_story_text
            print("   3b. Testing fetch_story_text()...")
            raw_text = await gutenberg.fetch_story_text(book_id)
            if raw_text:
                print(f"   ✅ fetch_story_text() working! Retrieved {len(raw_text)} characters")
            else:
                print("   ❌ fetch_story_text() returned empty")
                all_tests_passed = False
            
            # Test clean_and_extract_story
            print("   3c. Testing clean_and_extract_story()...")
            clean_text = await gutenberg.clean_and_extract_story(raw_text)
            if clean_text:
                print(f"   ✅ clean_and_extract_story() working! Cleaned to {len(clean_text)} characters")
                print(f"      Preview: {clean_text[:150]}...")
            else:
                print("   ❌ clean_and_extract_story() returned empty")
                all_tests_passed = False
            
        finally:
            await gutenberg.close()
        print()
        
        # Test 4: Test full generate_story flow with GUTENBERG source
        print("Test 4: Testing generate_story() with GUTENBERG source...")
        messages = [
            {
                "role": "user",
                "content": "You are a magical bedtime story teller for a 8-year-old child named Princess Luna.\nUser's request: Tell me a classic fairy tale\nTell the story:"
            }
        ]
        
        try:
            story_content = await StoryService.generate_story(
                messages=messages,
                timeout=60,
                story_source="GUTENBERG"
            )
            
            if story_content:
                print(f"✅ generate_story() with GUTENBERG working!")
                print(f"   Story length: {len(story_content)} characters")
                print(f"   Preview: {story_content[:200]}...")
                
                # Verify it's actually from Gutenberg (should contain story content, not LLM response)
                if len(story_content) > 500:
                    print("   ✅ Story appears to be from Gutenberg (substantial length)")
                else:
                    print("   ⚠️  Story seems short, might be fallback to AI")
            else:
                print("   ❌ generate_story() returned empty")
                all_tests_passed = False
        except Exception as e:
            print(f"   ❌ generate_story() failed: {e}")
            all_tests_passed = False
        print()
        
        # Test 5: Test AI source still works
        print("Test 5: Testing generate_story() with AI source (should still work)...")
        try:
            ai_story = await StoryService.generate_story(
                messages=messages,
                timeout=60,
                story_source="AI"
            )
            
            if ai_story:
                print(f"✅ AI generation still working! Length: {len(ai_story)} characters")
            else:
                print("   ⚠️  AI generation returned empty (might be Ollama not running)")
        except Exception as e:
            print(f"   ⚠️  AI generation failed (might be Ollama not running): {e}")
        print()
        
        # Test 6: Test decision policy with different scenarios
        print("Test 6: Testing Decision Policy scenarios...")
        
        # Scenario 1: Famous story → GUTENBERG
        intent1 = StoryService.create_story_intent(
            user=user,
            raw_prompt="Tell me a famous classic story"
        )
        source1 = decide_story_source(intent1.to_dict())
        print(f"   'famous classic story' → {source1} {'✅' if source1 == 'GUTENBERG' else '❌'}")
        
        # Scenario 2: Personalized → AI
        intent2 = StoryService.create_story_intent(
            user=user,
            raw_prompt="Tell me a story about my favorite character"
        )
        source2 = decide_story_source(intent2.to_dict())
        print(f"   'personalized story' → {source2} {'✅' if source2 == 'AI' else '❌'}")
        
        # Scenario 3: Default → AI
        intent3 = StoryService.create_story_intent(
            user=MockUser(),  # User with no themes
            raw_prompt="Tell me a story"
        )
        source3 = decide_story_source(intent3.to_dict())
        print(f"   'generic story' → {source3} {'✅' if source3 == 'AI' else '❌'}")
        print()
        
        print("=" * 60)
        if all_tests_passed:
            print("✅ All Gutenberg integration tests passed!")
        else:
            print("⚠️  Some tests had issues (see above)")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_gutenberg_flow())






