"""
High-level user & conversation service used by handlers.
Orchestrates repository calls and AI generation in one place.
"""
from __future__ import annotations

import logging
from typing import Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import repository
from app.db.models import MessageRole
from app.services.openai_service import generate_ai_response

logger = logging.getLogger(__name__)


async def handle_user_message(
    db: AsyncSession,
    tg_user,
    text: str,
) -> Tuple[str, int]:
    """
    Full pipeline for a user's chat message:
    1. Upsert user
    2. Get/create active conversation session
    3. Load message history
    4. Call OpenAI
    5. Persist both messages
    6. Increment request counter
    Returns (ai_reply, tokens_used).
    """
    # 1. Ensure user exists
    user = await repository.get_or_create_user(db, tg_user)

    # 2. Active session
    conv_session = await repository.get_or_create_active_session(db, user.id)

    # 3. History (excluding system messages — those are injected in the service)
    history = await repository.get_session_messages(
        db, conv_session.id, limit=settings.MAX_HISTORY_MESSAGES
    )

    # 4. AI generation — may raise ValueError on non-retryable errors
    reply, tokens = await generate_ai_response(list(history), text)

    # 5. Persist messages
    await repository.add_message(
        db, user.id, conv_session.id, MessageRole.user, text
    )
    await repository.add_message(
        db, user.id, conv_session.id, MessageRole.assistant, reply, tokens_used=tokens
    )

    # 6. Stats
    await repository.increment_user_requests(db, user.id)

    logger.info(
        "User %s | session %s | tokens %d", user.id, conv_session.id, tokens
    )
    return reply, tokens


async def reset_user_context(db: AsyncSession, tg_user) -> None:
    """Close active session and start a fresh one."""
    user = await repository.get_or_create_user(db, tg_user)
    await repository.create_session(db, user.id)
    logger.info("User %s: conversation context reset", user.id)
