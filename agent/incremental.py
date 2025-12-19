"""
Incremental Build Support.

Uses content hashing to skip regenerating files that haven't changed.
Caches file hashes to disk for persistence across runs.
"""

import hashlib
import json
import logging
from pathlib import Path

from agent.config import settings

logger = logging.getLogger(__name__)

# Default cache location
CACHE_DIR = Path(settings.cache_dir if hasattr(settings, "cache_dir") else ".cache")
HASH_CACHE_FILE = CACHE_DIR / "file_hashes.json"


class FileHashCache:
    """
    Cache for file content hashes to support incremental builds.

    Stores MD5 hashes of task descriptions + file content to detect changes.
    """

    def __init__(self, cache_file: Path | None = None):
        """
        Initialize the hash cache.

        Args:
            cache_file: Path to the cache file. Defaults to .cache/file_hashes.json
        """
        self.cache_file = cache_file or HASH_CACHE_FILE
        self._cache: dict[str, str] = {}
        self._load_cache()

    def _load_cache(self) -> None:
        """Load cache from disk."""
        try:
            if self.cache_file.exists():
                with open(self.cache_file, encoding="utf-8") as f:
                    self._cache = json.load(f)
                logger.debug(f"Loaded {len(self._cache)} cached hashes")
        except Exception as e:
            logger.warning(f"Failed to load hash cache: {e}")
            self._cache = {}

    def _save_cache(self) -> None:
        """Save cache to disk."""
        try:
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(self._cache, f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save hash cache: {e}")

    @staticmethod
    def _compute_hash(task_description: str, existing_content: str) -> str:
        """
        Compute a hash for the task inputs.

        Args:
            task_description: The task to be executed.
            existing_content: Current file content (or empty).

        Returns:
            MD5 hash string.
        """
        combined = f"{task_description}|||{existing_content}"
        return hashlib.md5(combined.encode("utf-8")).hexdigest()

    def should_rebuild(
        self,
        filepath: str,
        task_description: str,
        existing_content: str = "",
    ) -> bool:
        """
        Check if a file should be rebuilt.

        Args:
            filepath: Path to the file.
            task_description: The task description for this file.
            existing_content: Current file content.

        Returns:
            True if the file should be rebuilt, False if it can be skipped.
        """
        current_hash = self._compute_hash(task_description, existing_content)
        cached_hash = self._cache.get(filepath)

        if cached_hash == current_hash:
            logger.info(f"Skipping {filepath} (cached)")
            return False

        return True

    def mark_built(
        self,
        filepath: str,
        task_description: str,
        existing_content: str = "",
    ) -> None:
        """
        Mark a file as successfully built.

        Args:
            filepath: Path to the file.
            task_description: The task description used.
            existing_content: Content at build time.
        """
        current_hash = self._compute_hash(task_description, existing_content)
        self._cache[filepath] = current_hash
        self._save_cache()

    def invalidate(self, filepath: str) -> None:
        """
        Invalidate the cache for a specific file.

        Args:
            filepath: Path to the file to invalidate.
        """
        if filepath in self._cache:
            del self._cache[filepath]
            self._save_cache()
            logger.debug(f"Invalidated cache for {filepath}")

    def invalidate_all(self) -> None:
        """Clear the entire cache."""
        self._cache = {}
        self._save_cache()
        logger.info("Cleared all cached hashes")

    def get_cached_files(self) -> list[str]:
        """Get list of all cached file paths."""
        return list(self._cache.keys())

    def get_stats(self) -> dict:
        """Get cache statistics."""
        return {
            "cached_files": len(self._cache),
            "cache_file": str(self.cache_file),
            "cache_size_bytes": self.cache_file.stat().st_size if self.cache_file.exists() else 0,
        }


# Global cache instance
_hash_cache: FileHashCache | None = None


def get_hash_cache() -> FileHashCache:
    """Get or create the global hash cache instance."""
    global _hash_cache
    if _hash_cache is None:
        _hash_cache = FileHashCache()
    return _hash_cache


def should_rebuild_file(
    filepath: str,
    task_description: str,
    existing_content: str = "",
) -> bool:
    """
    Convenience function to check if a file needs rebuilding.

    Args:
        filepath: Path to the file.
        task_description: The task description.
        existing_content: Current file content.

    Returns:
        True if rebuild needed, False if can be skipped.
    """
    return get_hash_cache().should_rebuild(filepath, task_description, existing_content)


def mark_file_built(
    filepath: str,
    task_description: str,
    existing_content: str = "",
) -> None:
    """
    Convenience function to mark a file as built.

    Args:
        filepath: Path to the file.
        task_description: The task description used.
        existing_content: Content at build time.
    """
    get_hash_cache().mark_built(filepath, task_description, existing_content)


def clear_build_cache() -> None:
    """Clear all cached build hashes."""
    get_hash_cache().invalidate_all()
