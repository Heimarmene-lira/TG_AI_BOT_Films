"""
Main chat handler: processes free-text messages and calls the AI service.
"""
import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.main_kb import BTN_CANCEL, BTN_HELP, BTN_MY_STATS, BTN_NEW_CHAT, BTN_SETTINGS, main_menu_kb
from app.services.user_service import handle_user_message
from app.states import ChatStates

logger = logging.getLogger(__name__)
router = Router(name="chat")

# Messages shown while AI is generating
THINKING_TEXT = "🤔 <i>Думаю над ответом…</i>"
ERROR_PREFIX = "⚠️"


@router.message(
    ChatStates.idle,
    F.text,
    ~F.text.in_({BTN_NEW_CHAT, BTN_MY_STATS, BTN_HELP, BTN_SETTINGS, BTN_CANCEL}),
)
async def handle_message(message: Message, state: FSMContext, db: AsyncSession) -> None:
    """
    Handles any text message while in the idle state.
    Prevents double-submissions by switching to waiting_ai state.
    """
    await state.set_state(ChatStates.waiting_ai)

    # Show typing indicator + placeholder message
    thinking_msg = await message.answer(THINKING_TEXT)
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        reply, tokens = await handle_user_message(
            db=db,
            tg_user=message.from_user,
            text=message.text,
        )
        await thinking_msg.delete()
        await message.answer(reply, reply_markup=main_menu_kb())

    except ValueError as exc:
        # User-facing error (rate limit, connection issue, etc.)
        await thinking_msg.edit_text(str(exc))
        logger.warning("User %s: AI error: %s", message.from_user.id, exc)

    except Exception as exc:
        await thinking_msg.edit_text(
            "😔 Произошла непредвиденная ошибка. Попробуйте ещё раз."
        )
        logger.exception("Unhandled error for user %s: %s", message.from_user.id, exc)

    finally:
        # Always return to idle so the user can send the next message
        await state.set_state(ChatStates.idle)


@router.message(ChatStates.waiting_ai, F.text)
async def handle_message_while_waiting(message: Message) -> None:
    """Politely ask the user to wait while AI is processing."""
    await message.answer("⏳ Уже думаю, подождите немного…")
