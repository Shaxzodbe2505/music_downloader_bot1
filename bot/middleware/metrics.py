# bot/middleware/metrics.py
"""Metrics middleware for tracking bot usage."""
import logging
from typing import Callable, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

logger = logging.getLogger(__name__)


class MetricsMiddleware(BaseMiddleware):
    """Middleware for collecting bot metrics."""

    async def __call__(
        self,
        handler: Callable[[Any], Awaitable[Any]],
        event: Any,
        data: dict[str, Any],
    ) -> Any:
        """Process event through middleware."""
        if isinstance(event, Message):
            user_id = event.from_user.id
            logger.debug(f"Message from user {user_id}: {event.text[:50] if event.text else 'no text'}")
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id
            logger.debug(f"Callback from user {user_id}: {event.data}")

        return await handler(event, data)