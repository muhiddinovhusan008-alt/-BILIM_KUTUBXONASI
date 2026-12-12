"""
Milliy Sertifikat AI — Sinf va fan bo'yicha test tizimi moduli:
- 1. Sinf tanlash (5-sinf .. 11-sinf, profilda saqlanadi, istalgan vaqtda o'zgartiriladi)
- 2. Tanlangan sinfga mos fanlarni ko'rsatish (qat'iy sinf izolyatsiyasi)
- 3. 7 ta test turi (Mavzulashtirilgan, Boblar bo'yicha, Aralash, Murakkab, Namunaviy, Takrorlash, Imtihon shaklidagi) + Ishlangan testlar
- 4. Savollarni aralashtirish (shuffle) va takrorlanmasdan tanlash
- 5. Soxta savollar/natijalarsiz haqiqiy baza holati
- 6. Natijalarni sinf/fan kesimida saqlash va batafsil yechim tahlili
"""

import time
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database import (
    get_user,
    get_or_create_user,
    update_user_profile,
    get_school_classes,
    get_school_class_by_id,
    get_subject_by_id,
    get_grade_subject_breakdown,
    get_questions_by_subject,
    get_questions_filtered,
    get_chapters_by_grade_subject,
    get_topics_by_grade_subject,
    get_question_count_by_category,
    save_detailed_test_result,
    get_user_test_results,
)
from keyboards import (
    get_test_classes_keyboard,
    get_grade_subjects_keyboard,
    get_subject_sections_keyboard,
    get_chapters_keyboard,
    get_topics_keyboard,
    get_quiz_count_keyboard,
    get_quiz_options_keyboard,
)
from states import QuizStates
from utils import (
    escape_html,
    get_score_appraisal,
    get_certificate_grade,
    CERT_SUBJECT_BY_BTN,
    CERT_SUBJECT_BY_ID,
    TEST_CATEGORY_MAP,
)

router = Router()

MAIN_SUBJECT_BUTTONS = list(CERT_SUBJECT_BY_BTN.keys())


def _progress_bar(current: int, total: int, length: int = 8) -> str:
    if total <= 0:
        return "⬜" * length
    filled = max(1, min(length, round((current / total) * length)))
    return "🟦" * filled + "⬜" * (length - filled)


async def _get_active_user_grade(user_id: int, full_name: str = "O'quvchi", username: str = None) -> str:
    """Foydalanuvchi profilidagi faol sinfni qaytaradi (yo'q bo'lsa bo'sh satr)."""
    user = await get_user(user_id)
    if not user:
        user = await get_or_create_user(user_id=user_id, full_name=full_name, username=username)
    saved_grade = (user.get("grade") or "").strip()
    classes = await get_school_classes(only_active=True)
    valid_names = {c["name"] for c in classes}
    return saved_grade if saved_grade in valid_names else ""


async def _prompt_class_selection(target, is_edit: bool = False, intro: str = ""):
    """O'quvchidan sinfni tanlashni so'rash."""
    classes = await get_school_classes(only_active=True)
    header = intro + "\n\n" if intro else ""
    text = (
        f"{header}"
        "<b>🎓 SINFINGIZNI TANLANG</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Test ishlash uchun avval sinfingizni belgilang. "
        "Tanlangan sinf profilingizda saqlanadi va faqat shu sinf dasturiga mos testlar chiqadi.\n\n"
        "<i>Kerakli sinfni tanlang (istalgan vaqtda o‘zgartirish mumkin):</i>"
    )
    markup = get_test_classes_keyboard(classes, action_prefix="pick_test_grade", include_general=False)
    if is_edit:
        try:
            await target.edit_text(text, reply_markup=markup, parse_mode="HTML")
        except Exception:
            await target.answer(text, reply_markup=markup, parse_mode="HTML")
    else:
        await target.answer(text, reply_markup=markup, parse_mode="HTML")


