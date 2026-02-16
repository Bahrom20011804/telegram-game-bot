"""Main entry point for the Telegram Game Bot."""

import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.storage.redis import RedisStorage

from app.config import settings
from app.core.i18n import i18n
from app.core.middlewares import I18nMiddleware, RateLimitMiddleware
from app.core.rate_limit import RateLimiter
from app.core.scheduler import scheduler
from app.db.database import init_db, close_db, async_session_maker
from app.db.redis import redis_manager
from app.db.repositories.user_repo import UserRepository
from app.common.keyboards import create_language_keyboard, create_game_menu_keyboard
from app.games.mafia import handlers as mafia_handlers

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Create bot and dispatcher
bot = Bot(token=settings.BOT_TOKEN)
router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, i18n: callable, **kwargs):
    """Handle /start command."""
    user = message.from_user
    
    # Get or create user in database
    async with async_session_maker() as session:
        user_repo = UserRepository(session)
        await user_repo.get_or_create_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name
        )
    
    # Send welcome message
    welcome_text = i18n("core.start.welcome", name=user.first_name)
    await message.answer(welcome_text)
    
    # Show language selection
    lang_text = i18n("core.lang.choose")
    await message.answer(lang_text, reply_markup=create_language_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def handle_language_selection(callback: CallbackQuery, i18n: callable, **kwargs):
    """Handle language selection."""
    lang = callback.data.split(":")[1]
    user_id = callback.from_user.id
    
    # Update user language
    async with async_session_maker() as session:
        user_repo = UserRepository(session)
        await user_repo.update_language(user_id, lang)
    
    # Re-initialize i18n function with new language
    response = i18n("core.lang.set_ok", lang=lang)
    
    await callback.answer()
    await callback.message.edit_text(response)


@router.message(Command("games"))
async def cmd_games(message: Message, i18n: callable, **kwargs):
    """Handle /games command."""
    if message.chat.type == "private":
        text = i18n("core.error.dm_required")
        await message.answer(text)
        return
    
    text = i18n("games.menu.title")
    await message.answer(text, reply_markup=create_game_menu_keyboard())


@router.callback_query(F.data.startswith("game:"))
async def handle_game_selection(callback: CallbackQuery, i18n: callable, **kwargs):
    """Handle game selection."""
    game_type = callback.data.split(":")[1]
    
    if game_type in ["durak_soon", "kozel_soon"]:
        await callback.answer("🔜 Coming soon!", show_alert=True)
        return
    
    if game_type == "mafia":
        # TODO: Create mafia game lobby
        await callback.answer("🎭 Mafia game - coming soon in next commit!", show_alert=True)
        return
    
    await callback.answer()


@router.message(Command("help"))
async def cmd_help(message: Message, i18n: callable, **kwargs):
    """Handle /help command."""
    help_text = """
🎮 <b>Telegram Game Bot</b>

<b>Commands:</b>
/start - Start bot and choose language
/games - Show game menu (in groups)
/help - Show this help
/lang - Change language

<b>Games:</b>
🎭 Mafia - Social deduction game

<b>Admin Commands:</b>
/admin - Admin panel (owner only)

<b>Support:</b>
For questions, contact bot owner.
"""
    await message.answer(help_text, parse_mode="HTML")


@router.message(Command("lang"))
async def cmd_lang(message: Message, i18n: callable, **kwargs):
    """Handle /lang command."""
    text = i18n("core.lang.choose")
    await message.answer(text, reply_markup=create_language_keyboard())


async def on_startup():
    """Bot startup handler."""
    logger.info("Starting bot...")
    
    # Connect to Redis
    await redis_manager.connect()
    logger.info("Redis connected")
    
    # Initialize database
    await init_db()
    logger.info("Database initialized")
    
    logger.info("Bot started successfully")


async def on_shutdown():
    """Bot shutdown handler."""
    logger.info("Shutting down bot...")
    
    # Cancel all scheduled tasks
    await scheduler.cancel_all()
    
    # Close connections
    await close_db()
    await redis_manager.close()
    
    logger.info("Bot shutdown complete")


async def main():
    """Main function to run the bot."""
    # Create dispatcher with Redis storage for FSM
    storage = RedisStorage.from_url(settings.REDIS_URL)
    dp = Dispatcher(storage=storage)
    
    # Setup middlewares
    await redis_manager.connect()
    rate_limiter = RateLimiter(redis_manager.get_client())
    
    # Add middlewares
    dp.message.middleware(I18nMiddleware())
    dp.callback_query.middleware(I18nMiddleware())
    dp.message.middleware(RateLimitMiddleware(rate_limiter))
    
    # Register routers
    dp.include_router(router)
    dp.include_router(mafia_handlers.router)
    
    # Register startup/shutdown handlers
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    # Start polling
    try:
        logger.info("Starting polling...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"Error during polling: {e}", exc_info=True)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
