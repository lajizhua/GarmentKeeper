"""
Agent API routes for Smart Recommendation Agent.
Handles conversations, messages, recommendations, and preferences.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models import db
from app.models.conversation import (
    Conversation,
    Message,
    ConversationStatus,
    MessageRole,
    MessageType,
)
from app.models.preference import UserPreference, PreferenceCategory, PreferenceSource
from app.models.recommendation import Recommendation, FeedbackType
from app.services.cache_service import CacheService

agent_bp = Blueprint("agent", __name__)


# ============================================
# Helper Functions
# ============================================


def get_current_user_id():
    """Get current user ID from JWT."""
    return int(get_jwt_identity())


def success_response(data, code=0, message="success", status=200):
    """Standard success response."""
    return jsonify({"code": code, "message": message, "data": data}), status


def error_response(code, message, status, data=None):
    """Standard error response."""
    response = {"code": code, "message": message}
    if data:
        response["data"] = data
    return jsonify(response), status


# ============================================
# Conversation APIs
# ============================================


@agent_bp.route("/conversations", methods=["POST"])
@jwt_required()
def create_conversation():
    """Create a new conversation session."""
    user_id = get_current_user_id()
    data = request.get_json() or {}

    conversation = Conversation(user_id=user_id, title=data.get("title"))
    db.session.add(conversation)
    db.session.commit()

    return success_response(conversation.to_dict(), status=201)


@agent_bp.route("/conversations", methods=["GET"])
@jwt_required()
def list_conversations():
    """List user's conversations with pagination."""
    user_id = get_current_user_id()

    # Query parameters
    status_filter = request.args.get("status")
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 50)

    # Build query
    query = Conversation.query.filter_by(user_id=user_id)
    if status_filter:
        try:
            status_enum = ConversationStatus(status_filter)
            query = query.filter_by(status=status_enum)
        except ValueError:
            pass

    # Paginate
    pagination = query.order_by(Conversation.started_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return success_response(
        {
            "items": [c.to_dict() for c in pagination.items],
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": pagination.total,
                "total_pages": pagination.pages,
            },
        }
    )


@agent_bp.route("/conversations/<int:conversation_id>", methods=["GET"])
@jwt_required()
def get_conversation(conversation_id):
    """Get conversation details with messages."""
    user_id = get_current_user_id()
    message_limit = request.args.get("message_limit", 20, type=int)

    conversation = Conversation.query.filter_by(
        id=conversation_id, user_id=user_id
    ).first()

    if not conversation:
        return error_response(40401, "会话不存在", 404)

    return success_response(
        conversation.to_dict(include_messages=True, message_limit=message_limit)
    )


@agent_bp.route("/conversations/<int:conversation_id>/archive", methods=["PATCH"])
@jwt_required()
def archive_conversation(conversation_id):
    """Archive a conversation."""
    user_id = get_current_user_id()

    conversation = Conversation.query.filter_by(
        id=conversation_id, user_id=user_id
    ).first()

    if not conversation:
        return error_response(40401, "会话不存在", 404)

    conversation.status = ConversationStatus.ARCHIVED
    db.session.commit()

    return success_response(
        {"id": conversation.id, "status": conversation.status.value}
    )


@agent_bp.route("/conversations/<int:conversation_id>", methods=["DELETE"])
@jwt_required()
def delete_conversation(conversation_id):
    """Delete a conversation and all its messages."""
    user_id = get_current_user_id()

    conversation = Conversation.query.filter_by(
        id=conversation_id, user_id=user_id
    ).first()

    if not conversation:
        return error_response(40401, "会话不存在", 404)

    # Delete all messages first
    Message.query.filter_by(conversation_id=conversation_id).delete()

    # Delete the conversation
    db.session.delete(conversation)
    db.session.commit()

    return "", 204


# ============================================
# Chat APIs
# ============================================


