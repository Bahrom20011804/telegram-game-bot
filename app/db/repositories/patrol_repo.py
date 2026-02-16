"""Patrol repository for moderation operations."""

from typing import Optional, Dict, Any
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import PatrolRule, Warning, Punishment
from datetime import datetime


class PatrolRepository:
    """Repository for patrol operations."""

    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session

    async def get_patrol_rules(self, chat_id: int) -> Dict[str, Any]:
        """Get patrol rules for chat."""
        result = await self.session.execute(
            select(PatrolRule).where(PatrolRule.chat_id == chat_id)
        )
        rules = result.scalar_one_or_none()
        
        if not rules:
            # Create default rules
            rules = PatrolRule(chat_id=chat_id)
            self.session.add(rules)
            await self.session.commit()
            await self.session.refresh(rules)
        
        return {
            "chat_id": rules.chat_id,
            "enabled": rules.enabled,
            "flood_limit": rules.flood_limit,
            "flood_seconds": rules.flood_seconds,
            "link_policy": rules.link_policy,
            "captcha_enabled": rules.captcha_enabled,
            "keywords_json": rules.keywords_json,
            "whitelist_json": rules.whitelist_json
        }

    async def update_patrol_rules(self, chat_id: int, **kwargs) -> bool:
        """Update patrol rules."""
        await self.session.execute(
            update(PatrolRule)
            .where(PatrolRule.chat_id == chat_id)
            .values(**kwargs)
        )
        await self.session.commit()
        return True

    async def add_warning(self, chat_id: int, user_id: int) -> int:
        """Add warning to user and return new count."""
        result = await self.session.execute(
            select(Warning).where(
                Warning.chat_id == chat_id,
                Warning.user_id == user_id
            )
        )
        warning = result.scalar_one_or_none()
        
        if warning:
            new_count = warning.count + 1
            await self.session.execute(
                update(Warning)
                .where(
                    Warning.chat_id == chat_id,
                    Warning.user_id == user_id
                )
                .values(count=new_count, last_warn_at=datetime.utcnow())
            )
        else:
            warning = Warning(
                chat_id=chat_id,
                user_id=user_id,
                count=1
            )
            self.session.add(warning)
            new_count = 1
        
        await self.session.commit()
        return new_count

    async def get_warning_count(self, chat_id: int, user_id: int) -> int:
        """Get warning count for user."""
        result = await self.session.execute(
            select(Warning.count).where(
                Warning.chat_id == chat_id,
                Warning.user_id == user_id
            )
        )
        count = result.scalar_one_or_none()
        return count if count else 0

    async def reset_warnings(self, chat_id: int, user_id: int) -> bool:
        """Reset user warnings."""
        await self.session.execute(
            update(Warning)
            .where(
                Warning.chat_id == chat_id,
                Warning.user_id == user_id
            )
            .values(count=0)
        )
        await self.session.commit()
        return True

    async def add_punishment(
        self,
        chat_id: int,
        user_id: int,
        punishment_type: str,
        reason: Optional[str] = None,
        until_at: Optional[datetime] = None
    ) -> bool:
        """Add punishment record."""
        punishment = Punishment(
            chat_id=chat_id,
            user_id=user_id,
            type=punishment_type,
            reason=reason,
            until_at=until_at
        )
        self.session.add(punishment)
        await self.session.commit()
        return True
