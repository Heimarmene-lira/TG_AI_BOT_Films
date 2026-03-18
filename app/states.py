"""
FSM state groups used across the bot.
"""
from aiogram.fsm.state import State, StatesGroup


class ChatStates(StatesGroup):
    """Main conversation states."""
    idle = State()          # Default: user can chat or press menu buttons
    waiting_ai = State()    # AI request in flight — ignore extra messages


class FeedbackStates(StatesGroup):
    """States for the optional feedback flow."""
    waiting_text = State()
