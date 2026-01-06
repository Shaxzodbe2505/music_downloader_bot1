# bot/utils/search_cache.py
"""In-memory cache for search results pagination."""
import hashlib
from typing import Optional


class SearchCache:
    """
    Simple in-memory cache for storing search results by a stable ID (derived from query).
    Structure:
        id -> {
            "query": str,
            "results": list[dict]
        }
    """

    def __init__(self):
        self._cache: dict[str, dict] = {}

    def _make_id(self, query: str) -> str:
        return hashlib.md5(query.encode("utf-8")).hexdigest()[:8]

    def store(self, query: str, results: list[dict]) -> str:
        qid = self._make_id(query)
        self._cache[qid] = {"query": query, "results": results}
        return qid

    def get(self, qid: str) -> Optional[dict]:
        return self._cache.get(qid)

    def clear(self):
        self._cache.clear()


# Global instance
search_cache = SearchCache()
