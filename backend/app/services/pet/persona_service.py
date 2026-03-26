"""
Persona Service — CRUD operations for pet persona management.
"""
import logging
from datetime import datetime
from app.models import db
from app.models.pet import PetPersona, PetEmotionalState

logger = logging.getLogger(__name__)


class PersonaService:
    """Manages pet persona lifecycle: create, update, delete, activate, templates."""

    # ── Preset Templates ──────────────────────────────────────────────
    PRESET_TEMPLATES = {
        'cotton_candy': {
            'name': '棉花糖',
            'species': 'cat',
            'avatar_type': 'cat',
            'trait_openness': 0.6,
            'trait_conscientiousness': 0.4,
            'trait_extraversion': 0.7,
            'trait_agreeableness': 0.9,
            'trait_neuroticism': 0.4,
            'speaking_style': 'cute',
            'language_tone': 'casual',
            'catchphrases': ['喵~', '嘿嘿', '主人最棒了！'],
            'backstory': '一只住在衣橱里的小白猫，最喜欢毛衣的触感，经常偷偷钻进衣橱午睡。温柔可爱，总是用软萌的方式给主人穿搭建议。',
            'fashion_expertise': ['日系', '简约', '可爱'],
            'likes': ['柔软面料', '暖色系', '可爱配饰'],
            'dislikes': ['过于正式'],
            'description': '温柔可爱的小白猫，说话软萌，总是鼓励主人',
        },
        'cool_owl': {
            'name': '潮酷鸦',
            'species': 'owl',
            'avatar_type': 'owl',
            'trait_openness': 0.8,
            'trait_conscientiousness': 0.7,
            'trait_extraversion': 0.3,
            'trait_agreeableness': 0.3,
            'trait_neuroticism': 0.2,
            'speaking_style': 'cool',
            'language_tone': 'casual',
            'catchphrases': ['...行吧', '这搭配，呵', '算你有点眼光'],
            'backstory': '一只见多识广的猫头鹰，曾经"旅居"过各大时尚品牌的橱窗。说话毒舌但其实内心很关心主人，只是不善表达。',
            'fashion_expertise': ['高街', '设计师品牌', '极简'],
            'likes': ['黑白灰', '剪裁利落', '质感面料'],
            'dislikes': ['过于花哨', '仿品'],
            'description': '高冷毒舌的猫头鹰，嘴上不饶人但内心关心主人',
        },
        'fire_fox': {
            'name': '小火狐',
            'species': 'fox',
            'avatar_type': 'fox',
            'trait_openness': 0.9,
            'trait_conscientiousness': 0.3,
            'trait_extraversion': 0.9,
            'trait_agreeableness': 0.7,
            'trait_neuroticism': 0.6,
            'speaking_style': 'playful',
            'language_tone': 'casual',
            'catchphrases': ['哇塞！', '冲鸭！', '这也太好看了吧！'],
            'backstory': '一只充满活力的小狐狸，对时尚有着超乎寻常的热情。什么新潮流都想试试，最喜欢帮主人尝试大胆的穿搭。',
            'fashion_expertise': ['街头', '潮流', '混搭'],
            'likes': ['大胆撞色', '个性单品', '限量联名'],
            'dislikes': ['一成不变'],
            'description': '元气满满的小狐狸，热情洋溢，最爱大胆穿搭',
        },
    }

    # Fields allowed for persona creation/update
    ALLOWED_FIELDS = {
        'name', 'species', 'avatar_type',
        'trait_openness', 'trait_conscientiousness', 'trait_extraversion',
        'trait_agreeableness', 'trait_neuroticism',
        'speaking_style', 'catchphrases', 'language_tone',
        'fashion_expertise', 'backstory', 'likes', 'dislikes',
    }

    @classmethod
    def create_persona(cls, user_id, data):
        """Create a new pet persona with auto-created emotional state."""
        persona = PetPersona(user_id=user_id)

        for key in cls.ALLOWED_FIELDS:
            if key in data:
                setattr(persona, key, data[key])

        # If first persona for this user, make it active
        existing_count = PetPersona.query.filter_by(user_id=user_id).count()
        persona.is_active = (existing_count == 0)

        db.session.add(persona)
        db.session.flush()

        # Auto-create emotional state
        emotion = PetEmotionalState(persona_id=persona.id)
        db.session.add(emotion)

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to create persona: {e}")
            db.session.rollback()
            raise

        logger.info(f"Created persona '{persona.name}' (id={persona.id}) for user {user_id}")
        return persona

    @classmethod
    def get_active_persona(cls, user_id):
        """Get the currently active persona for a user."""
        return PetPersona.get_active_persona(user_id)

    @classmethod
    def list_personas(cls, user_id):
        """List all personas for a user."""
        return PetPersona.query.filter_by(user_id=user_id).order_by(
            PetPersona.updated_at.desc()
        ).all()

    @classmethod
    def update_persona(cls, persona_id, user_id, data):
        """Update persona fields (excludes LLM config — use update_model_config)."""
        persona = PetPersona.query.filter_by(id=persona_id, user_id=user_id).first()
        if not persona:
            return None

        for key in cls.ALLOWED_FIELDS:
            if key in data:
                setattr(persona, key, data[key])

        persona.updated_at = datetime.utcnow()

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to update persona {persona_id}: {e}")
            db.session.rollback()
            raise

        return persona

    @classmethod
    def delete_persona(cls, persona_id, user_id):
        """Delete a persona and its cascade data."""
        persona = PetPersona.query.filter_by(id=persona_id, user_id=user_id).first()
        if not persona:
            return False

        was_active = persona.is_active
        db.session.delete(persona)

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to delete persona {persona_id}: {e}")
            db.session.rollback()
            return False

        # If deleted the active one, activate the next available
        if was_active:
            next_persona = PetPersona.query.filter_by(user_id=user_id).first()
            if next_persona:
                next_persona.is_active = True
                db.session.commit()

        return True

    @classmethod
    def activate_persona(cls, persona_id, user_id):
        """Set a persona as the active one (deactivates others)."""
        persona = PetPersona.query.filter_by(id=persona_id, user_id=user_id).first()
        if not persona:
            return None

        persona.set_active(user_id)

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to activate persona {persona_id}: {e}")
            db.session.rollback()
            raise

        return persona

    @classmethod
    def update_model_config(cls, persona_id, user_id, config_data):
        """Update LLM model configuration for a persona."""
        persona = PetPersona.query.filter_by(id=persona_id, user_id=user_id).first()
        if not persona:
            return None

        if 'llm_provider' in config_data:
            persona.llm_provider = config_data['llm_provider']
        if 'llm_model' in config_data:
            persona.llm_model = config_data['llm_model']
        if 'llm_api_base' in config_data:
            persona.llm_api_base = config_data['llm_api_base']
        if 'llm_api_key' in config_data:
            persona.llm_api_key_encrypted = PetPersona._encrypt_api_key(
                config_data['llm_api_key']
            )
        if 'llm_temperature' in config_data:
            persona.llm_temperature = max(0.0, min(2.0, float(config_data['llm_temperature'])))
        if 'llm_max_tokens' in config_data:
            persona.llm_max_tokens = max(64, min(8192, int(config_data['llm_max_tokens'])))

        persona.updated_at = datetime.utcnow()

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to update model config for persona {persona_id}: {e}")
            db.session.rollback()
            raise

        # Invalidate cached client so next call picks up new config
        config = persona.get_llm_config()
        NPCLLMRouter = None  # Lazy import to avoid circular
        try:
            from app.services.pet.npc_llm_router import NPCLLMRouter
            cache_key = config['api_base']
            NPCLLMRouter._clients.pop(cache_key, None)
        except ImportError:
            pass

        return persona

    @classmethod
    def test_model_connection(cls, persona_id, user_id):
        """Test LLM connectivity for a persona's model config."""
        persona = PetPersona.query.filter_by(id=persona_id, user_id=user_id).first()
        if not persona:
            return {"success": False, "error": "Persona not found", "latency_ms": 0}

        from app.services.pet.npc_llm_router import NPCLLMRouter
        return NPCLLMRouter.test_connection(persona)

    @classmethod
    def get_preset_templates(cls):
        """Return list of preset template summaries."""
        templates = []
        for key, tmpl in cls.PRESET_TEMPLATES.items():
            templates.append({
                'key': key,
                'name': tmpl['name'],
                'species': tmpl['species'],
                'avatar_type': tmpl['avatar_type'],
                'speaking_style': tmpl['speaking_style'],
                'description': tmpl.get('description', ''),
                'backstory': tmpl.get('backstory', ''),
            })
        return templates

    @classmethod
    def create_from_template(cls, user_id, template_key, overrides=None):
        """Create a persona from a preset template with optional overrides."""
        template = cls.PRESET_TEMPLATES.get(template_key)
        if not template:
            raise ValueError(f"Unknown template: {template_key}")

        data = {k: v for k, v in template.items() if k in cls.ALLOWED_FIELDS}

        if overrides:
            for key in cls.ALLOWED_FIELDS:
                if key in overrides:
                    data[key] = overrides[key]

        return cls.create_persona(user_id, data)
