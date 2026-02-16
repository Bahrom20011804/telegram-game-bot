"""Common keyboard builders."""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List, Tuple


def create_inline_keyboard(
    buttons: List[Tuple[str, str]],
    row_width: int = 2
) -> InlineKeyboardMarkup:
    """
    Create inline keyboard from list of (text, callback_data) tuples.
    
    Args:
        buttons: List of (text, callback_data) tuples
        row_width: Number of buttons per row
    
    Returns:
        InlineKeyboardMarkup
    """
    builder = InlineKeyboardBuilder()
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(row_width)
    return builder.as_markup()


def create_language_keyboard() -> InlineKeyboardMarkup:
    """Create language selection keyboard."""
    buttons = [
        ("🇺🇿 O'zbek", "lang:uz"),
        ("🇷🇺 Русский", "lang:ru"),
        ("🇬🇧 English", "lang:en")
    ]
    return create_inline_keyboard(buttons, row_width=1)


def create_game_menu_keyboard() -> InlineKeyboardMarkup:
    """Create game selection menu."""
    buttons = [
        ("🎭 Mafiya / Мафия / Mafia", "game:mafia"),
        ("🃏 Durak (Tez kunda)", "game:durak_soon"),
        ("🎴 Kozel (Tez kunda)", "game:kozel_soon")
    ]
    return create_inline_keyboard(buttons, row_width=1)


def create_lobby_keyboard(session_id: str) -> InlineKeyboardMarkup:
    """Create lobby keyboard for joining/leaving game."""
    buttons = [
        ("🎮 Qo'shilish / Join", f"lobby_join:{session_id}"),
        ("🚪 Chiqish / Leave", f"lobby_leave:{session_id}"),
        ("▶️ Boshlash / Start", f"lobby_start:{session_id}"),
        ("❌ Bekor qilish / Cancel", f"lobby_cancel:{session_id}")
    ]
    return create_inline_keyboard(buttons, row_width=2)


def create_yes_no_keyboard(action: str) -> InlineKeyboardMarkup:
    """Create yes/no keyboard."""
    buttons = [
        ("✅ Ha / Yes", f"{action}:yes"),
        ("❌ Yo'q / No", f"{action}:no")
    ]
    return create_inline_keyboard(buttons, row_width=2)
