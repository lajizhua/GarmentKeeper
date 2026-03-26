"""
Emotion Engine — PAD (Pleasure-Arousal-Dominance) based emotion system for pet NPCs.
"""
import logging
from datetime import datetime
from app.models import db
from app.models.pet import PetEmotionalState

logger = logging.getLogger(__name__)

# Emotion trigger definitions — delta values for each PAD dimension
EMOTION_TRIGGERS = {
    'user_message':      {'pleasure': 0.05,  'arousal': 0.05,  'dominance': 0.0},
    'user_praised':      {'pleasure': 0.2,   'arousal': 0.1,   'dominance': 0.0},
    'user_ignored':      {'pleasure': -0.1,  'arousal': -0.1,  'dominance': -0.05},
    'outfit_liked':      {'pleasure': 0.15,  'arousal': 0.1,   'dominance': 0.05},
    'outfit_disliked':   {'pleasure': -0.1,  'arousal': 0.05,  'dominance': -0.1},
    'long_absence':      {'pleasure': -0.15, 'arousal': -0.15, 'dominance': 0.0},
    'new_garment_added': {'pleasure': 0.1,   'arousal': 0.2,   'dominance': 0.0},
    'pet_interaction':   {'pleasure': 0.2,   'arousal': 0.15,  'dominance': 0.0},
    'greeting':          {'pleasure': 0.1,   'arousal': 0.1,   'dominance': 0.0},
}


def _clamp(value, lo=-1.0, hi=1.0):
    return max(lo, min(hi, value))


class EmotionEngine:
    """Manages pet emotional state using the PAD (Pleasure-Arousal-Dominance) model."""

    @classmethod
    def get_current_state(cls, persona_id):
        """Get current emotional state, applying time-based decay."""
        state = PetEmotionalState.query.filter_by(persona_id=persona_id).first()
        if not state:
            logger.warning(f"No emotional state for persona {persona_id}")
            return None

        # Auto-decay if stale
        if state.last_interaction_at:
            hours = (datetime.utcnow() - state.last_interaction_at).total_seconds() / 3600
            if hours > 0.5:
                cls._apply_decay(state, hours)
                db.session.commit()

        return state

    @classmethod
    def update_emotion(cls, persona_id, trigger_name, intensity=1.0):
        """Update emotion based on a named trigger event."""
        state = PetEmotionalState.query.filter_by(persona_id=persona_id).first()
        if not state:
            logger.warning(f"No emotional state for persona {persona_id}")
            return None

        trigger = EMOTION_TRIGGERS.get(trigger_name)
        if not trigger:
            logger.warning(f"Unknown emotion trigger: {trigger_name}")
            return state

        state.pleasure = _clamp(state.pleasure + trigger['pleasure'] * intensity)
        state.arousal = _clamp(state.arousal + trigger['arousal'] * intensity)
        state.dominance = _clamp(state.dominance + trigger['dominance'] * intensity)

        # Energy decreases slightly per interaction
        state.energy_level = _clamp(state.energy_level - 0.02, lo=0.0, hi=1.0)

        # Intimacy grows slowly
        state.intimacy_level = _clamp(state.intimacy_level + 0.005, lo=0.0, hi=1.0)

        state.total_interactions += 1
        state.last_interaction_at = datetime.utcnow()
        state.mood_updated_at = datetime.utcnow()
        state.derive_mood()

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to commit emotion update: {e}")
            db.session.rollback()

        return state

    @classmethod
    def apply_response_emotion(cls, persona_id, emotion_delta):
        """Apply arbitrary emotion changes from LLM response."""
        if not emotion_delta:
            return None

        state = PetEmotionalState.query.filter_by(persona_id=persona_id).first()
        if not state:
            return None

        state.pleasure = _clamp(state.pleasure + emotion_delta.get('pleasure', 0))
        state.arousal = _clamp(state.arousal + emotion_delta.get('arousal', 0))
        state.dominance = _clamp(state.dominance + emotion_delta.get('dominance', 0))
        state.mood_updated_at = datetime.utcnow()
        state.derive_mood()

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to apply response emotion: {e}")
            db.session.rollback()

        return state

    @classmethod
    def decay_toward_baseline(cls, persona_id, hours_elapsed=None):
        """Decay emotions toward neutral (0,0,0) over time."""
        state = PetEmotionalState.query.filter_by(persona_id=persona_id).first()
        if not state:
            return None

        if hours_elapsed is None and state.last_interaction_at:
            hours_elapsed = (datetime.utcnow() - state.last_interaction_at).total_seconds() / 3600
        if not hours_elapsed or hours_elapsed <= 0:
            return state

        cls._apply_decay(state, hours_elapsed)

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to commit decay: {e}")
            db.session.rollback()

        return state

    @classmethod
    def _apply_decay(cls, state, hours_elapsed):
        """Internal: apply exponential decay toward baseline."""
        decay_factor = 0.9 ** hours_elapsed  # 10% decay per hour
        state.pleasure *= decay_factor
        state.arousal *= decay_factor
        state.dominance *= decay_factor

        # Energy recovers toward 1.0
        recovery_rate = 0.05 * hours_elapsed
        state.energy_level = _clamp(state.energy_level + recovery_rate, lo=0.0, hi=1.0)

        state.mood_updated_at = datetime.utcnow()
        state.derive_mood()
