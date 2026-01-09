"""
Test LLM reasoning step for story planning
"""

import asyncio
import sys
import os
import importlib.util

# Import modules directly
spec = importlib.util.spec_from_file_location(
    "story_planning_service", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "story_planning_service.py")
)
story_planning_service = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story_planning_service)

StoryPlanningService = story_planning_service.StoryPlanningService


class MockUser:
    """Mock user for testing"""
    def __init__(self):
        self.id = 1
        self.age = 8
        self.display_name = "Princess Luna"
        self.favorite_themes = "adventure, magic, princesses"


async def test_llm_reasoning():
    """Test LLM reasoning for story planning"""
    print("=" * 60)
    print("Testing LLM Reasoning for Story Planning")
    print("=" * 60)
    print()
    
    user = MockUser()
    
    test_cases = [
        {
            "name": "Classic Story Request",
            "prompt": "Tell me a classic fairy tale"
        },
        {
            "name": "Personalized Story Request",
            "prompt": "Tell me a story about a brave knight who loves adventure"
        },
        {
            "name": "Generic Story Request",
            "prompt": "Tell me a bedtime story"
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"Test {i}: {test_case['name']}")
        print(f"   Prompt: '{test_case['prompt']}'")
        try:
            story_plan = await StoryPlanningService.decide_story_plan(
                user=user,
                user_request=test_case['prompt']
            )
            
            print(f"   ✅ LLM Reasoning Result:")
            print(f"      desired_source: {story_plan.get('desired_source')}")
            print(f"      use_gutenberg_tool: {story_plan.get('use_gutenberg_tool')}")
            print(f"      reason: {story_plan.get('reason')}")
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
        print()
    
    print("=" * 60)
    print("LLM Reasoning tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_llm_reasoning())





