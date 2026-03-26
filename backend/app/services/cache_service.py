"""
Cache Service - Redis cache management with graceful degradation.
All methods silently fall back to uncached behavior if Redis is unavailable.
"""
import hashlib
import json
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class CacheService:
    _cache = None

    @classmethod
    def init(cls, cache):
        cls._cache = cache

    @classmethod
    def get(cls, key: str) -> Optional[Any]:
        if not cls._cache:
            return None
        try:
            value = cls._cache.get(key)
            if value is not None:
                logger.debug(f"Cache HIT: {key}")
            return value
        except Exception as e:
            logger.warning(f"Cache GET failed for {key}: {e}")
            return None

    @classmethod
    def set(cls, key: str, value: Any, timeout: Optional[int] = None) -> bool:
        if not cls._cache:
            return False
        try:
            cls._cache.set(key, value, timeout=timeout)
            logger.debug(f"Cache SET: {key} (ttl={timeout})")
            return True
        except Exception as e:
            logger.warning(f"Cache SET failed for {key}: {e}")
            return False

    @classmethod
    def delete(cls, key: str) -> bool:
        if not cls._cache:
            return False
        try:
            cls._cache.delete(key)
            logger.debug(f"Cache DELETE: {key}")
            return True
        except Exception as e:
            logger.warning(f"Cache DELETE failed for {key}: {e}")
            return False

    @classmethod
    def delete_pattern(cls, pattern: str) -> int:
        if not cls._cache:
            return 0
        try:
            redis_client = cls._cache.cache._read_client
            keys = redis_client.keys(pattern)
            if keys:
                redis_client.delete(*keys)
                logger.debug(f"Cache DELETE_PATTERN: {pattern} ({len(keys)} keys)")
                return len(keys)
            return 0
        except Exception as e:
            logger.warning(f"Cache DELETE_PATTERN failed for {pattern}: {e}")
            return 0

    @classmethod
    def get_weather(cls, cache_key: str) -> Optional[Dict[str, Any]]:
        return cls.get(f"weather:{cache_key}")

    @classmethod
    def set_weather(
        cls, cache_key: str, data: Dict[str, Any], ttl: int = 21600
    ) -> bool:
        return cls.set(f"weather:{cache_key}", data, timeout=ttl)

    @classmethod
    def get_preferences_summary(cls, user_id: int) -> Optional[Dict[str, Any]]:
        return cls.get(f"prefs:summary:{user_id}")

    @classmethod
    def set_preferences_summary(
        cls, user_id: int, data: Dict[str, Any], ttl: int = 3600
    ) -> bool:
        return cls.set(f"prefs:summary:{user_id}", data, timeout=ttl)

    @classmethod
    def invalidate_preferences(cls, user_id: int) -> bool:
        return cls.delete(f"prefs:summary:{user_id}")

    @classmethod
    def get_garments_list(cls, user_id: int, filter_hash: str = "") -> Optional[Any]:
        return cls.get(f"garments:list:{user_id}:{filter_hash}")

    @classmethod
    def set_garments_list(
        cls, user_id: int, data: Any, filter_hash: str = "", ttl: int = 300
    ) -> bool:
        return cls.set(f"garments:list:{user_id}:{filter_hash}", data, timeout=ttl)

    @classmethod
    def invalidate_garments(cls, user_id: int) -> int:
        return cls.delete_pattern(f"garments:list:{user_id}:*")

    @classmethod
    def make_filter_hash(cls, **kwargs) -> str:
        sorted_items = sorted((k, str(v)) for k, v in kwargs.items() if v is not None)
        raw = json.dumps(sorted_items, sort_keys=True)
        return hashlib.md5(raw.encode()).hexdigest()[:8]
