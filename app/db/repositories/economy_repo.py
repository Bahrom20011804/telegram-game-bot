"""Economy repository for wallet and ledger operations."""

from typing import Optional, Dict, Any
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import Wallet, WalletLedger


class EconomyRepository:
    """Repository for economy operations."""

    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session

    async def get_wallet(self, user_id: int) -> Dict[str, Any]:
        """Get user wallet or create if doesn't exist."""
        result = await self.session.execute(
            select(Wallet).where(Wallet.user_id == user_id)
        )
        wallet = result.scalar_one_or_none()
        
        if not wallet:
            wallet = Wallet(user_id=user_id, balance=0)
            self.session.add(wallet)
            await self.session.commit()
            await self.session.refresh(wallet)
        
        return {
            "user_id": wallet.user_id,
            "balance": wallet.balance,
            "updated_at": wallet.updated_at
        }

    async def add_coins(
        self,
        user_id: int,
        amount: int,
        reason: str,
        meta: Optional[Dict] = None
    ) -> int:
        """
        Add coins to user wallet atomically.
        
        Returns new balance.
        """
        # Get or create wallet
        await self.get_wallet(user_id)
        
        # Update balance
        await self.session.execute(
            update(Wallet)
            .where(Wallet.user_id == user_id)
            .values(balance=Wallet.balance + amount)
        )
        
        # Add ledger entry
        ledger_entry = WalletLedger(
            user_id=user_id,
            delta=amount,
            reason=reason,
            meta_json=meta or {}
        )
        self.session.add(ledger_entry)
        
        await self.session.commit()
        
        # Get new balance
        wallet = await self.get_wallet(user_id)
        return wallet["balance"]

    async def deduct_coins(
        self,
        user_id: int,
        amount: int,
        reason: str,
        meta: Optional[Dict] = None
    ) -> Optional[int]:
        """
        Deduct coins from user wallet if sufficient balance.
        
        Returns new balance or None if insufficient.
        """
        wallet = await self.get_wallet(user_id)
        
        if wallet["balance"] < amount:
            return None
        
        return await self.add_coins(user_id, -amount, reason, meta)

    async def get_balance(self, user_id: int) -> int:
        """Get user coin balance."""
        wallet = await self.get_wallet(user_id)
        return wallet["balance"]
