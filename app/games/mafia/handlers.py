"""Mafia game handlers for commands and callbacks."""

import asyncio
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.games.mafia.engine import MafiaEngine
from app.games.mafia.states import GameState
from app.games.mafia.roles import RoleType
from app.core.session_manager import SessionManager
from app.core.scheduler import scheduler
from app.db.redis import redis_manager
from app.db.repositories.user_repo import UserRepository
from app.db.repositories.economy_repo import EconomyRepository
from app.db.database import async_session_maker
from app.common.keyboards import create_lobby_keyboard
import logging

logger = logging.getLogger(__name__)

router = Router()


def create_mafia_keyboard(session_id: str, player_count: int, max_players: int) -> InlineKeyboardBuilder:
    """Create Mafia lobby keyboard."""
    builder = InlineKeyboardBuilder()
    builder.button(text=f"🎮 Join ({player_count}/{max_players})", callback_data=f"mafia_join:{session_id}")
    builder.button(text="🚪 Leave", callback_data=f"mafia_leave:{session_id}")
    if player_count >= MafiaEngine.MIN_PLAYERS:
        builder.button(text="▶️ Start", callback_data=f"mafia_start:{session_id}")
    builder.button(text="❌ Cancel", callback_data=f"mafia_cancel:{session_id}")
    builder.adjust(2, 2)
    return builder


@router.message(Command("mafia"))
async def cmd_mafia(message: Message, i18n: callable, **kwargs):
    """Create Mafia game lobby."""
    if message.chat.type == "private":
        await message.answer(i18n("core.error.dm_required"))
        return
    
    chat_id = message.chat.id
    user = message.from_user
    
    # Create session manager
    session_manager = SessionManager(redis_manager.get_client())
    
    # Check if there's already an active game
    existing_session = await session_manager.get_chat_session(chat_id, "mafia")
    if existing_session:
        await message.answer(i18n("mafia.error.already_in_game"))
        return
    
    # Create new session
    session_id = await session_manager.create_session(chat_id, "mafia")
    
    # Create game engine
    engine = MafiaEngine(session_id, chat_id)
    
    # Add creator as first player
    engine.add_player(user.id, user.username or "", user.first_name)
    
    # Save engine state
    await session_manager.update_session(session_id, engine.get_state_dict())
    
    # Send lobby message
    text = i18n("mafia.lobby.title", count=1, max=MafiaEngine.MAX_PLAYERS)
    keyboard = create_mafia_keyboard(session_id, 1, MafiaEngine.MAX_PLAYERS)
    
    lobby_msg = await message.answer(text, reply_markup=keyboard.as_markup())
    
    # Schedule auto-cancel after timeout
    async def auto_cancel():
        session = await session_manager.get_session(session_id)
        if session and session["state"].get("state") == GameState.LOBBY.value:
            await bot.edit_message_text(
                chat_id=chat_id,
                message_id=lobby_msg.message_id,
                text=i18n("games.lobby.cancelled")
            )
            await session_manager.delete_session(session_id)
    
    await scheduler.schedule(
        f"mafia_lobby_timeout:{session_id}",
        auto_cancel,
        MafiaEngine.LOBBY_TIMEOUT
    )
    
    logger.info(f"Mafia lobby created: {session_id} in chat {chat_id}")


@router.callback_query(F.data.startswith("mafia_join:"))
async def handle_mafia_join(callback: CallbackQuery, i18n: callable, **kwargs):
    """Handle player joining lobby."""
    session_id = callback.data.split(":")[1]
    user = callback.from_user
    
    session_manager = SessionManager(redis_manager.get_client())
    session_data = await session_manager.get_session(session_id)
    
    if not session_data:
        await callback.answer(i18n("mafia.error.game_not_found"), show_alert=True)
        return
    
    # Restore engine
    engine = MafiaEngine.from_state_dict(session_data["state"])
    
    # Try to add player
    if not engine.add_player(user.id, user.username or "", user.first_name):
        if user.id in engine.players:
            await callback.answer(i18n("mafia.error.already_in_game"), show_alert=True)
        else:
            await callback.answer(i18n("mafia.error.lobby_full"), show_alert=True)
        return
    
    # Save state
    await session_manager.update_session(session_id, engine.get_state_dict())
    
    # Update lobby message
    player_count = len(engine.players)
    text = i18n("mafia.lobby.title", count=player_count, max=MafiaEngine.MAX_PLAYERS)
    keyboard = create_mafia_keyboard(session_id, player_count, MafiaEngine.MAX_PLAYERS)
    
    await callback.message.edit_text(text, reply_markup=keyboard.as_markup())
    await callback.answer(i18n("games.lobby.joined", user=user.first_name, count=player_count, max=MafiaEngine.MAX_PLAYERS))


