"""
OpenAI integration service.
Wraps the openai async client and provides a clean interface for the handlers.
"""
from __future__ import annotations

import logging
from typing import List, Optional, Tuple

from openai import AsyncOpenAI, APIConnectionError, APIStatusError, RateLimitError

from app.config import settings
from app.db.models import Message, MessageRole

logger = logging.getLogger(__name__)

# Module-level singleton client
_client: Optional[AsyncOpenAI] = None


def get_openai_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


def _build_openai_messages(
    history: List[Message],
    user_text: str,
) -> List[dict]:
    """
    Convert DB message history to the format expected by the OpenAI API.
    Prepends the system prompt, appends the new user message.
    """
    messages = [{"role": "system", "content": settings.OPENAI_SYSTEM_PROMPT}]

    for msg in history:
        messages.append(
            {
                "role": msg.role.value,  # "user" | "assistant"
                "content": msg.content,
            }
        )

    # The latest user message is NOT yet in the DB at call time
    messages.append({"role": "user", "content": user_text})
    return messages


async def generate_ai_response(
    history: List[Message],
    user_text: str,
) -> Tuple[str, int]:
    """
    Call OpenAI Chat Completions API and return (reply_text, tokens_used).
    Raises ValueError on non-retryable errors, propagates others.
    """
    client = get_openai_client()
    messages = _build_openai_messages(history, user_text)

    try:
        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=messages,  # type: ignore[arg-type]
            max_tokens=settings.OPENAI_MAX_TOKENS,
            temperature=settings.OPENAI_TEMPERATURE,
        )
    except RateLimitError as exc:
        logger.warning("OpenAI rate limit hit: %s", exc)
        raise ValueError(
            "⚠️ Слишком много запросов к AI. Подождите немного и попробуйте снова."
        ) from exc
    except APIConnectionError as exc:
        logger.error("OpenAI connection error: %s", exc)
        raise ValueError(
            "⚠️ Не удалось подключиться к AI. Проверьте соединение."
        ) from exc
    except APIStatusError as exc:
        logger.error("OpenAI API status error %s: %s", exc.status_code, exc.message)
        raise ValueError(
            f"⚠️ Ошибка AI сервиса (код {exc.status_code}). Попробуйте позже."
        ) from exc

    choice = response.choices[0]
    reply = choice.message.content or ""
    tokens = response.usage.total_tokens if response.usage else 0

    logger.debug(
        "OpenAI response: model=%s tokens=%d finish_reason=%s",
        response.model,
        tokens,
        choice.finish_reason,
    )
    return reply.strip(), tokens
