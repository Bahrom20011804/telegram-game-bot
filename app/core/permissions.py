"""Permission system for role-based access control."""

from enum import Enum
from typing import Optional
from aiogram.types import Message, CallbackQuery


class Role(str, Enum):
    """User roles in chat."""
    OWNER = "owner"
    ADMIN = "admin"
    MODERATOR = "mod"
    USER = "user"


class PermissionChecker:
    """Check user permissions in chats."""

    @staticmethod
    async def get_user_role(event: Message | CallbackQuery, user_id: int, chat_id: int) -> Role:
        """Get user role in chat."""
        try:
            if isinstance(event, CallbackQuery):
                bot = event.bot
            else:
                bot = event.bot
            
            member = await bot.get_chat_member(chat_id, user_id)
            
            if member.status == "creator":
                return Role.OWNER
            elif member.status == "administrator":
                return Role.ADMIN
            else:
                return Role.USER
        except Exception:
            return Role.USER

    @staticmethod
    async def is_admin(event: Message | CallbackQuery, user_id: int, chat_id: int) -> bool:
        """Check if user is admin or owner."""
        role = await PermissionChecker.get_user_role(event, user_id, chat_id)
        return role in [Role.OWNER, Role.ADMIN]

    @staticmethod
    async def is_owner(event: Message | CallbackQuery, user_id: int, chat_id: int) -> bool:
        """Check if user is chat owner."""
        role = await PermissionChecker.get_user_role(event, user_id, chat_id)
        return role == Role.OWNER

    @staticmethod
    def is_bot_owner(user_id: int, admin_user_id: int) -> bool:
        """Check if user is bot owner."""
        return user_id == admin_user_id


# Global permission checker instance
permissions = PermissionChecker()
