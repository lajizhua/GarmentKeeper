"""
Conversation and Message models for Agent chat functionality.
"""
from datetime import datetime
from enum import Enum as PyEnum
from app.models import db


class ConversationStatus(PyEnum):
    """Conversation status enum."""
    ACTIVE = 'active'
    ARCHIVED = 'archived'


class MessageRole(PyEnum):
    """Message role enum."""
    USER = 'user'
    ASSISTANT = 'assistant'


class MessageType(PyEnum):
    """Message type enum."""
    TEXT = 'text'
    RECOMMENDATION = 'recommendation'
    CLARIFICATION = 'clarification'


class Conversation(db.Model):
    """
    Represents a conversation session between user and Agent.
    """
    __tablename__ = 'conversations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=True)
    status = db.Column(
        db.Enum(ConversationStatus),
        nullable=False,
        default=ConversationStatus.ACTIVE
    )
    started_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    last_message_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = db.relationship('User', backref=db.backref('conversations', lazy='dynamic'))
    messages = db.relationship('Message', backref='conversation', lazy='dynamic', cascade='all, delete-orphan')

    # Indexes
    __table_args__ = (
        db.Index('idx_conversation_user_started', 'user_id', 'started_at'),
        db.Index('idx_conversation_user_status', 'user_id', 'status'),
    )

    def to_dict(self, include_messages=False, message_limit=20):
        """Convert to dictionary."""
        data = {
            'id': self.id,
            'title': self.title,
            'status': self.status.value,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'last_message_at': self.last_message_at.isoformat() if self.last_message_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'message_count': self.messages.count()
        }
        if include_messages:
            messages = self.messages.order_by(Message.created_at.desc()).limit(message_limit).all()
            data['messages'] = [m.to_dict() for m in reversed(messages)]
        return data

    def get_recent_messages(self, limit=20):
        """Get recent messages for context."""
        messages = self.messages.order_by(Message.created_at.desc()).limit(limit).all()
        return list(reversed(messages))


class Message(db.Model):
    """
    Represents a single message in a conversation.
    """
    __tablename__ = 'messages'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversations.id'), nullable=False, index=True)
    role = db.Column(db.Enum(MessageRole), nullable=False)
    content = db.Column(db.Text, nullable=False)
    message_type = db.Column(
        db.Enum(MessageType),
        nullable=False,
        default=MessageType.TEXT
    )
    extra_data = db.Column(db.JSON, nullable=True)  # Store structured data like recommendation items
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Indexes
    __table_args__ = (
        db.Index('idx_message_conversation_created', 'conversation_id', 'created_at'),
    )

    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'role': self.role.value,
            'content': self.content,
            'message_type': self.message_type.value,
            'extra_data': self.extra_data,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
