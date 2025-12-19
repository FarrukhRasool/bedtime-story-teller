"""
Story and conversation routes
"""

from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session
from typing import List, Optional
import re
import json

from database import get_db, User, Message, Conversation
from models.schemas import StoryRequest, ConversationResponse, MessageResponse
from auth import get_current_user
from services.story_service import StoryService
from services.conversation_service import ConversationService
from services.story_planning_service import StoryPlanningService

router = APIRouter(prefix="/stories", tags=["stories"])


@router.post("/create")
async def create_story(
    request: StoryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a personalized bedtime story based on user's age and preferences
    """
    try:
        # Create structured StoryIntent from user data and raw prompt
        story_intent = StoryService.create_story_intent(
            user=current_user,
            raw_prompt=request.prompt
        )
        
        # LLM Reasoning Step: Decide story plan using LLM
        story_plan = await StoryPlanningService.decide_story_plan(
            user=current_user,
            user_request=request.prompt,
            story_intent=story_intent
        )
        
        # Extract decision from LLM reasoning
        intent_decision_source = story_plan.get("desired_source", "AI")
        use_gutenberg_tool = story_plan.get("use_gutenberg_tool", False)
        decision_reason = story_plan.get("reason", "")
        
        # Determine actual story source to use
        story_source = None  # Actual source to use (may be from existing conversation)
        
        if not request.conversation_id:
            # New conversation - use LLM decision
            story_source = intent_decision_source
        else:
            # For continuing conversations, use existing source (but keep LLM decision for response)
            # story_source will be set from existing conversation below
            pass
        
        # Get or create conversation (with story_source for new conversations)
        conversation = ConversationService.get_or_create_conversation(
            db, current_user.id, request.conversation_id, story_source
        )
        
        # If continuing conversation, use existing source (but keep intent_decision_source for response)
        if request.conversation_id:
            story_source = getattr(conversation, 'story_source', 'AI') or 'AI'
        
        # Convert StoryIntent to LLM prompt
        personalized_prompt = StoryService.intent_to_prompt(story_intent)
        
        # Load conversation history
        messages = ConversationService.get_conversation_messages(db, conversation.id)
        
        # Add user's new message with personalized prompt
        messages.append({"role": "user", "content": personalized_prompt})
        
        # Save user message (original prompt, not personalized)
        ConversationService.save_message(db, conversation.id, "user", request.prompt)
        
        # Generate story based on story_source
        # Handle missing story_source gracefully (for old conversations)
        story_source = getattr(conversation, 'story_source', 'AI') or 'AI'
        story_content = await StoryService.generate_story(
            messages, 
            timeout=120,
            story_source=story_source
        )
        
        # Save assistant response
        ConversationService.save_message(db, conversation.id, "assistant", story_content)
        
        # Update conversation
        ConversationService.update_conversation_timestamp(db, conversation)
        ConversationService.auto_generate_title(db, conversation, story_content)
        
        # Clean story and title to plain text (remove escaped characters, normalize whitespace)
        def clean_plain_text(text: Optional[str]) -> str:
            """Clean text to plain string - remove escaped characters, normalize whitespace"""
            if not text:
                return ""
            # Convert to string if not already
            text = str(text)
            
            # First, decode any JSON-encoded strings (handles \\n, \\", etc.)
            try:
                # If text is JSON-encoded, decode it
                import json
                if text.startswith('"') and text.endswith('"'):
                    text = json.loads(text)
            except:
                pass
            
            # Replace escaped sequences with actual characters
            text = text.replace('\\n', '\n')
            text = text.replace('\\r', '\r')
            text = text.replace('\\t', '\t')
            text = text.replace('\\"', '"')
            text = text.replace("\\'", "'")
            text = text.replace('\\\\', '\\')  # Handle double backslashes
            
            # Decode unicode escape sequences (like \u0020)
            try:
                text = text.encode('utf-8').decode('unicode_escape')
            except:
                pass
            
            # Normalize whitespace: preserve newlines but clean up spaces
            lines = text.split('\n')
            cleaned_lines = []
            for line in lines:
                # Strip leading/trailing whitespace from each line
                line = line.strip()
                # Replace multiple spaces with single space
                line = re.sub(r' +', ' ', line)
                # Remove any remaining backslashes that aren't part of valid content
                # (but keep actual backslashes in paths or special characters)
                if line:  # Only add non-empty lines
                    cleaned_lines.append(line)
            
            # Join lines with single newline, remove trailing/leading whitespace
            result = '\n'.join(cleaned_lines).strip()
            
            # Final cleanup: remove any remaining escape sequences
            result = result.replace('\\n', '\n')
            result = result.replace('\\r', '\r')
            result = result.replace('\\t', '\t')
            
            return result
        
        cleaned_story = clean_plain_text(story_content)
        cleaned_title = clean_plain_text(conversation.title) if conversation.title else None
        
        return {
            "status": "success",
            "conversation_id": conversation.id,
            "title": cleaned_title,
            "story": cleaned_story,
            "story_source": getattr(conversation, 'story_source', 'AI') or 'AI',
            "intent_decision_source": intent_decision_source or getattr(conversation, 'story_source', 'AI') or 'AI',
            "decision_reason": decision_reason,
            "use_gutenberg_tool": use_gutenberg_tool,
            "model": "mistral:latest"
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
                detail="Story service temporarily unavailable. Please ensure Ollama is running."
            )
        raise HTTPException(status_code=500, detail=f"Error creating story: {error_msg}")


# Conversation management routes
conversation_router = APIRouter(prefix="/conversations", tags=["conversations"])


@conversation_router.get("", response_model=List[ConversationResponse])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all conversations for the current user
    """
    conversations = ConversationService.get_user_conversations(db, current_user.id)
    
    result = []
    for conv in conversations:
        message_count = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).count()
        
        result.append({
            "id": conv.id,
            "user_id": conv.user_id,
            "title": conv.title,
            "story_source": getattr(conv, 'story_source', 'AI'),  # Handle missing column gracefully
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat(),
            "message_count": message_count
        })
    
    return result


@conversation_router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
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
    
    messages = ConversationService.get_conversation_messages_list(db, conversation_id)
    
    return [
        {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "created_at": msg.created_at.isoformat()
        }
        for msg in messages
    ]


@conversation_router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a conversation and all its messages
    """
    success = ConversationService.delete_conversation(
        db, conversation_id, current_user.id
    )
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found or access denied"
        )
    
    return {"status": "success", "message": "Conversation deleted"}

