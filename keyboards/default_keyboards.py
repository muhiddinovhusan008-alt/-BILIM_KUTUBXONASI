"""
Asosiy pastki klaviatura (ReplyKeyboardMarkup).
Milliy Sertifikat AI platformasining barcha fanlari, reyting va amaliy bo'limlari,
shuningdek mavjud Elektron kutubxona va Admin panel tugmalarini o'z ichiga oladi.
"""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
from config import WEBHOOK_URL


def get_main_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    """Asosiy menyu tugmalari (Milliy Sertifikat AI + Elektron kutubxona)."""
    keyboard = []

    # Agar HTTPS Webhook/WebApp URL mavjud bo'lsa, Dark Mode Mini App tugmasini qo'shamiz
    if WEBHOOK_URL and WEBHOOK_URL.startswith("https://"):
        webapp_url = f"{WEBHOOK_URL.rstrip('/')}/webapp"
        keyboard.append([
            KeyboardButton(
                text="📱 Milliy Sertifikat AI (Dark Mode)",
                web_app=WebAppInfo(url=webapp_url)
            )
        ])

    keyboard.extend([
        [
            KeyboardButton(text="🎓 Sinf bo‘yicha testlar"),
            KeyboardButton(text="📅 Kunlik 5 ta savol")
        ],
        [
            KeyboardButton(text="📐 Matematika"),
            KeyboardButton(text="⚛️ Fizika")
        ],
        [
            KeyboardButton(text="📜 Tarix"),
            KeyboardButton(text="🧪 Kimyo")
        ],
        [
            KeyboardButton(text="📚 Ona tili"),
            KeyboardButton(text="🧬 Biologiya")
        ],
        [
            KeyboardButton(text="🇬🇧 Ingliz tili"),
            KeyboardButton(text="🏆 Umumiy reyting")
        ],
        [
            KeyboardButton(text="🌍 Viloyatlar TOP-10"),
            KeyboardButton(text="📊 Mening natijalarim")
        ],
        [
            KeyboardButton(text="📚 Elektron kutubxona"),
            KeyboardButton(text="👤 Mening profilim")
        ],
        [
            KeyboardButton(text="📩 Admin bilan bog‘lanish")
        ]
    ])

    # Faqat administrator (8235455342) uchun maxsus tugma
    if is_admin:
        keyboard.append([KeyboardButton(text="⚙️ Admin panel")])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Fan yoki bo'limni tanlang..."
    )


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Jarayonni bekor qilish uchun Reply klaviatura."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Bekor qilish")]
        ],
        resize_keyboard=True
    )
