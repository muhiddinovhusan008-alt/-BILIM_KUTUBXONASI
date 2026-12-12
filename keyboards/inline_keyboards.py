"""
Inline tugmalar (InlineKeyboardMarkup).
"""

from typing import List, Dict, Any, Optional
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import WEBHOOK_URL
from utils.constants import CERT_SUBJECTS, TEST_CATEGORIES, GRADE_TEST_TYPES, DIFFICULTY_LEVELS, UZBEKISTAN_REGIONS


def get_subjects_keyboard(action_prefix: str = "sub_lib") -> InlineKeyboardMarkup:
    """
    Fanlar ro'yxatini chiqaruvchi inline klaviatura.
    action_prefix:
    - 'sub_lib' (kutubxona uchun)
    - 'sub_quiz' (test uchun)
    - 'sub_facts' (faktlar uchun)
    - 'adm_book_sub' (admin kitob qo'shishi uchun)
    - 'adm_q_sub' (admin savol qo'shishi uchun)
    """
    builder = InlineKeyboardBuilder()

    # 10 ta asosiy fanlar
    subjects = [
        ("📐 Matematika", 1),
        ("⚡ Fizika", 2),
        ("🧪 Kimyo", 3),
        ("🌿 Biologiya", 4),
        ("🏛 Tarix", 5),
        ("✍️ Ona tili", 6),
        ("📜 Adabiyot", 7),
        ("🇬🇧 Ingliz tili", 8),
        ("🌍 Geografiya", 9),
        ("💻 Informatika", 10),
    ]

    for name, s_id in subjects:
        builder.button(text=name, callback_data=f"{action_prefix}:{s_id}")

    builder.adjust(2)  # Har qatorda 2 tadan tugma

    if action_prefix == "sub_lib":
        # Qidirish tugmasi
        builder.row(InlineKeyboardButton(text="🔍 Kitob qidirish", callback_data="search_books"))

    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))

    return builder.as_markup()


def get_grades_keyboard(subject_id: int, action_prefix: str = "lib_grade") -> InlineKeyboardMarkup:
    """
    Sinflar menyusi (5-11-sinflar) 2 ustunli qulay mobil dizaynda.
    action_prefix:
    - 'lib_grade': Foydalanuvchi kutubxona sinfini tanlashi uchun
    - 'adm_book_grade': Admin yangi kitob sinfini tanlashi uchun
    """
    builder = InlineKeyboardBuilder()
    grades = ["5-sinf", "6-sinf", "7-sinf", "8-sinf", "9-sinf", "10-sinf", "11-sinf"]

    for gr in grades:
        builder.button(text=f"🎓 {gr}", callback_data=f"{action_prefix}:{subject_id}:{gr}")

    builder.adjust(2)  # 2 ustunli chiroyli mobil ko'rinish

    if action_prefix == "adm_book_grade":
        builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin:cancel"))
    else:
        builder.row(InlineKeyboardButton(text="⬅️ Fanlar ro'yxatiga", callback_data="back_to_subjects_lib"))
        builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))

    return builder.as_markup()


def get_books_keyboard(books: List[Dict[str, Any]], subject_id: int, grade: str = "") -> InlineKeyboardMarkup:
    """Aynan tanlangan fan va sinfga biriktirilgan kitoblar ro'yxati."""
    builder = InlineKeyboardBuilder()

    for book in books:
        title_btn = f"📖 {book['title']}"
        builder.button(text=title_btn, callback_data=f"book_info:{book['id']}:{grade}")

    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="⬅️ Sinflar ro'yxatiga", callback_data=f"sub_lib:{subject_id}"))
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_empty_books_keyboard(subject_id: int) -> InlineKeyboardMarkup:
    """Sinfda kitoblar mavjud bo'lmaganda ko'rsatiladigan menyu."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Sinflar ro'yxatiga", callback_data=f"sub_lib:{subject_id}"))
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_biology_grades_keyboard() -> InlineKeyboardMarkup:
    """Biologiya fani bo'yicha sinflar tanlovi (eski havolalar mosligi uchun saqlangan)."""
    return get_grades_keyboard(subject_id=4, action_prefix="lib_grade")



