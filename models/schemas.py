"""
Pydantic schemas for request/response validation
"""

from pydantic import BaseModel, Field
from typing import Optional, List


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    model: Optional[str] = None


class MCPRequest(BaseModel):
    query: str
    conversation_id: Optional[int] = None


class StoryRequest(BaseModel):
    prompt: str
    conversation_id: Optional[int] = None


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

