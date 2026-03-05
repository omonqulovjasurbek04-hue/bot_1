from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardRemove
)
from data import get_subjects


def main_menu() -> ReplyKeyboardMarkup:
    """Oddiy user uchun asosiy menyu."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 Testni boshlash")],
            [KeyboardButton(text="ℹ️ Ma'lumot")],
        ],
        resize_keyboard=True
    )


def subjects_keyboard() -> ReplyKeyboardMarkup:
    """Fan tanlash klaviaturasi."""
    subjects = get_subjects()
    buttons = [[KeyboardButton(text=f)] for f in subjects]
    buttons.append([KeyboardButton(text="🔙 Orqaga")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def options_keyboard(opts: list) -> InlineKeyboardMarkup:
    """Test variantlari uchun inline klaviatura (to'liq variant matni bilan)."""
    letters = ["A", "B", "C", "D"]
    keyboard = []
    for i, opt in enumerate(opts):
        keyboard.append([
            InlineKeyboardButton(text=f"{letters[i]}) {opt}", callback_data=f"ans_{letters[i]}")
        ])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)
