"""
Pet NPC related models: persona, emotional state, and long-term memory.
"""
import base64
import os
from datetime import datetime
from enum import Enum as PyEnum

from app.models import db


class PetPersona(db.Model):
    __tablename__ = 'pet_personas'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    name = db.Column(db.String(50), nullable=False)
    species = db.Column(db.String(30), nullable=False, default='cat')
    avatar_type = db.Column(db.String(30), nullable=False, default='cat')

    # Big Five personality traits (0.0 ~ 1.0)
    trait_openness = db.Column(db.Float, nullable=False, default=0.7)
    trait_conscientiousness = db.Column(db.Float, nullable=False, default=0.5)
    trait_extraversion = db.Column(db.Float, nullable=False, default=0.6)
    trait_agreeableness = db.Column(db.Float, nullable=False, default=0.7)
    trait_neuroticism = db.Column(db.Float, nullable=False, default=0.3)

    # Language style
    speaking_style = db.Column(db.String(20), nullable=False, default='cute')
    catchphrases = db.Column(db.JSON, nullable=True, default=list)
    language_tone = db.Column(db.String(20), nullable=False, default='casual')

    # Fashion expertise
    fashion_expertise = db.Column(db.JSON, nullable=True, default=list)

    # Backstory and behavior
    backstory = db.Column(db.Text, nullable=True)
    likes = db.Column(db.JSON, nullable=True, default=list)
    dislikes = db.Column(db.JSON, nullable=True, default=list)

    # Per-persona LLM config
    llm_provider = db.Column(db.String(30), nullable=True)
    llm_model = db.Column(db.String(50), nullable=True)
    llm_api_base = db.Column(db.String(200), nullable=True)
    llm_api_key_encrypted = db.Column(db.String(500), nullable=True)
    llm_temperature = db.Column(db.Float, nullable=True, default=0.8)
    llm_max_tokens = db.Column(db.Integer, nullable=True, default=1024)

    # Status
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    # Timestamps
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = db.relationship('User', backref=db.backref('pet_personas', lazy='dynamic'))
    emotional_state = db.relationship(
        'PetEmotionalState',
        uselist=False,
        back_populates='persona',
        cascade='all, delete-orphan'
    )
    memories = db.relationship(
        'PetMemory',
        back_populates='persona',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

    __table_args__ = (
        db.Index('idx_persona_user_active', 'user_id', 'is_active'),
    )

    @staticmethod
    def _encrypt_api_key(api_key):
        if not api_key:
            return None
        # TODO: Replace with production-grade encryption (e.g., Fernet + key rotation).
        return base64.urlsafe_b64encode(api_key.encode('utf-8')).decode('utf-8')

    @staticmethod
    def _decrypt_api_key(encrypted):
        if not encrypted:
            return None
        try:
            return base64.urlsafe_b64decode(encrypted.encode('utf-8')).decode('utf-8')
        except Exception:
            return None

    def to_dict(self, include_emotion=False, include_model_config=False):
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'species': self.species,
            'avatar_type': self.avatar_type,
            'trait_openness': self.trait_openness,
            'trait_conscientiousness': self.trait_conscientiousness,
            'trait_extraversion': self.trait_extraversion,
            'trait_agreeableness': self.trait_agreeableness,
            'trait_neuroticism': self.trait_neuroticism,
            'speaking_style': self.speaking_style,
            'catchphrases': self.catchphrases or [],
            'language_tone': self.language_tone,
            'fashion_expertise': self.fashion_expertise or [],
            'backstory': self.backstory,
            'likes': self.likes or [],
            'dislikes': self.dislikes or [],
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

        if include_model_config:
            data.update({
                'llm_provider': self.llm_provider,
                'llm_model': self.llm_model,
                'llm_api_base': self.llm_api_base,
                'llm_temperature': self.llm_temperature,
                'llm_max_tokens': self.llm_max_tokens,
                'has_custom_api_key': bool(self.llm_api_key_encrypted),
            })

        if include_emotion and self.emotional_state:
            data['emotional_state'] = self.emotional_state.to_dict()

        return data

    def get_llm_config(self):
        api_key = self._decrypt_api_key(self.llm_api_key_encrypted) if self.llm_api_key_encrypted else None
        return {
            'provider': self.llm_provider or os.getenv('LLM_PROVIDER', 'openai'),
            'model': self.llm_model or os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo'),
            'api_base': self.llm_api_base or os.getenv('OPENAI_API_BASE', 'https://api.openai.com/v1'),
            'api_key': api_key or os.getenv('OPENAI_API_KEY'),
            'temperature': self.llm_temperature if self.llm_temperature is not None else 0.8,
            'max_tokens': self.llm_max_tokens if self.llm_max_tokens is not None else 1024,
        }

    @classmethod
    def get_active_persona(cls, user_id):
        return cls.query.filter_by(user_id=user_id, is_active=True).first()

    def set_active(self, user_id):
        self.__class__.query.filter(
            self.__class__.user_id == user_id,
            self.__class__.id != self.id
        ).update({'is_active': False}, synchronize_session=False)
        self.is_active = True


class PetEmotionalState(db.Model):
    __tablename__ = 'pet_emotional_states'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    persona_id = db.Column(db.Integer, db.ForeignKey('pet_personas.id'), nullable=False, unique=True)

    # PAD model
    pleasure = db.Column(db.Float, nullable=False, default=0.3)
    arousal = db.Column(db.Float, nullable=False, default=0.3)
    dominance = db.Column(db.Float, nullable=False, default=0.0)

    current_mood = db.Column(db.String(20), nullable=False, default='neutral')
    energy_level = db.Column(db.Float, nullable=False, default=0.8)

    intimacy_level = db.Column(db.Float, nullable=False, default=0.1)
    total_interactions = db.Column(db.Integer, nullable=False, default=0)

    last_interaction_at = db.Column(db.DateTime, nullable=True)
    mood_updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    persona = db.relationship('PetPersona', back_populates='emotional_state')

    def to_dict(self):
        return {
            'id': self.id,
            'persona_id': self.persona_id,
            'pleasure': self.pleasure,
            'arousal': self.arousal,
            'dominance': self.dominance,
            'current_mood': self.current_mood,
            'energy_level': self.energy_level,
            'intimacy_level': self.intimacy_level,
            'total_interactions': self.total_interactions,
            'last_interaction_at': self.last_interaction_at.isoformat() if self.last_interaction_at else None,
            'mood_updated_at': self.mood_updated_at.isoformat() if self.mood_updated_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

    def derive_mood(self):
        mappings = [
            ((0.3, 1.0), (0.3, 1.0), (-1.0, 1.0), 'excited'),
            ((0.3, 1.0), (-1.0, 0.3), (-1.0, 1.0), 'happy'),
            ((-1.0, -0.3), (0.3, 1.0), (-1.0, 1.0), 'angry'),
            ((-1.0, -0.3), (-1.0, -0.3), (-1.0, 1.0), 'sad'),
            ((-0.3, 0.3), (-1.0, -0.3), (-1.0, 1.0), 'sleepy'),
            ((-0.3, 0.3), (0.3, 1.0), (-1.0, 1.0), 'alert'),
            ((-0.3, 0.3), (-0.3, 0.3), (-1.0, 1.0), 'neutral'),
        ]

        for p_range, a_range, d_range, mood in mappings:
            if (
                p_range[0] <= self.pleasure <= p_range[1]
                and a_range[0] <= self.arousal <= a_range[1]
                and d_range[0] <= self.dominance <= d_range[1]
            ):
                self.current_mood = mood
                return mood

        self.current_mood = 'neutral'
        return 'neutral'


class PetMemoryType(PyEnum):
    EPISODIC = 'episodic'
    SEMANTIC = 'semantic'
    EMOTIONAL = 'emotional'


class PetMemory(db.Model):
    __tablename__ = 'pet_memories'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    persona_id = db.Column(db.Integer, db.ForeignKey('pet_personas.id'), nullable=False, index=True)
    memory_type = db.Column(db.Enum(PetMemoryType), nullable=False)
    content = db.Column(db.Text, nullable=False)
    importance = db.Column(db.Float, nullable=False, default=0.5)
    emotion_tag = db.Column(db.String(20), nullable=True)
    source_conversation_id = db.Column(db.Integer, db.ForeignKey('conversations.id'), nullable=True)
    embedding_id = db.Column(db.String(100), nullable=True)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    persona = db.relationship('PetPersona', back_populates='memories')

    __table_args__ = (
        db.Index('idx_memory_persona_type', 'persona_id', 'memory_type'),
        db.Index('idx_memory_persona_importance', 'persona_id', 'importance'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'persona_id': self.persona_id,
            'memory_type': self.memory_type.value,
            'content': self.content,
            'importance': self.importance,
            'emotion_tag': self.emotion_tag,
            'source_conversation_id': self.source_conversation_id,
            'embedding_id': self.embedding_id,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def is_expired(self):
        return bool(self.expires_at and datetime.utcnow() > self.expires_at)
