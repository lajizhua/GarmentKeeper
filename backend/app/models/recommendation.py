"""
Recommendation model for storing outfit recommendations and feedback.
"""
from datetime import datetime
from enum import Enum as PyEnum
from app.models import db


class FeedbackType(PyEnum):
    """User feedback type for recommendations."""
    LIKED = 'liked'
    DISLIKED = 'disliked'


class Recommendation(db.Model):
    """
    Stores outfit recommendations and user feedback.
    """
    __tablename__ = 'recommendations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversations.id'), nullable=True, index=True)
    message_id = db.Column(db.Integer, db.ForeignKey('messages.id'), nullable=True)
    garment_ids = db.Column(db.JSON, nullable=False)  # List of garment IDs: [1, 5, 12]
    reason = db.Column(db.Text, nullable=True)
    request_context = db.Column(db.JSON, nullable=True)  # Parsed intent tags from user request
    feedback = db.Column(db.Enum(FeedbackType), nullable=True)
    feedback_reason = db.Column(db.String(200), nullable=True)
    is_fallback = db.Column(db.Boolean, nullable=False, default=False)  # True if rule-based fallback
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    feedback_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    user = db.relationship('User', backref=db.backref('recommendations', lazy='dynamic'))
    conversation = db.relationship('Conversation', backref=db.backref('recommendations', lazy='dynamic'))
    message = db.relationship('Message', backref='recommendation')

    # Indexes
    __table_args__ = (
        db.Index('idx_recommendation_user_created', 'user_id', 'created_at'),
        db.Index('idx_recommendation_user_feedback', 'user_id', 'feedback'),
    )

    def to_dict(self, include_garments=False):
        """Convert to dictionary."""
        data = {
            'id': self.id,
            'garment_ids': self.garment_ids,
            'reason': self.reason,
            'feedback': self.feedback.value if self.feedback else None,
            'feedback_reason': self.feedback_reason,
            'is_fallback': self.is_fallback,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'feedback_at': self.feedback_at.isoformat() if self.feedback_at else None
        }
        if include_garments:
            # Lazy import to avoid circular dependency
            from app.models.garment import Garment
            garments = Garment.query.filter(Garment.id.in_(self.garment_ids or [])).all()
            data['garments'] = [g.to_dict() for g in garments]
        return data

    def set_feedback(self, feedback_type, reason=None):
        """Set user feedback on this recommendation."""
        self.feedback = feedback_type
        self.feedback_reason = reason
        self.feedback_at = datetime.utcnow()

    @classmethod
    def get_user_recommendations(cls, user_id, feedback=None, limit=20, offset=0):
        """Get user's recommendation history."""
        query = cls.query.filter_by(user_id=user_id)
        if feedback is not None:
            query = query.filter_by(feedback=feedback)
        return query.order_by(cls.created_at.desc()).offset(offset).limit(limit).all()
