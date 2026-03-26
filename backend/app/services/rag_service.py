import logging
import os
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

_chroma_client = None
_collections = {}


def _get_client():
    global _chroma_client
    if _chroma_client is None:
        import chromadb
        persist_dir = os.getenv('CHROMA_PERSIST_DIR', './chroma_db')
        os.makedirs(persist_dir, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(path=persist_dir)
        logger.info(f"ChromaDB initialized at {persist_dir}")
    return _chroma_client


def _get_collection(name: str):
    if name not in _collections:
        client = _get_client()
        _collections[name] = client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"}
        )
    return _collections[name]


GARMENTS_COLLECTION = "garments"
RECOMMENDATIONS_COLLECTION = "recommendations"
SEMANTIC_CACHE_COLLECTION = "semantic_cache"


class RAGService:

    @classmethod
    def index_garment(cls, garment_dict: Dict, user_id: int) -> Optional[str]:
        from app.services.embedding_service import generate_embedding, build_garment_text

        text = build_garment_text(garment_dict)
        embedding = generate_embedding(text)
        if embedding is None:
            return None

        doc_id = f"garment_{garment_dict['id']}"
        try:
            collection = _get_collection(GARMENTS_COLLECTION)
            collection.upsert(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[text],
                metadatas=[{
                    "user_id": str(user_id),
                    "garment_id": str(garment_dict['id']),
                    "category": garment_dict.get('category', ''),
                    "season": garment_dict.get('season', ''),
                    "color": garment_dict.get('color', ''),
                    "style": garment_dict.get('style', ''),
                    "type": "garment"
                }]
            )
            logger.debug(f"Indexed garment {doc_id}")
            return doc_id
        except Exception as e:
            logger.warning(f"Failed to index garment {doc_id}: {e}")
            return None

    @classmethod
    def remove_garment(cls, garment_id: int) -> bool:
        doc_id = f"garment_{garment_id}"
        try:
            collection = _get_collection(GARMENTS_COLLECTION)
            collection.delete(ids=[doc_id])
            return True
        except Exception as e:
            logger.warning(f"Failed to remove garment {doc_id}: {e}")
            return False

    @classmethod
    def index_recommendation(
        cls,
        recommendation_id: int,
        user_id: int,
        reason: str,
        garment_names: List[str],
        feedback: Optional[str] = None
    ) -> Optional[str]:
        from app.services.embedding_service import generate_embedding, build_recommendation_text

        text = build_recommendation_text(reason, garment_names)
        embedding = generate_embedding(text)
        if embedding is None:
            return None

        doc_id = f"rec_{recommendation_id}"
        try:
            collection = _get_collection(RECOMMENDATIONS_COLLECTION)
            collection.upsert(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[text],
                metadatas=[{
                    "user_id": str(user_id),
                    "recommendation_id": str(recommendation_id),
                    "feedback": feedback or "",
                    "type": "recommendation"
                }]
            )
            return doc_id
        except Exception as e:
            logger.warning(f"Failed to index recommendation {doc_id}: {e}")
            return None

    @classmethod
    def search_similar_garments(
        cls,
        query: str,
        user_id: int,
        n_results: int = 5,
        filters: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        from app.services.embedding_service import generate_embedding

        embedding = generate_embedding(query)
        if embedding is None:
            return []

        try:
            collection = _get_collection(GARMENTS_COLLECTION)
            where = {"user_id": str(user_id)}
            if filters:
                for k, v in filters.items():
                    if v:
                        where[k] = str(v)

            results = collection.query(
                query_embeddings=[embedding],
                n_results=n_results,
                where=where if len(where) > 1 else {"user_id": str(user_id)},
                include=["documents", "metadatas", "distances"]
            )
            return cls._format_results(results)
        except Exception as e:
            logger.warning(f"Garment search failed: {e}")
            return []

    @classmethod
    def search_similar_recommendations(
        cls,
        query: str,
        user_id: int,
        n_results: int = 3,
        liked_only: bool = False
    ) -> List[Dict[str, Any]]:
        from app.services.embedding_service import generate_embedding

        embedding = generate_embedding(query)
        if embedding is None:
            return []

        try:
            collection = _get_collection(RECOMMENDATIONS_COLLECTION)
            where = {"user_id": str(user_id)}
            if liked_only:
                where["feedback"] = "liked"

            results = collection.query(
                query_embeddings=[embedding],
                n_results=n_results,
                where=where if len(where) > 1 else {"user_id": str(user_id)},
                include=["documents", "metadatas", "distances"]
            )
            return cls._format_results(results)
        except Exception as e:
            logger.warning(f"Recommendation search failed: {e}")
            return []

    @classmethod
    def semantic_cache_lookup(
        cls,
        query: str,
        conversation_id: int,
        threshold: float = 0.90
    ) -> Optional[Dict[str, Any]]:
        """
        Search for semantically similar cached LLM responses.
        Returns cached response if similarity > threshold and within TTL.
        """
        from app.services.embedding_service import generate_embedding
        import time

        embedding = generate_embedding(query)
        if embedding is None:
            return None

        try:
            collection = _get_collection(SEMANTIC_CACHE_COLLECTION)
            results = collection.query(
                query_embeddings=[embedding],
                n_results=1,
                where={"conversation_id": str(conversation_id)},
                include=["documents", "metadatas", "distances"]
            )

            if not results or not results['ids'] or not results['ids'][0]:
                return None

            distance = results['distances'][0][0]
            similarity = 1 - distance  # cosine distance → similarity

            if similarity < threshold:
                return None

            metadata = results['metadatas'][0][0]
            cached_at = float(metadata.get('cached_at', 0))
            ttl = int(metadata.get('ttl', 7200))

            if time.time() - cached_at > ttl:
                return None

            return {
                'response': metadata.get('response', ''),
                'similarity': similarity,
                'cached_at': cached_at,
                'is_cached': True
            }
        except Exception as e:
            logger.warning(f"Semantic cache lookup failed: {e}")
            return None

    @classmethod
    def semantic_cache_store(
        cls,
        query: str,
        response: str,
        conversation_id: int,
        ttl: int = 7200
    ) -> bool:
        from app.services.embedding_service import generate_embedding
        import time
        import hashlib

        embedding = generate_embedding(query)
        if embedding is None:
            return False

        doc_id = f"cache_{hashlib.md5(f'{conversation_id}:{query}'.encode()).hexdigest()[:12]}"
        try:
            collection = _get_collection(SEMANTIC_CACHE_COLLECTION)
            collection.upsert(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[query],
                metadatas=[{
                    "conversation_id": str(conversation_id),
                    "response": response,
                    "cached_at": str(time.time()),
                    "ttl": str(ttl)
                }]
            )
            return True
        except Exception as e:
            logger.warning(f"Semantic cache store failed: {e}")
            return False

    @classmethod
    def _format_results(cls, results: Dict) -> List[Dict[str, Any]]:
        if not results or not results.get('ids') or not results['ids'][0]:
            return []

        formatted = []
        for i, doc_id in enumerate(results['ids'][0]):
            entry = {
                'id': doc_id,
                'document': results['documents'][0][i] if results.get('documents') else '',
                'metadata': results['metadatas'][0][i] if results.get('metadatas') else {},
                'distance': results['distances'][0][i] if results.get('distances') else 0,
                'similarity': 1 - results['distances'][0][i] if results.get('distances') else 1
            }
            formatted.append(entry)
        return formatted