async def _show_grade_subjects(target, grade: str, is_edit: bool = False):
    """Tanlangan sinfga mos fanlar va savollar sonini ko'rsatish."""
    subs = await get_grade_subject_breakdown(grade)
    total_q = sum(s["questions_count"] for s in subs)
    text = (
        f"🎓 <b>Sinf: {escape_html(grade)}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 Ushbu sinf uchun bazadagi jami savollar: <b>{total_q} ta</b>\n\n"
        f"<i>Test ishlash uchun fanni tanlang (qavs ichida shu sinfdagi savollar soni ko‘rsatilgan):</i>"
    )
    markup = get_grade_subjects_keyboard(grade=grade, subjects_with_counts=subs, action_prefix="cert_sub")
    if is_edit:
        try:
            await target.edit_text(text, reply_markup=markup, parse_mode="HTML")
        except Exception:
            await target.answer(text, reply_markup=markup, parse_mode="HTML")
    else:
        await target.answer(text, reply_markup=markup, parse_mode="HTML")


async def _show_subject_sections(target, subject_id: int, grade: str, is_edit: bool = False):
    """Tanlangan sinf va fan ichidagi test bo'limlarini ko'rsatish."""
    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id)
    db_sub = await get_subject_by_id(subject_id)
    sub_name = (db_sub["name"] if db_sub else None) or (sub_meta["name"] if sub_meta else "Fan")
    sub_icon = (sub_meta["icon"] if sub_meta else None) or (db_sub["icon"] if db_sub else "📘")

    counts = await get_question_count_by_category(subject_id, grade=grade)
    total_q = counts.get("__total__", 0)

    text = (
        f"{sub_icon} <b>{escape_html(sub_name).upper()}</b>  |  🎓 <b>{escape_html(grade)}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 <b>{escape_html(grade)}</b> uchun mavjud savollar: <b>{total_q} ta</b>\n\n"
        f"Kerakli test turini tanlang:\n"
        f"• 📚 <b>Mavzulashtirilgan testlar</b>\n"
        f"• 🗂 <b>Boblar bo‘yicha testlar</b>\n"
        f"• 🎲 <b>Aralash testlar</b>\n"
        f"• 🔥 <b>Murakkab testlar</b>\n"
        f"• 📝 <b>Namunaviy testlar</b>\n"
        f"• 🔁 <b>Takrorlash testlari</b>\n"
        f"• 🎓 <b>Imtihon shaklidagi testlar</b>\n"
        f"• ✅ <b>Ishlangan testlar</b>"
    )
    markup = get_subject_sections_keyboard(subject_id, counts=counts, grade=grade)
    if is_edit:
        try:
            await target.edit_text(text, reply_markup=markup, parse_mode="HTML")
        except Exception:
            await target.answer(text, reply_markup=markup, parse_mode="HTML")
    else:
        await target.answer(text, reply_markup=markup, parse_mode="HTML")


# ==================== SINF VA FANLARNI TANLASH ====================

@router.message(F.text == "🎓 Sinf bo‘yicha testlar")
@router.message(F.text == "📝 Test ishlash")
async def start_grade_test_flow(message: Message, state: FSMContext):
    """Test bo'limiga kirish: sinf tanlanmagan bo'lsa avval sinfni so'raydi."""
    await state.clear()
    active_grade = await _get_active_user_grade(
        message.from_user.id,
        full_name=message.from_user.full_name or "O'quvchi",
        username=message.from_user.username
    )
    if not active_grade:
        await _prompt_class_selection(message, is_edit=False)
        return
    await _show_grade_subjects(message, active_grade, is_edit=False)


@router.message(F.text.in_(MAIN_SUBJECT_BUTTONS))
async def handle_subject_reply_button(message: Message, state: FSMContext):
    """Asosiy menyudan fan tugmasi bosilganda (avval sinf tanlanmagan bo'lsa sinf so'raladi)."""
    await state.clear()
    sub = CERT_SUBJECT_BY_BTN.get(message.text)
    if not sub:
        return
    active_grade = await _get_active_user_grade(
        message.from_user.id,
        full_name=message.from_user.full_name or "O'quvchi",
        username=message.from_user.username
    )
    if not active_grade:
        await state.update_data(pending_subject_id=sub["id"])
        await _prompt_class_selection(
            message,
            is_edit=False,
            intro=f"{sub['icon']} <b>{sub['name']}</b> fanidan test boshlash uchun avval sinfingizni tanlang:"
        )
        return

    await _show_subject_sections(message, sub["id"], grade=active_grade, is_edit=False)


@router.callback_query(F.data == "change_test_grade")
async def change_test_grade_cb(call: CallbackQuery, state: FSMContext):
    """Istalgan vaqtda sinfni o'zgartirish."""
    await state.update_data(pending_subject_id=None)
    await _prompt_class_selection(call.message, is_edit=True)
    await call.answer()


