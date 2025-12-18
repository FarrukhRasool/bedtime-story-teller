"""
LLM and MCP query routes
"""

from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session

from database import get_db, User
from models.schemas import ChatRequest, MCPRequest, ChatMessage
from auth import get_current_user
from services.llm_service import LLMService
from services.conversation_service import ConversationService
from config import OLLAMA_MODEL

router = APIRouter(prefix="/v1", tags=["llm"])
mcp_router = APIRouter(prefix="/mcp", tags=["mcp"])


@router.post("/chat/completions")
async def chat_completions(request: ChatRequest):
    """
    OpenAI-compatible chat endpoint that forwards requests to Ollama
    """
    model = request.model or OLLAMA_MODEL
    
    # Convert messages to Ollama format
    ollama_messages = [
        {"role": msg.role, "content": msg.content}
        for msg in request.messages
    ]
    
    try:
        ollama_response = await LLMService.chat_completion(ollama_messages, model)
        
        # Convert Ollama response to OpenAI-compatible format
        return {
            "id": "chatcmpl-local",
            "object": "chat.completion",
            "created": ollama_response.get("created_at", 0),
            "model": model,
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": ollama_response.get("message", {}).get("content", "")
                },
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0
            }
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@mcp_router.post("/query")
async def mcp_query(
    request: MCPRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    MCP query endpoint with conversation history support
    """
    try:
        # Get or create conversation (no story_source needed for LLM queries)
        conversation = ConversationService.get_or_create_conversation(
            db, current_user.id, request.conversation_id, None
        )
        
        # Load conversation history
        messages = ConversationService.get_conversation_messages(db, conversation.id)
        
        # Add user's new message
        messages.append({"role": "user", "content": request.query})
        
        # Save user message
        ConversationService.save_message(db, conversation.id, "user", request.query)
        
        # Get response from Ollama
        ollama_response = await LLMService.chat_completion(messages)
        assistant_content = ollama_response.get("message", {}).get("content", "")
        
        # Save assistant response
        ConversationService.save_message(db, conversation.id, "assistant", assistant_content)
        
        # Update conversation timestamp
        ConversationService.update_conversation_timestamp(db, conversation)
        
        return {
            "status": "success",
            "conversation_id": conversation.id,
            "query": request.query,
            "response": assistant_content,
            "model": OLLAMA_MODEL
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        error_msg = str(e)
        # Check if it's an Ollama connection error
        if "Ollama" in error_msg or "connection" in error_msg.lower():
            raise HTTPException(
                status_code=503,
                detail="LLM service temporarily unavailable. Please ensure Ollama is running."
            )
        raise HTTPException(status_code=500, detail=f"Error processing query: {error_msg}")


@mcp_router.get("/tools")
async def list_tools():
    """
    List available MCP tools
    """
    return {
        "tools": [
            {
                "name": "query_llm",
                "description": "Query the local LLM with a text prompt",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The query to send to the LLM"
                        }
                    },
                    "required": ["query"]
                }
            }
        ]
    }

