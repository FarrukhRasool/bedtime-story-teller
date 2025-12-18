"""
Service for story generation and intent orchestration
"""

from typing import List, Optional
from database import User
from models.schemas import StoryIntent
from config import OLLAMA_BASE_URL, OLLAMA_MODEL
import httpx


class StoryService:
    """Service for story generation and intent orchestration"""
    
    @staticmethod
    def create_story_intent(user: User, raw_prompt: str, story_type: Optional[str] = None, 
                           mood: Optional[str] = None, length_preference: Optional[str] = None) -> StoryIntent:
        """
        Create structured StoryIntent from user data and raw prompt.
        This is the Story Orchestrator Agent that structures the intent.
        """
        # Parse favorite themes from comma-separated string to list
        themes = []
        if user.favorite_themes:
            themes = [t.strip() for t in user.favorite_themes.split(",") if t.strip()]
        
        # Create structured intent
        story_intent = StoryIntent(
            user_age=user.age,
            user_display_name=user.display_name,
            favorite_themes=themes,
            raw_prompt=raw_prompt,
            story_type=story_type,
            mood=mood,
            length_preference=length_preference
        )
        
        return story_intent
    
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

