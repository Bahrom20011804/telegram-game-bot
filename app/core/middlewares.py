"""aiogram middlewares for i18n, rate limiting, and permissions."""

from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject
from app.core.i18n import i18n
from app.core.rate_limit import RateLimiter
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class I18nMiddleware(BaseMiddleware):
    """Middleware to set user language in context."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Set user language from DB or default."""
        user = None
        
        if isinstance(event, Message):
            user = event.from_user
        elif isinstance(event, CallbackQuery):
            user = event.from_user
        
        # Default language
        lang = "uz"
        
        if user:
            # Get user language from database
            user_repo = data.get("user_repo")
            if user_repo:
                try:
                    db_user = await user_repo.get_user(user.id)
                    if db_user:
                        lang = db_user.get("lang", "uz")
                except Exception as e:
                    logger.warning(f"Failed to get user language: {e}")
        
        # Add i18n function to data
        data["lang"] = lang
        data["i18n"] = lambda key, **kwargs: i18n.get(key, lang, **kwargs)
        
        return await handler(event, data)


class RateLimitMiddleware(BaseMiddleware):
    """Middleware for rate limiting."""

    def __init__(self, rate_limiter: RateLimiter):
        """Initialize with rate limiter."""
        super().__init__()
        self.rate_limiter = rate_limiter

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Check rate limits before processing."""
        user = None
        chat_id = None
        
        if isinstance(event, Message):
            user = event.from_user
            chat_id = event.chat.id if event.chat else None
        elif isinstance(event, CallbackQuery):
            user = event.from_user
            chat_id = event.message.chat.id if event.message and event.message.chat else None
        
        if user and chat_id:
            # Rate limit key
            key = f"user:{user.id}:chat:{chat_id}"
            
            # Check rate limit (5 messages per 10 seconds)
            allowed, wait_time = await self.rate_limiter.check_rate_limit(key, limit=5, window=10)
            
            if not allowed and wait_time:
                # User is rate limited
                if isinstance(event, Message):
                    _i18n = data.get("i18n", lambda k, **kw: k)
                    await event.answer(
                        _i18n("core.error.rate_limited", seconds=wait_time)
                    )
                return  # Don't process the event
        
        return await handler(event, data)


class PermissionMiddleware(BaseMiddleware):
    """Middleware to add permission checker to context."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Add permission helpers to data."""
        user = None
        
        if isinstance(event, Message):
            user = event.from_user
        elif isinstance(event, CallbackQuery):
            user = event.from_user
        
        if user:
            data["is_bot_owner"] = user.id == settings.ADMIN_USER_ID
        else:
            data["is_bot_owner"] = False
        
        return await handler(event, data)
