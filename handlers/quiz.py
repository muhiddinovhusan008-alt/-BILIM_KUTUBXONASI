"""
Milliy Sertifikat AI — Test tizimi moduli:
- 7 ta asosiy fan uchun 6 ta bo'lim (Milliy sertifikat, Namunaviy, Murakkab, Repetitsion, Mavzulashtirilgan, Ishlangan testlar)
- Savollar, A/B/C/D javob variantlari, oldingi/keyingi navigatsiya va yakunlash tugmasi
- Batafsil natijalar (ball, to'g'ri, noto'g'ri, foiz, sertifikat darajasi) va har bir savolning yechimi/tushuntirishi.
"""

import time
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

from database import (
    get_subject_by_id,
    get_questions_by_subject,
    get_questions_filtered,
    get_topics_by_subject_and_category,
    get_question_count_by_category,
    save_detailed_test_result,
    get_user_test_results
)
from keyboards import (
    get_cert_subjects_keyboard,
    get_subject_sections_keyboard,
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


async def _show_subject_sections(target, subject_id: int, is_edit: bool = False):
    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id)
    db_sub = await get_subject_by_id(subject_id)
    sub_name = (db_sub["name"] if db_sub else None) or (sub_meta["name"] if sub_meta else "Fan")
    sub_icon = (sub_meta["icon"] if sub_meta else None) or (db_sub["icon"] if db_sub else "📘")
    counts = await get_question_count_by_category(subject_id)
    total_q = sum(counts.values())

    text = (
        f"{sub_icon} <b>{escape_html(sub_name).upper()} — MILLIY SERTIFIKAT AI</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 <i>Bazadagi jami savollar:</i> <b>{total_q} ta</b>\n\n"
        f"Tayyorlanish bo‘limini tanlang:\n"
        f"• 🎓 <b>Milliy sertifikat testlari</b> — imtihon darajasida\n"
        f"• 📝 <b>Namunaviy testlar</b> — asosiy mashqlar\n"
        f"• 🔥 <b>Murakkab testlar</b> — A / A+ uchun yuqori daraja\n"
        f"• ⏱ <b>Repetitsion testlar</b> — sinov imtihonlari\n"
        f"• 📚 <b>Mavzulashtirilgan testlar</b> — mavzular kesimida\n"
        f"• ✅ <b>Ishlangan testlar</b> — natija va yechimlar tahlili"
    )
    markup = get_subject_sections_keyboard(subject_id, counts=counts)
    if is_edit:
        try:
            await target.edit_text(text, reply_markup=markup, parse_mode="HTML")
        except Exception:
            await target.answer(text, reply_markup=markup, parse_mode="HTML")
    else:
        await target.answer(text, reply_markup=markup, parse_mode="HTML")


# ==================== FANLAR VA BO'LIMLAR ====================

@router.message(F.text.in_(MAIN_SUBJECT_BUTTONS))
async def handle_subject_reply_button(message: Message, state: FSMContext):
    """Asosiy menyudan 7 ta fan tugmalaridan biri bosilganda."""
    await state.clear()
    sub = CERT_SUBJECT_BY_BTN.get(message.text)
    if not sub:
        return
    await _show_subject_sections(message, sub["id"], is_edit=False)


@router.message(F.text == "📝 Test ishlash")
async def show_quiz_subjects(message: Message, state: FSMContext):
    """Test topshirish uchun fanni tanlash."""
    await state.clear()
    text = (
        "<b>📝 MILLIY SERTIFIKAT TEST TIZIMI</b>\n\n"
        "Tayyorgarlik ko‘rish uchun fanni tanlang:"
    )
    await message.answer(text, reply_markup=get_cert_subjects_keyboard(action_prefix="cert_sub"), parse_mode="HTML")


@router.callback_query(F.data == "back_to_cert_subjects")
@router.callback_query(F.data == "back_to_subjects_quiz")
async def back_to_subjects_quiz(call: CallbackQuery, state: FSMContext):
    """Fanlar ro'yxatiga qaytish."""
    await state.clear()
    text = (
        "<b>📝 MILLIY SERTIFIKAT TEST TIZIMI</b>\n\n"
        "Tayyorgarlik ko‘rish uchun fanni tanlang:"
    )
    await call.message.edit_text(
        text,
        reply_markup=get_cert_subjects_keyboard(action_prefix="cert_sub"),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("cert_sub:"))
async def open_cert_subject_sections(call: CallbackQuery, state: FSMContext):
    """Tanlangan fan ichidagi 6 ta bo'limni ochish."""
    await state.clear()
    subject_id = int(call.data.split(":")[1])
    await _show_subject_sections(call.message, subject_id, is_edit=True)
    await call.answer()