def get_book_action_keyboard(
    book_id: int,
    subject_id: int,
    grade: str = "",
    has_file: bool = False,
    file_url: Optional[str] = None
) -> InlineKeyboardMarkup:
    """Kitobni ko'rish yoki yuklab olish harakatlari."""
    builder = InlineKeyboardBuilder()

    if has_file:
        builder.button(text="📥 PDF faylni yuklab olish", callback_data=f"download_book:{book_id}")
    if file_url:
        builder.button(text="🌐 Rasmiy onlayn nusxa", url=file_url)
    if not has_file and not file_url:
        builder.button(text="📥 Faylni qabul qilish", callback_data=f"download_book:{book_id}")

    builder.adjust(1)
    if grade:
        builder.row(InlineKeyboardButton(text="⬅️ Kitoblar ro'yxatiga", callback_data=f"lib_grade:{subject_id}:{grade}"))
    else:
        builder.row(InlineKeyboardButton(text="⬅️ Sinflar ro'yxatiga", callback_data=f"sub_lib:{subject_id}"))
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_cert_subjects_keyboard(action_prefix: str = "cert_sub") -> InlineKeyboardMarkup:
    """Milliy Sertifikat AI 7 ta asosiy fanlar menyusi."""
    builder = InlineKeyboardBuilder()
    for s in CERT_SUBJECTS:
        builder.button(text=s["btn_text"], callback_data=f"{action_prefix}:{s['id']}")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_test_classes_keyboard(
    classes: List[Dict[str, Any]],
    action_prefix: str = "pick_test_grade",
    include_general: bool = False
) -> InlineKeyboardMarkup:
    """Sinf tanlash klaviaturasi (bazadagi faol sinflar asosida)."""
    builder = InlineKeyboardBuilder()
    for cls in classes:
        builder.button(text=f"🎓 {cls['name']}", callback_data=f"{action_prefix}:{cls['id']}")
    builder.adjust(2)
    if include_general:
        builder.row(InlineKeyboardButton(text="🏅 Umumiy (Milliy sertifikat)", callback_data=f"{action_prefix}:0"))
    if action_prefix.startswith("adm_"):
        builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin:cancel"))
    else:
        builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_grade_subjects_keyboard(
    grade: str,
    subjects_with_counts: List[Dict[str, Any]],
    action_prefix: str = "cert_sub"
) -> InlineKeyboardMarkup:
    """Tanlangan sinfga mos fanlar va mavjud savollar soni."""
    builder = InlineKeyboardBuilder()
    for sub in subjects_with_counts:
        cnt = sub.get("questions_count", 0)
        badge = f" ({cnt})" if cnt > 0 else " (0)"
        builder.button(
            text=f"{sub.get('icon', '📘')} {sub['name']}{badge}",
            callback_data=f"{action_prefix}:{sub['id']}"
        )
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🔄 Sinfni o‘zgartirish", callback_data="change_test_grade"))
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_subject_sections_keyboard(
    subject_id: int,
    counts: Optional[Dict[str, int]] = None,
    grade: Optional[str] = None
) -> InlineKeyboardMarkup:
    """Har bir sinf va fan ichidagi test bo'limlari."""
    builder = InlineKeyboardBuilder()
    counts = counts or {}
    cats = GRADE_TEST_TYPES if grade else TEST_CATEGORIES

    for cat in cats:
        cnt = counts.get(cat["key"], 0)
        badge = f" ({cnt})" if cnt > 0 else " (0)"
        builder.button(
            text=f"{cat['icon']} {cat['title']}{badge}",
            callback_data=f"cert_cat:{subject_id}:{cat['key']}"
        )

    builder.button(text="✅ Ishlangan testlar", callback_data=f"cert_completed:{subject_id}")
    builder.adjust(1)
    if grade:
        builder.row(
            InlineKeyboardButton(text="🔄 Sinfni o‘zgartirish", callback_data="change_test_grade"),
            InlineKeyboardButton(text="⬅️ Fanlar", callback_data="back_to_cert_subjects"),
        )
        builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    else:
        builder.row(
            InlineKeyboardButton(text="⬅️ Fanlar", callback_data="back_to_cert_subjects"),
            InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"),
        )
    return builder.as_markup()