@agent_bp.route("/conversations/<int:conversation_id>/messages", methods=["POST"])
@agent_bp.route("/conversations/<int:conversation_id>/chat", methods=["POST"])
@jwt_required()
def send_message(conversation_id):
    """Send a message and get agent response."""
    user_id = get_current_user_id()
    data = request.get_json() or {}

    content = data.get("content", "").strip()
    if not content:
        return error_response(40002, "消息内容不能为空", 400)

    conversation = Conversation.query.filter_by(
        id=conversation_id, user_id=user_id
    ).first()

    if not conversation:
        return error_response(40401, "会话不存在", 404)

    # Import service here to avoid circular import
    from app.services.agent_service import AgentService

    try:
        result = AgentService.process_message(user_id, conversation_id, content)
        return success_response(result)
    except Exception as e:
        # Check for specific LLM errors
        error_type = type(e).__name__
        if "LLMTimeoutError" in error_type:
            return error_response(
                50001,
                "AI 服务响应超时，请稍后重试",
                504,
                {"can_retry": True, "fallback_available": True},
            )
        elif "LLMServiceError" in error_type:
            return error_response(
                50002,
                "AI 服务暂时不可用",
                503,
                {
                    "can_retry": True,
                    "fallback_available": True,
                    "fallback_hint": "可使用降级推荐功能",
                },
            )
        else:
            # Log unexpected error
            import logging

            logging.error(f"Agent error: {e}")
            return error_response(50003, "内部服务错误", 500)


@agent_bp.route(
    "/conversations/<int:conversation_id>/fallback-recommend", methods=["POST"]
)
@jwt_required()
def fallback_recommend(conversation_id):
    """Get rule-based fallback recommendation when LLM is unavailable."""
    user_id = get_current_user_id()
    data = request.get_json() or {}

    conversation = Conversation.query.filter_by(
        id=conversation_id, user_id=user_id
    ).first()

    if not conversation:
        return error_response(40401, "会话不存在", 404)

    # Import service here to avoid circular import
    from app.services.fallback_service import FallbackService

    filters = {}
    occasion = data.get("occasion")
    season = data.get("season")
    style = data.get("style")

    if isinstance(occasion, str) and occasion.strip():
        filters["occasion"] = occasion
    if isinstance(season, str) and season.strip():
        filters["season"] = season
    if isinstance(style, str) and style.strip():
        filters["style"] = style

    try:
        result = FallbackService.get_fallback_recommendation(
            user_id, conversation_id, filters
        )
        return success_response(result)
    except Exception as e:
        import logging

        logging.error(f"Fallback error: {e}")
        return error_response(50003, "内部服务错误", 500)


# ============================================
# Recommendation Feedback APIs
# ============================================


@agent_bp.route("/recommendations/<int:recommendation_id>/feedback", methods=["POST"])
@jwt_required()
def submit_feedback(recommendation_id):
    """Submit feedback for a recommendation."""
    user_id = get_current_user_id()
    data = request.get_json() or {}

    recommendation = Recommendation.query.filter_by(
        id=recommendation_id, user_id=user_id
    ).first()

    if not recommendation:
        return error_response(40402, "推荐记录不存在", 404)

    feedback_str = data.get("feedback")
    if feedback_str not in ["liked", "disliked"]:
        return error_response(40001, "feedback 必须是 liked 或 disliked", 400)

    feedback_type = FeedbackType(feedback_str)
    reason = data.get("reason")

    recommendation.set_feedback(feedback_type, reason)
    db.session.commit()

    # Trigger preference learning
    from app.services.preference_service import PreferenceService

    PreferenceService.learn_from_feedback(recommendation_id, feedback_type)

    return success_response(
        {
            "id": recommendation.id,
            "feedback": recommendation.feedback.value,
            "feedback_at": recommendation.feedback_at.isoformat(),
        }
    )


@agent_bp.route("/recommendations", methods=["GET"])
@jwt_required()
def list_recommendations():
    """List user's recommendation history."""
    user_id = get_current_user_id()

    feedback_filter = request.args.get("feedback")
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 50)

    query = Recommendation.query.filter_by(user_id=user_id)

    if feedback_filter:
        if feedback_filter == "null":
            query = query.filter(Recommendation.feedback.is_(None))
        else:
            try:
                feedback_enum = FeedbackType(feedback_filter)
                query = query.filter_by(feedback=feedback_enum)
            except ValueError:
                pass

    pagination = query.order_by(Recommendation.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return success_response(
        {
            "items": [r.to_dict(include_garments=True) for r in pagination.items],
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": pagination.total,
                "total_pages": pagination.pages,
            },
        }
    )


# ============================================
# Preference APIs
# ============================================


