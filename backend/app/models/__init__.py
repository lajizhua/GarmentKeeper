from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from app.models.user import User
from app.models.garment import Garment
from app.models.conversation import Conversation, Message, ConversationStatus, MessageRole, MessageType
from app.models.conversation_summary import ConversationSummary
from app.models.preference import UserPreference, PreferenceCategory, PreferenceSource
from app.models.recommendation import Recommendation, FeedbackType
from app.models.pet import PetPersona, PetEmotionalState, PetMemory, PetMemoryType