@router.callback_query(F.data.startswith("pick_test_grade:"))
async def pick_test_grade_cb(call: CallbackQuery, state: FSMContext):
    """Sinf tanlandi: profilga saqlash va fanga o'tish."""
    cls_id = int(call.data.split(":")[1])
    cls = await get_school_class_by_id(cls_id)
    if not cls:
        await call.answer("Sinf topilmadi!", show_alert=True)
        return

    grade_name = cls["name"]
    await update_user_profile(user_id=call.from_user.id, grade=grade_name)

    data = await state.get_data()
    pending_sub_id = data.get("pending_subject_id")
    await state.update_data(pending_subject_id=None)

    await call.answer(f"✅ {grade_name} tanlandi va profilga saqlandi!")
    if pending_sub_id:
        await _show_subject_sections(call.message, int(pending_sub_id), grade=grade_name, is_edit=True)
    else:
        await _show_grade_subjects(call.message, grade=grade_name, is_edit=True)


@router.callback_query(F.data == "back_to_cert_subjects")
@router.callback_query(F.data == "back_to_subjects_quiz")
async def back_to_subjects_quiz(call: CallbackQuery, state: FSMContext):
    """Sinfga mos fanlar ro'yxatiga qaytish."""
    await state.clear()
    active_grade = await _get_active_user_grade(
        call.from_user.id,
        full_name=call.from_user.full_name or "O'quvchi",
        username=call.from_user.username
    )
    if not active_grade:
        await _prompt_class_selection(call.message, is_edit=True)
    else:
        await _show_grade_subjects(call.message, grade=active_grade, is_edit=True)
    await call.answer()


@router.callback_query(F.data.startswith("cert_sub:"))
@router.callback_query(F.data.startswith("sub_quiz:"))
async def open_cert_subject_sections(call: CallbackQuery, state: FSMContext):
    """Tanlangan fan ichidagi test bo'limlarini ochish."""
    await state.clear()
    subject_id = int(call.data.split(":")[1])
    active_grade = await _get_active_user_grade(
        call.from_user.id,
        full_name=call.from_user.full_name or "O'quvchi",
        username=call.from_user.username
    )
    if not active_grade:
        await state.update_data(pending_subject_id=subject_id)
        await _prompt_class_selection(call.message, is_edit=True)
        await call.answer()
        return

    await _show_subject_sections(call.message, subject_id, grade=active_grade, is_edit=True)
    await call.answer()


# ==================== TEST TURLARI (7 TA BO'LIM) ====================

