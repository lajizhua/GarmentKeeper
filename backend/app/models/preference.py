"""
UserPreference model for storing user style preferences.
"""
from datetime import datetime
from enum import Enum as PyEnum
from app.models import db


class PreferenceCategory(PyEnum):
    """Categories of user preferences."""
    STYLE = 'style'       # 风格：简约、休闲、正式、运动
    COLOR = 'color'       # 颜色：深色系、浅色系、特定颜色
    OCCASION = 'occasion' # 场合：工作、约会、运动、居家
    SEASON = 'season'     # 季节：春、夏、秋、冬
    BRAND = 'brand'       # 品牌偏好


class PreferenceSource(PyEnum):
    """Source of preference extraction."""
    CONVERSATION = 'conversation'  # 从对话中自动提取
    MANUAL = 'manual'              # 用户手动设置
    FEEDBACK = 'feedback'          # 从推荐反馈中学习


class UserPreference(db.Model):
    """
    Stores user preferences for outfit recommendations.
    """
    __tablename__ = 'user_preferences'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    category = db.Column(db.Enum(PreferenceCategory), nullable=False)
    value = db.Column(db.String(50), nullable=False)
    is_positive = db.Column(db.Boolean, nullable=False, default=True)  # True=喜欢, False=不喜欢
    weight = db.Column(db.Integer, nullable=False, default=3)  # 1-5 权重
    source = db.Column(
        db.Enum(PreferenceSource),
        nullable=False,
        default=PreferenceSource.CONVERSATION
    )
    source_message_id = db.Column(db.Integer, db.ForeignKey('messages.id'), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = db.relationship('User', backref=db.backref('preferences', lazy='dynamic'))
    source_message = db.relationship('Message', backref='extracted_preferences')

    # Constraints and Indexes
    __table_args__ = (
        db.UniqueConstraint('user_id', 'category', 'value', name='uq_user_category_value'),
        db.Index('idx_preference_user_category', 'user_id', 'category'),
        db.Index('idx_preference_user_positive', 'user_id', 'is_positive'),
        db.CheckConstraint('weight >= 1 AND weight <= 5', name='chk_preference_weight'),
    )

    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'category': self.category.value,
            'value': self.value,
            'is_positive': self.is_positive,
            'weight': self.weight,
            'source': self.source.value,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def get_user_preferences(cls, user_id, category=None, is_positive=None):
        """Get user preferences with optional filters."""
        query = cls.query.filter_by(user_id=user_id)
        if category:
            query = query.filter_by(category=category)
        if is_positive is not None:
            query = query.filter_by(is_positive=is_positive)
        return query.order_by(cls.weight.desc()).all()

    @classmethod
    def get_preferences_summary(cls, user_id):
        """Get a summary of user preferences."""
        preferences = cls.query.filter_by(user_id=user_id).all()
        likes = []
        dislikes = []
        for pref in preferences:
            label = f"{pref.value}"
            if pref.is_positive:
                likes.append(label)
            else:
                dislikes.append(label)
        return {
            'likes': likes,
            'dislikes': dislikes
        }