def get_chapters_keyboard(subject_id: int, chapters: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Boblar bo'yicha testlar ichidagi boblar ro'yxati."""
    builder = InlineKeyboardBuilder()
    for idx, ch in enumerate(chapters):
        builder.button(
            text=f"🗂 {ch['chapter']} ({ch['cnt']} savol)",
            callback_data=f"cert_chapter:{subject_id}:{idx}"
        )
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="⬅️ Bo'limlar", callback_data=f"cert_sub:{subject_id}"),
        InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"),
    )
    return builder.as_markup()


def get_topics_keyboard(subject_id: int, category: str, topics: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Mavzulashtirilgan testlar ichidagi mavzular ro'yxati."""
    builder = InlineKeyboardBuilder()
    for idx, t in enumerate(topics):
        builder.button(
            text=f"📌 {t['topic']} ({t['cnt']} savol)",
            callback_data=f"cert_topic:{subject_id}:{category}:{idx}"
        )
    builder.button(
        text="🎲 Barcha mavzulardan aralash test",
        callback_data=f"cert_start_cat:{subject_id}:{category}"
    )
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="⬅️ Bo'limlar", callback_data=f"cert_sub:{subject_id}"),
        InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"),
    )
    return builder.as_markup()


def get_quiz_count_keyboard(
    subject_id: int,
    category: str = "umumiy",
    total_avail: int = 30,
    shuffle: bool = True
) -> InlineKeyboardMarkup:
    """Test savollari sonini va aralashtirish rejimini tanlash (faqat mavjud savollar doirasida)."""
    builder = InlineKeyboardBuilder()
    if category == "umumiy":
        builder.button(text="🔹 10 ta savol", callback_data=f"start_quiz:{subject_id}:10")
        builder.button(text="🔹 20 ta savol", callback_data=f"start_quiz:{subject_id}:20")
        builder.button(text="🔹 30 ta savol", callback_data=f"start_quiz:{subject_id}:30")
        builder.adjust(1)
        builder.row(InlineKeyboardButton(text="🔙 Fanlar ro'yxatiga qaytish", callback_data="back_to_subjects_quiz"))
    else:
        shuffle_txt = "🔀 Savollarni aralashtirish: ✅ Yoqilgan" if shuffle else "🔀 Savollarni aralashtirish: ❌ Tartib bo‘yicha"
        builder.button(text=shuffle_txt, callback_data=f"toggle_shuffle:{subject_id}:{category}")

        shown_counts = []
        for cnt in [5, 10, 20, 30]:
            if total_avail >= cnt:
                shown_counts.append(cnt)
                builder.button(text=f"▶️ {cnt} ta savol bilan boshlash", callback_data=f"cert_run:{subject_id}:{category}:{cnt}")

        if total_avail > 0 and total_avail not in shown_counts:
            builder.button(
                text=f"🔥 Barcha mavjud ({total_avail} ta savol)",
                callback_data=f"cert_run:{subject_id}:{category}:{total_avail}"
            )
        elif total_avail > 30:
            builder.button(
                text=f"🔥 Barchasi ({min(total_avail, 50)} ta savol)",
                callback_data=f"cert_run:{subject_id}:{category}:{min(total_avail, 50)}"
            )

        builder.adjust(1)
        builder.row(
            InlineKeyboardButton(text="⬅️ Bo'limlarga qaytish", callback_data=f"cert_sub:{subject_id}"),
            InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"),
        )
    return builder.as_markup()


