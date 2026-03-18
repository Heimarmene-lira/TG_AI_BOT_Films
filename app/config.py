"""
Centralised configuration loaded from environment variables / .env file.
All settings are typed and validated by Pydantic.
"""
from functools import lru_cache
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Telegram ──────────────────────────────────────────────────────────────
    BOT_TOKEN: str = Field(..., description="Telegram Bot API token")

    # ── OpenAI ────────────────────────────────────────────────────────────────
    OPENAI_API_KEY: str = Field(..., description="OpenAI API key")
    OPENAI_MODEL: str = Field("gpt-4o-mini", description="OpenAI model to use")
    OPENAI_MAX_TOKENS: int = Field(1024, description="Max tokens per AI response")
    OPENAI_TEMPERATURE: float = Field(0.7, ge=0.0, le=2.0)
    OPENAI_SYSTEM_PROMPT: str = Field(
        "Ты — умный и дружелюбный AI-ассистент в Telegram. "
        "Отвечай кратко, по делу, используй эмодзи там, где уместно. "
        "Форматируй ответы для Telegram HTML (допустимы <b>, <i>, <code>).",
        description="System prompt injected into every OpenAI request",
    )

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = Field(
        ..., description="Async PostgreSQL DSN (asyncpg driver)"
    )

    # ── Redis (optional, for FSM & caching) ──────────────────────────────────
    REDIS_URL: Optional[str] = Field(None, description="Redis URL for FSM storage")

    # ── App ───────────────────────────────────────────────────────────────────
    LOG_LEVEL: str = Field("INFO", description="Python logging level")
    THROTTLE_RATE_LIMIT: float = Field(
        0.5, description="Minimum seconds between user messages"
    )
    MAX_HISTORY_MESSAGES: int = Field(
        20, description="Max conversation messages kept per user"
    )

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def patch_asyncpg(cls, v: str) -> str:
        """Ensure asyncpg driver is used."""
        if isinstance(v, str) and v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