async def _render_empty_section(call: CallbackQuery, subject_id: int, grade: str, title: str):
    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id)
    db_sub = await get_subject_by_id(subject_id)
    sub_name = (db_sub["name"] if db_sub else None) or (sub_meta["name"] if sub_meta else "Fan")
    sub_icon = (sub_meta["icon"] if sub_meta else None) or (db_sub["icon"] if db_sub else "📘")

    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Bo'limlarga qaytish", callback_data=f"cert_sub:{subject_id}")
    builder.button(text="🔄 Sinfni o‘zgartirish", callback_data="change_test_grade")
    builder.adjust(1)
    await call.message.edit_text(
        f"{sub_icon} <b>{escape_html(sub_name)}</b> ({escape_html(grade)}) — {escape_html(title)}\n\n"
        "📭 <b>Ushbu sinf va bo‘lim uchun hozircha test savollari bazaga kiritilmagan.</b>\n\n"
        "<i>Boshqa sinf yoki bo‘limni tanlashingiz mumkin.</i>",
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("cert_cat:"))
async def open_category(call: CallbackQuery, state: FSMContext):
    """Fan va sinf ichidagi test turini ochish."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    category = parts[2]

    active_grade = await _get_active_user_grade(
        call.from_user.id,
        full_name=call.from_user.full_name or "O'quvchi",
        username=call.from_user.username
    )
    if not active_grade:
        await state.update_data(pending_subject_id=subject_id)
        await _prompt_class_selection(call.message, is_edit=True)
        await call.answer()
        return

    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id)
    db_sub = await get_subject_by_id(subject_id)
    sub_name = (db_sub["name"] if db_sub else None) or (sub_meta["name"] if sub_meta else "Fan")
    sub_icon = (sub_meta["icon"] if sub_meta else None) or (db_sub["icon"] if db_sub else "📘")
    cat_meta = TEST_CATEGORY_MAP.get(category, {"title": "Testlar", "icon": "📝", "desc": ""})

    # 1. Boblar bo'yicha testlar
    if category == "boblar":
        chapters = [c for c in await get_chapters_by_grade_subject(subject_id, active_grade) if c["cnt"] > 0]
        if not chapters:
            await _render_empty_section(call, subject_id, active_grade, cat_meta["title"])
            return
        await state.update_data(chapter_list=[c["chapter"] for c in chapters], active_grade=active_grade)
        await call.message.edit_text(
            f"{sub_icon} <b>{escape_html(sub_name)} ({escape_html(active_grade)}) — 🗂 Boblar bo‘yicha</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>Test yechish uchun bobni tanlang:</i>",
            reply_markup=get_chapters_keyboard(subject_id, chapters),
            parse_mode="HTML"
        )
        await call.answer()
        return

    # 2. Mavzulashtirilgan testlar
    if category == "mavzulashtirilgan":
        topics = [t for t in await get_topics_by_grade_subject(subject_id, active_grade) if t["cnt"] > 0]
        if not topics:
            await _render_empty_section(call, subject_id, active_grade, cat_meta["title"])
            return
        await state.update_data(topic_list=[t["topic"] for t in topics], active_grade=active_grade)
        await call.message.edit_text(
            f"{sub_icon} <b>{escape_html(sub_name)} ({escape_html(active_grade)}) — 📚 Mavzulashtirilgan</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "<i>Test yechish uchun aniq mavzuni tanlang:</i>",
            reply_markup=get_topics_keyboard(subject_id, category, topics),
            parse_mode="HTML"
        )
        await call.answer()
        return

    # 3. Boshqa bo'limlar (Aralash, Murakkab, Namunaviy, Takrorlash, Imtihon)
    questions = await get_questions_filtered(
        subject_id=subject_id,
        grade=active_grade,
        category=category,
        limit=500
    )
    total_avail = len(questions)
    if total_avail == 0:
        await _render_empty_section(call, subject_id, active_grade, cat_meta["title"])
        return

    data = await state.get_data()
    shuffle = data.get("shuffle_mode", True)

    text = (
        f"{sub_icon} <b>{escape_html(sub_name)}</b>  |  🎓 <b>{escape_html(active_grade)}</b>\n"
        f"{cat_meta['icon']} <b>Bo‘lim:</b> {cat_meta['title']}\n"
        f"<i>{cat_meta.get('desc', '')}</i>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 Bu sinf va bo‘limdagi mavjud savollar: <b>{total_avail} ta</b>\n\n"
        f"Savollar tartibi va sonini tanlang:"
    )
    await call.message.edit_text(
        text,
        reply_markup=get_quiz_count_keyboard(subject_id, category=category, total_avail=total_avail, shuffle=shuffle),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("toggle_shuffle:"))
async def toggle_shuffle_handler(call: CallbackQuery, state: FSMContext):
    """Savollarni aralashtirish rejimini yoqish/o'chirish."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    category = parts[2]
    data = await state.get_data()
    new_shuffle = not data.get("shuffle_mode", True)
    await state.update_data(shuffle_mode=new_shuffle)

    active_grade = await _get_active_user_grade(call.from_user.id)
    questions = await get_questions_filtered(subject_id=subject_id, grade=active_grade or None, category=category, limit=500)
    await call.message.edit_reply_markup(
        reply_markup=get_quiz_count_keyboard(subject_id, category=category, total_avail=len(questions), shuffle=new_shuffle)
    )
    await call.answer("🔀 Aralashtirish yoqildi" if new_shuffle else "📋 Tartib bo'yicha tanlandi")


