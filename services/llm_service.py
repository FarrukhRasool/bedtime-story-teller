"""
Service for LLM interactions with function calling support
"""

from typing import List, Optional, Dict, Any
from config import OLLAMA_BASE_URL, OLLAMA_MODEL
import httpx
import json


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
    
    @staticmethod
    async def chat_completion_with_tools(
        messages: List[dict],
        tools: List[Dict[str, Any]],
        tool_executor: callable,
        model: str = None,
        timeout: int = 60,
        max_iterations: int = 5
    ) -> dict:
        """
        Chat completion with automatic tool calling and execution.
        Handles tool calls, executes them, and continues conversation.
        
        Args:
            messages: List of message dictionaries
            tools: List of tool definitions
            tool_executor: Async function to execute tools: (tool_name, arguments) -> result
            model: Model name
            timeout: Request timeout
            max_iterations: Maximum tool call iterations
        
        Returns:
            Final response from LLM
        """
        model = model or OLLAMA_MODEL
        iterations = 0
        
        while iterations < max_iterations:
            # Call LLM with tools
            response = await LLMService.chat_completion(
                messages=messages,
                model=model,
                timeout=timeout,
                tools=tools
            )
            
            # Check if LLM wants to call a tool
            # Ollama returns tool_calls in the message object
            message = response.get("message", {})
            tool_calls = message.get("tool_calls", [])
            
            if not tool_calls:
                # No tool calls, return the response
                return response
            
            # Execute tool calls
            tool_results = []
            for tool_call in tool_calls:
                function = tool_call.get("function", {})
                tool_name = function.get("name", "")
                arguments_str = function.get("arguments", "{}")
                
                try:
                    # Arguments might be a string (JSON) or already a dict
                    if isinstance(arguments_str, str):
                        arguments = json.loads(arguments_str)
                    else:
                        arguments = arguments_str
                except (json.JSONDecodeError, TypeError):
                    arguments = {}
                
                # Execute tool
                tool_result = await tool_executor(tool_name, arguments)
                
                # Format result for Ollama
                if isinstance(tool_result, dict):
                    tool_result_str = json.dumps(tool_result)
                else:
                    tool_result_str = str(tool_result)
                
                tool_results.append({
                    "tool_call_id": tool_call.get("id", ""),
                    "name": tool_name,
                    "content": tool_result_str
                })
            
            # Add assistant message with tool calls
            assistant_message = {
                "role": "assistant",
                "content": message.get("content", ""),
                "tool_calls": tool_calls
            }
            messages.append(assistant_message)
            
            # Add tool results as tool messages
            for tool_result in tool_results:
                messages.append({
                    "role": "tool",
                    "name": tool_result["name"],
                    "content": tool_result["content"]
                })
            
            iterations += 1
        
        # If we hit max iterations, return the last response
        return response
    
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

