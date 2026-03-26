from datetime import datetime
from app.models import db


class ConversationSummary(db.Model):
    __tablename__ = 'conversation_summaries'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversations.id'), nullable=False, index=True)
    summary_text = db.Column(db.Text, nullable=False)
    summarized_up_to_message_id = db.Column(db.Integer, db.ForeignKey('messages.id'), nullable=False)
    message_count = db.Column(db.Integer, nullable=False, default=0)
    token_count = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    conversation = db.relationship('Conversation', backref=db.backref('summaries', lazy='dynamic'))
    summarized_up_to_message = db.relationship('Message')

    __table_args__ = (
        db.Index('idx_summary_conversation', 'conversation_id', 'created_at'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'conversation_id': self.conversation_id,
            'summary_text': self.summary_text,
            'summarized_up_to_message_id': self.summarized_up_to_message_id,
            'message_count': self.message_count,
            'token_count': self.token_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
