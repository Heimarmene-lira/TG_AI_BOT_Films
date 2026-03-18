"""
Data-access layer: all database queries live here.
Handlers never touch SQLAlchemy directly — they call repository functions.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional, Sequence

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ConversationSession, Message, MessageRole, User


# ─────────────────────────────────────────────────────────────────────────────
# User
# ─────────────────────────────────────────────────────────────────────────────


async def get_or_create_user(session: AsyncSession, tg_user) -> User:
    """
    Upsert a Telegram user.
    ``tg_user`` is an ``aiogram.types.User`` instance.
    """
    result = await session.execute(select(User).where(User.id == tg_user.id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
            last_name=tg_user.last_name,
            language_code=tg_user.language_code,
            is_bot=tg_user.is_bot,
        )
        session.add(user)
    else:
        # Refresh mutable fields in case the user changed their profile
        user.username = tg_user.username
        user.first_name = tg_user.first_name
        user.last_name = tg_user.last_name
        user.language_code = tg_user.language_code

    await session.commit()
    await session.refresh(user)
    return user


async def increment_user_requests(session: AsyncSession, user_id: int) -> None:
    await session.execute(
        update(User)
        .where(User.id == user_id)
        .values(total_requests=User.total_requests + 1)
    )
    await session.commit()


async def get_user(session: AsyncSession, user_id: int) -> Optional[User]:
    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


# ─────────────────────────────────────────────────────────────────────────────
# Conversation Sessions
# ─────────────────────────────────────────────────────────────────────────────


async def get_active_session(
    session: AsyncSession, user_id: int
) -> Optional[ConversationSession]:
    result = await session.execute(
        select(ConversationSession)
        .where(
            ConversationSession.user_id == user_id,
            ConversationSession.is_active == True,  # noqa: E712
        )
        .order_by(ConversationSession.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def create_session(
    session: AsyncSession, user_id: int
) -> ConversationSession:
    # Close existing active sessions first
    await session.execute(
        update(ConversationSession)
        .where(
            ConversationSession.user_id == user_id,
            ConversationSession.is_active == True,  # noqa: E712
        )
        .values(is_active=False, closed_at=datetime.now(timezone.utc))
    )
    new_session = ConversationSession(user_id=user_id)
    session.add(new_session)
    await session.commit()
    await session.refresh(new_session)
    return new_session


async def get_or_create_active_session(
    session: AsyncSession, user_id: int
) -> ConversationSession:
    conv_session = await get_active_session(session, user_id)
    if conv_session is None:
        conv_session = await create_session(session, user_id)
    return conv_session


# ─────────────────────────────────────────────────────────────────────────────
# Messages
# ─────────────────────────────────────────────────────────────────────────────


async def add_message(
    session: AsyncSession,
    user_id: int,
    session_id: int,
    role: MessageRole,
    content: str,
    tokens_used: Optional[int] = None,
) -> Message:
    msg = Message(
        user_id=user_id,
        session_id=session_id,
        role=role,
        content=content,
        tokens_used=tokens_used,
    )
    session.add(msg)
    await session.commit()
    await session.refresh(msg)
    return msg


async def get_session_messages(
    session: AsyncSession,
    session_id: int,
    limit: int = 20,
) -> Sequence[Message]:
    """Return the last ``limit`` messages for an AI context window."""
    result = await session.execute(
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    rows = result.scalars().all()
    # Reverse so oldest message is first (correct OpenAI order)
    return list(reversed(rows))


async def get_user_stats(session: AsyncSession, user_id: int) -> dict:
    """Return basic statistics for a user."""
    user = await get_user(session, user_id)
    if not user:
        return {}

    msg_result = await session.execute(
        select(Message).where(Message.user_id == user_id)
    )
    messages = msg_result.scalars().all()

    total_tokens = sum(m.tokens_used or 0 for m in messages)
    user_messages = sum(1 for m in messages if m.role == MessageRole.user)

    return {
        "full_name": user.full_name,
        "username": user.username,
        "total_requests": user.total_requests,
        "total_messages": user_messages,
        "total_tokens": total_tokens,
        "member_since": user.created_at,
    }