@router.callback_query(F.data.startswith("cert_cat:"))
async def open_category(call: CallbackQuery, state: FSMContext):
    """Fan ichidagi bo'lim bosilganda (Mavzulashtirilgan -> mavzular, boshqalar -> savol soni)."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    category = parts[2]

    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id, {})
    cat_meta = TEST_CATEGORY_MAP.get(category, {"title": "Testlar", "icon": "📝", "desc": ""})

    if category == "mavzulashtirilgan":
        topics = await get_topics_by_subject_and_category(subject_id, category)
        if not topics:
            builder = InlineKeyboardBuilder()
            builder.button(text="⬅️ Bo'limlarga qaytish", callback_data=f"cert_sub:{subject_id}")
            await call.message.edit_text(
                f"{sub_meta.get('icon', '📚')} <b>{escape_html(sub_meta.get('name', 'Fan'))}</b> — {cat_meta['title']}\n\n"
                "Ushbu bo'limda hozircha mavzular mavjud emas.",
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            await call.answer()
            return

        # Mavzular ro'yxatini FSMga vaqtincha yozib qo'yamiz (indeks orqali callback 64-bayt chegarasidan oshmasligi uchun)
        await state.update_data(topic_list=[t["topic"] for t in topics])
        text = (
            f"{sub_meta.get('icon', '📚')} <b>{escape_html(sub_meta.get('name', 'Fan'))} — {cat_meta['icon']} {cat_meta['title']}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"<i>Test yechish uchun aniq mavzuni tanlang:</i>"
        )
        await call.message.edit_text(
            text,
            reply_markup=get_topics_keyboard(subject_id, category, topics),
            parse_mode="HTML"
        )
        await call.answer()
        return

    # Boshqa bo'limlar uchun mavjud savollar sonini tekshirish
    questions = await get_questions_filtered(subject_id=subject_id, category=category, limit=100)
    total_avail = len(questions)

    if total_avail == 0:
        builder = InlineKeyboardBuilder()
        builder.button(text="⬅️ Bo'limlarga qaytish", callback_data=f"cert_sub:{subject_id}")
        await call.message.edit_text(
            f"{sub_meta.get('icon', '📘')} <b>{escape_html(sub_meta.get('name', 'Fan'))}</b> — {cat_meta['icon']} {cat_meta['title']}\n\n"
            "Hozircha bu bo‘limda test savollari joylanmagan. Admin tez orada qo‘shadi.",
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
        await call.answer()
        return

    text = (
        f"{sub_meta.get('icon', '📘')} <b>{escape_html(sub_meta.get('name', 'Fan'))}</b>\n"
        f"{cat_meta['icon']} <b>Bo‘lim:</b> {cat_meta['title']}\n"
        f"<i>{cat_meta.get('desc', '')}</i>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 Mavjud savollar: <b>{total_avail} ta</b>\n\n"
        f"Test savollari sonini tanlang:"
    )
    await call.message.edit_text(
        text,
        reply_markup=get_quiz_count_keyboard(subject_id, category=category, total_avail=total_avail),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("cert_topic:"))
async def start_topic_quiz(call: CallbackQuery, state: FSMContext):
    """Mavzulashtirilgan testda tanlangan mavzu bo'yicha testni boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    category = parts[2]
    topic_idx = int(parts[3])

    data = await state.get_data()
    topic_list = data.get("topic_list", [])
    if topic_idx >= len(topic_list):
        topics = await get_topics_by_subject_and_category(subject_id, category)
        topic_list = [t["topic"] for t in topics]

    topic_name = topic_list[topic_idx] if topic_idx < len(topic_list) else None
    questions = await get_questions_filtered(
        subject_id=subject_id,
        category=category,
        topic=topic_name,
        limit=30
    )
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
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
    questions = await get_questions_filtered(subject_id=subject_id, category=category, limit=20)
    cat_title = TEST_CATEGORY_MAP.get(category, {}).get("title", "Test")
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        category=category,
        test_title=cat_title,
        questions=questions
    )


@router.callback_query(F.data.startswith("cert_run:"))
async def start_cert_quiz(call: CallbackQuery, state: FSMContext):
    """Tanlangan kategoriya va savollar soni bilan testni boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    category = parts[2]
    limit = int(parts[3])
    questions = await get_questions_filtered(subject_id=subject_id, category=category, limit=limit)
    cat_title = TEST_CATEGORY_MAP.get(category, {}).get("title", "Test")
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        category=category,
        test_title=cat_title,
        questions=questions
    )


@router.callback_query(F.data.startswith("cert_completed:"))
async def show_subject_completed_tests(call: CallbackQuery):
    """Tanlangan fan bo'yicha avval ishlangan testlar ro'yxati."""
    subject_id = int(call.data.split(":")[1])
    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id, {})
    results = await get_user_test_results(user_id=call.from_user.id, subject_id=subject_id, limit=8)

    builder = InlineKeyboardBuilder()
    if not results:
        builder.button(text="📝 Yangi test boshlash", callback_data=f"cert_cat:{subject_id}:milliy_sertifikat")
        builder.button(text="⬅️ Bo'limlarga qaytish", callback_data=f"cert_sub:{subject_id}")
        builder.adjust(1)
        await call.message.edit_text(
            f"{sub_meta.get('icon', '📘')} <b>{escape_html(sub_meta.get('name', 'Fan'))} — ✅ Ishlangan testlar</b>\n\n"
            "Siz hali bu fandan test ishlamagansiz.\n"
            "Birinchi testingizni hoziroq boshlashingiz mumkin!",
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
        await call.answer()
        return

    lines = [
        f"{sub_meta.get('icon', '📘')} <b>{escape_html(sub_meta.get('name', 'Fan'))} — ✅ ISHLANGAN TESTLAR</b>",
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


# ==================== ESKI START_QUIZ MOSLIGI ====================

@router.callback_query(F.data.startswith("sub_quiz:"))
async def choose_quiz_length(call: CallbackQuery):
    """Eski oqim bilan moslik: fandan bo'limlarni ochish."""
    subject_id = int(call.data.split(":")[1])
    await _show_subject_sections(call.message, subject_id, is_edit=True)
    await call.answer()


