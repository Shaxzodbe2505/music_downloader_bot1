# bot/models/download_history.py
from datetime import datetime
from typing import List


class DownloadHistory:
    """Track user download history."""

    async def add_download(self, user_id: int, title: str, url: str, format: str):
        """Record a download."""
        key = f"history:{user_id}"
        data = {
            "title": title,
            "url": url,
            "format": format,
            "timestamp": datetime.utcnow().isoformat()
        }
        # Add to Redis list with expiry
        await redis.lpush(key, json.dumps(data))
        await redis.ltrim(key, 0, 49)  # Keep last 50
        await redis.expire(key, 2592000)  # 30 days

    async def get_history(self, user_id: int) -> List[dict]:
        """Get user's download history."""
        key = f"history:{user_id}"
        items = await redis.lrange(key, 0, -1)
        return [json.loads(item) for item in items]