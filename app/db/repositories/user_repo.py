"""User repository for user operations."""

from typing import Optional, Dict, Any
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import User


class UserRepository:
    """Repository for user operations."""

    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session

    async def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user by ID."""
        result = await self.session.execute(
            select(User).where(User.user_id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if user:
            return {
                "user_id": user.user_id,
                "username": user.username,
                "first_name": user.first_name,
                "lang": user.lang,
                "created_at": user.created_at,
                "is_banned_global": user.is_banned_global
            }
        return None

    async def create_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        lang: str = "uz"
    ) -> Dict[str, Any]:
        """Create a new user."""
        user = User(
            user_id=user_id,
            username=username,
            first_name=first_name,
            lang=lang
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        
        return {
            "user_id": user.user_id,
            "username": user.username,
            "first_name": user.first_name,
            "lang": user.lang,
            "created_at": user.created_at,
            "is_banned_global": user.is_banned_global
        }

    async def get_or_create_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        lang: str = "uz"
    ) -> Dict[str, Any]:
        """Get existing user or create new one."""
        user = await self.get_user(user_id)
        if not user:
            user = await self.create_user(user_id, username, first_name, lang)
        return user

    async def update_language(self, user_id: int, lang: str) -> bool:
        """Update user language."""
        await self.session.execute(
            update(User)
            .where(User.user_id == user_id)
            .values(lang=lang)
        )
        await self.session.commit()
        return True

    async def ban_user(self, user_id: int) -> bool:
        """Ban user globally."""
        await self.session.execute(
            update(User)
            .where(User.user_id == user_id)
            .values(is_banned_global=True)
        )
        await self.session.commit()
        return True

    async def unban_user(self, user_id: int) -> bool:
        """Unban user globally."""
        await self.session.execute(
            update(User)
            .where(User.user_id == user_id)
            .values(is_banned_global=False)
        )
        await self.session.commit()
        return True

    async def count_users(self) -> int:
        """Count total users."""
        from sqlalchemy import func
        result = await self.session.execute(
            select(func.count(User.user_id))
        )
        return result.scalar_one()
