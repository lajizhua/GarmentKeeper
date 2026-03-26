"""
Pet NPC API routes — persona management, chat, emotions, interactions.
"""
import logging
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

logger = logging.getLogger(__name__)

pet_bp = Blueprint("pet", __name__)


def success_response(data=None, message="success"):
    return jsonify({"code": 0, "message": message, "data": data or {}})


def error_response(message="error", code=1, status=400):
    return jsonify({"code": code, "message": message}), status


# ═══════════════════════════════════════════════════════════════════
#  Persona CRUD
# ═══════════════════════════════════════════════════════════════════

@pet_bp.route('/persona', methods=['POST'])
@jwt_required()
def create_persona():
    """Create a new pet persona."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    data = request.get_json() or {}

    if not data.get('name'):
        return error_response("宠物名字不能为空")

    try:
        persona = PersonaService.create_persona(user_id, data)
        return success_response(
            {"persona": persona.to_dict(include_emotion=True)},
            message="创建成功"
        )
    except Exception as e:
        logger.error(f"Create persona failed: {e}")
        return error_response(f"创建失败: {str(e)}", status=500)


@pet_bp.route('/persona', methods=['GET'])
@jwt_required()
def get_active_persona():
    """Get the active pet persona for current user."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    persona = PersonaService.get_active_persona(user_id)

    if not persona:
        return success_response({"persona": None}, message="暂无宠物")

    return success_response({
        "persona": persona.to_dict(include_emotion=True, include_model_config=True)
    })


@pet_bp.route('/persona/all', methods=['GET'])
@jwt_required()
def list_personas():
    """List all personas for current user."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    personas = PersonaService.list_personas(user_id)

    return success_response({
        "personas": [p.to_dict(include_emotion=True) for p in personas]
    })


@pet_bp.route('/persona/<int:persona_id>', methods=['PUT'])
@jwt_required()
def update_persona(persona_id):
    """Update persona configuration."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    data = request.get_json() or {}

    persona = PersonaService.update_persona(persona_id, user_id, data)
    if not persona:
        return error_response("宠物不存在", status=404)

    return success_response({"persona": persona.to_dict(include_emotion=True)})


@pet_bp.route('/persona/<int:persona_id>', methods=['DELETE'])
@jwt_required()
def delete_persona(persona_id):
    """Delete a persona."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    ok = PersonaService.delete_persona(persona_id, user_id)

    if not ok:
        return error_response("宠物不存在", status=404)

    return success_response(message="已删除")


@pet_bp.route('/persona/<int:persona_id>/activate', methods=['POST'])
@jwt_required()
def activate_persona(persona_id):
    """Set a persona as the active one."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    persona = PersonaService.activate_persona(persona_id, user_id)

    if not persona:
        return error_response("宠物不存在", status=404)

    return success_response({"persona": persona.to_dict(include_emotion=True)})


# ═══════════════════════════════════════════════════════════════════
#  Model Configuration
# ═══════════════════════════════════════════════════════════════════

@pet_bp.route('/persona/<int:persona_id>/model', methods=['PUT'])
@jwt_required()
def update_model_config(persona_id):
    """Update LLM model configuration for a persona."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    data = request.get_json() or {}

    persona = PersonaService.update_model_config(persona_id, user_id, data)
    if not persona:
        return error_response("宠物不存在", status=404)

    return success_response({
        "persona": persona.to_dict(include_model_config=True)
    })


@pet_bp.route('/persona/<int:persona_id>/model/test', methods=['POST'])
@jwt_required()
def test_model_connection(persona_id):
    """Test LLM connectivity for a persona."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    result = PersonaService.test_model_connection(persona_id, user_id)

    return success_response(result)


# ═══════════════════════════════════════════════════════════════════
#  Chat
# ═══════════════════════════════════════════════════════════════════

