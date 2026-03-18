"""
Keyboard factories.
All keyboards are defined here — one source of truth for button labels.
"""
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

# ── Button labels ─────────────────────────────────────────────────────────────

BTN_NEW_CHAT = "🔄 Новый чат"
BTN_MY_STATS = "📊 Моя статистика"
BTN_HELP = "❓ Помощь"
BTN_SETTINGS = "⚙️ Настройки"
BTN_CANCEL = "❌ Отмена"
BTN_CONFIRM = "✅ Подтвердить"
BTN_BACK = "⬅️ Назад"

# Callback data prefixes (keeps them predictable)
CB_RESET_CONFIRM = "reset:confirm"
CB_RESET_CANCEL = "reset:cancel"
CB_CLOSE = "close"


def main_menu_kb() -> ReplyKeyboardMarkup:
    """Persistent bottom keyboard shown in the main state."""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text=BTN_NEW_CHAT),
        KeyboardButton(text=BTN_MY_STATS),
    )
    builder.row(
        KeyboardButton(text=BTN_HELP),
        KeyboardButton(text=BTN_SETTINGS),
    )
    return builder.as_markup(
        resize_keyboard=True,
        one_time_keyboard=False,
        input_field_placeholder="Напишите сообщение или выберите действие…",
    )


def cancel_kb() -> ReplyKeyboardMarkup:
    """Single-button keyboard for states that support cancellation."""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text=BTN_CANCEL))
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)


def remove_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


def reset_confirm_kb() -> InlineKeyboardMarkup:
    """Inline keyboard asking the user to confirm context reset."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=BTN_CONFIRM, callback_data=CB_RESET_CONFIRM),
        InlineKeyboardButton(text=BTN_CANCEL, callback_data=CB_RESET_CANCEL),
    )
    return builder.as_markup()


def close_kb() -> InlineKeyboardMarkup:
    """Simple ✖ close button for informational inline messages."""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="✖ Закрыть", callback_data=CB_CLOSE))
    return builder.as_markup()