def get_quiz_options_keyboard(
    current_index: int,
    total_count: int,
    show_prev: bool = False
) -> InlineKeyboardMarkup:
    """Testdagi 4 ta javob varianti (A, B, C, D) + navigatsiya va yakunlash tugmasi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🅰️ A", callback_data="ans:A")
    builder.button(text="🅱️ B", callback_data="ans:B")
    builder.button(text="🅲 C", callback_data="ans:C")
    builder.button(text="🅳 D", callback_data="ans:D")
    builder.adjust(2)

    nav = []
    if show_prev:
        nav.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data="quiz_prev"))
    if current_index < total_count:
        nav.append(InlineKeyboardButton(text="⏭ Keyingi", callback_data="quiz_skip"))
    if nav:
        builder.row(*nav)

    builder.row(InlineKeyboardButton(text="🏁 Testni yakunlash", callback_data="stop_quiz"))
    return builder.as_markup()


def get_rating_menu_keyboard() -> InlineKeyboardMarkup:
    """O'quvchilar reytingi bo'limi inline menyusi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🏆 Umumiy reyting", callback_data="rating:top")
    builder.button(text="📚 Fanlar bo‘yicha", callback_data="rating:subjects")
    builder.button(text="🌍 Viloyatlar TOP-10", callback_data="rating:regions")
    builder.button(text="🌟 Eng yaxshi natijalar", callback_data="rating:best")
    builder.button(text="📅 Haftalik TOP-10", callback_data="rating:weekly")
    builder.button(text="📍 Mening o‘rnim", callback_data="rating:my_rank")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_regions_keyboard(action_prefix: str = "view_region") -> InlineKeyboardMarkup:
    """O'zbekistonning 14 ta viloyati tanlovi."""
    builder = InlineKeyboardBuilder()
    for idx, reg in enumerate(UZBEKISTAN_REGIONS):
        builder.button(text=f"📍 {reg}", callback_data=f"{action_prefix}:{idx}")
    builder.adjust(2)
    if action_prefix == "view_region":
        builder.row(InlineKeyboardButton(text="🔙 Reyting menyusi", callback_data="rating:top"))
    else:
        builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_daily_menu_keyboard() -> InlineKeyboardMarkup:
    """Kunlik bilim bo'limi menyusi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📅 Kunlik 5 ta savol (Seriya)", callback_data="daily5:start")
    builder.button(text="🔬 Bugungi ilmiy fakt", callback_data="daily:fact")
    builder.button(text="❓ Kunlik bilim savoli (+5 ball)", callback_data="daily:question")
    builder.button(text="📚 Fanlar bo'yicha faktlar", callback_data="daily:subjects")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_daily_5_keyboard() -> InlineKeyboardMarkup:
    """Kunlik 5 ta savol uchun javob tugmalari."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🅰️ A", callback_data="daily5_ans:A")
    builder.button(text="🅱️ B", callback_data="daily5_ans:B")
    builder.button(text="🅲 C", callback_data="daily5_ans:C")
    builder.button(text="🅳 D", callback_data="daily5_ans:D")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_daily_question_keyboard(daily_q_id: int) -> InlineKeyboardMarkup:
    """Kunlik savolga javob variantlari."""
    builder = InlineKeyboardBuilder()
    builder.button(text="A", callback_data=f"daily_ans:{daily_q_id}:A")
    builder.button(text="B", callback_data=f"daily_ans:{daily_q_id}:B")
    builder.button(text="C", callback_data=f"daily_ans:{daily_q_id}:C")
    builder.button(text="D", callback_data=f"daily_ans:{daily_q_id}:D")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🔙 Kunlik bilimga qaytish", callback_data="back_to_daily"))
    return builder.as_markup()


def get_profile_keyboard() -> InlineKeyboardMarkup:
    """Shaxsiy profil menyusi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Ismni o'zgartirish", callback_data="edit_profile:name")
    builder.button(text="🌍 Viloyatni tanlash", callback_data="edit_profile:region")
    builder.button(text="🎓 Sinfni o'zgartirish", callback_data="edit_profile:grade")
    builder.button(text="📊 Mening natijalarim", callback_data="my_results:0")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_admin_main_keyboard() -> InlineKeyboardMarkup:
    """Admin maxsus boshqaruv paneli menyusi (Sinflar, Fanlar, Testlar, CSV/Excel va Kitoblar)."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Test qo‘shish", callback_data="admin:add_question")
    builder.button(text="✏️ Testni tahrirlash", callback_data="admin:edit_q_menu")
    builder.button(text="🗑 Testni o‘chirish", callback_data="admin:del_question")
    builder.button(text="📥 CSV / Excel import", callback_data="admin:bulk_import")
    builder.button(text="🏫 Sinflarni boshqarish", callback_data="admin:classes_menu")
    builder.button(text="➕ Fan qo‘shish", callback_data="admin:add_subject")
    builder.button(text="🗂 Mavzu va boblar", callback_data="admin:units_menu")
    builder.button(text="📋 Sinflar bo‘yicha testlar", callback_data="admin:grade_stats")
    builder.button(text="📚 Kitob qo‘shish", callback_data="admin:add_book")
    builder.button(text="✏️ Kitobni tahrirlash", callback_data="admin:edit_book_menu")
    builder.button(text="🗑 Kitobni o‘chirish", callback_data="admin:del_book_menu")
    builder.button(text="📖 Barcha kitoblarni ko‘rish", callback_data="admin:view_all:0")
    builder.button(text="📊 Statistika", callback_data="admin:stats")
    builder.button(text="💡 Kunlik fakt", callback_data="admin:add_fact")
    builder.button(text="📢 Xabar yuborish", callback_data="admin:broadcast")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return builder.as_markup()


