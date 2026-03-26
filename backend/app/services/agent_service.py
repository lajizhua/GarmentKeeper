"""
Agent Service - Core business logic for the Smart Recommendation Agent.
"""
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

from app.models import db
from app.models.conversation import Conversation, Message, MessageRole, MessageType
from app.models.preference import UserPreference
from app.models.recommendation import Recommendation
from app.models.garment import Garment
from app.services.llm_service import LLMService, AgentResponse
from app.services.prompts import build_context_prompt, build_wardrobe_prompt, build_messages
from app.services.memory_service import MemoryService
from app.services.cache_service import CacheService
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)


class AgentService:
    """Service for processing agent conversations and generating recommendations."""
    
    # Maximum conversation history rounds to include in context
    MAX_HISTORY_ROUNDS = 10
    
    @classmethod
    def process_message(
        cls,
        user_id: int,
        conversation_id: int,
        content: str
    ) -> Dict[str, Any]:
        """
        Process a user message and generate agent response.
        
        Args:
            user_id: The user's ID
            conversation_id: The conversation ID
            content: The user's message content
        
        Returns:
            Dict containing user_message, agent_message, and optional recommendation
        
        Raises:
            LLMTimeoutError: If LLM service times out
            LLMServiceError: If LLM service is unavailable
        """
        # Get conversation
        conversation = Conversation.query.get(conversation_id)
        if not conversation or str(conversation.user_id) != str(user_id):
            raise ValueError("Conversation not found")
        
        # Save user message
        user_message = cls._save_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
            message_type=MessageType.TEXT
        )
        
        # Update conversation last_message_at
        conversation.last_message_at = datetime.utcnow()
        
        try:
            # Check semantic cache first
            cached = RAGService.semantic_cache_lookup(
                query=content,
                conversation_id=conversation_id
            )
            if cached:
                agent_response = LLMService.parse_agent_response(cached['response'])
                agent_message = cls._save_message(
                    conversation_id=conversation_id,
                    role=MessageRole.ASSISTANT,
                    content=agent_response.message,
                    message_type=MessageType.TEXT,
                    metadata={'is_cached': True, 'similarity': cached['similarity']}
                )
                db.session.commit()
                return {
                    'user_message': user_message.to_dict(),
                    'agent_message': agent_message.to_dict(),
                    'is_cached': True
                }

            # Build context
            context = cls._build_context(user_id, conversation)
            
            # Call LLM
            llm_response = LLMService.chat_completion(context['messages'])

            # Cache the response for future semantic matching
            RAGService.semantic_cache_store(
                query=content,
                response=llm_response,
                conversation_id=conversation_id
            )
            
            # Parse response
            garment_ids = [g['id'] for g in context['garments']]
            agent_response = LLMService.parse_agent_response(llm_response, garment_ids)
            
            # Determine message type
            if agent_response.type == 'recommendation' and agent_response.items:
                message_type = MessageType.RECOMMENDATION
            elif agent_response.type == 'clarification':
                message_type = MessageType.CLARIFICATION
            else:
                message_type = MessageType.TEXT
            
            # Build metadata for recommendation messages
            metadata = None
            if message_type == MessageType.RECOMMENDATION:
                metadata = {
                    'type': agent_response.type,
                    'items': [
                        {'garment_id': item.garment_id, 'reason': item.reason}
                        for item in agent_response.items
                    ],
                    'follow_up': agent_response.follow_up
                }
            
            # Save agent message
            agent_message = cls._save_message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=agent_response.message,
                message_type=message_type,
                metadata=metadata
            )
            
            # Create recommendation record if applicable
            recommendation = None
            if agent_response.items:
                recommendation = cls._create_recommendation(
                    user_id=user_id,
                    conversation_id=conversation_id,
                    message_id=agent_message.id,
                    agent_response=agent_response,
                    garments=context['garments']
                )
            
            # Process extracted preferences
            if agent_response.extracted_preferences:
                cls._process_preferences(
                    user_id=user_id,
                    message_id=user_message.id,
                    preferences=agent_response.extracted_preferences
                )
            
            db.session.commit()
            
            # Trigger summarization if conversation is getting long
            try:
                MemoryService.maybe_summarize(conversation)
                db.session.commit()
            except Exception as e:
                logger.warning(f"Failed to summarize conversation: {e}")
            
            # Build response
            result = {
                'user_message': user_message.to_dict(),
                'agent_message': agent_message.to_dict()
            }
            
            if recommendation:
                result['recommendation'] = recommendation.to_dict(include_garments=True)
            
            return result
            
        except Exception as e:
            db.session.rollback()
            # Re-save user message without agent response
            db.session.add(user_message)
            db.session.commit()
            raise
    
    @classmethod
    def _build_context(cls, user_id: int, conversation: Conversation) -> Dict[str, Any]:
        """Build the context for LLM request."""
        from app.services.prompts import SYSTEM_PROMPT

        preferences_summary = CacheService.get_preferences_summary(user_id)
        if preferences_summary is None:
            preferences_summary = UserPreference.get_preferences_summary(user_id)
            CacheService.set_preferences_summary(user_id, preferences_summary)

        garments = Garment.query.filter_by(user_id=user_id).all()
        garment_dicts = [g.to_dict() for g in garments]

        wardrobe_summary = {}
        for g in garment_dicts:
            garment_type = g.get('type', '其他')
            wardrobe_summary[garment_type] = wardrobe_summary.get(garment_type, 0) + 1

        context_prompt = build_context_prompt(preferences_summary, wardrobe_summary)
        wardrobe_prompt = build_wardrobe_prompt(garment_dicts)

        system_content = SYSTEM_PROMPT
        if context_prompt:
            system_content += f"\n\n{context_prompt}"
        if wardrobe_prompt:
            system_content += f"\n\n{wardrobe_prompt}"

        messages = [{"role": "system", "content": system_content}]

        context_messages = MemoryService.build_context_messages(conversation)
        messages.extend(context_messages)

        return {
            'messages': messages,
            'garments': garment_dicts,
            'preferences': preferences_summary
        }
    
    @classmethod
    def _save_message(
        cls,
        conversation_id: int,
        role: MessageRole,
        content: str,
        message_type: MessageType = MessageType.TEXT,
        metadata: Optional[Dict] = None
    ) -> Message:
        """Save a message to the database."""
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            message_type=message_type,
            metadata=metadata
        )
        db.session.add(message)
        db.session.flush()  # Get the ID
        return message
    
    @classmethod
    def _create_recommendation(
        cls,
        user_id: int,
        conversation_id: int,
        message_id: int,
        agent_response: AgentResponse,
        garments: List[Dict]
    ) -> Recommendation:
        """Create a recommendation record."""
        garment_ids = [item.garment_id for item in agent_response.items]
        
        # Build request context from extracted info
        request_context = {
            'response_type': agent_response.type,
            'follow_up': agent_response.follow_up
        }
        
        # Build reason from item reasons
        reasons = [f"• {item.reason}" for item in agent_response.items if item.reason]
        reason = "\n".join(reasons) if reasons else agent_response.message
        
        recommendation = Recommendation(
            user_id=user_id,
            conversation_id=conversation_id,
            message_id=message_id,
            garment_ids=garment_ids,
            reason=reason,
            request_context=request_context,
            is_fallback=False
        )
        db.session.add(recommendation)
        db.session.flush()

        garment_names = []
        for gid in garment_ids:
            for g in garments:
                if g.get('id') == gid:
                    garment_names.append(g.get('name', ''))
                    break
        RAGService.index_recommendation(
            recommendation_id=recommendation.id,
            user_id=user_id,
            reason=reason,
            garment_names=garment_names
        )

        return recommendation
    
    @classmethod
    def _process_preferences(
        cls,
        user_id: int,
        message_id: int,
        preferences: List
    ) -> None:
        """Process and save extracted preferences."""
        from app.services.preference_service import PreferenceService
        
        for pref in preferences:
            try:
                PreferenceService.update_preference(
                    user_id=user_id,
                    category=pref.category,
                    value=pref.value,
                    is_positive=pref.is_positive,
                    weight=3,  # Default weight for auto-extracted
                    source='conversation',
                    source_message_id=message_id
                )
            except Exception as e:
                logger.warning(f"Failed to save preference: {e}")
