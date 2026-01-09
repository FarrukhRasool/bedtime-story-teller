"""
Pydantic schemas for request/response validation
"""

from pydantic import BaseModel, Field, field_validator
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
    prompt: str = Field(..., min_length=1, description="Story prompt or request")
    conversation_id: Optional[int] = Field(None, description="Optional conversation ID to continue existing conversation")
    
    @field_validator('prompt')
    @classmethod
    def validate_prompt_not_empty(cls, v: str) -> str:
        """Validate that prompt is not empty or whitespace-only"""
        if not v or not v.strip():
            raise ValueError("Prompt cannot be empty or whitespace-only")
        return v.strip()


class StoryIntent(BaseModel):
    """Structured intent for story generation based on user data"""
    user_age: int = Field(..., description="Age of the child (0-18)")
    user_display_name: str = Field(..., description="Child's display name")
    favorite_themes: List[str] = Field(default_factory=list, description="List of favorite story themes")
    raw_prompt: str = Field(..., description="Original user request/prompt")
    story_type: Optional[str] = Field(None, description="Type of story (e.g., 'bedtime', 'adventure', 'educational')")
    mood: Optional[str] = Field(None, description="Desired mood (e.g., 'calming', 'exciting', 'funny')")
    length_preference: Optional[str] = Field(None, description="Story length preference (e.g., 'short', 'medium', 'long')")
    requires_famous_story: bool = Field(default=False, description="Whether the request requires a famous/classic story")
    personalization: Optional[dict] = Field(None, description="Personalization preferences")
    
    def to_dict(self) -> dict:
        """Convert StoryIntent to dictionary for decision policy"""
        return {
            "requiresFamousStory": self.requires_famous_story,
            "personalization": self.personalization,
            "favorite_themes": self.favorite_themes,
            "user_age": self.user_age,
            "story_type": self.story_type
        }
    
    def to_prompt(self) -> str:
        """Convert StoryIntent to LLM prompt"""
        age_context = f"for a {self.user_age}-year-old child named {self.user_display_name}"
        themes_context = ""
        
        if self.favorite_themes:
            themes_context = f" Include themes like: {', '.join(self.favorite_themes)}."
        
        story_type_context = ""
        if self.story_type:
            story_type_context = f" Make it a {self.story_type} story."
        
        mood_context = ""
        if self.mood:
            mood_context = f" The story should have a {self.mood} mood."
        
        length_context = ""
        if self.length_preference:
            length_context = f" Keep it {self.length_preference} in length."
        
        prompt = f"""You are a magical bedtime story teller {age_context}. 
Create an engaging, age-appropriate bedtime story.{themes_context}{story_type_context}{mood_context}{length_context}
Make it warm, comforting, and suitable for bedtime.

User's request: {self.raw_prompt}

Tell the story:"""
        
        return prompt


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
    story_source: Optional[str] = "AI"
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

