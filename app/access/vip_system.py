"""VIP system for subscription management."""

from datetime import datetime, timedelta
from typing import Optional
from app.db.database import async_session_maker
from sqlalchemy import select
from app.db.models import Subscription
import logging

logger = logging.getLogger(__name__)


class VIPSystem:
    """VIP subscription system."""
    
    @staticmethod
    async def is_vip(user_id: int) -> bool:
        """Check if user has active VIP subscription."""
        async with async_session_maker() as session:
            result = await session.execute(
                select(Subscription).where(
                    Subscription.user_id == user_id,
                    Subscription.status == "active",
                    Subscription.expires_at > datetime.utcnow()
                )
            )
            subscription = result.scalar_one_or_none()
            return subscription is not None
    
    @staticmethod
    async def get_vip_expiry(user_id: int) -> Optional[datetime]:
        """Get VIP expiry date."""
        async with async_session_maker() as session:
            result = await session.execute(
                select(Subscription.expires_at).where(
                    Subscription.user_id == user_id,
                    Subscription.status == "active",
                    Subscription.expires_at > datetime.utcnow()
                )
            )
            expiry = result.scalar_one_or_none()
            return expiry
    
    @staticmethod
    async def grant_vip(user_id: int, days: int = 30, tariff_id: int = 1) -> bool:
        """Grant VIP subscription to user."""
        async with async_session_maker() as session:
            # Check existing subscription
            result = await session.execute(
                select(Subscription).where(
                    Subscription.user_id == user_id,
                    Subscription.status == "active"
                )
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                # Extend existing subscription
                existing.expires_at = existing.expires_at + timedelta(days=days)
            else:
                # Create new subscription
                subscription = Subscription(
                    user_id=user_id,
                    tariff_id=tariff_id,
                    status="active",
                    expires_at=datetime.utcnow() + timedelta(days=days)
                )
                session.add(subscription)
            
            await session.commit()
            logger.info(f"Granted VIP to user {user_id} for {days} days")
            return True


# Global VIP system instance
vip_system = VIPSystem()