@agent_bp.route("/preferences", methods=["GET"])
@jwt_required()
def get_preferences():
    """Get user's preferences."""
    user_id = get_current_user_id()
    category_filter = request.args.get("category")

    query = UserPreference.query.filter_by(user_id=user_id)

    if category_filter:
        try:
            category_enum = PreferenceCategory(category_filter)
            query = query.filter_by(category=category_enum)
        except ValueError:
            pass

    preferences = query.order_by(UserPreference.weight.desc()).all()
    summary = UserPreference.get_preferences_summary(user_id)

    return success_response(
        {"preferences": [p.to_dict() for p in preferences], "summary": summary}
    )


@agent_bp.route("/preferences", methods=["PUT"])
@jwt_required()
def update_preferences():
    """Batch update user preferences (styles, colors, dislikes)."""
    user_id = get_current_user_id()
    data = request.get_json() or {}

    styles = data.get("styles", [])
    colors = data.get("colors", [])
    dislikes = data.get("dislikes", [])

    # Clear existing manual preferences for these categories
    UserPreference.query.filter(
        UserPreference.user_id == user_id,
        UserPreference.source == PreferenceSource.MANUAL,
        UserPreference.category.in_(
            [PreferenceCategory.STYLE, PreferenceCategory.COLOR]
        ),
    ).delete(synchronize_session=False)

    # Add new style preferences
    for style in styles:
        pref = UserPreference(
            user_id=user_id,
            category=PreferenceCategory.STYLE,
            value=style,
            is_positive=True,
            weight=3,
            source=PreferenceSource.MANUAL,
        )
        db.session.add(pref)

    # Add new color preferences
    for color in colors:
        pref = UserPreference(
            user_id=user_id,
            category=PreferenceCategory.COLOR,
            value=color,
            is_positive=True,
            weight=3,
            source=PreferenceSource.MANUAL,
        )
        db.session.add(pref)

    # Add dislikes (as negative preferences)
    for dislike in dislikes:
        pref = UserPreference(
            user_id=user_id,
            category=PreferenceCategory.STYLE,
            value=dislike,
            is_positive=False,
            weight=3,
            source=PreferenceSource.MANUAL,
        )
        db.session.add(pref)

    db.session.commit()
    CacheService.invalidate_preferences(user_id)

    return success_response({"message": "偏好已更新"})


@agent_bp.route("/preferences", methods=["POST"])
@jwt_required()
def add_preference():
    """Add a user preference manually."""
    user_id = get_current_user_id()
    data = request.get_json() or {}

    # Validate required fields
    category_str = data.get("category")
    value = data.get("value", "").strip()

    if not category_str or not value:
        return error_response(40001, "category 和 value 是必填项", 400)

    try:
        category = PreferenceCategory(category_str)
    except ValueError:
        return error_response(40001, f"无效的 category: {category_str}", 400)

    is_positive = data.get("is_positive", True)
    weight = data.get("weight", 3)

    if not (1 <= weight <= 5):
        return error_response(40001, "weight 必须在 1-5 之间", 400)

    # Check for existing preference
    existing = UserPreference.query.filter_by(
        user_id=user_id, category=category, value=value
    ).first()

    if existing:
        # Update existing preference
        existing.is_positive = is_positive
        existing.weight = weight
        existing.source = PreferenceSource.MANUAL
        db.session.commit()
        CacheService.invalidate_preferences(user_id)
        return success_response(existing.to_dict())

    # Create new preference
    preference = UserPreference(
        user_id=user_id,
        category=category,
        value=value,
        is_positive=is_positive,
        weight=weight,
        source=PreferenceSource.MANUAL,
    )
    db.session.add(preference)
    db.session.commit()
    CacheService.invalidate_preferences(user_id)

    return success_response(preference.to_dict(), status=201)


@agent_bp.route("/preferences/<int:preference_id>", methods=["DELETE"])
@jwt_required()
def delete_preference(preference_id):
    """Delete a user preference."""
    user_id = get_current_user_id()

    preference = UserPreference.query.filter_by(
        id=preference_id, user_id=user_id
    ).first()

    if not preference:
        return error_response(40401, "偏好记录不存在", 404)

    db.session.delete(preference)
    db.session.commit()
    CacheService.invalidate_preferences(user_id)

    return "", 204
