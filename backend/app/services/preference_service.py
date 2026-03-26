"""
Preference Service - Manages user preference extraction and learning.
"""
import logging
import re
from typing import Optional, List, Dict, Any

from app.models import db
from app.models.preference import UserPreference, PreferenceCategory, PreferenceSource
from app.models.recommendation import Recommendation, FeedbackType
from app.models.garment import Garment
from app.services.cache_service import CacheService
from flask import current_app

logger = logging.getLogger(__name__)


# Keyword mappings for preference extraction
STYLE_KEYWORDS = {
    '简约': ['简约', '简单', '极简', '基础'],
    '休闲': ['休闲', '随意', '日常', '舒适'],
    '正式': ['正式', '商务', '职业', '西装'],
    '运动': ['运动', '健身', '跑步', '户外'],
    '时尚': ['时尚', '潮流', '新潮', '流行'],
    '复古': ['复古', '古典', '经典', '怀旧'],
    '甜美': ['甜美', '可爱', '萌', '少女'],
    '酷感': ['酷', '街头', '嘻哈', '朋克']
}

COLOR_KEYWORDS = {
    '深色系': ['深色', '黑色', '深蓝', '深灰', '暗色'],
    '浅色系': ['浅色', '白色', '米色', '淡色', '亮色'],
    '彩色': ['彩色', '鲜艳', '亮丽', '多彩'],
    '黑色': ['黑色', '纯黑', '全黑'],
    '白色': ['白色', '纯白', '米白'],
    '蓝色': ['蓝色', '藏青', '天蓝', '海军蓝'],
    '红色': ['红色', '酒红', '暗红', '枣红']
}

OCCASION_KEYWORDS = {
    '工作': ['工作', '上班', '办公', '开会', '面试'],
    '约会': ['约会', '恋爱', '浪漫', '见面'],
    '聚会': ['聚会', '派对', '朋友', '社交'],
    '运动': ['运动', '健身', '锻炼', '跑步'],
    '居家': ['居家', '在家', '宅家', '休息'],
    '旅行': ['旅行', '旅游', '度假', '出行'],
    '婚礼': ['婚礼', '婚宴', '喜宴']
}

SEASON_KEYWORDS = {
    '春季': ['春天', '春季', '春装'],
    '夏季': ['夏天', '夏季', '夏装', '热'],
    '秋季': ['秋天', '秋季', '秋装'],
    '冬季': ['冬天', '冬季', '冬装', '冷']
}

# Negative indicators
NEGATIVE_WORDS = ['不喜欢', '不要', '讨厌', '不想', '别', '避免', '不行', '不太']


