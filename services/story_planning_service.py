"""
Story Planning Service - LLM Reasoning for Story Source Decision
Uses LLM to analyze user request and decide story source
"""

import json
import os
import logging
import re
from typing import Dict, Optional
from database import User
from models.schemas import StoryIntent
from services.llm_service import LLMService
from services.ollama_tools import OllamaTools
from services.gutenberg_tool import GutenbergTool
from config import OLLAMA_MODEL


class StoryPlanningService:
    """Service for LLM-based story planning and source decision"""
    
    PROMPT_TEMPLATE_PATH = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "prompts",
        "decide_story_plan.txt"
    )
    
    @staticmethod
    def _load_prompt_template() -> str:
        """Load the prompt template from file"""
        try:
            with open(StoryPlanningService.PROMPT_TEMPLATE_PATH, 'r') as f:
                return f.read()
        except FileNotFoundError:
            # Fallback template if file doesn't exist
            return """You are a Story Planning Assistant.

Given the user request and context, decide:
1. Whether a classic public-domain story is needed
2. Whether to use the Gutenberg tool
3. Whether an original story should be generated

Rules:
- If the user asks for a famous or classic story, choose GUTENBERG.
- If personalization is required, choose AI or HYBRID.
- Output ONLY valid JSON in this format:

{{
  "desired_source": "GUTENBERG | AI | HYBRID",
  "use_gutenberg_tool": true | false,
  "reason": "short explanation"
}}

User Context:
- Age: {user_age}
- Display Name: {user_display_name}
- Favorite Themes: {favorite_themes}
- User Request: {user_request}

Analyze the request and provide your decision:
"""
    
    @staticmethod
    async def decide_story_plan(
        user: User,
        user_request: str,
        story_intent: Optional[StoryIntent] = None
    ) -> Dict:
        """
        Use LLM reasoning to decide story plan based on user request and context.
        
        Args:
            user: User object with age, display_name, favorite_themes
            user_request: Original user prompt/request
            story_intent: Optional StoryIntent for additional context
            
        Returns:
            Dictionary with:
                - desired_source: "GUTENBERG" | "AI" | "HYBRID"
                - use_gutenberg_tool: bool
                - reason: str
        """
        try:
            # Load prompt template
            template = StoryPlanningService._load_prompt_template()
            
            # Prepare context
            favorite_themes_str = ""
            if user.favorite_themes:
                themes = [t.strip() for t in user.favorite_themes.split(",") if t.strip()]
                favorite_themes_str = ", ".join(themes) if themes else "None"
            else:
                favorite_themes_str = "None"
            
            # Format prompt with user context
            prompt = template.format(
                user_age=user.age,
                user_display_name=user.display_name,
                favorite_themes=favorite_themes_str,
                user_request=user_request
            )
            
            # Call LLM for reasoning (simplified - no tools needed for planning decision)
            messages = [
                {
                    "role": "system",
                    "content": "You are a Story Planning Assistant. Always respond with ONLY valid JSON, no other text. Your response must be a valid JSON object."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            
            # Use simple chat completion (no tools needed for planning decision)
            llm_response = await LLMService.chat_completion(
                messages=messages,
                timeout=30
            )
            response_content = llm_response.get("message", {}).get("content", "")
            
            # Debug: Log the raw response for troubleshooting
            logging.debug(f"LLM raw response: {response_content[:500]}")
            
            # Parse JSON from response - handle various formats
            original_content = response_content
            
            # Step 1: Try to extract from markdown code blocks
            if "```json" in response_content:
                json_start = response_content.find("```json") + 7
                json_end = response_content.find("```", json_start)
                if json_end > json_start:
                    response_content = response_content[json_start:json_end].strip()
            elif "```" in response_content:
                json_start = response_content.find("```") + 3
                json_end = response_content.find("```", json_start)
                if json_end > json_start:
                    response_content = response_content[json_start:json_end].strip()
            
            # Step 2: Extract JSON object if not already extracted
            if not response_content.strip().startswith('{'):
                # Find the first { and matching }
                start_idx = response_content.find('{')
                if start_idx >= 0:
                    # Find the matching closing brace
                    brace_count = 0
                    end_idx = start_idx
                    for i in range(start_idx, len(response_content)):
                        if response_content[i] == '{':
                            brace_count += 1
                        elif response_content[i] == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end_idx = i
                                break
                    if end_idx > start_idx:
                        response_content = response_content[start_idx:end_idx+1]
            
            # Step 3: Clean up whitespace
            response_content = response_content.strip()
            
            # Step 4: Try regex extraction as last resort
            if not response_content.startswith('{'):
                json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', original_content, re.DOTALL)
                if json_match:
                    response_content = json_match.group(0).strip()
            
            # Parse JSON
            try:
                plan = json.loads(response_content)
                
                # Validate and normalize response
                desired_source = plan.get("desired_source", "AI").upper()
                if desired_source not in ["GUTENBERG", "AI", "HYBRID"]:
                    desired_source = "AI"
                
                use_gutenberg_tool = plan.get("use_gutenberg_tool", False)
                if desired_source == "GUTENBERG":
                    use_gutenberg_tool = True
                
                return {
                    "desired_source": desired_source,
                    "use_gutenberg_tool": use_gutenberg_tool,
                    "reason": plan.get("reason", "LLM decision")
                }
            except json.JSONDecodeError as e:
                # If JSON parsing fails, fallback to decision policy
                logging.warning(f"JSON parsing failed. Original response: {original_content[:200]}")
                logging.warning(f"Extracted content: {response_content[:200]}")
                logging.warning(f"JSON error: {str(e)}")
                
                from services.decision_policy import decide_story_source
                if story_intent:
                    intent_dict = story_intent.to_dict()
                    desired_source = decide_story_source(intent_dict)
                else:
                    desired_source = "AI"
                
                return {
                    "desired_source": desired_source,
                    "use_gutenberg_tool": desired_source == "GUTENBERG",
                    "reason": f"LLM response parsing failed, used fallback decision policy. Error: {str(e)}"
                }
                
        except Exception as e:
            # Fallback to decision policy on any error
            from services.decision_policy import decide_story_source
            if story_intent:
                intent_dict = story_intent.to_dict()
                desired_source = decide_story_source(intent_dict)
            else:
                desired_source = "AI"
            
            return {
                "desired_source": desired_source,
                "use_gutenberg_tool": desired_source == "GUTENBERG",
                "reason": f"LLM reasoning failed, used fallback decision policy. Error: {str(e)}"
            }





