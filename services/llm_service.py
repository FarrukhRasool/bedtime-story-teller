"""
Service for LLM interactions with function calling support
"""

from typing import List, Optional, Dict, Any
from config import OLLAMA_BASE_URL, OLLAMA_MODEL
import httpx


class LLMService:
    """Service for LLM queries with function calling support"""
    
    @staticmethod
    async def chat_completion(
        messages: List[dict],
        model: str = None,
        timeout: int = 60,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> dict:
        """
        Send chat completion request to Ollama with optional function calling
        
        Args:
            messages: List of message dictionaries
            model: Model name (defaults to OLLAMA_MODEL)
            timeout: Request timeout in seconds
            tools: Optional list of tool definitions for function calling
        
        Returns:
            Response dictionary from Ollama
        """
        model = model or OLLAMA_MODEL
        
        request_payload = {
            "model": model,
            "messages": messages,
            "stream": False
        }
        
        # Add tools if provided
        if tools:
            request_payload["tools"] = tools
        
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json=request_payload
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            raise Exception(f"Failed to connect to Ollama: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise Exception(f"Ollama error: {str(e)}")
    

