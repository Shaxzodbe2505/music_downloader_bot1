# bot/middleware/rate_limit.py
import time
import logging
from typing import Callable, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from bot.config.settings import settings
from bot.config.constants import MESSAGES

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseMiddleware):
    """Rate limiting middleware using in-memory storage."""

    def __init__(self):
        super().__init__()
        self.requests = {}

    async def __call__(
            self,
            handler: Callable[[Any], Awaitable[Any]],
            event: Any,
            data: dict[str, Any],
    ) -> Any:
        user_id = None

        if isinstance(event, Message):
            user_id = event.from_user.id
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id

        if user_id:
            now = time.time()
            window_start = now - settings.RATE_LIMIT_WINDOW

            # Initialize user requests list if needed
            if user_id not in self.requests:
                self.requests[user_id] = []

            # Remove old requests outside the window
            self.requests[user_id] = [
                req_time for req_time in self.requests[user_id]
                if req_time > window_start
            ]

            # Check rate limit
            if len(self.requests[user_id]) >= settings.RATE_LIMIT_REQUESTS:
                if isinstance(event, Message):
                    await event.answer(MESSAGES["rate_limited"])
                elif isinstance(event, CallbackQuery):
                    await event.answer(MESSAGES["rate_limited"], show_alert=True)
                return

            # Record this request
            self.requests[user_id].append(now)

        return await handler(event, data)