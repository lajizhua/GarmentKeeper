"""
NPC Response Parser — Parses structured JSON responses from the LLM into NPCResponse.
"""
import json
import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

VALID_MOODS = {'happy', 'sad', 'excited', 'neutral', 'angry', 'sleepy', 'alert'}
VALID_ACTIONS = {'wag_tail', 'yawn', 'sparkle', 'nod', 'shake_head'}
VALID_TYPES = {'chat', 'recommendation', 'reaction', 'greeting'}


@dataclass
class NPCResponse:
    """Structured response from the pet NPC LLM."""
    type: str = 'chat'
    message: str = ''
    emotion_delta: Dict[str, float] = field(
        default_factory=lambda: {'pleasure': 0, 'arousal': 0, 'dominance': 0}
    )
    mood_expression: str = 'neutral'
    items: List[Dict] = field(default_factory=list)
    follow_up: Optional[str] = None
    extracted_preferences: List[Dict] = field(default_factory=list)
    extracted_memories: List[Dict] = field(default_factory=list)
    action: Optional[str] = None
    tool_request: Optional[Dict] = None


class NPCResponseParser:
    """Parses LLM output text into structured NPCResponse."""

    @classmethod
    def parse(cls, llm_output, valid_garment_ids=None):
        """
        Parse LLM output into NPCResponse.
        Falls back gracefully if JSON is malformed.
        """
        if not llm_output:
            return NPCResponse(message="...")

        # Try to extract JSON from the output
        data = cls._extract_json(llm_output)
        if data is None:
            # Couldn't parse JSON — return raw text as chat message
            return NPCResponse(type='chat', message=llm_output.strip())

        # Parse each field with validation
        resp = NPCResponse()

        resp.type = data.get('type', 'chat')
        if resp.type not in VALID_TYPES:
            resp.type = 'chat'

        resp.message = str(data.get('message', '')).strip()
        if not resp.message:
            resp.message = llm_output.strip()

        # Emotion delta — clamp values
        raw_delta = data.get('emotion_delta', {})
        if isinstance(raw_delta, dict):
            resp.emotion_delta = {
                'pleasure': cls._clamp(raw_delta.get('pleasure', 0), -0.3, 0.3),
                'arousal': cls._clamp(raw_delta.get('arousal', 0), -0.3, 0.3),
                'dominance': cls._clamp(raw_delta.get('dominance', 0), -0.3, 0.3),
            }

        # Mood expression
        mood = data.get('mood_expression', 'neutral')
        resp.mood_expression = mood if mood in VALID_MOODS else 'neutral'

        # Items — validate garment IDs
        raw_items = data.get('items', [])
        if isinstance(raw_items, list):
            for item in raw_items:
                if not isinstance(item, dict):
                    continue
                gid = item.get('garment_id')
                if gid is None:
                    continue
                try:
                    gid = int(gid)
                except (ValueError, TypeError):
                    continue
                if valid_garment_ids is not None and gid not in valid_garment_ids:
                    continue
                resp.items.append({
                    'garment_id': gid,
                    'reason': str(item.get('reason', '')),
                })

        # Follow up
        follow = data.get('follow_up')
        resp.follow_up = str(follow).strip() if follow else None

        # Preferences
        raw_prefs = data.get('extracted_preferences', [])
        if isinstance(raw_prefs, list):
            for pref in raw_prefs:
                if isinstance(pref, dict) and pref.get('category') and pref.get('value'):
                    resp.extracted_preferences.append({
                        'category': str(pref['category']),
                        'value': str(pref['value']),
                        'is_positive': bool(pref.get('is_positive', True)),
                    })

        # Memories
        raw_mems = data.get('extracted_memories', [])
        if isinstance(raw_mems, list):
            for mem in raw_mems:
                if isinstance(mem, dict) and mem.get('content'):
                    resp.extracted_memories.append({
                        'type': str(mem.get('type', 'episodic')),
                        'content': str(mem['content']),
                        'importance': cls._clamp(
                            float(mem.get('importance', 0.5)), 0.0, 1.0
                        ),
                    })

        # Action
        action = data.get('action')
        if action and action in VALID_ACTIONS:
            resp.action = action

        # Tool request (prompt-based fallback for models without native function calling)
        raw_tool_req = data.get('tool_request')
        if isinstance(raw_tool_req, dict) and raw_tool_req.get('name'):
            resp.tool_request = {
                'name': str(raw_tool_req['name']),
                'arguments': raw_tool_req.get('arguments', {}),
            }

        return resp

    @classmethod
    def _extract_json(cls, text):
        """Extract JSON object from text that may contain markdown fences."""
        # Try direct parse first
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            pass

        # Try to find JSON in markdown code blocks
        patterns = [
            r'```json\s*(.*?)\s*```',
            r'```\s*(.*?)\s*```',
            r'(\{.*\})',
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except (json.JSONDecodeError, TypeError):
                    continue

        return None

    @staticmethod
    def _clamp(value, lo, hi):
        try:
            return max(lo, min(hi, float(value)))
        except (ValueError, TypeError):
            return 0.0
