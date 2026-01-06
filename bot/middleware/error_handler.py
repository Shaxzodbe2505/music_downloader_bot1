
# bot/middleware/error_handler.py
import logging
import traceback
from typing import Callable, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from bot.config.constants import MESSAGES

logger = logging.getLogger(__name__)


class ErrorHandlerMiddleware(BaseMiddleware):
    """Global error handling middleware."""

    async def __call__(
        self,
        handler: Callable[[Any], Awaitable[Any]],
        event: Any,
        data: dict[str, Any],
    ) -> Any:
        try:
            return await handler(event, data)
        except Exception as e:
            logger.error(f"Error processing event: {e}")
            logger.error(traceback.format_exc())

            try:
                if isinstance(event, Message):
                    await event.answer(MESSAGES["error_generic"])
                elif isinstance(event, CallbackQuery):
                    await event.answer(MESSAGES["error_generic"], show_alert=True)
            except Exception as send_error:
                logger.error(f"Error sending error message: {send_error}")