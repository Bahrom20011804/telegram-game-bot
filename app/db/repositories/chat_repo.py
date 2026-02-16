"""Chat repository for chat and member operations."""

from typing import Optional, Dict, Any, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import Chat, ChatMember


class ChatRepository:
    """Repository for chat operations."""

    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session

    async def get_or_create_chat(
        self,
        chat_id: int,
        chat_type: str,
        title: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get existing chat or create new one."""
        result = await self.session.execute(
            select(Chat).where(Chat.chat_id == chat_id)
        )
        chat = result.scalar_one_or_none()
        
        if not chat:
            chat = Chat(
                chat_id=chat_id,
                type=chat_type,
                title=title
            )
            self.session.add(chat)
            await self.session.commit()
            await self.session.refresh(chat)
        
        return {
            "chat_id": chat.chat_id,
            "type": chat.type,
            "title": chat.title,
            "created_at": chat.created_at
        }

    async def add_member(
        self,
        chat_id: int,
        user_id: int,
        role: str = "user"
    ) -> bool:
        """Add member to chat."""
        # Check if member already exists
        result = await self.session.execute(
            select(ChatMember).where(
                ChatMember.chat_id == chat_id,
                ChatMember.user_id == user_id
            )
        )
        existing = result.scalar_one_or_none()
        
        if not existing:
            member = ChatMember(
                chat_id=chat_id,
                user_id=user_id,
                role=role
            )
            self.session.add(member)
            await self.session.commit()
        
        return True

    async def get_member_role(self, chat_id: int, user_id: int) -> Optional[str]:
        """Get member role in chat."""
        result = await self.session.execute(
            select(ChatMember.role).where(
                ChatMember.chat_id == chat_id,
                ChatMember.user_id == user_id
            )
        )
        role = result.scalar_one_or_none()
        return role
