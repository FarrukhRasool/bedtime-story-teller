"""
Service for LLM interactions
"""

from typing import List
from config import OLLAMA_BASE_URL, OLLAMA_MODEL
import httpx


class LLMService:
    """Service for LLM queries"""
    
    @staticmethod
    async def chat_completion(
        messages: List[dict],
        model: str = None,
        timeout: int = 60
    ) -> dict:
        """Send chat completion request to Ollama"""
        model = model or OLLAMA_MODEL
        
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": model,
                        "messages": messages,
                        "stream": False
                    }
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            raise Exception(f"Failed to connect to Ollama: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise Exception(f"Ollama error: {str(e)}")
    
    @staticmethod
    async def query(
        query: str,
        messages: List[dict] = None,
        timeout: int = 60
    ) -> str:
        """Simple query to LLM"""
        if messages is None:
            messages = [{"role": "user", "content": query}]
        else:
            messages.append({"role": "user", "content": query})
        
        response = await LLMService.chat_completion(messages, timeout=timeout)
        return response.get("message", {}).get("content", "")

