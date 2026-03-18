"""
/start and /help command handlers.
"""
import logging

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository
from app.keyboards.main_kb import main_menu_kb
from app.states import ChatStates

logger = logging.getLogger(__name__)
router = Router(name="start")

WELCOME_TEXT = (
    "👋 <b>Привет, {name}!</b>\n\n"
    "Я — AI-ассистент на базе <b>GPT-4o mini</b>.\n"
    "Просто напиши мне что-нибудь, и я отвечу 🤖\n\n"
    "📌 <b>Что я умею:</b>\n"
    "• Отвечать на любые вопросы\n"
    "• Помогать с текстами и кодом\n"
    "• Объяснять сложные темы просто\n"
    "• Поддерживать контекст разговора\n\n"
    "Используй кнопки внизу для навигации."
)

HELP_TEXT = (
    "❓ <b>Помощь</b>\n\n"
    "<b>Команды:</b>\n"
    "/start — перезапустить бота\n"
    "/help — показать это сообщение\n"
    "/new — начать новый диалог\n"
    "/stats — моя статистика\n\n"
    "<b>Кнопки:</b>\n"
    "🔄 <b>Новый чат</b> — сбросить контекст диалога\n"
    "📊 <b>Моя статистика</b> — сколько запросов вы сделали\n"
    "❓ <b>Помощь</b> — это сообщение\n"
    "⚙️ <b>Настройки</b> — информация об аккаунте\n\n"
    "💡 <i>Бот запоминает последние 20 сообщений для поддержки контекста.</i>"
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db: AsyncSession) -> None:
    user = await repository.get_or_create_user(db, message.from_user)
    await state.set_state(ChatStates.idle)
    await message.answer(
        WELCOME_TEXT.format(name=user.first_name),
        reply_markup=main_menu_kb(),
    )
    logger.info("User %s started the bot", message.from_user.id)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)
