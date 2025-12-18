"""
Service for managing conversations and messages
"""

from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from database import Conversation, Message, User


class ConversationService:
    """Service for conversation management"""
    
    @staticmethod
    def get_or_create_conversation(
        db: Session,
        user_id: int,
        conversation_id: Optional[int] = None,
        story_source: Optional[str] = None
    ) -> Conversation:
        """
        Get existing conversation or create a new one.
        If continuing a conversation, use existing story_source.
        If creating new, use provided story_source or default to "AI".
        """
        if conversation_id:
            # Continuing existing conversation - use its existing story_source
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            ).first()
            if not conversation:
                raise ValueError("Conversation not found or access denied")
            return conversation
        else:
            # Creating new conversation - use provided story_source or default
            # Before creating a new conversation, ensure user has max 10 conversations
            ConversationService._limit_user_conversations(db, user_id, max_conversations=10)
            
            conversation = Conversation(
                user_id=user_id,
                title=None,
                story_source=story_source or "AI"
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            return conversation
    
    @staticmethod
    def get_conversation_messages(db: Session, conversation_id: int) -> List[dict]:
        """Get all messages from a conversation in Ollama format"""
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at).all()
        
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
    
    @staticmethod
    def save_message(db: Session, conversation_id: int, role: str, content: str) -> Message:
        """Save a message to the conversation"""
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content
        )
        db.add(message)
        db.commit()
        db.refresh(message)
        return message
    
    @staticmethod
    def update_conversation_timestamp(db: Session, conversation: Conversation):
        """Update conversation's updated_at timestamp"""
        conversation.updated_at = datetime.utcnow()
        db.commit()
    
    @staticmethod
    def set_conversation_title(db: Session, conversation: Conversation, title: str):
        """Set conversation title"""
        conversation.title = title
        db.commit()
    
    @staticmethod
    def auto_generate_title(db: Session, conversation: Conversation, story_content: str):
        """Auto-generate title from story content if no title exists"""
        if not conversation.title and story_content:
            # Extract first sentence or first 50 chars as title
            title = story_content.split('\n')[0][:50]
            if len(story_content.split('\n')[0]) > 50:
                title += "..."
            conversation.title = title
            db.commit()
    
    @staticmethod
    def get_user_conversations(db: Session, user_id: int) -> List[Conversation]:
        """Get all conversations for a user"""
        return db.query(Conversation).filter(
            Conversation.user_id == user_id
        ).order_by(Conversation.updated_at.desc()).all()
    
    @staticmethod
    def get_conversation_messages_list(db: Session, conversation_id: int) -> List[Message]:
        """Get all messages from a conversation"""
        return db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at).all()
    
    @staticmethod
    def delete_conversation(db: Session, conversation_id: int, user_id: int) -> bool:
        """Delete a conversation if it belongs to the user"""
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        ).first()
        
        if not conversation:
            return False
        
        db.delete(conversation)
        db.commit()
        return True
    
    @staticmethod
    def _limit_user_conversations(db: Session, user_id: int, max_conversations: int = 10):
        """
        Ensure user has at most max_conversations conversations.
        Deletes the oldest conversations (by updated_at) if limit is exceeded.
        """
        # Get all conversations for the user, ordered by updated_at (oldest first)
        all_conversations = db.query(Conversation).filter(
            Conversation.user_id == user_id
        ).order_by(Conversation.updated_at.asc()).all()
        
        # If user has more than max_conversations, delete the oldest ones
        if len(all_conversations) >= max_conversations:
            # Calculate how many to delete
            # We want to keep (max_conversations - 1) so that after creating a new one, we have max_conversations
            conversations_to_delete = all_conversations[:len(all_conversations) - (max_conversations - 1)]
            
            for conversation in conversations_to_delete:
                db.delete(conversation)
            
            db.commit()

