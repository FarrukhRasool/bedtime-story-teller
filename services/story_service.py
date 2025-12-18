"""
Service for story generation and intent orchestration
"""

from typing import List, Optional
from database import User
from models.schemas import StoryIntent
from services.decision_policy import decide_story_source
from config import OLLAMA_BASE_URL, OLLAMA_MODEL
import httpx


class StoryService:
    """Service for story generation and intent orchestration"""
    
    @staticmethod
    def create_story_intent(user: User, raw_prompt: str, story_type: Optional[str] = None, 
                           mood: Optional[str] = None, length_preference: Optional[str] = None,
                           requires_famous_story: bool = False, personalization: Optional[dict] = None) -> StoryIntent:
        """
        Create structured StoryIntent from user data and raw prompt.
        This is the Story Orchestrator Agent that structures the intent.
        """
        # Parse favorite themes from comma-separated string to list
        themes = []
        if user.favorite_themes:
            themes = [t.strip() for t in user.favorite_themes.split(",") if t.strip()]
        
        # Detect if prompt requires famous story (simple heuristic)
        # Check for keywords like "classic", "famous", "traditional", "well-known"
        famous_keywords = ["classic", "famous", "traditional", "well-known", "popular story", 
                          "fairy tale", "folktale", "legend", "myth"]
        requires_famous = requires_famous_story or any(
            keyword in raw_prompt.lower() for keyword in famous_keywords
        )
        
        # Create structured intent
        story_intent = StoryIntent(
            user_age=user.age,
            user_display_name=user.display_name,
            favorite_themes=themes,
            raw_prompt=raw_prompt,
            story_type=story_type,
            mood=mood,
            length_preference=length_preference,
            requires_famous_story=requires_famous,
            personalization=personalization if personalization else ({"enabled": True} if themes else None)
        )
        
        return story_intent
    
    @staticmethod
    def determine_story_source(story_intent: StoryIntent) -> str:
        """
        Determine story source using decision policy.
        This is a wrapper around the pure function decide_story_source.
        """
        intent_dict = story_intent.to_dict()
        return decide_story_source(intent_dict)
    
    @staticmethod
    def intent_to_prompt(story_intent: StoryIntent) -> str:
        """Convert StoryIntent to LLM prompt"""
        return story_intent.to_prompt()
    
    @staticmethod
    async def generate_story(
        messages: List[dict],
        timeout: int = 120
    ) -> str:
        """Generate story from Ollama"""
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": messages,
                        "stream": False
                    }
                )
                response.raise_for_status()
                ollama_response = response.json()
                return ollama_response.get("message", {}).get("content", "")
        except httpx.RequestError as e:
            raise Exception(f"Failed to connect to Ollama: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise Exception(f"Ollama error: {str(e)}")