@router.callback_query(F.data.startswith("start_quiz:"))
async def start_quiz_session(call: CallbackQuery, state: FSMContext):
    """Umumiy aralash testni boshlash."""
    parts = call.data.split(":")
    subject_id = int(parts[1])
    desired_count = int(parts[2])
    questions = await get_questions_by_subject(subject_id=subject_id, limit=desired_count)
    await _begin_quiz_session(
        call, state,
        subject_id=subject_id,
        category="umumiy",
        test_title="Umumiy test",
        questions=questions
    )


async def _begin_quiz_session(
    call: CallbackQuery,
    state: FSMContext,
    subject_id: int,
    category: str,
    test_title: str,
    questions: list
):
    if not questions:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="⬅️ Bo'limlarga qaytish", callback_data=f"cert_sub:{subject_id}"))
        await call.message.edit_text(
            "Ushbu bo'limda hozircha test savollari mavjud emas.",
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
    test_title = data.get("test_title", "Test")
    answers_map = data.get("answers_map", {})

    if idx >= len(questions):
        await finish_quiz(message, state, is_edit=is_edit)
        return

    q = questions[idx]
    q_num = idx + 1
    bar = _progress_bar(q_num, total)
    prev_selected = answers_map.get(str(idx))
    chosen_note = f"\n✅ <i>Siz tanlagan variant: <b>{prev_selected}</b></i>" if prev_selected else ""

    text = (
        f"{subject_icon} <b>{escape_html(subject_name)}</b> • <i>{escape_html(test_title)}</i>\n"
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
    """Test natijalarini hisoblash, batafsil tahlil bilan bazaga saqlash va hisobot berish."""
    data = await state.get_data()
    user_id = message.chat.id
    subject_id = data.get("subject_id", 1)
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

    for idx, q in enumerate(questions):
        sel = answers_map.get(str(idx))
        # Agar muddatidan oldin yakunlangan bo'lsa, faqat javob berilgan yoki ko'rilgan savollarni emas,
        # balki barcha test savollarini tahlilga kiritamiz (belgilanmaganlar noto'g'ri/belgilanmagan hisoblanadi)
        if is_stopped and str(idx) not in answers_map and idx > 0 and len(answers_map) > 0:
            # Foydalanuvchi javob berib ulgurmagan oxirgi savollar ham tahlilda ko'rinsin
            pass
        corr = q["correct_option"].upper()
        is_corr = (sel == corr)
        if sel is not None:
            if is_corr:
                correct_count += 1
            else:
                wrong_count += 1
        else:
            wrong_count += 1

        detailed_answers.append({
            "question_id": q["id"],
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
        duration_seconds=duration_seconds
    )

    score_earned = saved["score"]
    result_id = saved["id"]

    await state.clear()
    appraisal = get_score_appraisal(percent)
    cert = get_certificate_grade(percent)

    mins, secs = divmod(duration_seconds, 60)
    time_str = f"{mins} daq {secs} son" if mins else f"{secs} soniya"
    status_title = "🏁 <b>TEST YAKUNLANDI!</b>"

    # Qisqacha savollar holati (1.✅ 2.❌ ...)
    mini_grid = " ".join(
        f"{i+1}.{'✅' if a['is_correct'] else '❌'}"
        for i, a in enumerate(detailed_answers[:15])
    )
    if len(detailed_answers) > 15:
        mini_grid += " ..."

    text = (
        f"{status_title}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"{subject_icon} <b>Fan:</b> {escape_html(subject_name)}\n"
        f"📂 <b>Bo‘lim:</b> {escape_html(test_title)}\n"
        f"⏱ <b>Sarflangan vaqt:</b> {time_str}\n\n"
        f"⭐️ <b>Umumiy ball:</b> +{score_earned} ball\n"
        f"✅ <b>To‘g‘ri javoblar:</b> {correct_count} ta\n"
        f"❌ <b>Noto‘g‘ri javoblar:</b> {wrong_count} ta\n"
        f"📈 <b>Natija foizi:</b> {percent}%\n"
        f"🎖 <b>Sertifikat darajasi:</b> {cert['badge']} — <i>{cert['label']}</i>\n\n"
        f"📋 <b>Savollar xaritasi:</b>\n{mini_grid}\n\n"
        f"{appraisal}\n\n"
        f"<i>📖 Har bir savolning to‘g‘ri javobi va batafsil yechimini ko‘rish uchun pastdagi tugmani bosing:</i>"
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
