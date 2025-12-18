"""
Service for story generation and intent orchestration
"""

from typing import List, Optional
from database import User
from models.schemas import StoryIntent
from services.decision_policy import decide_story_source
from services.gutenberg_tool import GutenbergTool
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
        timeout: int = 120,
        story_source: str = "AI"
    ) -> str:
        """
        Generate story from Ollama or Gutenberg based on story_source
        
        Args:
            messages: Conversation messages for LLM context
            timeout: Request timeout in seconds
            story_source: "AI", "GUTENBERG", or "HYBRID"
        """
        # Normalize story_source (handle None, empty string, etc.)
        if not story_source or story_source not in ["AI", "GUTENBERG", "HYBRID"]:
            story_source = "AI"
        
        if story_source == "GUTENBERG":
            return await StoryService._generate_from_gutenberg(messages, timeout)
        elif story_source == "HYBRID":
            # For hybrid, we could combine Gutenberg + AI, but for now use AI
            return await StoryService._generate_from_ai(messages, timeout)
        else:
            # Default to AI
            return await StoryService._generate_from_ai(messages, timeout)
    
    @staticmethod
    async def _generate_from_ai(messages: List[dict], timeout: int = 120) -> str:
        """Generate story from Ollama LLM"""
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
    
    @staticmethod
    async def _generate_from_gutenberg(messages: List[dict], timeout: int = 120) -> str:
        """
        Generate story from Gutenberg based on user's prompt.
        Extracts query from the last user message and searches Gutenberg.
        """
        try:
            # Extract the raw prompt from the last user message
            # The last message should be the personalized prompt
            # We need to extract the original user request
            user_prompt = None
            for msg in reversed(messages):
                if msg.get("role") == "user":
                    content = msg.get("content", "")
                    # Try to extract the original request from the personalized prompt
                    if "User's request:" in content:
                        # Extract the part after "User's request:"
                        parts = content.split("User's request:")
                        if len(parts) > 1:
                            user_prompt = parts[1].strip().split("\n")[0].strip()
                            break
                    else:
                        # If no personalized format, use the content directly
                        user_prompt = content
                        break
            
            if not user_prompt:
                # Fallback: use the last user message
                for msg in reversed(messages):
                    if msg.get("role") == "user":
                        user_prompt = msg.get("content", "")
                        break
            
            if not user_prompt:
                raise Exception("Could not extract user prompt from messages")
            
            # Initialize Gutenberg tool with shorter timeout for faster fallback
            gutenberg = GutenbergTool(timeout=15)
            
            try:
                # Search for stories matching the user's request
                search_results = await gutenberg.search_stories(
                    query=user_prompt,
                    language="en",
                    limit=3  # Reduced limit for faster response
                )
                
                if not search_results:
                    # If no results, fallback to AI generation
                    return await StoryService._generate_from_ai(messages, timeout)
                
                # Try to fetch and clean the first suitable story
                for book in search_results[:2]:  # Try only first 2 books for speed
                    try:
                        # Fetch the story text
                        raw_text = await gutenberg.fetch_story_text(book["id"])
                        
                        # Clean and extract the story
                        clean_story = gutenberg.clean_and_extract_story(raw_text)
                        
                        # Limit story length for bedtime stories (max 5000 chars)
                        if len(clean_story) > 5000:
                            clean_story = clean_story[:5000] + "..."
                        
                        # Return the cleaned story
                        return clean_story
                        
                    except Exception as e:
                        # If this book fails, try the next one
                        continue
                
                # If all books failed, fallback to AI
                return await StoryService._generate_from_ai(messages, timeout)
                
            except Exception as e:
                # If Gutenberg tool fails completely, fallback to AI
                import logging
                logging.warning(f"Gutenberg tool error: {str(e)}")
                return await StoryService._generate_from_ai(messages, timeout)
            finally:
                try:
                    await gutenberg.close()
                except:
                    pass
                
        except Exception as e:
            # If Gutenberg fails, fallback to AI generation
            # Log the error for debugging but don't fail the request
            import logging
            logging.warning(f"Gutenberg generation failed, falling back to AI: {str(e)}")
            return await StoryService._generate_from_ai(messages, timeout)

