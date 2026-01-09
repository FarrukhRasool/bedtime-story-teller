"""
Decision Policy for Story Source Selection
Pure function to decide story source based on intent
"""

from typing import Literal

StorySource = Literal["AI", "GUTENBERG", "HYBRID"]


def decide_story_source(intent: dict) -> StorySource:
    """
    Pure function to decide story source based on intent.
    
    Decision logic:
    1. If requiresFamousStory is True → return "GUTENBERG"
    2. If personalization exists → return "AI"
    3. If has favorite_themes and story_type → return "HYBRID"
    4. Default → return "AI"
    
    Args:
        intent: Dictionary containing intent information with keys:
            - requiresFamousStory: bool
            - personalization: dict or None
            - favorite_themes: list
            - story_type: str or None
            - user_age: int
    
    Returns:
        StorySource: "AI", "GUTENBERG", or "HYBRID"
    """
    # Check if requires famous/classic story
    if intent.get("requiresFamousStory", False):
        return "GUTENBERG"
    
    # Check if personalization is requested
    if intent.get("personalization") is not None:
        return "AI"
    
    # Check for hybrid conditions (has themes and specific story type)
    favorite_themes = intent.get("favorite_themes", [])
    story_type = intent.get("story_type")
    
    if favorite_themes and story_type:
        return "HYBRID"
    
    # Default to AI generation
    return "AI"






