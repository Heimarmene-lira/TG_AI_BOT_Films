"""
Global error handler for unhandled exceptions in the dispatcher.
"""
import logging

from aiogram import Router
from aiogram.filters import ExceptionTypeFilter
from aiogram.types import ErrorEvent, Message

logger = logging.getLogger(__name__)
router = Router(name="errors")


@router.errors(ExceptionTypeFilter(Exception))
async def global_error_handler(event: ErrorEvent) -> None:
    """
    Catch-all error handler.
    Logs the traceback and tries to notify the user with a friendly message.
    """
    logger.exception(
        "Unhandled exception while processing update %s",
        event.update.update_id,
        exc_info=event.exception,
    )

    # Try to find a message to reply to
    update = event.update
    message: Message | None = None

    if update.message:
        message = update.message
    elif update.callback_query and update.callback_query.message:
        message = update.callback_query.message

    if message:
        try:
            await message.answer(
                "😔 <b>Что-то пошло не так.</b>\n"
                "Пожалуйста, попробуйте ещё раз или воспользуйтесь командой /start."
            )
        except Exception:
            pass  # If even this fails, just swallow it
