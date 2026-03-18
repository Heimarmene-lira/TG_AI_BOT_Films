"""
Handlers for the main menu buttons and related inline callbacks.
"""
import logging
from datetime import datetime, timezone

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository
from app.keyboards.main_kb import (
    BTN_HELP,
    BTN_MY_STATS,
    BTN_NEW_CHAT,
    BTN_SETTINGS,
    CB_CLOSE,
    CB_RESET_CANCEL,
    CB_RESET_CONFIRM,
    close_kb,
    main_menu_kb,
    reset_confirm_kb,
)
from app.services.user_service import reset_user_context
from app.states import ChatStates

logger = logging.getLogger(__name__)
router = Router(name="menu")


# ─────────────────────────────────────────────────────────────────────────────
# New chat
# ─────────────────────────────────────────────────────────────────────────────


@router.message(F.text == BTN_NEW_CHAT)
@router.message(Command("new"))
async def btn_new_chat(message: Message, state: FSMContext) -> None:
    await state.set_state(ChatStates.idle)
    await message.answer(
        "♻️ Вы уверены, что хотите начать <b>новый диалог</b>?\n"
        "История текущего разговора будет закрыта.",
        reply_markup=reset_confirm_kb(),
    )


@router.callback_query(F.data == CB_RESET_CONFIRM)
async def cb_reset_confirm(callback: CallbackQuery, state: FSMContext, db: AsyncSession) -> None:
    await reset_user_context(db, callback.from_user)
    await state.set_state(ChatStates.idle)
    await callback.message.edit_text(
        "✅ <b>Новый диалог начат!</b>\nЗадайте мне вопрос 💬"
    )
    await callback.answer("Контекст сброшен")


@router.callback_query(F.data == CB_RESET_CANCEL)
async def cb_reset_cancel(callback: CallbackQuery) -> None:
    await callback.message.edit_text("👌 Отмена. Продолжаем текущий диалог.")
    await callback.answer()


# ─────────────────────────────────────────────────────────────────────────────
# Statistics
# ─────────────────────────────────────────────────────────────────────────────


@router.message(F.text == BTN_MY_STATS)
@router.message(Command("stats"))
async def btn_stats(message: Message, db: AsyncSession) -> None:
    stats = await repository.get_user_stats(db, message.from_user.id)
    if not stats:
        await message.answer("Статистика пока недоступна.")
        return

    since: datetime = stats["member_since"]
    since_str = since.strftime("%d.%m.%Y")

    text = (
        "📊 <b>Ваша статистика</b>\n\n"
        f"👤 <b>Имя:</b> {stats['full_name']}\n"
        f"🔗 <b>Username:</b> @{stats['username'] or '—'}\n"
        f"📅 <b>Регистрация:</b> {since_str}\n\n"
        f"💬 <b>Сообщений отправлено:</b> {stats['total_messages']}\n"
        f"🤖 <b>Всего запросов:</b> {stats['total_requests']}\n"
        f"🔢 <b>Токенов использовано:</b> {stats['total_tokens']:,}\n"
    )
    await message.answer(text, reply_markup=close_kb())


# ─────────────────────────────────────────────────────────────────────────────
# Help
# ─────────────────────────────────────────────────────────────────────────────


@router.message(F.text == BTN_HELP)
async def btn_help(message: Message) -> None:
    text = (
        "❓ <b>Как пользоваться ботом</b>\n\n"
        "Просто напишите мне сообщение на любую тему, и я отвечу.\n\n"
        "<b>Команды:</b>\n"
        "/new — начать новый диалог\n"
        "/stats — ваша статистика\n"
        "/help — эта справка\n\n"
        "💡 <i>Я запоминаю последние 20 сообщений для поддержания контекста.</i>"
    )
    await message.answer(text, reply_markup=close_kb())


# ─────────────────────────────────────────────────────────────────────────────
# Settings
# ─────────────────────────────────────────────────────────────────────────────


@router.message(F.text == BTN_SETTINGS)
async def btn_settings(message: Message, db: AsyncSession) -> None:
    from app.config import settings as cfg

    user = await repository.get_user(db, message.from_user.id)
    text = (
        "⚙️ <b>Настройки</b>\n\n"
        f"🤖 <b>Модель AI:</b> <code>{cfg.OPENAI_MODEL}</code>\n"
        f"🌡 <b>Температура:</b> <code>{cfg.OPENAI_TEMPERATURE}</code>\n"
        f"📏 <b>Макс. токенов:</b> <code>{cfg.OPENAI_MAX_TOKENS}</code>\n"
        f"📚 <b>История:</b> последние <code>{cfg.MAX_HISTORY_MESSAGES}</code> сообщений\n\n"
        f"🆔 <b>Ваш ID:</b> <code>{message.from_user.id}</code>\n"
        f"🌐 <b>Язык:</b> {message.from_user.language_code or '—'}"
    )
    await message.answer(text, reply_markup=close_kb())


# ─────────────────────────────────────────────────────────────────────────────
# Generic close callback
# ─────────────────────────────────────────────────────────────────────────────


@router.callback_query(F.data == CB_CLOSE)
async def cb_close(callback: CallbackQuery) -> None:
    await callback.message.delete()
    await callback.answer()
