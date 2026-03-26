"""
Memory Engine — Long-term pet memory management with ChromaDB vector search.
"""
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any

from app.models import db
from app.models.pet import PetMemory, PetMemoryType

logger = logging.getLogger(__name__)

PET_MEMORIES_COLLECTION = "pet_memories"


class MemoryEngine:
    """Manages long-term memories for pet NPCs using DB + ChromaDB."""

    @classmethod
    def store_memory(
        cls,
        persona_id,
        content,
        memory_type='episodic',
        importance=0.5,
        emotion_tag=None,
        conversation_id=None
    ):
        """Store a new memory to DB and optionally to ChromaDB for vector search."""
        try:
            mem_type = PetMemoryType(memory_type)
        except ValueError:
            mem_type = PetMemoryType.EPISODIC

        memory = PetMemory(
            persona_id=persona_id,
            memory_type=mem_type,
            content=content,
            importance=max(0.0, min(1.0, importance)),
            emotion_tag=emotion_tag,
            source_conversation_id=conversation_id,
        )
        db.session.add(memory)
        db.session.flush()  # Get the ID

        # Index in ChromaDB (graceful degradation)
        embedding_id = cls._index_in_chromadb(memory)
        if embedding_id:
            memory.embedding_id = embedding_id

        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"Failed to store memory: {e}")
            db.session.rollback()
            return None

        logger.debug(f"Stored pet memory {memory.id} for persona {persona_id}")
        return memory

    @classmethod
    def retrieve_relevant(cls, persona_id, query, n_results=5):
        """Retrieve relevant memories using semantic search."""
        try:
            from app.services.embedding_service import generate_embedding
            embedding = generate_embedding(query)
            if embedding is None:
                return cls.get_recent_memories(persona_id, limit=n_results)

            from app.services.rag_service import _get_collection
            collection = _get_collection(PET_MEMORIES_COLLECTION)
            results = collection.query(
                query_embeddings=[embedding],
                n_results=n_results,
                where={"persona_id": str(persona_id)},
                include=["documents", "metadatas", "distances"]
            )

            if not results or not results['ids'] or not results['ids'][0]:
                return cls.get_recent_memories(persona_id, limit=n_results)

            # Fetch PetMemory objects by embedding_id
            memory_ids = []
            for i, doc_id in enumerate(results['ids'][0]):
                # doc_id format: "pet_mem_{id}"
                try:
                    mem_id = int(doc_id.replace("pet_mem_", ""))
                    memory_ids.append(mem_id)
                except (ValueError, AttributeError):
                    continue

            if not memory_ids:
                return cls.get_recent_memories(persona_id, limit=n_results)

            memories = PetMemory.query.filter(
                PetMemory.id.in_(memory_ids),
                PetMemory.persona_id == persona_id
            ).all()

            # Filter out expired
            return [m for m in memories if not m.is_expired()]

        except Exception as e:
            logger.warning(f"Semantic memory search failed, falling back to recent: {e}")
            return cls.get_recent_memories(persona_id, limit=n_results)

    @classmethod
    def get_recent_memories(cls, persona_id, limit=10):
        """Get most recent memories by creation time."""
        return PetMemory.query.filter_by(
            persona_id=persona_id
        ).order_by(
            PetMemory.created_at.desc()
        ).limit(limit).all()

    @classmethod
    def cleanup_expired(cls, persona_id):
        """Remove expired memories from DB and ChromaDB."""
        expired = PetMemory.query.filter(
            PetMemory.persona_id == persona_id,
            PetMemory.expires_at.isnot(None),
            PetMemory.expires_at < datetime.utcnow()
        ).all()

        count = 0
        for mem in expired:
            if mem.embedding_id:
                try:
                    from app.services.rag_service import _get_collection
                    collection = _get_collection(PET_MEMORIES_COLLECTION)
                    collection.delete(ids=[mem.embedding_id])
                except Exception as e:
                    logger.warning(f"Failed to remove memory {mem.id} from ChromaDB: {e}")
            db.session.delete(mem)
            count += 1

        if count > 0:
            try:
                db.session.commit()
                logger.info(f"Cleaned up {count} expired memories for persona {persona_id}")
            except Exception as e:
                logger.error(f"Failed to commit memory cleanup: {e}")
                db.session.rollback()
                return 0

        return count

    @classmethod
    def format_memories_for_prompt(cls, memories):
        """Format memories as text for system prompt injection."""
        if not memories:
            return ""

        lines = []
        for m in memories:
            type_label = m.memory_type.value if hasattr(m.memory_type, 'value') else str(m.memory_type)
            emotion = f" ({m.emotion_tag})" if m.emotion_tag else ""
            lines.append(f"- [{type_label}] {m.content}{emotion}")

        return "\n".join(lines)

    @classmethod
    def extract_and_store_memories(cls, persona_id, extracted_memories, conversation_id=None):
        """Process extracted_memories from LLM response and store them."""
        if not extracted_memories:
            return []

        stored = []
        for mem_data in extracted_memories:
            if not isinstance(mem_data, dict) or not mem_data.get('content'):
                continue

            memory = cls.store_memory(
                persona_id=persona_id,
                content=mem_data['content'],
                memory_type=mem_data.get('type', 'episodic'),
                importance=mem_data.get('importance', 0.5),
                emotion_tag=mem_data.get('emotion_tag'),
                conversation_id=conversation_id,
            )
            if memory:
                stored.append(memory)

        return stored

    @classmethod
    def _index_in_chromadb(cls, memory):
        """Index a memory in ChromaDB for vector search."""
        try:
            from app.services.embedding_service import generate_embedding
            embedding = generate_embedding(memory.content)
            if embedding is None:
                return None

            from app.services.rag_service import _get_collection
            collection = _get_collection(PET_MEMORIES_COLLECTION)
            doc_id = f"pet_mem_{memory.id}"

            collection.upsert(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[memory.content],
                metadatas=[{
                    "persona_id": str(memory.persona_id),
                    "memory_type": memory.memory_type.value,
                    "importance": str(memory.importance),
                    "emotion_tag": memory.emotion_tag or "",
                }]
            )
            return doc_id

        except Exception as e:
            logger.warning(f"Failed to index memory in ChromaDB: {e}")
            return None
