"""
Service for story generation and intent orchestration
"""

from typing import List, Optional
from database import User
from models.schemas import StoryIntent
from services.decision_policy import decide_story_source
from services.gutenberg_tool import GutenbergTool
from services.story_planning_service import StoryPlanningService
from config import OLLAMA_BASE_URL, OLLAMA_MODEL
import httpx
import re
import logging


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
    async def _should_adapt_gutenberg_story(user_prompt: str, timeout: int = 10) -> bool:
        """
        Let LLM decide whether to adapt a Gutenberg story based on the user's prompt.
        
        Args:
            user_prompt: The user's original request/prompt
            timeout: Request timeout in seconds
        
        Returns:
            True if story should be adapted, False if it should be kept original
        """
        try:
            decision_prompt = f"""You are a Story Planning Assistant.

A user has requested a classic story from Project Gutenberg. Based on their request, decide whether the story should be:
1. ADAPTED - Rewritten for bedtime (age-appropriate, simplified, calming tone)
2. ORIGINAL - Kept exactly as written (preserve original language and style)

User's request: "{user_prompt}"

Rules:
- If the user asks for "exact", "original", "as written", "classic version", "authentic" → return ORIGINAL
- If the user asks for "bedtime", "simplified", "for kids", "age-appropriate" → return ADAPTED
- If the user asks for a specific classic story by name (e.g., "Alice in Wonderland") → return ORIGINAL
- If the user asks for "fairy tale" or "story" without specifics → return ADAPTED (for bedtime)

Respond with ONLY one word: "ADAPTED" or "ORIGINAL"."""

            messages = [
                {
                    "role": "system",
                    "content": "You are a Story Planning Assistant. Respond with only one word: ADAPTED or ORIGINAL."
                },
                {
                    "role": "user",
                    "content": decision_prompt
                }
            ]
            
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
                decision = ollama_response.get("message", {}).get("content", "").strip().upper()
                
                # Parse decision
                if "ORIGINAL" in decision:
                    return False
                elif "ADAPTED" in decision:
                    return True
                else:
                    # Default to adapted if unclear
                    logging.warning(f"[GUTENBERG] Unclear LLM decision: {decision}, defaulting to ADAPTED")
                    return True
                    
        except Exception as e:
            # Default to adapted on error
            logging.warning(f"[GUTENBERG] Error deciding adaptation: {str(e)}, defaulting to ADAPTED")
            return True
    
    @staticmethod
    async def adapt_story_with_llm(
        cleaned_story: str,
        messages: List[dict],
        timeout: int = 120
    ) -> str:
        """
        Adapt a retrieved Gutenberg story for bedtime using LLM.
        The LLM rewrites the story to be age-appropriate, calming, and suitable for bedtime.
        
        Args:
            cleaned_story: The cleaned story text from Gutenberg
            messages: Conversation messages for context (contains user age, themes, etc.)
            timeout: Request timeout in seconds
        
        Returns:
            Adapted story text suitable for bedtime
        """
        try:
            # Extract user context from messages
            # Look for personalized prompt that contains age and themes
            user_context = ""
            user_age = None
            user_name = None
            themes = []
            
            for msg in reversed(messages):
                if msg.get("role") == "user":
                    content = msg.get("content", "")
                    # Extract age from personalized prompt
                    if "for a" in content and "-year-old" in content:
                        try:
                            # Extract age like "for a 5-year-old child"
                            age_match = re.search(r'for a (\d+)-year-old', content)
                            if age_match:
                                user_age = int(age_match.group(1))
                            
                            # Extract name
                            name_match = re.search(r'named (\w+)', content)
                            if name_match:
                                user_name = name_match.group(1)
                            
                            # Extract themes
                            if "Include themes like:" in content:
                                themes_match = re.search(r'Include themes like: ([^.]+)', content)
                                if themes_match:
                                    themes_str = themes_match.group(1)
                                    themes = [t.strip() for t in themes_str.split(",")]
                        except Exception:
                            pass
                    break
            
            # Build adaptation prompt
            age_context = f"for a {user_age}-year-old child" if user_age else "for a child"
            name_context = f"named {user_name}" if user_name else ""
            themes_context = f" Include their favorite themes: {', '.join(themes)}." if themes else ""
            
            adaptation_prompt = f"""You are a magical bedtime story teller {age_context} {name_context}.

I have retrieved a classic story from Project Gutenberg. Please adapt it for bedtime storytelling:

1. Make it age-appropriate and suitable for bedtime
2. Use a warm, calming, and comforting tone
3. Keep the core story and characters, but simplify complex language if needed
4. Ensure it has a peaceful, happy ending
5. Make it engaging but not too exciting (suitable for sleep)
6. Keep it concise - aim for a story that can be read in 5-10 minutes{themes_context}

Original story from Gutenberg:
---
{cleaned_story[:8000]}
---

Please rewrite this story as a beautiful bedtime story, preserving the essence and main plot but adapting it for bedtime. Return only the adapted story, no explanations."""

            # Create adaptation messages
            adaptation_messages = [
                {
                    "role": "system",
                    "content": "You are a skilled storyteller who adapts classic stories for bedtime. You preserve the original story's magic while making it perfect for bedtime."
                },
                {
                    "role": "user",
                    "content": adaptation_prompt
                }
            ]
            
            # Call LLM for adaptation
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": adaptation_messages,
                        "stream": False
                    }
                )
                response.raise_for_status()
                ollama_response = response.json()
                adapted_story = ollama_response.get("message", {}).get("content", "")
                
                # If adaptation failed or returned empty, return cleaned story as fallback
                if not adapted_story or len(adapted_story.strip()) < 100:
                    logging.warning("Story adaptation returned empty or too short, using cleaned story")
                    return cleaned_story[:5000] + "..." if len(cleaned_story) > 5000 else cleaned_story
                
                return adapted_story
                
        except Exception as e:
            # If adaptation fails, return cleaned story as fallback
            logging.warning(f"Story adaptation failed: {str(e)}, using cleaned story")
            # Return a truncated version of cleaned story
            return cleaned_story[:5000] + "..." if len(cleaned_story) > 5000 else cleaned_story
    
    @staticmethod
    async def _generate_from_gutenberg(messages: List[dict], timeout: int = 120) -> str:
        """
        Generate story from Gutenberg based on user's prompt.
        Extracts query from the last user message and searches Gutenberg.
        LLM decides whether to adapt the story or keep it original based on the prompt.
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
            
            logging.info(f"[GUTENBERG] Extracted user prompt: {user_prompt[:100]}")
            
            # Let LLM decide whether to adapt the story based on the prompt
            should_adapt = await StoryService._should_adapt_gutenberg_story(user_prompt, timeout=10)
            logging.info(f"[GUTENBERG] LLM decision: adapt_story = {should_adapt}")
            
            # Initialize Gutenberg tool with shorter timeout for faster fallback
            gutenberg = GutenbergTool(timeout=15)
            
            try:
                # Search for stories matching the user's request
                logging.info(f"[GUTENBERG] Searching Gutenberg for: {user_prompt}")
                search_results = await gutenberg.search_stories(
                    query=user_prompt,
                    language="en",
                    limit=3  # Reduced limit for faster response
                )
                
                logging.info(f"[GUTENBERG] Found {len(search_results)} search results")
                for i, book in enumerate(search_results, 1):
                    logging.info(f"[GUTENBERG] Result {i}: {book.get('title')} (ID: {book.get('id')})")
                
                if not search_results:
                    logging.warning("[GUTENBERG] No search results, falling back to AI")
                    return await StoryService._generate_from_ai(messages, timeout)
                
                # Try to fetch and clean the first suitable story
                for book in search_results[:2]:  # Try only first 2 books for speed
                    try:
                        book_id = book["id"]
                        book_title = book.get("title", "Unknown")
                        logging.info(f"[GUTENBERG] Fetching book ID {book_id}: {book_title}")
                        
                        # Fetch the story text
                        raw_text = await gutenberg.fetch_story_text(book_id)
                        logging.info(f"[GUTENBERG] Fetched raw text: {len(raw_text)} characters")
                        
                        # Clean and extract the story (with LLM fallback and user prompt for story selection)
                        clean_story = await gutenberg.clean_and_extract_story(raw_text, use_llm_fallback=True, user_prompt=user_prompt)
                        logging.info(f"[GUTENBERG] Cleaned story: {len(clean_story)} characters")
                        
                        # Validate we got actual story content
                        if not clean_story or len(clean_story) < 100:
                            logging.warning(f"[GUTENBERG] Cleaned story is empty or too short, trying next book")
                            continue
                        
                        # Check if we got actual content (not just legal notice)
                        if "project gutenberg" in clean_story.lower()[:500] and len(clean_story) < 2000:
                            # Likely got only legal notice, try next book
                            logging.warning(f"[GUTENBERG] Cleaned story appears to be only legal notice, trying next book")
                            continue
                        
                        # Adapt the story if LLM decided to adapt
                        if should_adapt:
                            # Limit story length for bedtime stories (max 10000 chars before adaptation)
                            # We'll let the LLM decide the final length during adaptation
                            if len(clean_story) > 10000:
                                clean_story = clean_story[:10000] + "..."
                                logging.info(f"[GUTENBERG] Truncated story to 10000 chars for adaptation")
                            
                            # Adapt the story with LLM for bedtime
                            logging.info(f"[GUTENBERG] Adapting story with LLM for bedtime...")
                            adapted_story = await StoryService.adapt_story_with_llm(
                                cleaned_story=clean_story,
                                messages=messages,
                                timeout=timeout
                            )
                            logging.info(f"[GUTENBERG] Adapted story: {len(adapted_story)} characters")
                            
                            # Return the adapted story
                            return adapted_story
                        else:
                            # Return exact story (no adaptation)
                            logging.info(f"[GUTENBERG] Returning exact story (no adaptation): {len(clean_story)} characters")
                            # Limit length for response (max 50000 chars for exact stories)
                            if len(clean_story) > 50000:
                                clean_story = clean_story[:50000] + "..."
                            return clean_story
                        
                    except Exception as e:
                        # If this book fails, try the next one
                        logging.warning(f"[GUTENBERG] Failed to process book {book.get('id')}: {str(e)}")
                        continue
                
                # If all books failed, fallback to AI
                logging.warning("[GUTENBERG] All books failed, falling back to AI")
                return await StoryService._generate_from_ai(messages, timeout)
                
            except Exception as e:
                # If Gutenberg tool fails completely, fallback to AI
                logging.warning(f"[GUTENBERG] Tool error: {str(e)}")
                return await StoryService._generate_from_ai(messages, timeout)
            finally:
                try:
                    await gutenberg.close()
                except:
                    pass
                
        except Exception as e:
            # If Gutenberg fails, fallback to AI generation
            # Log the error for debugging but don't fail the request
            logging.warning(f"[GUTENBERG] Generation failed, falling back to AI: {str(e)}")
            return await StoryService._generate_from_ai(messages, timeout)

