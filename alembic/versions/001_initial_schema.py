"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2026-02-16

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Users table
    op.create_table(
        'users',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('username', sa.String(255), nullable=True),
        sa.Column('first_name', sa.String(255), nullable=True),
        sa.Column('lang', sa.String(5), server_default='uz'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('is_banned_global', sa.Boolean(), server_default='false'),
        sa.PrimaryKeyConstraint('user_id')
    )

    # Chats table
    op.create_table(
        'chats',
        sa.Column('chat_id', sa.BigInteger(), nullable=False),
        sa.Column('type', sa.String(20)),
        sa.Column('title', sa.String(255)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('chat_id')
    )

    # Chat members table
    op.create_table(
        'chat_members',
        sa.Column('chat_id', sa.BigInteger(), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('role', sa.String(20), server_default='user'),
        sa.Column('joined_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.chat_id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('chat_id', 'user_id')
    )

    # Tariffs table
    op.create_table(
        'tariffs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('price', sa.Integer(), nullable=False),
        sa.Column('duration_days', sa.Integer(), nullable=False),
        sa.Column('limits_json', postgresql.JSON(), server_default='{}'),
        sa.PrimaryKeyConstraint('id')
    )

    # Subscriptions table
    op.create_table(
        'subscriptions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.BigInteger()),
        sa.Column('chat_id', sa.BigInteger(), nullable=True),
        sa.Column('tariff_id', sa.Integer()),
        sa.Column('status', sa.String(20), server_default='active'),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.chat_id']),
        sa.ForeignKeyConstraint(['tariff_id'], ['tariffs.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_subscriptions_user', 'subscriptions', ['user_id', 'status'])

    # Payments table
    op.create_table(
        'payments',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('provider', sa.String(30), nullable=False),
        sa.Column('external_id', sa.String(255)),
        sa.Column('user_id', sa.BigInteger()),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('currency', sa.String(10), nullable=False),
        sa.Column('status', sa.String(20), server_default='pending'),
        sa.Column('payload_json', postgresql.JSON(), server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_payments_user', 'payments', ['user_id', sa.text('created_at DESC')])
    op.create_index('idx_payments_unique', 'payments', ['provider', 'external_id'], unique=True)

    # Entitlements table
    op.create_table(
        'entitlements',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.BigInteger()),
        sa.Column('key', sa.String(50), nullable=False),
        sa.Column('value', sa.String(255)),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_entitlements_unique', 'entitlements', ['user_id', 'key'], unique=True)

    # Wallets table
    op.create_table(
        'wallets',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('balance', sa.Integer(), server_default='0'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('user_id')
    )

    # Wallet ledger table
    op.create_table(
        'wallet_ledger',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.BigInteger()),
        sa.Column('delta', sa.Integer(), nullable=False),
        sa.Column('reason', sa.String(50), nullable=False),
        sa.Column('meta_json', postgresql.JSON(), server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_wallet_ledger_user', 'wallet_ledger', ['user_id', sa.text('created_at DESC')])

    # Patrol rules table
    op.create_table(
        'patrol_rules',
        sa.Column('chat_id', sa.BigInteger(), nullable=False),
        sa.Column('enabled', sa.Boolean(), server_default='false'),
        sa.Column('flood_limit', sa.Integer(), server_default='5'),
        sa.Column('flood_seconds', sa.Integer(), server_default='10'),
        sa.Column('link_policy', sa.String(20), server_default='deny'),
        sa.Column('captcha_enabled', sa.Boolean(), server_default='true'),
        sa.Column('keywords_json', postgresql.JSON(), server_default='[]'),
        sa.Column('whitelist_json', postgresql.JSON(), server_default='[]'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.chat_id']),
        sa.PrimaryKeyConstraint('chat_id')
    )

    # Warnings table
    op.create_table(
        'warnings',
        sa.Column('chat_id', sa.BigInteger(), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('count', sa.Integer(), server_default='0'),
        sa.Column('last_warn_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.chat_id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('chat_id', 'user_id')
    )
    op.create_index('idx_warnings_chat', 'warnings', ['chat_id', sa.text('count DESC')])

    # Punishments table
    op.create_table(
        'punishments',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('chat_id', sa.BigInteger()),
        sa.Column('user_id', sa.BigInteger()),
        sa.Column('type', sa.String(20), nullable=False),
        sa.Column('reason', sa.Text()),
        sa.Column('until_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.chat_id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_punishments_chat', 'punishments', ['chat_id', sa.text('created_at DESC')])

    # Game sessions table
    op.create_table(
        'game_sessions',
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('chat_id', sa.BigInteger()),
        sa.Column('game_type', sa.String(20), nullable=False),
        sa.Column('status', sa.String(20), server_default='lobby'),
        sa.Column('state_json', postgresql.JSON(), server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.chat_id']),
        sa.PrimaryKeyConstraint('session_id')
    )
    op.create_index('idx_game_sessions_chat_status', 'game_sessions', ['chat_id', 'status'])
    op.create_index('idx_game_sessions_type_status', 'game_sessions', ['game_type', 'status'])

    # Game players table
    op.create_table(
        'game_players',
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('seat', sa.Integer()),
        sa.Column('role', sa.String(30)),
        sa.Column('state', sa.String(20), server_default='alive'),
        sa.Column('joined_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('left_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['session_id'], ['game_sessions.session_id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('session_id', 'user_id')
    )
    op.create_index('idx_game_players_session_seat', 'game_players', ['session_id', 'seat'])

    # Game events table
    op.create_table(
        'game_events',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True)),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('payload_json', postgresql.JSON(), server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['session_id'], ['game_sessions.session_id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_game_events_session', 'game_events', ['session_id', sa.text('created_at DESC')])

    # Stats table
    op.create_table(
        'stats',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('game_type', sa.String(20), nullable=False),
        sa.Column('games_played', sa.Integer(), server_default='0'),
        sa.Column('wins', sa.Integer(), server_default='0'),
        sa.Column('losses', sa.Integer(), server_default='0'),
        sa.Column('points', sa.Integer(), server_default='0'),
        sa.Column('rating', sa.Integer(), server_default='1000'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('user_id', 'game_type')
    )
    op.create_index('idx_stats_rating', 'stats', ['game_type', sa.text('rating DESC')])


def downgrade() -> None:
    op.drop_table('stats')
    op.drop_table('game_events')
    op.drop_table('game_players')
    op.drop_table('game_sessions')
    op.drop_table('punishments')
    op.drop_table('warnings')
    op.drop_table('patrol_rules')
    op.drop_table('wallet_ledger')
    op.drop_table('wallets')
    op.drop_table('entitlements')
    op.drop_table('payments')
    op.drop_table('subscriptions')
    op.drop_table('tariffs')
    op.drop_table('chat_members')
    op.drop_table('chats')
    op.drop_table('users')