@router.callback_query(F.data.startswith("mafia_leave:"))
async def handle_mafia_leave(callback: CallbackQuery, i18n: callable, **kwargs):
    """Handle player leaving lobby."""
    session_id = callback.data.split(":")[1]
    user_id = callback.from_user.id
    
    session_manager = SessionManager(redis_manager.get_client())
    session_data = await session_manager.get_session(session_id)
    
    if not session_data:
        await callback.answer(i18n("mafia.error.game_not_found"), show_alert=True)
        return
    
    # Restore engine
    engine = MafiaEngine.from_state_dict(session_data["state"])
    
    # Remove player
    if not engine.remove_player(user_id):
        await callback.answer(i18n("mafia.error.not_in_game"), show_alert=True)
        return
    
    # If no players left, cancel game
    if len(engine.players) == 0:
        await callback.message.edit_text(i18n("games.lobby.cancelled"))
        await session_manager.delete_session(session_id)
        await callback.answer()
        return
    
    # Save state
    await session_manager.update_session(session_id, engine.get_state_dict())
    
    # Update lobby message
    player_count = len(engine.players)
    text = i18n("mafia.lobby.title", count=player_count, max=MafiaEngine.MAX_PLAYERS)
    keyboard = create_mafia_keyboard(session_id, player_count, MafiaEngine.MAX_PLAYERS)
    
    await callback.message.edit_text(text, reply_markup=keyboard.as_markup())
    await callback.answer(i18n("games.lobby.left", user=callback.from_user.first_name))


@router.callback_query(F.data.startswith("mafia_start:"))
async def handle_mafia_start(callback: CallbackQuery, i18n: callable, **kwargs):
    """Handle game start."""
    session_id = callback.data.split(":")[1]
    user_id = callback.from_user.id
    
    session_manager = SessionManager(redis_manager.get_client())
    session_data = await session_manager.get_session(session_id)
    
    if not session_data:
        await callback.answer(i18n("mafia.error.game_not_found"), show_alert=True)
        return
    
    # Restore engine
    engine = MafiaEngine.from_state_dict(session_data["state"])
    
    # Check if can start
    if not engine.can_start():
        await callback.answer(
            i18n("mafia.lobby.need_players", min=MafiaEngine.MIN_PLAYERS),
            show_alert=True
        )
        return
    
    # Start game
    engine.start_game(has_vip=False)  # TODO: Check VIP status
    await session_manager.update_session(session_id, engine.get_state_dict())
    
    # Cancel lobby timeout
    await scheduler.cancel(f"mafia_lobby_timeout:{session_id}")
    
    # Send starting message
    await callback.message.edit_text(i18n("mafia.starting"))
    
    # Send roles via DM
    for player_id, player in engine.players.items():
        role = player["role"]
        role_key = f"mafia.role.{role.value}"
        try:
            await callback.bot.send_message(
                player_id,
                i18n("mafia.role.sent_dm", role=i18n(f"mafia.role.{role.value}"), description=i18n(role_key))
            )
        except Exception as e:
            logger.warning(f"Failed to send role DM to {player_id}: {e}")
            # Notify in group that user needs to start bot
            await callback.message.answer(
                f"⚠️ {player['first_name']}: {i18n('mafia.error.dm_required')}"
            )
    
    # Start first night
    engine.start_night()
    await session_manager.update_session(session_id, engine.get_state_dict())
    
    # Send night message
    night_text = i18n("mafia.night.start", role_actions="")
    await callback.message.answer(night_text)
    
    # TODO: Send night action keyboards to players
    # TODO: Schedule phase timer
    
    await callback.answer()


@router.callback_query(F.data.startswith("mafia_cancel:"))
async def handle_mafia_cancel(callback: CallbackQuery, i18n: callable, **kwargs):
    """Handle game cancellation."""
    session_id = callback.data.split(":")[1]
    
    session_manager = SessionManager(redis_manager.get_client())
    
    # Delete session
    await session_manager.delete_session(session_id)
    
    # Cancel scheduled tasks
    await scheduler.cancel(f"mafia_lobby_timeout:{session_id}")
    
    # Update message
    await callback.message.edit_text(i18n("games.lobby.cancelled"))
    await callback.answer()
