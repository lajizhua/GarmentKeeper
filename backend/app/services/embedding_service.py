import logging
import os
from typing import List, Optional

logger = logging.getLogger(__name__)

_client = None


def _get_client():
    global _client
    if _client is None:
        from openai import OpenAI
        # Embedding 支持独立配置，fallback 到 LLM 的通用配置
        api_key = os.getenv('EMBEDDING_API_KEY') or os.getenv('OPENAI_API_KEY')
        base_url = os.getenv('EMBEDDING_API_BASE') or os.getenv('OPENAI_API_BASE', 'https://api.openai.com/v1')
        if not api_key:
            raise RuntimeError("EMBEDDING_API_KEY / OPENAI_API_KEY not set — embedding service unavailable")
        _client = OpenAI(api_key=api_key, base_url=base_url)
    return _client


def get_model() -> str:
    return os.getenv('EMBEDDING_MODEL', 'text-embedding-v3')


def generate_embeddings(texts: List[str]) -> Optional[List[List[float]]]:
    """
    Generate embeddings for a list of texts using OpenAI-compatible API.
    Returns None on failure (graceful degradation).
    """
    if not texts:
        return []
    try:
        client = _get_client()
        model = get_model()
        response = client.embeddings.create(model=model, input=texts)
        return [item.embedding for item in response.data]
    except Exception as e:
        logger.warning(f"Embedding generation failed: {e}")
        return None


def generate_embedding(text: str) -> Optional[List[float]]:
    result = generate_embeddings([text])
    if result and len(result) > 0:
        return result[0]
    return None


def build_garment_text(garment_dict: dict) -> str:
    parts = []
    for field in ['name', 'category', 'color', 'style', 'material', 'season', 'brand', 'features', 'notes']:
        value = garment_dict.get(field)
        if value:
            parts.append(str(value))
    return " ".join(parts) if parts else "未命名服饰"


def build_recommendation_text(reason: str, garment_names: List[str]) -> str:
    items_str = ", ".join(garment_names) if garment_names else ""
    return f"推荐搭配: {items_str}. 理由: {reason}" if reason else f"推荐搭配: {items_str}"