@pet_bp.route('/chat', methods=['POST'])
@jwt_required()
def pet_chat():
    """Send a message to the active pet."""
    from app.services.pet.persona_service import PersonaService
    from app.services.pet.pet_agent_service import PetAgentService

    user_id = get_jwt_identity()
    data = request.get_json() or {}
    content = data.get('content', '').strip()

    if not content:
        return error_response("消息不能为空")

    persona = PersonaService.get_active_persona(user_id)
    if not persona:
        return error_response("请先创建一个宠物", status=404)

    try:
        result = PetAgentService.process_message(
            user_id=user_id,
            persona_id=persona.id,
            content=content,
            conversation_id=data.get('conversation_id'),
        )
        return success_response(result)
    except Exception as e:
        logger.error(f"Pet chat failed: {e}")
        return error_response(f"对话失败: {str(e)}", status=500)


# ═══════════════════════════════════════════════════════════════════
#  Status & Interactions
# ═══════════════════════════════════════════════════════════════════

@pet_bp.route('/status', methods=['GET'])
@jwt_required()
def get_pet_status():
    """Get current pet status (persona + emotion + greeting)."""
    from app.services.pet.persona_service import PersonaService
    from app.services.pet.pet_agent_service import PetAgentService
    from app.services.pet.emotion_engine import EmotionEngine

    user_id = get_jwt_identity()
    persona = PersonaService.get_active_persona(user_id)

    if not persona:
        return success_response({"persona": None, "has_pet": False})

    emotion = EmotionEngine.get_current_state(persona.id)
    greeting = PetAgentService.generate_greeting(user_id, persona.id)

    return success_response({
        "has_pet": True,
        "persona": persona.to_dict(include_emotion=True),
        "emotional_state": emotion.to_dict() if emotion else None,
        "greeting": greeting,
    })


@pet_bp.route('/interaction', methods=['POST'])
@jwt_required()
def pet_interaction():
    """Non-chat interaction (pet, feed, play)."""
    from app.services.pet.persona_service import PersonaService
    from app.services.pet.pet_agent_service import PetAgentService

    user_id = get_jwt_identity()
    data = request.get_json() or {}
    action = data.get('action', 'pet')

    if action not in ('pet', 'feed', 'play'):
        return error_response("未知的互动类型")

    persona = PersonaService.get_active_persona(user_id)
    if not persona:
        return error_response("请先创建一个宠物", status=404)

    try:
        result = PetAgentService.process_interaction(user_id, persona.id, action)
        return success_response(result)
    except Exception as e:
        logger.error(f"Pet interaction failed: {e}")
        return error_response(str(e), status=500)


# ═══════════════════════════════════════════════════════════════════
#  Memories
# ═══════════════════════════════════════════════════════════════════

@pet_bp.route('/memories', methods=['GET'])
@jwt_required()
def list_memories():
    """List pet memories."""
    from app.services.pet.persona_service import PersonaService
    from app.services.pet.memory_engine import MemoryEngine

    user_id = get_jwt_identity()
    persona = PersonaService.get_active_persona(user_id)

    if not persona:
        return error_response("请先创建一个宠物", status=404)

    limit = request.args.get('limit', 20, type=int)
    memories = MemoryEngine.get_recent_memories(persona.id, limit=limit)

    return success_response({
        "memories": [m.to_dict() for m in memories]
    })


# ═══════════════════════════════════════════════════════════════════
#  Templates
# ═══════════════════════════════════════════════════════════════════

@pet_bp.route('/templates', methods=['GET'])
@jwt_required()
def get_templates():
    """Get preset persona templates."""
    from app.services.pet.persona_service import PersonaService
    return success_response({"templates": PersonaService.get_preset_templates()})


@pet_bp.route('/persona/from-template', methods=['POST'])
@jwt_required()
def create_from_template():
    """Create persona from a preset template."""
    from app.services.pet.persona_service import PersonaService

    user_id = get_jwt_identity()
    data = request.get_json() or {}
    template_key = data.get('template_key')

    if not template_key:
        return error_response("请选择一个模板")

    overrides = {k: v for k, v in data.items() if k != 'template_key'}

    try:
        persona = PersonaService.create_from_template(user_id, template_key, overrides)
        return success_response(
            {"persona": persona.to_dict(include_emotion=True)},
            message="创建成功"
        )
    except ValueError as e:
        return error_response(str(e))
    except Exception as e:
        logger.error(f"Create from template failed: {e}")
        return error_response(str(e), status=500)