def get_admin_question_categories_keyboard(action_prefix: str = "adm_q_cat") -> InlineKeyboardMarkup:
    """Test savolini qo'shish/tahrirlash uchun kategoriya tanlash."""
    builder = InlineKeyboardBuilder()
    for cat in TEST_CATEGORIES:
        builder.button(text=f"{cat['icon']} {cat['title']}", callback_data=f"{action_prefix}:{cat['key']}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin:cancel"))
    return builder.as_markup()


def get_admin_difficulty_keyboard(action_prefix: str = "adm_q_diff") -> InlineKeyboardMarkup:
    """Savol qiyinlik darajasini tanlash."""
    builder = InlineKeyboardBuilder()
    for d in DIFFICULTY_LEVELS:
        builder.button(text=f"{d['icon']} {d['title']}", callback_data=f"{action_prefix}:{d['key']}")
    builder.adjust(3)
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin:cancel"))
    return builder.as_markup()


def get_admin_questions_list_keyboard(
    questions: List[Dict[str, Any]],
    offset: int = 0,
    action_type: str = "edit",
    subject_id: int = 0
) -> InlineKeyboardMarkup:
    """Admin uchun savollar ro'yxati (tahrirlash yoki o'chirish)."""
    builder = InlineKeyboardBuilder()
    for q in questions:
        prefix = "✏️" if action_type == "edit" else "🗑"
        preview = q["question_text"][:38] + ("..." if len(q["question_text"]) > 38 else "")
        builder.button(text=f"{prefix} #{q['id']} {preview}", callback_data=f"adm_q_act:{action_type}:{q['id']}")
    builder.adjust(1)

    nav_btns = []
    if offset >= 8:
        nav_btns.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"adm_q_page:{action_type}:{offset - 8}:{subject_id}"))
    if len(questions) == 8:
        nav_btns.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"adm_q_page:{action_type}:{offset + 8}:{subject_id}"))
    if nav_btns:
        builder.row(*nav_btns)

    builder.row(InlineKeyboardButton(text="🔙 Admin panelga", callback_data="admin:menu"))
    return builder.as_markup()


