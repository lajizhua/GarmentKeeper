import logging
import os
from typing import Dict, List, Optional

from app.models import db
from app.models.conversation import Conversation, Message, MessageRole
from app.models.conversation_summary import ConversationSummary
from app.services.llm_service import LLMService, LLMServiceError

logger = logging.getLogger(__name__)

SUMMARY_PROMPT = """请将以下对话历史总结为简洁的摘要，保留关键信息（用户需求、偏好、推荐过的服饰、重要决定）。
用中文回答，不超过200字。

对话历史：
{history}

摘要："""

DEFAULT_WINDOW_SIZE = 6
SUMMARY_TRIGGER_THRESHOLD = 8


class MemoryService:

    @classmethod
    def get_window_size(cls) -> int:
        try:
            return int(os.getenv('MEMORY_WINDOW_SIZE', str(DEFAULT_WINDOW_SIZE)))
        except (TypeError, ValueError):
            return DEFAULT_WINDOW_SIZE

    @classmethod
    def build_context_messages(cls, conversation: Conversation) -> List[Dict[str, str]]:
        """
        Build optimized context: latest summary + recent messages within window.
        Returns list of {"role": ..., "content": ...} dicts for LLM.
        """
        window_size = cls.get_window_size()
        messages = []

        latest_summary = ConversationSummary.query.filter_by(
            conversation_id=conversation.id
        ).order_by(ConversationSummary.created_at.desc()).first()

        if latest_summary:
            messages.append({
                "role": "system",
                "content": f"[对话历史摘要]\n{latest_summary.summary_text}"
            })

        recent_messages = conversation.get_recent_messages(limit=window_size * 2)

        if latest_summary:
            recent_messages = [
                m for m in recent_messages
                if m.id > latest_summary.summarized_up_to_message_id
            ]

        for msg in recent_messages:
            messages.append({
                "role": msg.role.value,
                "content": msg.content
            })

        return messages

    @classmethod
    def maybe_summarize(cls, conversation: Conversation) -> Optional[ConversationSummary]:
        """
        Check if summarization is needed and trigger it.
        Summarizes messages older than the window that haven't been summarized yet.
        """
        window_size = cls.get_window_size()
        total_messages = conversation.messages.count()

        if total_messages < SUMMARY_TRIGGER_THRESHOLD:
            return None

        latest_summary = ConversationSummary.query.filter_by(
            conversation_id=conversation.id
        ).order_by(ConversationSummary.created_at.desc()).first()

        last_summarized_id = latest_summary.summarized_up_to_message_id if latest_summary else 0

        all_messages = conversation.messages.order_by(Message.created_at.asc()).all()
        unsummarized = [m for m in all_messages if m.id > last_summarized_id]

        if len(unsummarized) <= window_size:
            return None

        messages_to_summarize = unsummarized[:-window_size]

        if len(messages_to_summarize) < 4:
            return None

        return cls._create_summary(conversation.id, messages_to_summarize, latest_summary)

    @classmethod
    def _create_summary(
        cls,
        conversation_id: int,
        messages: List[Message],
        existing_summary: Optional[ConversationSummary]
    ) -> Optional[ConversationSummary]:
        history_lines = []
        if existing_summary:
            history_lines.append(f"[之前的摘要]: {existing_summary.summary_text}\n")

        for msg in messages:
            role_label = "用户" if msg.role == MessageRole.USER else "助手"
            history_lines.append(f"{role_label}: {msg.content}")

        history_text = "\n".join(history_lines)
        prompt = SUMMARY_PROMPT.format(history=history_text)

        try:
            summary_text = LLMService.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                timeout=30,
                max_retries=1
            )
        except LLMServiceError as e:
            logger.warning(f"Failed to generate conversation summary: {e}")
            return None

        last_message = messages[-1]
        total_count = (existing_summary.message_count if existing_summary else 0) + len(messages)

        summary = ConversationSummary(
            conversation_id=conversation_id,
            summary_text=summary_text.strip(),
            summarized_up_to_message_id=last_message.id,
            message_count=total_count,
            token_count=len(summary_text)
        )
        db.session.add(summary)
        db.session.flush()

        logger.info(
            f"Created summary for conversation {conversation_id}: "
            f"summarized {len(messages)} messages, total {total_count}"
        )
        return summary
