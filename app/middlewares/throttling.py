"""
Anti-flood throttling middleware.
Simple in-memory rate limiter using cachetools TTLCache.
For multi-instance deployments replace TTLCache with a Redis-backed solution.
"""
import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from cachetools import TTLCache

logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    """
    Drops messages from a user who sends too fast.
    ``rate_limit`` — minimum seconds between accepted messages per user.
    """

    def __init__(self, rate_limit: float = 0.5) -> None:
        self.rate_limit = rate_limit
        # key = user_id, value = True; entry expires after rate_limit seconds
        self._cache: TTLCache = TTLCache(maxsize=10_000, ttl=rate_limit)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        if user_id in self._cache:
            logger.debug("Throttled user %s", user_id)
            return  # silently drop the update

        self._cache[user_id] = True
        return await handler(event, data)
