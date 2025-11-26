"""
Bedtime Story Teller Application with MCP
A child-friendly bedtime story application using local LLM (Ollama/Mistral)
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from typing import Optional, List
from sqlalchemy.orm import Session
import httpx
import os
import traceback
from datetime import timedelta, datetime

from database import get_db, User, Base, engine, Conversation, Message
from auth import (
    get_password_hash,
    authenticate_user,
    create_access_token,
    get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

app = FastAPI(
    title="Bedtime Story Teller",
    description="A magical bedtime story application for children",
    version="1.0.0"
)

# Ollama configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral:latest")


# Helper functions for conversation management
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


def get_conversation_messages(db: Session, conversation_id: int) -> List[dict]:
    """Get all messages from a conversation in Ollama format"""
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at).all()
    
    return [
        {"role": msg.role, "content": msg.content}
        for msg in messages
    ]


def save_message(db: Session, conversation_id: int, role: str, content: str):
    """Save a message to the conversation"""
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content
    )
    db.add(message)
    db.commit()
    return message


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    model: Optional[str] = None


class MCPRequest(BaseModel):
    query: str
    conversation_id: Optional[int] = None  # Optional: continue existing conversation


class StoryRequest(BaseModel):
    prompt: str
    conversation_id: Optional[int] = None  # Optional: continue existing conversation


class ConversationResponse(BaseModel):
    id: int
    user_id: int
    title: Optional[str]
    created_at: str
    updated_at: str
    message_count: int
    
    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: str
    
    class Config:
        from_attributes = True


# Authentication Models
class UserSignup(BaseModel):
    username: str = Field(..., min_length=3, max_length=20, description="Choose a fun username!")
    display_name: str = Field(..., min_length=2, max_length=30, description="Your story character name")
    age: int = Field(..., ge=0, le=18, description="Your age (0-18)")
    password: str = Field(..., min_length=6, description="Create a password")
    favorite_themes: Optional[str] = Field(None, description="Favorite story themes (e.g., 'adventure, magic, animals')")


class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    username: str
    display_name: str


class UserResponse(BaseModel):
    id: int
    username: str
    display_name: str
    age: int
    favorite_themes: Optional[str]
    
    class Config:
        from_attributes = True


# Create database tables on startup
@app.on_event("startup")
async def startup():
    Base.metadata.create_all(bind=engine)


@app.get("/")
async def root():
    """Welcome endpoint"""
    return {
        "status": "online",
        "service": "Bedtime Story Teller",
        "message": "Welcome to your magical bedtime story app! 🌙✨",
        "ollama_url": OLLAMA_BASE_URL,
        "model": OLLAMA_MODEL
    }


@app.get("/health")
async def health():
    """Health check with Ollama connection test"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5.0)
            if response.status_code == 200:
                return {
                    "status": "healthy",
                    "ollama_connected": True,
                    "model": OLLAMA_MODEL
                }
            else:
                return {
                    "status": "unhealthy",
                    "ollama_connected": False,
                    "error": f"Ollama returned status {response.status_code}"
                }
    except Exception as e:
        return {
            "status": "unhealthy",
            "ollama_connected": False,
            "error": str(e)
        }


@app.post("/v1/chat/completions")
async def chat_completions(request: ChatRequest):
    """
    MCP-compatible chat endpoint that forwards requests to Ollama
    """
    model = request.model or OLLAMA_MODEL
    
    # Convert messages to Ollama format
    ollama_messages = [
        {"role": msg.role, "content": msg.content}
        for msg in request.messages
    ]
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": model,
                    "messages": ollama_messages,
                    "stream": False
                }
            )
            response.raise_for_status()
            ollama_response = response.json()
            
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
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Failed to connect to Ollama: {str(e)}")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"Ollama error: {str(e)}")


