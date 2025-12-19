"""
LLM response caching for App-Builder.

Provides disk-based caching of LLM responses to:
- Reduce API costs during development
- Speed up repeated operations
- Enable offline testing with cached responses
"""

import hashlib
import json
import logging
from pathlib import Path
from typing import Any

from agent.config import settings

logger = logging.getLogger(__name__)


class LLMCache:
    """
    Disk-based cache for LLM responses.

    Uses SHA256 hash of prompts as cache keys.
    Stores responses as JSON files.
    """

    def __init__(self, cache_dir: str | None = None):
        """
        Initialize the cache.

        Args:
            cache_dir: Optional cache directory path. Defaults to settings.cache_dir.
        """
        self.cache_dir = Path(cache_dir or settings.cache_dir)
        self.enabled = settings.cache_enabled

        if self.enabled:
            self._ensure_cache_dir()

    def _ensure_cache_dir(self) -> None:
        """Create cache directory if it doesn't exist."""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Cache directory ready: {self.cache_dir}")
        except Exception as e:
            logger.warning(f"Failed to create cache directory: {e}")
            self.enabled = False

    def _get_cache_key(self, prompt: str, model: str = "") -> str:
        """
        Generate a cache key from prompt and model.

        Args:
            prompt: The LLM prompt.
            model: Optional model identifier.

        Returns:
            SHA256 hash truncated to 16 characters.
        """
        content = f"{model}:{prompt}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def _get_cache_path(self, cache_key: str) -> Path:
        """Get the file path for a cache key."""
        return self.cache_dir / f"{cache_key}.json"

    def get(self, prompt: str, model: str = "") -> dict[str, Any] | None:
        """
        Retrieve a cached response.

        Args:
            prompt: The original prompt.
            model: Optional model identifier.

        Returns:
            Cached response dict, or None if not found.
        """
        if not self.enabled:
            return None

        cache_key = self._get_cache_key(prompt, model)
        cache_path = self._get_cache_path(cache_key)

        if not cache_path.exists():
            logger.debug(f"Cache miss for key: {cache_key}")
            return None

        try:
            with open(cache_path, encoding="utf-8") as f:
                data = json.load(f)
            logger.debug(f"Cache hit for key: {cache_key}")
            return data
        except (OSError, json.JSONDecodeError) as e:
            logger.warning(f"Failed to read cache file {cache_path}: {e}")
            return None

    def set(self, prompt: str, response: dict[str, Any], model: str = "") -> bool:
        """
        Store a response in the cache.

        Args:
            prompt: The original prompt.
            response: The LLM response to cache.
            model: Optional model identifier.

        Returns:
            True if cached successfully, False otherwise.
        """
        if not self.enabled:
            return False

        cache_key = self._get_cache_key(prompt, model)
        cache_path = self._get_cache_path(cache_key)

        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(response, f, ensure_ascii=False, indent=2)
            logger.debug(f"Cached response for key: {cache_key}")
            return True
        except (OSError, TypeError) as e:
            logger.warning(f"Failed to write cache file {cache_path}: {e}")
            return False

    def clear(self) -> int:
        """
        Clear all cached responses.

        Returns:
            Number of cache files deleted.
        """
        if not self.enabled or not self.cache_dir.exists():
            return 0

        count = 0
        try:
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()
                count += 1
            logger.info(f"Cleared {count} cached responses")
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")

        return count

    def get_stats(self) -> dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dict with cache stats (enabled, count, size_bytes).
        """
        if not self.enabled or not self.cache_dir.exists():
            return {"enabled": self.enabled, "count": 0, "size_bytes": 0}

        files = list(self.cache_dir.glob("*.json"))
        total_size = sum(f.stat().st_size for f in files)

        return {
            "enabled": self.enabled,
            "count": len(files),
            "size_bytes": total_size,
            "cache_dir": str(self.cache_dir),
        }


# Global cache instance
llm_cache = LLMCache()


def cached_invoke(llm, prompt: str, model: str = "") -> Any:
    """
    Invoke LLM with caching support.

    Args:
        llm: The LLM instance to invoke.
        prompt: The prompt to send.
        model: Optional model identifier for cache key.

    Returns:
        LLM response (from cache or fresh).
    """
    # Check cache first
    cached = llm_cache.get(prompt, model)
    if cached is not None:
        return cached

    # Invoke LLM
    response = llm.invoke(prompt)

    # Cache the response
    if hasattr(response, "model_dump"):
        llm_cache.set(prompt, response.model_dump(), model)
    elif hasattr(response, "dict"):
        llm_cache.set(prompt, response.dict(), model)
    elif isinstance(response, dict):
        llm_cache.set(prompt, response, model)

    return response
