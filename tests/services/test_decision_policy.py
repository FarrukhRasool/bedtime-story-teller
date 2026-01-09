"""
Unit tests for Story Source Decision Policy
Tests the pure function decide_story_source()
"""

import unittest
import sys
import os
import importlib.util

# Import the function directly without going through __init__.py to avoid dependencies
spec = importlib.util.spec_from_file_location(
    "decision_policy", 
    os.path.join(os.path.dirname(__file__), "..", "..", "services", "decision_policy.py")
)
decision_policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decision_policy)

decide_story_source = decision_policy.decide_story_source


class TestDecisionPolicy(unittest.TestCase):
    """Test cases for story source decision policy"""
    
    def test_requires_famous_story_returns_gutenberg(self):
        """Test that requiresFamousStory=True returns GUTENBERG"""
        intent = {
            "requiresFamousStory": True,
            "personalization": {"enabled": True},
            "favorite_themes": ["adventure", "magic"],
            "story_type": "bedtime"
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "GUTENBERG", "Should return GUTENBERG when requiresFamousStory is True")
    
    def test_personalization_returns_ai(self):
        """Test that personalization exists returns AI"""
        intent = {
            "requiresFamousStory": False,
            "personalization": {"enabled": True, "themes": ["adventure"]},
            "favorite_themes": [],
            "story_type": None
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI", "Should return AI when personalization exists")
    
    def test_favorite_themes_and_story_type_returns_hybrid(self):
        """Test that favorite_themes + story_type returns HYBRID"""
        intent = {
            "requiresFamousStory": False,
            "personalization": None,
            "favorite_themes": ["adventure", "magic", "princesses"],
            "story_type": "bedtime"
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "HYBRID", "Should return HYBRID when favorite_themes and story_type both exist")
    
    def test_default_returns_ai(self):
        """Test that default case returns AI"""
        intent = {
            "requiresFamousStory": False,
            "personalization": None,
            "favorite_themes": [],
            "story_type": None
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI", "Should return AI as default")
    
    def test_only_favorite_themes_returns_ai(self):
        """Test that only favorite_themes (without story_type) returns AI"""
        intent = {
            "requiresFamousStory": False,
            "personalization": None,
            "favorite_themes": ["adventure", "magic"],
            "story_type": None
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI", "Should return AI when only favorite_themes exist (no story_type)")
    
    def test_only_story_type_returns_ai(self):
        """Test that only story_type (without favorite_themes) returns AI"""
        intent = {
            "requiresFamousStory": False,
            "personalization": None,
            "favorite_themes": [],
            "story_type": "bedtime"
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI", "Should return AI when only story_type exists (no favorite_themes)")
    
    def test_empty_personalization_dict_returns_ai(self):
        """Test that empty personalization dict still returns AI"""
        intent = {
            "requiresFamousStory": False,
            "personalization": {},
            "favorite_themes": [],
            "story_type": None
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI", "Should return AI when personalization is empty dict")
    
    def test_priority_order_famous_story_first(self):
        """Test that requiresFamousStory takes priority over personalization"""
        intent = {
            "requiresFamousStory": True,
            "personalization": {"enabled": True},
            "favorite_themes": ["adventure"],
            "story_type": "bedtime"
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "GUTENBERG", "requiresFamousStory should take priority over personalization")
    
    def test_priority_order_personalization_over_hybrid(self):
        """Test that personalization takes priority over hybrid conditions"""
        intent = {
            "requiresFamousStory": False,
            "personalization": {"enabled": True},
            "favorite_themes": ["adventure", "magic"],
            "story_type": "bedtime"
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI", "personalization should take priority over hybrid conditions")
    
    def test_missing_keys_handled_gracefully(self):
        """Test that missing keys in intent dict are handled gracefully"""
        intent = {
            "requiresFamousStory": False
            # Missing other keys
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI", "Should return AI when keys are missing")
    
    def test_all_conditions_false_returns_ai(self):
        """Test edge case: all conditions are False/None/empty"""
        intent = {
            "requiresFamousStory": False,
            "personalization": None,
            "favorite_themes": [],
            "story_type": None,
            "user_age": 8
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI", "Should return AI when all conditions are false")
    
    def test_real_world_scenario_classic_story(self):
        """Test real-world scenario: user asks for classic story"""
        intent = {
            "requiresFamousStory": True,
            "personalization": None,
            "favorite_themes": ["adventure"],
            "story_type": None
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "GUTENBERG")
    
    def test_real_world_scenario_personalized_story(self):
        """Test real-world scenario: user wants personalized story with themes"""
        intent = {
            "requiresFamousStory": False,
            "personalization": {"enabled": True, "themes": ["princesses", "magic"]},
            "favorite_themes": ["princesses", "magic"],
            "story_type": None
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "AI")
    
    def test_real_world_scenario_hybrid_story(self):
        """Test real-world scenario: user has themes and specific story type"""
        intent = {
            "requiresFamousStory": False,
            "personalization": None,
            "favorite_themes": ["adventure", "animals"],
            "story_type": "educational"
        }
        result = decide_story_source(intent)
        self.assertEqual(result, "HYBRID")


if __name__ == "__main__":
    print("=" * 60)
    print("Testing Story Source Decision Policy")
    print("=" * 60)
    print()
    
    # Run tests
    unittest.main(verbosity=2)