@router.callback_query(F.data.startswith("cert_chapter:"))
async def start_chapter_quiz(call: CallbackQuery, state: FSMContext):
    """Tanlangan bob bo'yicha testni boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    chap_idx = int(parts[2])

    active_grade = await _get_active_user_grade(call.from_user.id)
    data = await state.get_data()
    chapter_list = data.get("chapter_list", [])
    if chap_idx >= len(chapter_list):
        chapters = [c for c in await get_chapters_by_grade_subject(subject_id, active_grade) if c["cnt"] > 0]
        chapter_list = [c["chapter"] for c in chapters]

    chapter_name = chapter_list[chap_idx] if chap_idx < len(chapter_list) else None
    shuffle = data.get("shuffle_mode", True)
    questions = await get_questions_filtered(
        subject_id=subject_id,
        grade=active_grade or None,
        category="boblar",
        chapter=chapter_name,
        limit=30,
        shuffle=shuffle
    )
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        grade=active_grade,
        category="boblar",
        test_title=chapter_name or "Boblar bo'yicha test",
        questions=questions
    )


@router.callback_query(F.data.startswith("cert_topic:"))
async def start_topic_quiz(call: CallbackQuery, state: FSMContext):
    """Mavzulashtirilgan testda tanlangan mavzu bo'yicha testni boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    category = parts[2]
    topic_idx = int(parts[3])

    active_grade = await _get_active_user_grade(call.from_user.id)
    data = await state.get_data()
    topic_list = data.get("topic_list", [])
    if topic_idx >= len(topic_list):
        topics = [t for t in await get_topics_by_grade_subject(subject_id, active_grade) if t["cnt"] > 0]
        topic_list = [t["topic"] for t in topics]

    topic_name = topic_list[topic_idx] if topic_idx < len(topic_list) else None
    shuffle = data.get("shuffle_mode", True)
    questions = await get_questions_filtered(
        subject_id=subject_id,
        grade=active_grade or None,
        category=category,
        topic=topic_name,
        limit=30,
        shuffle=shuffle
    )
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        grade=active_grade,
        category=category,
        test_title=topic_name or "Mavzulashtirilgan test",
        questions=questions
    )


@router.callback_query(F.data.startswith("cert_start_cat:"))
async def start_category_mixed_quiz(call: CallbackQuery, state: FSMContext):
    """Kategoriyadagi barcha mavzulardan aralash test boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    category = parts[2]
    active_grade = await _get_active_user_grade(call.from_user.id)
    data = await state.get_data()
    shuffle = data.get("shuffle_mode", True)

    questions = await get_questions_filtered(
        subject_id=subject_id,
        grade=active_grade or None,
        category="aralash" if category == "mavzulashtirilgan" else category,
        limit=20,
        shuffle=shuffle
    )
    cat_title = TEST_CATEGORY_MAP.get(category, {}).get("title", "Test")
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        grade=active_grade,
        category=category,
        test_title=cat_title,
        questions=questions
    )


@router.callback_query(F.data.startswith("cert_run:"))
async def start_cert_quiz(call: CallbackQuery, state: FSMContext):
    """Tanlangan sinf, kategoriya va savollar soni bilan testni boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    category = parts[2]
    limit = int(parts[3])
    active_grade = await _get_active_user_grade(call.from_user.id)
    data = await state.get_data()
    shuffle = data.get("shuffle_mode", True)

    questions = await get_questions_filtered(
        subject_id=subject_id,
        grade=active_grade or None,
        category=category,
        limit=limit,
        shuffle=shuffle
    )
    cat_title = TEST_CATEGORY_MAP.get(category, {}).get("title", "Test")
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        grade=active_grade,
        category=category,
        test_title=cat_title,
        questions=questions
    )


