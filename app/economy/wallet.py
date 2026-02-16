"""Wallet operations."""

from typing import Optional
from app.db.repositories.economy_repo import EconomyRepository
from app.db.database import async_session_maker
import logging

logger = logging.getLogger(__name__)


class WalletManager:
    """Wallet manager for coin operations."""
    
    @staticmethod
    async def add_coins(user_id: int, amount: int, reason: str, meta: Optional[dict] = None) -> int:
        """
        Add coins to user wallet.
        
        Returns new balance.
        """
        async with async_session_maker() as session:
            economy_repo = EconomyRepository(session)
            new_balance = await economy_repo.add_coins(user_id, amount, reason, meta)
            logger.info(f"Added {amount} coins to user {user_id}. Reason: {reason}")
            return new_balance
    
    @staticmethod
    async def deduct_coins(user_id: int, amount: int, reason: str, meta: Optional[dict] = None) -> Optional[int]:
        """
        Deduct coins from user wallet.
        
        Returns new balance or None if insufficient.
        """
        async with async_session_maker() as session:
            economy_repo = EconomyRepository(session)
            new_balance = await economy_repo.deduct_coins(user_id, amount, reason, meta)
            
            if new_balance is not None:
                logger.info(f"Deducted {amount} coins from user {user_id}. Reason: {reason}")
            else:
                logger.warning(f"Failed to deduct {amount} coins from user {user_id} - insufficient balance")
            
            return new_balance
    
    @staticmethod
    async def get_balance(user_id: int) -> int:
        """Get user coin balance."""
        async with async_session_maker() as session:
            economy_repo = EconomyRepository(session)
            return await economy_repo.get_balance(user_id)


# Global wallet manager
wallet_manager = WalletManager()