@app.post("/mcp/query")
async def mcp_query(
    request: MCPRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    MCP query endpoint with conversation history support
    """
    try:
        # Get or create conversation
        conversation = None
        if request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            if not conversation:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found or access denied"
                )
        else:
            # Create new conversation
            conversation = Conversation(
                user_id=current_user.id,
                title=None  # Can be auto-generated later
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # Load conversation history
        messages = get_conversation_messages(db, conversation.id)
        
        # Add user's new message
        messages.append({"role": "user", "content": request.query})
        
        # Save user message
        save_message(db, conversation.id, "user", request.query)
        
        # Get response from Ollama
        async with httpx.AsyncClient(timeout=60.0) as client:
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
            assistant_content = ollama_response.get("message", {}).get("content", "")
            
            # Save assistant response
            save_message(db, conversation.id, "assistant", assistant_content)
            
            # Update conversation timestamp
            conversation.updated_at = datetime.utcnow()
            db.commit()
            
            return {
                "status": "success",
                "conversation_id": conversation.id,
                "query": request.query,
                "response": assistant_content,
                "model": OLLAMA_MODEL
            }
    except HTTPException:
        raise
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Failed to connect to Ollama: {str(e)}")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"Ollama error: {str(e)}")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@app.get("/mcp/tools")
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


# Authentication Endpoints
@app.post("/auth/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(user_data: UserSignup, db: Session = Depends(get_db)):
    """
    Sign up a new user (child-friendly registration)
    """
    try:
        # Check if username already exists
        existing_user = db.query(User).filter(User.username == user_data.username).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken! Try a different one. ✨"
            )
        
        # Create new user
        try:
            hashed_password = get_password_hash(user_data.password)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error hashing password: {str(e)}"
            )
        
        new_user = User(
            username=user_data.username,
            display_name=user_data.display_name,
            age=user_data.age,
            password_hash=hashed_password,
            favorite_themes=user_data.favorite_themes
        )
        
        try:
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error: {str(e)}"
            )
        
        # Convert to response model
        return UserResponse(
            id=new_user.id,
            username=new_user.username,
            display_name=new_user.display_name,
            age=new_user.age,
            favorite_themes=new_user.favorite_themes
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        error_trace = traceback.format_exc()
        print(f"Unexpected error in signup: {error_trace}")  # Log for debugging
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating user: {str(e)}"
        )


@app.post("/auth/signin", response_model=Token)
async def signin(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Sign in and get access token
    """
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "username": user.username,
        "display_name": user.display_name
    }


@app.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Get current user information
    """
    return current_user


# Story and Conversation Endpoints
@app.post("/stories/create")
async def create_story(
    request: StoryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a personalized bedtime story based on user's age and preferences
    """
    try:
        # Get or create conversation
        conversation = None
        if request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            if not conversation:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found or access denied"
                )
        else:
            # Create new conversation
            conversation = Conversation(
                user_id=current_user.id,
                title=None
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # Create personalized prompt
        personalized_prompt = create_personalized_prompt(current_user, request.prompt)
        
        # Load conversation history
        messages = get_conversation_messages(db, conversation.id)
        
        # Add user's new message with personalized prompt
        messages.append({"role": "user", "content": personalized_prompt})
        
        # Save user message
        save_message(db, conversation.id, "user", request.prompt)
        
        # Get response from Ollama
        async with httpx.AsyncClient(timeout=120.0) as client:  # Longer timeout for stories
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
            story_content = ollama_response.get("message", {}).get("content", "")
            
            # Save assistant response
            save_message(db, conversation.id, "assistant", story_content)
            
            # Update conversation timestamp
            conversation.updated_at = datetime.utcnow()
            
            # Auto-generate title from first part of story if no title
            if not conversation.title and story_content:
                # Extract first sentence or first 50 chars as title
                title = story_content.split('\n')[0][:50]
                if len(story_content.split('\n')[0]) > 50:
                    title += "..."
                conversation.title = title
            
            db.commit()
            
            return {
                "status": "success",
                "conversation_id": conversation.id,
                "title": conversation.title,
                "story": story_content,
                "model": OLLAMA_MODEL
            }
    except HTTPException:
        raise
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Failed to connect to Ollama: {str(e)}")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"Ollama error: {str(e)}")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@app.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all conversations for the current user
    """
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.updated_at.desc()).all()
    
    result = []
    for conv in conversations:
        message_count = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).count()
        
        result.append({
            "id": conv.id,
            "user_id": conv.user_id,
            "title": conv.title,
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat(),
            "message_count": message_count
        })
    
    return result


@app.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages_endpoint(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all messages from a specific conversation
    """
    # Verify conversation belongs to user
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found or access denied"
        )
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at).all()
    
    return [
        {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "created_at": msg.created_at.isoformat()
        }
        for msg in messages
    ]


@app.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a conversation and all its messages
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found or access denied"
        )
    
    db.delete(conversation)
    db.commit()
    
    return {"status": "success", "message": "Conversation deleted"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