@router.callback_query(F.data.startswith("practice_weak:"))
async def start_weak_topic_practice(call: CallbackQuery, state: FSMContext):
    """O'quvchi ko'p xato qilgan mavzudan darhol mashq boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    weak_idx = int(parts[2])
    data = await state.get_data()
    weak_list = data.get("weak_topics_list", [])
    topic_name = weak_list[weak_idx] if weak_idx < len(weak_list) else None
    active_grade = await _get_active_user_grade(call.from_user.id)

    questions = await get_questions_filtered(
        subject_id=subject_id,
        grade=active_grade or None,
        topic=topic_name,
        limit=15,
        shuffle=True
    )
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        grade=active_grade,
        category="mavzulashtirilgan",
        test_title=f"Xatolar ustida ishlash: {topic_name or 'Mavzu'}",
        questions=questions
    )


@router.callback_query(F.data.startswith("cert_completed:"))
async def show_subject_completed_tests(call: CallbackQuery):
    """Tanlangan sinf va fan bo'yicha avval ishlangan testlar ro'yxati."""
    subject_id = int(call.data.split(":")[1])
    active_grade = await _get_active_user_grade(call.from_user.id)
    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id, {})
    db_sub = await get_subject_by_id(subject_id)
    sub_name = (db_sub["name"] if db_sub else None) or sub_meta.get("name", "Fan")
    sub_icon = sub_meta.get("icon") or (db_sub["icon"] if db_sub else "📘")

    results = await get_user_test_results(
        user_id=call.from_user.id,
        subject_id=subject_id,
        grade=active_grade or None,
        limit=8
    )

    builder = InlineKeyboardBuilder()
    if not results:
        builder.button(text="📝 Yangi test boshlash", callback_data=f"cert_sub:{subject_id}")
        await call.message.edit_text(
            f"{sub_icon} <b>{escape_html(sub_name)} ({escape_html(active_grade or 'Barcha')}) — ✅ Ishlangan testlar</b>\n\n"
            "Siz hali bu sinf va fandan test ishlamagansiz.",
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
        await call.answer()
        return

    lines = [
        f"{sub_icon} <b>{escape_html(sub_name)} ({escape_html(active_grade or 'Umumiy')}) — ✅ ISHLANGAN TESTLAR</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        "<i>Batafsil natija va yechimlarni ko‘rish uchun istalgan urinishni bosing:</i>"
    ]
    for r in results:
        pct = r.get("percent") or round((r["correct_answers"] / max(1, r["total_questions"])) * 100, 1)
        cat_info = TEST_CATEGORY_MAP.get(r.get("category", ""), {})
        cat_icon = cat_info.get("icon", "📝")
        builder.button(
            text=f"{cat_icon} {r['correct_answers']}/{r['total_questions']} ({pct}%) • +{r['score']} ball",
            callback_data=f"view_result:{r['id']}"
        )
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="⬅️ Bo'limlar", callback_data=f"cert_sub:{subject_id}"),
        InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"),
    )
    await call.message.edit_text("\n".join(lines), reply_markup=builder.as_markup(), parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data.startswith("start_quiz:"))
async def start_quiz_session(call: CallbackQuery, state: FSMContext):
    """Eski oqim bilan moslik: aralash testni boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    desired_count = int(parts[2])
    active_grade = await _get_active_user_grade(call.from_user.id)
    questions = await get_questions_filtered(
        subject_id=subject_id,
        grade=active_grade or None,
        limit=desired_count,
        shuffle=True
    )
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        grade=active_grade,
        category="aralash",
        test_title="Aralash test",
        questions=questions
    )


async def _begin_quiz_session(
    call: CallbackQuery,
    state: FSMContext,
    subject_id: int,
    grade: str,
    category: str,
    test_title: str,
    questions: list
):
    if not questions:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="⬅️ Bo'limlarga qaytish", callback_data=f"cert_sub:{subject_id}"))
        await call.message.edit_text(
            "📭 Ushbu sinf va bo'limda hozircha test savollari mavjud emas.",
            reply_markup=builder.as_markup()
        )
        await call.answer()
        return

    subject = await get_subject_by_id(subject_id)
    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id, {})
    subject_name = (subject["name"] if subject else None) or sub_meta.get("name", "Fan")
    subject_icon = sub_meta.get("icon") or (subject["icon"] if subject else "📝")

    await state.set_state(QuizStates.answering)
    await state.update_data(
        subject_id=subject_id,
        grade=grade,
        subject_name=subject_name,
        subject_icon=subject_icon,
        category=category,
        test_title=test_title,
        questions=questions,
        current_index=0,
        total_questions=len(questions),
        answers_map={},
        started_at=int(time.time()),
    )

    await send_next_question(call.message, state, is_edit=True)
    await call.answer()


# ==================== TEST JARAYONI ====================

