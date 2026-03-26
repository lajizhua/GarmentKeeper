"""
Fallback Service - Rule-based recommendations when LLM is unavailable.
"""
import logging
import random
from datetime import datetime
from typing import Dict, Any, List, Optional

from app.models import db
from app.models.conversation import Conversation, Message, MessageRole, MessageType
from app.models.preference import UserPreference, PreferenceCategory
from app.models.recommendation import Recommendation
from app.models.garment import Garment

logger = logging.getLogger(__name__)


# Garment type categories for outfit composition
UPPER_BODY_TYPES = ['上装', 'T恤', '衬衫', '毛衣', '卫衣', '外套', '夹克', '西装']
LOWER_BODY_TYPES = ['下装', '裤子', '牛仔裤', '短裤', '裙子', '半裙']
FOOTWEAR_TYPES = ['鞋子', '运动鞋', '皮鞋', '休闲鞋', '靴子', '凉鞋']
ACCESSORIES_TYPES = ['配饰', '帽子', '围巾', '包', '手表', '眼镜']

# Season mapping
CURRENT_SEASON_MAP = {
    1: '冬季', 2: '冬季', 3: '春季',
    4: '春季', 5: '春季', 6: '夏季',
    7: '夏季', 8: '夏季', 9: '秋季',
    10: '秋季', 11: '秋季', 12: '冬季'
}