def get_admin_edit_question_fields_keyboard(question_id: int) -> InlineKeyboardMarkup:
    """Test savolining qaysi maydonini tahrirlashni tanlash."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🎓 Sinf", callback_data=f"adm_eq_field:{question_id}:grade")
    builder.button(text="📂 Bo‘lim", callback_data=f"adm_eq_field:{question_id}:category")
    builder.button(text="🗂 Bob", callback_data=f"adm_eq_field:{question_id}:chapter")
    builder.button(text="📌 Mavzu", callback_data=f"adm_eq_field:{question_id}:topic")
    builder.button(text="⚡ Qiyinlik", callback_data=f"adm_eq_field:{question_id}:difficulty")
    builder.button(text="📖 Manba", callback_data=f"adm_eq_field:{question_id}:source")
    builder.button(text="❓ Savol matni", callback_data=f"adm_eq_field:{question_id}:text")
    builder.button(text="🎯 To‘g‘ri javob", callback_data=f"adm_eq_field:{question_id}:correct")
    builder.button(text="🅰️ A varianti", callback_data=f"adm_eq_field:{question_id}:a")
    builder.button(text="🅱️ B varianti", callback_data=f"adm_eq_field:{question_id}:b")
    builder.button(text="🅲 C varianti", callback_data=f"adm_eq_field:{question_id}:c")
    builder.button(text="🅳 D varianti", callback_data=f"adm_eq_field:{question_id}:d")
    builder.button(text="💡 Batafsil izoh", callback_data=f"adm_eq_field:{question_id}:explanation")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🔙 Savollar ro'yxatiga", callback_data="admin:edit_q_menu"))
    builder.row(InlineKeyboardButton(text="🔙 Admin panelga", callback_data="admin:menu"))
    return builder.as_markup()


def get_admin_books_list_keyboard(
    books: List[Dict[str, Any]],
    offset: int = 0,
    action_type: str = "view",
    subject_id: Optional[int] = None
) -> InlineKeyboardMarkup:
    """Admin kitoblar ro'yxati (ko'rish, o'chirish yoki tahrirlash uchun)."""
    builder = InlineKeyboardBuilder()

    for book in books:
        prefix = "📖" if action_type == "view" else ("🗑" if action_type == "delete" else "✏️")
        btn_text = f"{prefix} {book['title']} ({book['grade']})"
        builder.button(text=btn_text, callback_data=f"adm_book_act:{action_type}:{book['id']}")

    builder.adjust(1)

    # Sahifalash (Pagination) tugmalari
    nav_btns = []
    if offset >= 8:
        nav_btns.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"adm_books_page:{action_type}:{offset - 8}:{subject_id or 0}"))
    if len(books) == 8:
        nav_btns.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"adm_books_page:{action_type}:{offset + 8}:{subject_id or 0}"))

    if nav_btns:
        builder.row(*nav_btns)

    builder.row(InlineKeyboardButton(text="🔙 Admin panelga", callback_data="admin:menu"))
    return builder.as_markup()


def get_admin_edit_fields_keyboard(book_id: int) -> InlineKeyboardMarkup:
    """Kitobni tahrirlashda qaysi maydonni o'zgartirishni tanlash."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Nomini o'zgartirish", callback_data=f"adm_edit_field:{book_id}:title")
    builder.button(text="🎓 Sinfini o'zgartirish", callback_data=f"adm_edit_field:{book_id}:grade")
    builder.button(text="📝 Tavsifini o'zgartirish", callback_data=f"adm_edit_field:{book_id}:desc")
    builder.button(text="📎 PDF faylni yangilash", callback_data=f"adm_edit_field:{book_id}:file")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="🔙 Kitoblar ro'yxatiga", callback_data="admin:edit_book_menu"))
    builder.row(InlineKeyboardButton(text="🔙 Admin panelga", callback_data="admin:menu"))
    return builder.as_markup()


def get_admin_confirm_delete_keyboard(book_id: int) -> InlineKeyboardMarkup:
    """Kitobni o'chirishni tasdiqlash klaviaturasi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🗑 Ha, o'chirilsin", callback_data=f"adm_do_delete:{book_id}")
    builder.button(text="❌ Bekor qilish", callback_data="admin:del_book_menu")
    builder.adjust(2)
    return builder.as_markup()


def get_admin_cancel_keyboard() -> InlineKeyboardMarkup:
    """Admin amalini bekor qilish."""
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Bekor qilish", callback_data="admin:cancel")
    return builder.as_markup()


def get_back_keyboard(callback_data: str) -> InlineKeyboardMarkup:
    """Oddiy orqaga qaytish tugmasi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Ortga", callback_data=callback_data)
    return builder.as_markup()


INSTAGRAM_URL = "https://www.instagram.com/muh1dd1nov_ai?psln=eTdsMGtodmgxZXlz"
ADMIN_USERNAME = "Muhiddinov_official"


def get_instagram_sub_keyboard() -> InlineKeyboardMarkup:
    """Instagram sahifaga obuna bo'lish tugmalari."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📲 Instagram sahifaga obuna bo'lish", url=INSTAGRAM_URL)
    builder.button(text="✅ Obunani tasdiqlash", callback_data="check_insta_sub")
    builder.adjust(1)
    return builder.as_markup()


def get_contact_admin_keyboard() -> InlineKeyboardMarkup:
    """Administratorga to'g'ridan-to'g'ri havola beruvchi inline klaviatura."""
    builder = InlineKeyboardBuilder()
    builder.button(text="💬 Administratorga yozish (@Muhiddinov_official)", url=f"https://t.me/{ADMIN_USERNAME}")
    builder.button(text="🔙 Asosiy menyu", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()