async def send_next_question(message: Message, state: FSMContext, is_edit: bool = False):
    """Navbatdagi savolni foydalanuvchiga yuborish."""
    data = await state.get_data()
    questions = data.get("questions", [])
    idx = data.get("current_index", 0)
    total = data.get("total_questions", len(questions))
    subject_name = data.get("subject_name", "Fan")
    subject_icon = data.get("subject_icon", "📝")
    grade = data.get("grade", "")
    test_title = data.get("test_title", "Test")
    answers_map = data.get("answers_map", {})

    if idx >= len(questions):
        await finish_quiz(message, state, is_edit=is_edit)
        return

    q = questions[idx]
    q_num = idx + 1
    bar = _progress_bar(q_num, total)
    prev_selected = answers_map.get(str(idx))
    chosen_note = f"\n✅ <i>Tanlangan javob: <b>{prev_selected}</b></i>" if prev_selected else ""
    grade_badge = f" ({escape_html(grade)})" if grade else ""
    meta_parts = [p for p in [q.get("chapter"), q.get("topic")] if p]
    meta_line = f"📌 <i>{escape_html(' • '.join(meta_parts))}</i>\n" if meta_parts else ""

    text = (
        f"{subject_icon} <b>{escape_html(subject_name)}{grade_badge}</b> • <i>{escape_html(test_title)}</i>\n"
        f"{meta_line}"
        f"{bar}  <b>{q_num}/{total}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ <b>{escape_html(q['question_text'])}</b>\n\n"
        f"<b>A)</b> {escape_html(q['option_a'])}\n"
        f"<b>B)</b> {escape_html(q['option_b'])}\n"
        f"<b>C)</b> {escape_html(q['option_c'])}\n"
        f"<b>D)</b> {escape_html(q['option_d'])}"
        f"{chosen_note}\n\n"
        f"<i>To‘g‘ri javob variantini tanlang:</i>"
    )

    markup = get_quiz_options_keyboard(current_index=q_num, total_count=total, show_prev=(idx > 0))

    if is_edit:
        try:
            await message.edit_text(text, reply_markup=markup, parse_mode="HTML")
        except Exception:
            await message.answer(text, reply_markup=markup, parse_mode="HTML")
    else:
        await message.answer(text, reply_markup=markup, parse_mode="HTML")


@router.callback_query(QuizStates.answering, F.data.startswith("ans:"))
async def process_quiz_answer(call: CallbackQuery, state: FSMContext):
    """Foydalanuvchi javobini qabul qilish va keyingi savolga o'tish."""
    selected_option = call.data.split(":")[1].upper()
    data = await state.get_data()

    idx = data.get("current_index", 0)
    answers_map = dict(data.get("answers_map", {}))
    answers_map[str(idx)] = selected_option

    await state.update_data(
        current_index=idx + 1,
        answers_map=answers_map
    )

    await send_next_question(call.message, state, is_edit=True)
    await call.answer(f"Tanlandi: {selected_option}")


@router.callback_query(QuizStates.answering, F.data == "quiz_prev")
async def quiz_prev_handler(call: CallbackQuery, state: FSMContext):
    """Oldingi savolga qaytish."""
    data = await state.get_data()
    idx = max(0, data.get("current_index", 0) - 1)
    await state.update_data(current_index=idx)
    await send_next_question(call.message, state, is_edit=True)
    await call.answer()


@router.callback_query(QuizStates.answering, F.data == "quiz_skip")
async def quiz_skip_handler(call: CallbackQuery, state: FSMContext):
    """Savolni o'tkazib keyingi savolga o'tish."""
    data = await state.get_data()
    idx = data.get("current_index", 0) + 1
    await state.update_data(current_index=idx)
    await send_next_question(call.message, state, is_edit=True)
    await call.answer("Keyingi savol")


@router.callback_query(QuizStates.answering, F.data == "stop_quiz")
async def stop_quiz_handler(call: CallbackQuery, state: FSMContext):
    """Testni yakunlash tugmasi bosilganda."""
    await finish_quiz(call.message, state, is_edit=True, is_stopped=True)
    await call.answer("Test yakunlandi!")