class FallbackService:
    """Rule-based fallback recommendation service."""
    
    @classmethod
    def get_fallback_recommendation(
        cls,
        user_id: int,
        conversation_id: int,
        filters: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Generate a rule-based recommendation when LLM is unavailable.
        
        Args:
            user_id: User ID
            conversation_id: Conversation ID
            filters: Optional filters (occasion, season, style)
        
        Returns:
            Dict with agent_message and recommendation
        """
        filters = filters or {}
        
        # Get current season if not specified
        season = filters.get('season')
        if not season:
            current_month = datetime.now().month
            season = CURRENT_SEASON_MAP.get(current_month, '春季')
        
        occasion = filters.get('occasion')
        style = filters.get('style')
        
        # Get user's garments
        garments = Garment.query.filter_by(user_id=user_id).all()
        
        if not garments:
            # No garments - return helpful message
            message_content = "您的衣橱还是空的，请先添加一些服饰，我才能为您推荐搭配哦！"
            agent_message = cls._save_fallback_message(
                conversation_id=conversation_id,
                content=message_content
            )
            return {
                'agent_message': agent_message.to_dict(),
                'recommendation': None
            }
        
        garment_dicts = [g.to_dict() for g in garments]
        
        # Get user preferences
        preferences = UserPreference.query.filter_by(user_id=user_id).all()
        liked_values = set()
        disliked_values = set()
        
        for pref in preferences:
            if pref.is_positive:
                liked_values.add(pref.value)
            else:
                disliked_values.add(pref.value)
        
        # Filter garments
        filtered_garments = cls._filter_garments(
            garments=garment_dicts,
            season=season,
            occasion=occasion,
            style=style,
            liked_values=liked_values,
            disliked_values=disliked_values
        )
        
        # Compose outfit
        outfit = cls._compose_outfit(filtered_garments)
        
        if not outfit:
            # No suitable garments found
            message_content = f"抱歉，根据当前条件（{season}）在您的衣橱中没有找到合适的搭配。建议您放宽条件或添加更多服饰。"
            agent_message = cls._save_fallback_message(
                conversation_id=conversation_id,
                content=message_content
            )
            return {
                'agent_message': agent_message.to_dict(),
                'recommendation': None
            }
        
        # Build recommendation
        garment_ids = [g['id'] for g in outfit]
        reason = cls._generate_reason(outfit, season, occasion)
        
        # Create recommendation record
        recommendation = Recommendation(
            user_id=user_id,
            conversation_id=conversation_id,
            garment_ids=garment_ids,
            reason=reason,
            request_context={'season': season, 'occasion': occasion, 'style': style},
            is_fallback=True
        )
        db.session.add(recommendation)
        
        # Build message content
        outfit_names = [g.get('name', '服饰') for g in outfit]
        message_content = f"（基于规则推荐）根据当前{season}和您的衣橱，为您推荐这套搭配：\n\n"
        for i, g in enumerate(outfit, 1):
            message_content += f"{i}. {g.get('name', '未命名')} - {g.get('type', '服饰')}\n"
        message_content += f"\n推荐理由：{reason}"
        
        # Build metadata
        metadata = {
            'type': 'recommendation',
            'items': [
                {'garment_id': g['id'], 'reason': f"适合{season}穿着"}
                for g in outfit
            ],
            'is_fallback': True
        }
        
        # Save agent message
        agent_message = cls._save_fallback_message(
            conversation_id=conversation_id,
            content=message_content,
            metadata=metadata
        )
        
        # Link message to recommendation
        recommendation.message_id = agent_message.id
        db.session.commit()
        
        return {
            'agent_message': agent_message.to_dict(),
            'recommendation': recommendation.to_dict(include_garments=True)
        }
    
    @classmethod
    def _filter_garments(
        cls,
        garments: List[Dict],
        season: Optional[str] = None,
        occasion: Optional[str] = None,
        style: Optional[str] = None,
        liked_values: Optional[set] = None,
        disliked_values: Optional[set] = None
    ) -> List[Dict]:
        """Filter garments based on criteria and preferences."""
        liked_values = liked_values or set()
        disliked_values = disliked_values or set()
        
        filtered = []
        
        for g in garments:
            # Filter by season if specified
            if season:
                g_season = g.get('season', '')
                # Allow if season matches or garment is for all seasons
                if g_season and season not in g_season and '四季' not in g_season:
                    continue
            
            # Filter by occasion if specified
            if occasion:
                g_occasion = g.get('occasion', '')
                if g_occasion and occasion not in g_occasion:
                    continue
            
            # Filter by style if specified
            if style:
                g_style = g.get('style', '')
                if g_style and style not in g_style:
                    continue
            
            # Exclude disliked attributes
            g_color = g.get('color', '')
            g_style = g.get('style', '')
            
            if g_color in disliked_values or g_style in disliked_values:
                continue
            
            # Calculate preference score (higher = more preferred)
            score = 0
            if g_color in liked_values:
                score += 2
            if g_style in liked_values:
                score += 2
            
            g['_preference_score'] = score
            filtered.append(g)
        
        # Sort by preference score (descending)
        filtered.sort(key=lambda x: x.get('_preference_score', 0), reverse=True)
        
        return filtered
    
    @classmethod
    def _compose_outfit(cls, garments: List[Dict]) -> List[Dict]:
        """
        Compose an outfit from available garments.
        Tries to include upper body + lower body + optional footwear.
        """
        # Group garments by type category
        upper = []
        lower = []
        footwear = []
        accessories = []
        
        for g in garments:
            g_type = g.get('type', '')
            
            if any(t in g_type for t in UPPER_BODY_TYPES):
                upper.append(g)
            elif any(t in g_type for t in LOWER_BODY_TYPES):
                lower.append(g)
            elif any(t in g_type for t in FOOTWEAR_TYPES):
                footwear.append(g)
            elif any(t in g_type for t in ACCESSORIES_TYPES):
                accessories.append(g)
        
        outfit = []
        
        # Add upper body garment
        if upper:
            outfit.append(upper[0])  # Already sorted by preference
        
        # Add lower body garment
        if lower:
            outfit.append(lower[0])
        
        # Add footwear (optional)
        if footwear and len(outfit) >= 2:
            outfit.append(footwear[0])
        
        # If we couldn't compose a proper outfit, try to return any available items
        if len(outfit) < 2 and garments:
            # Just return up to 3 items
            outfit = garments[:min(3, len(garments))]
        
        return outfit
    
    @classmethod
    def _generate_reason(
        cls,
        outfit: List[Dict],
        season: str,
        occasion: Optional[str]
    ) -> str:
        """Generate a simple recommendation reason."""
        reasons = []
        
        # Season reason
        reasons.append(f"适合{season}穿着")
        
        # Occasion reason
        if occasion:
            reasons.append(f"适合{occasion}场合")
        
        # Color coordination (simple check)
        colors = [g.get('color', '') for g in outfit if g.get('color')]
        if colors:
            unique_colors = set(colors)
            if len(unique_colors) <= 2:
                reasons.append("颜色搭配协调")
        
        return "，".join(reasons) + "。"
    
    @classmethod
    def _save_fallback_message(
        cls,
        conversation_id: int,
        content: str,
        metadata: Optional[Dict] = None
    ) -> Message:
        """Save a fallback agent message."""
        message = Message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=content,
            message_type=MessageType.RECOMMENDATION if metadata else MessageType.TEXT,
            metadata=metadata
        )
        db.session.add(message)
        
        # Update conversation last_message_at
        conversation = Conversation.query.get(conversation_id)
        if conversation:
            conversation.last_message_at = datetime.utcnow()
        
        db.session.flush()
        return message
