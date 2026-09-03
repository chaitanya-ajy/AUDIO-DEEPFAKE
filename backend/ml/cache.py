"""Simple caching layer for extracted audio features.

Supports both in-memory LRU cache and Redis-backed cache with automatic
fallback. Keys are based on file hashes so identical files reuse work
even with different filenames.
"""

import hashlib
import json
import logging
import os
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


def _file_hash(file_path: str) -> str:
    """Stable hash of a file's content."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


class LRUCache:
    """Thread-unsafe LRU cache with size and TTL limits."""

    def __init__(self, max_size: int = 256, ttl_seconds: int = 3600):
        self.max_size = max_size
        self.ttl = ttl_seconds
        self._cache: OrderedDict = OrderedDict()
        self._timestamps: Dict[Any, float] = {}

    def get(self, key: Any) -> Optional[Any]:
        if key not in self._cache:
            return None

        # Check TTL
        if time.time() - self._timestamps[key] > self.ttl:
            self._delete(key)
            return None

        # Move to end (most recently used)
        self._cache.move_to_end(key)
        return self._cache[key]

    def set(self, key: Any, value: Any) -> None:
        if key in self._cache:
            self._cache.move_to_end(key)
        else:
            if len(self._cache) >= self.max_size:
                self._popitem()
        self._cache[key] = value
        self._timestamps[key] = time.time()

    def _delete(self, key: Any) -> None:
        self._cache.pop(key, None)
        self._timestamps.pop(key, None)

    def _popitem(self) -> None:
        if self._cache:
            self._cache.popitem(last=False)

    def clear(self) -> None:
        self._cache.clear()
        self._timestamps.clear()

    def stats(self) -> Dict[str, int]:
        return {
            "size": len(self._cache),
            "max_size": self.max_size,
        }


class RedisCacheWrapper:
    """Thin wrapper around redis-py with the same interface as LRUCache."""

    def __init__(self, redis_url: str, max_size: int, ttl_seconds: int):
        self.ttl = ttl_seconds
        try:
            import redis
            self._client = redis.from_url(redis_url)
            # Test connection
            self._client.ping()
            logger.info("Redis cache connected at %s", redis_url)
        except ImportError:
            raise RuntimeError("redis package not installed")
        except Exception as exc:
            logger.warning("Could not connect to Redis: %s", exc)
            raise

    def get(self, key: Any) -> Optional[Any]:
        try:
            raw = self._client.get(self._make_key(key))
            if raw is None:
                return None
            return json.loads(raw)
        except Exception as exc:
            logger.warning("Redis GET failed: %s", exc)
            return None

    def set(self, key: Any, value: Any) -> None:
        try:
            serialized = json.dumps(value)
            self._client.setex(
                self._make_key(key),
                self.ttl,
                serialized
            )
        except Exception as exc:
            logger.warning("Redis SET failed: %s", exc)

    def clear(self) -> None:
        try:
            self._client.flushdb()
        except Exception as exc:
            logger.warning("Redis FLUSH failed: %s", exc)

    def stats(self) -> Dict[str, int]:
        try:
            info = self._client.info()
            return {
                "size": info.get("used_memory", 0) // 1024,  # KB
                "keys": self._client.dbsize(),
            }
        except Exception:
            return {"size": 0, "keys": 0}

    def _make_key(self, key: Any) -> str:
        if isinstance(key, str):
            return f"audio-cache:{key}"
        return f"audio-cache:{json.dumps(key, sort_keys=True)}"


# Global cache instance - initialized lazily
_cache_instance: Optional[LRUCache | RedisCacheWrapper] = None


def get_cache() -> LRUCache | RedisCacheWrapper:
    """Get or create the global cache instance."""
    global _cache_instance
    if _cache_instance is None:
        from config import Config

        cache_enabled = Config.CACHE_ENABLED
        max_size = Config.CACHE_MAX_SIZE
        ttl = Config.CACHE_TTL_SECONDS

        if cache_enabled and Config.REDIS_URL:
            try:
                _cache_instance = RedisCacheWrapper(
                    Config.REDIS_URL,
                    max_size,
                    ttl,
                )
                logger.info("Using Redis cache")
            except Exception as exc:
                logger.warning(
                    "Falling back to in-memory cache due to Redis error: %s",
                    exc,
                )
                _cache_instance = LRUCache(max_size, ttl)
        else:
            _cache_instance = LRUCache(max_size, ttl)
            logger.info("Using in-memory cache (size=%d, ttl=%ds)", max_size, ttl)
    return _cache_instance


def cache_key_for_file(file_path: str) -> str:
    """Generate a stable cache key for a file path."""
    h = _file_hash(file_path)
    return f"features:{h}"


def get_cached_features(file_path: str, loader_func) -> Any:
    """Load features either from cache or by calling loader_func.

    Args:
        file_path: Path to the audio file
        loader_func: Function that takes file_path and returns features

    Returns:
        The features (either cached or freshly computed)
    """
    cache = get_cache()
    key = cache_key_for_file(file_path)

    cached = cache.get(key)
    if cached is not None:
        logger.debug("Cache hit for %s", file_path)
        return cached

    logger.debug("Cache miss for %s - computing features", file_path)
    features = loader_func(file_path)
    cache.set(key, features)
    return features


def invalidate_file_cache(file_path: str) -> None:
    """Remove a file's features from the cache."""
    cache = get_cache()
    cache.delete(cache_key_for_file(file_path))


def clear_cache() -> None:
    """Clear the entire cache."""
    get_cache().clear()


def cache_stats() -> dict:
    """Get statistics about the cache."""
    return get_cache().stats()