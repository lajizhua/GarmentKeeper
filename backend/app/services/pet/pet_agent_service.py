"""
Pet Agent Service — Main orchestrator for pet NPC conversations.
Coordinates persona, emotion, memory, prompt building, LLM routing,
and response processing.
"""
import json
import logging
from datetime import datetime

from app.models import db
from app.models.pet import PetPersona
from app.models.conversation import Conversation, Message, MessageRole, MessageType, ConversationStatus
from app.models.garment import Garment
from app.models.recommendation import Recommendation

logger = logging.getLogger(__name__)


class PetAgentService:
    """Main orchestrator for pet NPC conversations."""

    @classmethod
    def process_message(cls, user_id, persona_id, content, conversation_id=None):
        """
        Process a user message through the pet NPC pipeline.

        Returns:
            dict with user_message, assistant_message, recommendation (if any)
        """
        from app.services.pet.emotion_engine import EmotionEngine
        from app.services.pet.memory_engine import MemoryEngine
        from app.services.pet.npc_prompt_builder import NPCPromptBuilder
        from app.services.pet.npc_response_parser import NPCResponseParser
        from app.services.pet.npc_llm_router import NPCLLMRouter
        from app.services.preference_service import PreferenceService
        from app.services.memory_service import MemoryService

        # 1. Get persona
        persona = PetPersona.query.get(persona_id)
        if not persona or str(persona.user_id) != str(user_id):
            raise ValueError("Persona not found")

        # 2. Get or create conversation
        if conversation_id:
            conversation = Conversation.query.get(conversation_id)
        else:
            conversation = cls.get_or_create_conversation(user_id, persona_id)
        conversation_id = conversation.id

        # 3. Save user message
        user_msg = Message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
            message_type=MessageType.TEXT,
        )
        db.session.add(user_msg)
        db.session.flush()

        # 4. Decay emotion based on time since last interaction
        EmotionEngine.decay_toward_baseline(persona_id)

        # 5. Trigger user_message emotion
        emotion_state = EmotionEngine.update_emotion(persona_id, 'user_message')

        # 6. Retrieve relevant memories
        memories = MemoryEngine.retrieve_relevant(persona_id, content, n_results=5)
        memories_text = MemoryEngine.format_memories_for_prompt(memories)

        # 7. Get user preferences + wardrobe
        prefs_summary = PreferenceService.get_preferences_summary(user_id)
        prefs_text = cls._format_preferences(prefs_summary)

        garments = Garment.query.filter_by(user_id=user_id).all()
        garment_dicts = [g.to_dict() for g in garments]
        valid_garment_ids = {g.id for g in garments}
        wardrobe_text = cls._format_wardrobe(garment_dicts)

        # 8. Load tools and build NPC system prompt
        from app.services.pet.tool_registry import ToolRegistry
        from app.services.pet.tools import load_all_tools
        load_all_tools()

        openai_tools = ToolRegistry.get_openai_tools() if ToolRegistry.has_tools() else None
        tool_prompt_desc = ToolRegistry.get_prompt_description() if ToolRegistry.has_tools() else None

        system_prompt = NPCPromptBuilder.build_system_prompt(
            persona=persona,
            emotion_state=emotion_state,
            memories_text=memories_text,
            wardrobe_summary=wardrobe_text,
            user_preferences_summary=prefs_text,
            tool_descriptions=tool_prompt_desc,
        )

        # 9. Build conversation history
        try:
            context_messages = MemoryService.build_context_messages(conversation)
        except Exception as e:
            logger.warning(f"Failed to build context messages: {e}")
            context_messages = []

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(context_messages)
        messages.append({"role": "user", "content": content})

        # 10. Route to persona's LLM (with tools, fallback to no-tools on error)
        try:
            raw_response = NPCLLMRouter.chat_completion(persona, messages, tools=openai_tools)
        except Exception as e:
            if openai_tools:
                logger.warning(f"Tool-calling LLM failed, retrying without tools: {e}")
                try:
                    raw_response = NPCLLMRouter.chat_completion(persona, messages, tools=None)
                except Exception as e2:
                    logger.error(f"LLM call failed for persona {persona_id}: {e2}")
                    raw_response = None
            else:
                logger.error(f"LLM call failed for persona {persona_id}: {e}")
                raw_response = None

        if raw_response is None:
            fallback_msg = Message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content="呜...我脑子好像卡住了，等一下再问我好不好？",
                message_type=MessageType.TEXT,
            )
            db.session.add(fallback_msg)
            conversation.last_message_at = datetime.utcnow()
            db.session.commit()
            return {
                'user_message': user_msg.to_dict(),
                'assistant_message': fallback_msg.to_dict(),
                'recommendation': None,
            }

        # 11. Parse response
        npc_response = NPCResponseParser.parse(raw_response, valid_garment_ids)

        # 11b. Handle prompt-based tool request fallback
        if npc_response.tool_request and not openai_tools:
            npc_response = cls._handle_fallback_tool_request(
                persona, messages, npc_response, valid_garment_ids
            )

        # 12. Apply emotion delta from response
        if npc_response.emotion_delta:
            EmotionEngine.apply_response_emotion(persona_id, npc_response.emotion_delta)

        # 13. Store extracted memories
        MemoryEngine.extract_and_store_memories(
            persona_id, npc_response.extracted_memories, conversation_id
        )

        # 14. Process extracted preferences
        for pref in npc_response.extracted_preferences:
            try:
                PreferenceService.update_preference(
                    user_id=user_id,
                    category=pref['category'],
                    value=pref['value'],
                    is_positive=pref.get('is_positive', True),
                    source='conversation',
                    source_message_id=user_msg.id,
                )
            except Exception as e:
                logger.warning(f"Failed to save preference: {e}")

        # 15. Determine message type and create recommendation if needed
        msg_type = MessageType.TEXT
        recommendation = None
        extra_data = {}

        if npc_response.items:
            msg_type = MessageType.RECOMMENDATION
            recommendation = Recommendation(
                user_id=user_id,
                conversation_id=conversation_id,
                garment_ids=[item['garment_id'] for item in npc_response.items],
                reason=npc_response.message,
                request_context={'source': 'pet_npc', 'persona_id': persona_id},
                is_fallback=False,
            )
            db.session.add(recommendation)
            db.session.flush()
            extra_data['items'] = npc_response.items

        if npc_response.action:
            extra_data['action'] = npc_response.action
        if npc_response.mood_expression:
            extra_data['mood_expression'] = npc_response.mood_expression
        if npc_response.follow_up:
            extra_data['follow_up'] = npc_response.follow_up

        # 16. Save assistant message
        assistant_msg = Message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=npc_response.message,
            message_type=msg_type,
            extra_data=extra_data if extra_data else None,
        )
        db.session.add(assistant_msg)

        if recommendation:
            recommendation.message_id = assistant_msg.id

        conversation.last_message_at = datetime.utcnow()

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to commit pet response: {e}")
            db.session.rollback()
            raise

        # 17. Maybe summarize conversation
        try:
            MemoryService.maybe_summarize(conversation)
        except Exception as e:
            logger.warning(f"Conversation summarization failed: {e}")

        result = {
            'user_message': user_msg.to_dict(),
            'assistant_message': assistant_msg.to_dict(),
            'recommendation': recommendation.to_dict(include_garments=True) if recommendation else None,
        }

        return result

    @classmethod
    def process_interaction(cls, user_id, persona_id, action):
        """
        Handle non-chat interactions (pet, feed, play).

        Returns:
            dict with reaction message and updated emotion
        """
        from app.services.pet.emotion_engine import EmotionEngine

        persona = PetPersona.query.get(persona_id)
        if not persona or str(persona.user_id) != str(user_id):
            raise ValueError("Persona not found")

        # Update emotion
        EmotionEngine.update_emotion(persona_id, 'pet_interaction', intensity=1.0)
        state = EmotionEngine.get_current_state(persona_id)

        # Generate reaction based on action and personality
        reaction = cls._generate_interaction_reaction(persona, action, state)

        return {
            'reaction': reaction,
            'emotional_state': state.to_dict() if state else None,
        }

    @classmethod
    def generate_greeting(cls, user_id, persona_id):
        """Generate a time-aware greeting from the pet."""
        from app.services.pet.emotion_engine import EmotionEngine

        persona = PetPersona.query.get(persona_id)
        if not persona or str(persona.user_id) != str(user_id):
            return None

        state = EmotionEngine.get_current_state(persona_id)
        if not state:
            return None

        # Check time since last interaction
        hours_absent = 0
        if state.last_interaction_at:
            hours_absent = (datetime.utcnow() - state.last_interaction_at).total_seconds() / 3600

        hour = datetime.utcnow().hour
        greeting = cls._build_greeting(persona, state, hour, hours_absent)

        return {
            'message': greeting,
            'mood': state.current_mood,
            'action': 'sparkle' if hours_absent < 2 else 'yawn' if hours_absent > 8 else 'nod',
        }

    @classmethod
    def get_or_create_conversation(cls, user_id, persona_id):
        """Find active conversation for this persona, or create new one."""
        persona = PetPersona.query.get(persona_id)

        # Look for existing active conversation
        conversation = Conversation.query.filter_by(
            user_id=user_id,
            status=ConversationStatus.ACTIVE,
        ).order_by(Conversation.last_message_at.desc()).first()

        # Check if it's a recent pet conversation (within 24 hours)
        if conversation and conversation.last_message_at:
            hours_ago = (datetime.utcnow() - conversation.last_message_at).total_seconds() / 3600
            if hours_ago < 24:
                return conversation

        # Create new conversation
        title = f"{persona.name}的对话" if persona else "宠物对话"
        conversation = Conversation(
            user_id=user_id,
            title=title,
            status=ConversationStatus.ACTIVE,
        )
        db.session.add(conversation)
        db.session.flush()

        return conversation

    # ── Private helpers ────────────────────────────────────────────

    @classmethod
    def _handle_fallback_tool_request(cls, persona, messages, npc_response, valid_garment_ids):
        """
        Handle prompt-based tool calling for models without native function calling.

        Executes the tool requested via npc_response.tool_request, appends the result
        to the conversation, and calls the LLM again for a final response.
        """
        from app.services.pet.tool_executor import ToolExecutor
        from app.services.pet.npc_llm_router import NPCLLMRouter
        from app.services.pet.npc_response_parser import NPCResponseParser

        tool_req = npc_response.tool_request
        logger.info(f"Fallback tool request: {tool_req['name']}({tool_req.get('arguments', {})})")

        result = ToolExecutor.execute(tool_req['name'], tool_req.get('arguments', {}))

        messages.append({
            "role": "assistant",
            "content": json.dumps({
                "type": npc_response.type,
                "message": npc_response.message,
                "tool_request": tool_req,
            }, ensure_ascii=False),
        })
        messages.append({
            "role": "user",
            "content": f"[工具结果] {tool_req['name']} 返回:\n{json.dumps(result, ensure_ascii=False)}\n\n请根据以上工具结果回复主人。",
        })

        try:
            raw_response = NPCLLMRouter.chat_completion(persona, messages, tools=None)
            return NPCResponseParser.parse(raw_response, valid_garment_ids)
        except Exception as e:
            logger.error(f"Fallback tool follow-up LLM call failed: {e}")
            return npc_response

    @classmethod
    def _format_preferences(cls, prefs_summary):
        """Format preferences summary dict into text."""
        if not prefs_summary:
            return ""
        lines = []
        likes = prefs_summary.get('likes', {})
        dislikes = prefs_summary.get('dislikes', {})
        if likes:
            for cat, values in likes.items():
                if values:
                    lines.append(f"喜欢的{cat}：{'、'.join(values)}")
        if dislikes:
            for cat, values in dislikes.items():
                if values:
                    lines.append(f"不喜欢的{cat}：{'、'.join(values)}")
        return "\n".join(lines) if lines else ""

    @classmethod
    def _format_wardrobe(cls, garment_dicts):
        """Format wardrobe into a concise summary text."""
        if not garment_dicts:
            return "主人的衣橱目前是空的。"

        categories = {}
        for g in garment_dicts:
            cat = g.get('category', '其他')
            if cat not in categories:
                categories[cat] = []
            name = g.get('name', '未命名')
            color = g.get('color', '')
            desc = f"{name}({color})" if color else name
            categories[cat].append(desc)

        lines = [f"主人衣橱共有{len(garment_dicts)}件衣服："]
        for cat, items in categories.items():
            lines.append(f"  {cat}({len(items)}件)：{'、'.join(items[:5])}")
            if len(items) > 5:
                lines[-1] += f"等共{len(items)}件"

        return "\n".join(lines)

    @classmethod
    def _generate_interaction_reaction(cls, persona, action, state):
        """Generate a simple rule-based reaction for non-chat interactions."""
        style = persona.speaking_style
        mood = state.current_mood if state else 'neutral'

        reactions = {
            'pet': {
                'cute': '嘿嘿，摸摸真舒服~喵~',
                'cool': '...哼，也不是不可以。',
                'playful': '哇啊好舒服！再摸摸再摸摸！',
                'witty': '你知道我的弱点是哪里吗？是这里！啊不对...',
                'formal': '感谢主人的关爱，我很享受。',
            },
            'feed': {
                'cute': '好好吃！主人最好了~',
                'cool': '嗯...味道还行。',
                'playful': '哇塞好吃的！还要还要！',
                'witty': '这是贿赂吗？...我接受。',
                'formal': '感谢款待，非常美味。',
            },
            'play': {
                'cute': '好开心！和主人玩是最快乐的事了！',
                'cool': '...行吧，陪你玩一会儿。',
                'playful': '冲鸭！来玩来玩来玩！',
                'witty': '运动有益健康，虽然我只是在旁边看。',
                'formal': '愉快的休闲时光，让我精神焕发。',
            },
        }

        action_reactions = reactions.get(action, reactions.get('pet'))
        reaction = action_reactions.get(style, '...')

        if mood == 'sleepy' and action != 'feed':
            reaction = '呜...人家好困...但既然主人想玩...' + reaction

        return reaction

    @classmethod
    def _build_greeting(cls, persona, state, hour, hours_absent):
        """Build a time-aware greeting message."""
        name = persona.name

        if hour < 6:
            time_greeting = "这么晚了还没睡呀？"
        elif hour < 11:
            time_greeting = "早上好！"
        elif hour < 14:
            time_greeting = "中午好！"
        elif hour < 18:
            time_greeting = "下午好！"
        else:
            time_greeting = "晚上好！"

        if hours_absent > 24:
            absence_note = f"主人好久没来了！{name}好想你！"
        elif hours_absent > 8:
            absence_note = f"主人终于来了，{name}等了好久呢~"
        elif hours_absent > 2:
            absence_note = "主人又来看我啦！"
        else:
            absence_note = ""

        mood_note = ""
        if state.current_mood == 'happy':
            mood_note = "今天心情超好！"
        elif state.current_mood == 'sleepy':
            mood_note = "（打了个哈欠）"
        elif state.current_mood == 'sad':
            mood_note = "...有点闷闷的。"

        parts = [f"主人{time_greeting}"]
        if absence_note:
            parts.append(absence_note)
        if mood_note:
            parts.append(mood_note)
        parts.append("今天想穿什么呀？")

        return " ".join(parts)
