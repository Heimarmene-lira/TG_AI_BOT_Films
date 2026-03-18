"""
Logging configuration for the entire application.
Call ``setup_logging()`` once at startup in bot.py.
"""
import logging
import sys


def setup_logging(level: str = "INFO") -> None:
    """
    Configure root logger with a human-readable format.
    Third-party libraries are silenced to WARNING to reduce noise.
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    # Silence noisy third-party loggers
    for noisy in ("aiogram", "httpx", "httpcore", "openai", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        "Logging initialised at level %s", level.upper()
    )
