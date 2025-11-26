"""
Service for story generation and personalization
"""

from typing import List
from database import User
from config import OLLAMA_BASE_URL, OLLAMA_MODEL
import httpx


class StoryService:
    """Service for story generation"""
    
    @staticmethod
    def create_personalized_prompt(user: User, query: str) -> str:
        """Create a personalized prompt based on user's age and favorite themes"""
        age_context = f"for a {user.age}-year-old child"
        themes_context = ""
        
        if user.favorite_themes:
            themes = user.favorite_themes.split(",")
            themes = [t.strip() for t in themes if t.strip()]
            if themes:
                themes_context = f" Include themes like: {', '.join(themes)}."
        
        personalized_prompt = f"""You are a magical bedtime story teller {age_context}. 
Create an engaging, age-appropriate bedtime story.{themes_context}
Make it warm, comforting, and suitable for bedtime.

User's request: {query}

Tell the story:"""
        
        return personalized_prompt
    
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