class PreferenceService:
    """Service for managing user preferences."""
    
    @classmethod
    def get_user_preferences(
        cls,
        user_id: int,
        category: Optional[str] = None,
        is_positive: Optional[bool] = None
    ) -> List[UserPreference]:
        """Get user preferences with optional filters."""
        return UserPreference.get_user_preferences(user_id, category, is_positive)
    
    @classmethod
    def get_preferences_summary(cls, user_id: int) -> Dict[str, List[str]]:
        """Get a summary of user likes and dislikes."""
        cached = CacheService.get_preferences_summary(user_id)
        if cached is not None:
            return cached

        summary = UserPreference.get_preferences_summary(user_id)
        try:
            ttl = current_app.config.get('CACHE_PREFS_TTL', 3600)
        except Exception:
            ttl = 3600
        CacheService.set_preferences_summary(user_id, summary, ttl=ttl)
        return summary
    
    @classmethod
    def update_preference(
        cls,
        user_id: int,
        category: str,
        value: str,
        is_positive: bool = True,
        weight: int = 3,
        source: str = 'conversation',
        source_message_id: Optional[int] = None
    ) -> UserPreference:
        """
        Update or create a user preference.
        If the preference already exists, update its weight (merge).
        """
        # Validate category
        try:
            category_enum = PreferenceCategory(category)
        except ValueError:
            logger.warning(f"Invalid preference category: {category}")
            raise ValueError(f"Invalid category: {category}")
        
        # Validate source
        try:
            source_enum = PreferenceSource(source)
        except ValueError:
            source_enum = PreferenceSource.CONVERSATION
        
        # Check for existing preference
        existing = UserPreference.query.filter_by(
            user_id=user_id,
            category=category_enum,
            value=value
        ).first()
        
        if existing:
            # Update existing preference
            # If polarity changed, update it
            if existing.is_positive != is_positive:
                existing.is_positive = is_positive
                existing.weight = weight
            else:
                # Merge weights (increase confidence)
                existing.weight = min(5, existing.weight + 1)
            
            existing.source = source_enum
            if source_message_id:
                existing.source_message_id = source_message_id
            
            db.session.commit()
            CacheService.invalidate_preferences(user_id)
            return existing
        
        # Create new preference
        preference = UserPreference(
            user_id=user_id,
            category=category_enum,
            value=value,
            is_positive=is_positive,
            weight=weight,
            source=source_enum,
            source_message_id=source_message_id
        )
        db.session.add(preference)
        db.session.commit()
        CacheService.invalidate_preferences(user_id)
        return preference
    
    @classmethod
    def delete_preference(cls, user_id: int, preference_id: int) -> bool:
        """Delete a user preference."""
        preference = UserPreference.query.filter_by(
            id=preference_id,
            user_id=user_id
        ).first()
        
        if not preference:
            return False
        
        db.session.delete(preference)
        db.session.commit()
        CacheService.invalidate_preferences(user_id)
        return True
    
    @classmethod
    def extract_preferences_from_message(cls, content: str) -> List[Dict[str, Any]]:
        """
        Extract preferences from a user message using keyword matching.
        
        Returns:
            List of dicts with category, value, is_positive
        """
        preferences = []
        content_lower = content.lower()
        
        # Check if sentence contains negative words
        def is_negative_context(text: str, keyword: str) -> bool:
            """Check if keyword appears in a negative context."""
            # Find keyword position
            pos = text.find(keyword)
            if pos == -1:
                return False
            
            # Check if any negative word appears before the keyword (within 10 chars)
            prefix = text[max(0, pos - 15):pos]
            return any(neg in prefix for neg in NEGATIVE_WORDS)
        
        # Extract style preferences
        for pref_value, keywords in STYLE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in content_lower:
                    is_positive = not is_negative_context(content_lower, keyword)
                    preferences.append({
                        'category': 'style',
                        'value': pref_value,
                        'is_positive': is_positive
                    })
                    break
        
        # Extract color preferences
        for pref_value, keywords in COLOR_KEYWORDS.items():
            for keyword in keywords:
                if keyword in content_lower:
                    is_positive = not is_negative_context(content_lower, keyword)
                    preferences.append({
                        'category': 'color',
                        'value': pref_value,
                        'is_positive': is_positive
                    })
                    break
        
        # Extract occasion preferences
        for pref_value, keywords in OCCASION_KEYWORDS.items():
            for keyword in keywords:
                if keyword in content_lower:
                    is_positive = not is_negative_context(content_lower, keyword)
                    preferences.append({
                        'category': 'occasion',
                        'value': pref_value,
                        'is_positive': is_positive
                    })
                    break
        
        # Extract season preferences
        for pref_value, keywords in SEASON_KEYWORDS.items():
            for keyword in keywords:
                if keyword in content_lower:
                    is_positive = not is_negative_context(content_lower, keyword)
                    preferences.append({
                        'category': 'season',
                        'value': pref_value,
                        'is_positive': is_positive
                    })
                    break
        
        return preferences
    
    @classmethod
    def learn_from_feedback(
        cls,
        recommendation_id: int,
        feedback: FeedbackType
    ) -> None:
        """
        Learn user preferences from recommendation feedback.
        
        If user likes a recommendation, increase preference for those garment attributes.
        If user dislikes it, decrease preference or add negative preference.
        """
        recommendation = Recommendation.query.get(recommendation_id)
        if not recommendation:
            logger.warning(f"Recommendation not found: {recommendation_id}")
            return
        
        user_id = recommendation.user_id
        garment_ids = recommendation.garment_ids or []
        
        if not garment_ids:
            return
        
        # Get garment details
        garments = Garment.query.filter(Garment.id.in_(garment_ids)).all()
        
        # Extract attributes from garments
        attributes = {
            'color': set(),
            'style': set(),
            'season': set(),
            'occasion': set()
        }
        
        for g in garments:
            g_dict = g.to_dict()
            if g_dict.get('color'):
                attributes['color'].add(g_dict['color'])
            if g_dict.get('style'):
                attributes['style'].add(g_dict['style'])
            if g_dict.get('season'):
                attributes['season'].add(g_dict['season'])
            if g_dict.get('occasion'):
                attributes['occasion'].add(g_dict['occasion'])
        
        # Update preferences based on feedback
        is_positive = (feedback == FeedbackType.LIKED)
        weight_delta = 1 if is_positive else -1
        
        for category, values in attributes.items():
            for value in values:
                if not value:
                    continue
                
                try:
                    existing = UserPreference.query.filter_by(
                        user_id=user_id,
                        category=PreferenceCategory(category),
                        value=value
                    ).first()
                    
                    if existing:
                        # Adjust weight
                        new_weight = max(1, min(5, existing.weight + weight_delta))
                        existing.weight = new_weight
                        
                        # If disliked and weight drops to 1, flip to negative
                        if not is_positive and existing.is_positive and existing.weight == 1:
                            existing.is_positive = False
                            existing.weight = 3
                        
                        existing.source = PreferenceSource.FEEDBACK
                    else:
                        # Create new preference
                        new_pref = UserPreference(
                            user_id=user_id,
                            category=PreferenceCategory(category),
                            value=value,
                            is_positive=is_positive,
                            weight=3,
                            source=PreferenceSource.FEEDBACK
                        )
                        db.session.add(new_pref)
                    
                except Exception as e:
                    logger.warning(f"Failed to update preference from feedback: {e}")
        
        db.session.commit()
        CacheService.invalidate_preferences(user_id)
