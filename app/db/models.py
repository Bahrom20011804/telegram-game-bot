"""Database models for all tables."""

from sqlalchemy import (
    Column, BigInteger, String, Integer, Boolean, 
    DateTime, Text, ForeignKey, Index, JSON, UUID
)
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid
from app.db.database import Base


class User(Base):
    """Users table."""
    __tablename__ = "users"

    user_id = Column(BigInteger, primary_key=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    lang = Column(String(5), default="uz")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_banned_global = Column(Boolean, default=False)


class Chat(Base):
    """Chats table."""
    __tablename__ = "chats"

    chat_id = Column(BigInteger, primary_key=True)
    type = Column(String(20))
    title = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ChatMember(Base):
    """Chat members table."""
    __tablename__ = "chat_members"

    chat_id = Column(BigInteger, ForeignKey("chats.chat_id"), primary_key=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"), primary_key=True)
    role = Column(String(20), default="user")
    joined_at = Column(DateTime(timezone=True), server_default=func.now())


class Tariff(Base):
    """Tariffs table."""
    __tablename__ = "tariffs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    price = Column(Integer, nullable=False)
    duration_days = Column(Integer, nullable=False)
    limits_json = Column(JSON, default={})


class Subscription(Base):
    """Subscriptions table."""
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    chat_id = Column(BigInteger, ForeignKey("chats.chat_id"), nullable=True)
    tariff_id = Column(Integer, ForeignKey("tariffs.id"))
    status = Column(String(20), default="active")
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)


Index("idx_subscriptions_user", Subscription.user_id, Subscription.status)


class Payment(Base):
    """Payments table."""
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    provider = Column(String(30), nullable=False)
    external_id = Column(String(255))
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    amount = Column(Integer, nullable=False)
    currency = Column(String(10), nullable=False)
    status = Column(String(20), default="pending")
    payload_json = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())


Index("idx_payments_user", Payment.user_id, Payment.created_at.desc())
Index("idx_payments_unique", Payment.provider, Payment.external_id, unique=True)


class Entitlement(Base):
    """Entitlements table."""
    __tablename__ = "entitlements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    key = Column(String(50), nullable=False)
    value = Column(String(255))
    expires_at = Column(DateTime(timezone=True), nullable=True)


Index("idx_entitlements_unique", Entitlement.user_id, Entitlement.key, unique=True)


class Wallet(Base):
    """Wallets table."""
    __tablename__ = "wallets"

    user_id = Column(BigInteger, ForeignKey("users.user_id"), primary_key=True)
    balance = Column(Integer, default=0)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class WalletLedger(Base):
    """Wallet ledger table for audit trail."""
    __tablename__ = "wallet_ledger"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    delta = Column(Integer, nullable=False)
    reason = Column(String(50), nullable=False)
    meta_json = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())


Index("idx_wallet_ledger_user", WalletLedger.user_id, WalletLedger.created_at.desc())


class PatrolRule(Base):
    """Patrol rules per chat."""
    __tablename__ = "patrol_rules"

    chat_id = Column(BigInteger, ForeignKey("chats.chat_id"), primary_key=True)
    enabled = Column(Boolean, default=False)
    flood_limit = Column(Integer, default=5)
    flood_seconds = Column(Integer, default=10)
    link_policy = Column(String(20), default="deny")
    captcha_enabled = Column(Boolean, default=True)
    keywords_json = Column(JSON, default=[])
    whitelist_json = Column(JSON, default=[])
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Warning(Base):
    """Warnings table."""
    __tablename__ = "warnings"

    chat_id = Column(BigInteger, ForeignKey("chats.chat_id"), primary_key=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"), primary_key=True)
    count = Column(Integer, default=0)
    last_warn_at = Column(DateTime(timezone=True), server_default=func.now())


Index("idx_warnings_chat", Warning.chat_id, Warning.count.desc())


class Punishment(Base):
    """Punishments table."""
    __tablename__ = "punishments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(BigInteger, ForeignKey("chats.chat_id"))
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    type = Column(String(20), nullable=False)
    reason = Column(Text)
    until_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


Index("idx_punishments_chat", Punishment.chat_id, Punishment.created_at.desc())


class GameSession(Base):
    """Game sessions table."""
    __tablename__ = "game_sessions"

    session_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chat_id = Column(BigInteger, ForeignKey("chats.chat_id"))
    game_type = Column(String(20), nullable=False)
    status = Column(String(20), default="lobby")
    state_json = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


Index("idx_game_sessions_chat_status", GameSession.chat_id, GameSession.status)
Index("idx_game_sessions_type_status", GameSession.game_type, GameSession.status)


class GamePlayer(Base):
    """Game players table."""
    __tablename__ = "game_players"

    session_id = Column(PG_UUID(as_uuid=True), ForeignKey("game_sessions.session_id"), primary_key=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"), primary_key=True)
    seat = Column(Integer)
    role = Column(String(30))
    state = Column(String(20), default="alive")
    joined_at = Column(DateTime(timezone=True), server_default=func.now())
    left_at = Column(DateTime(timezone=True), nullable=True)


Index("idx_game_players_session_seat", GamePlayer.session_id, GamePlayer.seat)


class GameEvent(Base):
    """Game events table for audit."""
    __tablename__ = "game_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(PG_UUID(as_uuid=True), ForeignKey("game_sessions.session_id"))
    type = Column(String(50), nullable=False)
    payload_json = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())


Index("idx_game_events_session", GameEvent.session_id, GameEvent.created_at.desc())


class Stat(Base):
    """Stats table."""
    __tablename__ = "stats"

    user_id = Column(BigInteger, ForeignKey("users.user_id"), primary_key=True)
    game_type = Column(String(20), primary_key=True)
    games_played = Column(Integer, default=0)
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    points = Column(Integer, default=0)
    rating = Column(Integer, default=1000)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


Index("idx_stats_rating", Stat.game_type, Stat.rating.desc())