async def finish_quiz(message: Message, state: FSMContext, is_edit: bool = False, is_stopped: bool = False):
    """Test natijalarini hisoblash, sinf/fan/mavzu bilan saqlash va xatolar tahlilini berish."""
    data = await state.get_data()
    user_id = message.chat.id
    subject_id = data.get("subject_id", 1)
    grade = data.get("grade", "")
    subject_name = data.get("subject_name", "Fan")
    subject_icon = data.get("subject_icon", "📝")
    category = data.get("category", "umumiy")
    test_title = data.get("test_title", "Test")
    questions = data.get("questions", [])
    answers_map = data.get("answers_map", {})
    started_at = data.get("started_at", int(time.time()))
    duration_seconds = max(1, int(time.time()) - started_at)

    detailed_answers = []
    correct_count = 0
    wrong_count = 0
    weak_topic_counts = {}

    for idx, q in enumerate(questions):
        sel = answers_map.get(str(idx))
        corr = q["correct_option"].upper()
        is_corr = (sel == corr)
        if sel is not None and is_corr:
            correct_count += 1
        else:
            wrong_count += 1
            t_name = q.get("topic") or "Umumiy"
            weak_topic_counts[t_name] = weak_topic_counts.get(t_name, 0) + 1

        detailed_answers.append({
            "question_id": q["id"],
            "grade": q.get("grade") or grade,
            "chapter": q.get("chapter", ""),
            "topic": q.get("topic", ""),
            "source": q.get("source", ""),
            "question_text": q["question_text"],
            "options": {
                "A": q["option_a"],
                "B": q["option_b"],
                "C": q["option_c"],
                "D": q["option_d"],
            },
            "selected": sel or "Belgilanmagan",
            "correct": corr,
            "is_correct": is_corr,
            "points": q.get("points", 2),
            "explanation": q.get("explanation", "")
        })

    total_q = max(1, len(questions))
    percent = round((correct_count / total_q) * 100, 1)

    saved = await save_detailed_test_result(
        user_id=user_id,
        subject_id=subject_id,
        total_questions=len(questions),
        correct_answers=correct_count,
        wrong_answers=wrong_count,
        category=category,
        test_title=test_title,
        answers=detailed_answers,
        duration_seconds=duration_seconds,
        grade=grade
    )

    score_earned = saved["score"]
    result_id = saved["id"]

    await state.clear()
    appraisal = get_score_appraisal(percent)
    cert = get_certificate_grade(percent)

    mins, secs = divmod(duration_seconds, 60)
    time_str = f"{mins} daq {secs} son" if mins else f"{secs} soniya"

    mini_grid = " ".join(
        f"{i+1}.{'✅' if a['is_correct'] else '❌'}"
        for i, a in enumerate(detailed_answers[:15])
    )
    if len(detailed_answers) > 15:
        mini_grid += " ..."

    weak_line = ""
    if weak_topic_counts:
        top_weak = sorted(weak_topic_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        weak_str = ", ".join(f"{escape_html(t)} ({cnt} ta)" for t, cnt in top_weak)
        weak_line = f"\n⚠️ <b>Xato qilingan mavzular:</b> {weak_str}"

    grade_line = f"🎓 <b>Sinf:</b> {escape_html(grade)}\n" if grade else ""
    text = (
        f"🏁 <b>TEST YAKUNLANDI!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"{grade_line}"
        f"{subject_icon} <b>Fan:</b> {escape_html(subject_name)}\n"
        f"📂 <b>Bo‘lim:</b> {escape_html(test_title)}\n"
        f"⏱ <b>Sarflangan vaqt:</b> {time_str}\n\n"
        f"⭐️ <b>Umumiy ball:</b> +{score_earned} ball\n"
        f"✅ <b>To‘g‘ri javoblar:</b> {correct_count} ta\n"
        f"❌ <b>Noto‘g‘ri javoblar:</b> {wrong_count} ta\n"
        f"📈 <b>Natija foizi:</b> {percent}%\n"
        f"🎖 <b>Daraja:</b> {cert['badge']} — <i>{cert['label']}</i>"
        f"{weak_line}\n\n"
        f"📋 <b>Savollar xaritasi:</b>\n{mini_grid}\n\n"
        f"{appraisal}\n\n"
        f"<i>📖 Har bir savolning to‘g‘ri javobi va batafsil izohini ko‘rish uchun pastdagi tugmani bosing:</i>"
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="📖 Batafsil tahlil va yechimlar", callback_data=f"review_q:{result_id}:0")
    builder.button(text="🔄 Shu bo‘limda qayta test", callback_data=f"cert_run:{subject_id}:{category}:{len(questions)}")
    builder.button(text=f"{subject_icon} {subject_name} bo‘limlari", callback_data=f"cert_sub:{subject_id}")
    builder.button(text="🏆 Reytingni ko‘rish", callback_data="rating:top")
    builder.button(text="🏠 Asosiy menyu", callback_data="back_to_main")
    builder.adjust(1)

    if is_edit:
        try:
            await message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
        except Exception:
            await message.answer(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    else:
        await message.answer(text, reply_markup=builder.as_markup(), parse_mode="HTML")
