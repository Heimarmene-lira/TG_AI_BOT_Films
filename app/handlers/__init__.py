"""
Aggregate router — includes all sub-routers in the correct priority order.
"""
from aiogram import Router

from app.handlers import chat, errors, menu, start

router = Router(name="main")

# Order matters: more specific routers should be registered first.
router.include_router(start.router)   # /start, /help
router.include_router(menu.router)    # button presses & callbacks
router.include_router(chat.router)    # free-text AI chat
router.include_router(errors.router)  # global error handler (always last)
