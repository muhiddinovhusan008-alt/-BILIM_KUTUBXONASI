from typing import Optional
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import ADMIN_IDS, WEBHOOK_URL
from database import (
    get_or_create_user, get_user, update_user_profile, update_user_region, get_user_rank,
    get_user_stats_summary, get_user_test_results, get_test_result_by_id,
    get_school_classes, get_school_class_by_id,
    set_user_subscribed_insta, is_user_subscribed_insta
)
from keyboards import (
    get_main_keyboard,
    get_cancel_keyboard,
    get_profile_keyboard,
    get_test_classes_keyboard,
    get_regions_keyboard,
    get_subjects_keyboard,
    get_rating_menu_keyboard,
    get_daily_menu_keyboard,
    get_admin_main_keyboard,
    get_instagram_sub_keyboard
)
from states import EditProfileStates, InstagramVerifyStates
from utils import (
    is_admin, format_user_profile, escape_html,
    UZBEKISTAN_REGIONS, TEST_CATEGORY_MAP, get_certificate_grade
)

router = Router()


def _build_welcome_text(full_name: str, confirmed: bool = False) -> str:
    prefix = "🎉 <b>TABRIKLAYMIZ! OBUNANGIZ TASDIQLANDI!</b>\n\n" if confirmed else ""
    return (
        f"{prefix}"
        f"Assalomu alaykum, <b>{escape_html(full_name)}</b>!\n\n"
        f"🎓 <b>MILLIY SERTIFIKAT AI</b> — O‘zbekiston Milliy sertifikat imtihonlariga tayyorlovchi zamonaviy ta'lim platformasiga xush kelibsiz!\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📘 <b>7 ta asosiy fan:</b> Matematika, Fizika, Tarix, Kimyo, Ona tili, Biologiya, Ingliz tili\n"
        f"📝 <b>6 ta tayyorgarlik bo‘limi:</b> Milliy sertifikat, Namunaviy, Murakkab, Repetitsion, Mavzulashtirilgan va Ishlangan testlar\n"
        f"📅 <b>Kunlik 5 ta savol:</b> Har kuni yangi mashqlar va kunlik seriya (streak)\n"
        f"🌍 <b>Reyting tizimi:</b> Umumiy, fanlar bo‘yicha va viloyatlar TOP-10\n"
        f"📚 <b>Elektron kutubxona:</b> 5–11-sinf darsliklari va PDF kitoblar\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👇 <i>Pastdagi menyudan kerakli fan yoki bo‘limni tanlang:</i>"
    )


@router.callback_query(F.data == "check_insta_sub")
async def process_insta_verification(call: CallbackQuery, state: FSMContext):
    """Instagram obunasini tasdiqlash tugmasi bosilganda avtomatik bot menyusini chiqarish."""
    await state.clear()
    user_id = call.from_user.id
    full_name = call.from_user.full_name or "O'quvchi"

    # Obunani bazada tasdiqlash
    await set_user_subscribed_insta(user_id, is_sub=True)
    admin_flag = is_admin(user_id)

    try:
        await call.message.delete()
    except Exception:
        pass

    await call.message.answer(
        text=_build_welcome_text(full_name, confirmed=True),
        reply_markup=get_main_keyboard(is_admin=admin_flag),
        parse_mode="HTML"
    )
    await call.answer("✅ Obunangiz tasdiqlandi! Xush kelibsiz!")



@router.message(Command("reset_sub"))
async def cmd_reset_sub(message: Message):
    """Obunani qayta sinash uchun holatni nolga tushirish (sinov uchun)."""
    await set_user_subscribed_insta(message.from_user.id, is_sub=False)
    await message.answer(
        "🔄 <b>Obunangiz holati qayta sinash uchun nolga tushirildi!</b>\n\n"
        "Endi /start buyrug'ini yuboring va obuna oynasini tekshiring.",
        parse_mode="HTML"
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Start buyrug'i qayta ishlanadi."""
    await state.clear()
    user_id = message.from_user.id
    full_name = message.from_user.full_name or "O'quvchi"
    username = message.from_user.username

    # Bazaga yozish yoki olish
    await get_or_create_user(user_id=user_id, full_name=full_name, username=username)
    admin_flag = is_admin(user_id)

    # Instagram obunasi tekshiruvi (administrator bo'lmasa tekshiriladi)
    if not admin_flag:
        is_sub = await is_user_subscribed_insta(user_id)
        if not is_sub:
            sub_text = (
                f"Assalomu alaykum, <b>{escape_html(full_name)}</b>!\n\n"
                f"<b>«BILIM KUTUBXONASI»</b> platformasiga xush kelibsiz! 🎓\n\n"
                f"⚠️ <b>Botdan to‘liq foydalanish uchun bizning rasmiy Instagram sahifamizga obuna bo‘lishingiz kerak!</b>\n\n"
                f"1️⃣ Pastdagi <b>«📲 Instagram sahifaga obuna bo‘lish»</b> tugmasi orqali sahifamizga o‘ting va obuna bo‘ling;\n"
                f"2️⃣ So‘ngra <b>«✅ Obunani tasdiqlash»</b> tugmasini bosing."
            )
            await message.answer(
                text=sub_text,
                reply_markup=get_instagram_sub_keyboard(),
                parse_mode="HTML",
                disable_web_page_preview=True
            )
            return

    await message.answer(
        text=_build_welcome_text(full_name, confirmed=False),
        reply_markup=get_main_keyboard(is_admin=admin_flag),
        parse_mode="HTML"
    )

    # Agar HTTPS WebApp mavjud bo'lsa, Dark Mode ilova kartochkasini ko'rsatish
    if WEBHOOK_URL and WEBHOOK_URL.startswith("https://"):
        builder = InlineKeyboardBuilder()
        builder.button(
            text="🌑 Dark Mode Ilovani ochish (Milliy Sertifikat AI)",
            web_app=WebAppInfo(url=f"{WEBHOOK_URL.rstrip('/')}/webapp")
        )
        builder.button(text="🌍 Viloyatni tanlash", callback_data="edit_profile:region")
        builder.adjust(1)
        await message.answer(
            "✨ <b>Zamonaviy Dark Mode interfeys tayyor!</b>\n"
            "Ilova ko‘rinishida ishlash yoki viloyatingizni belgilash uchun quyidagi tugmalardan foydalaning:",
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )




@router.message(Command("help"))
async def cmd_help(message: Message):
    """Yordam buyrug'i."""
    help_text = (
        "<b>📖 BOTDAN FOYDALANISH BO'YICHA YO'RIQNOMA:</b>\n\n"
        "1. <b>📚 Elektron kutubxona:</b> O'zingiz qiziqqan fanni tanlang, mavjud darsliklarni ko'ring yoki qidiruv orqali kerakli adabiyotni toping.\n"
        "2. <b>📝 Test ishlash:</b> Fan va savollar sonini (10, 20 yoki 30 ta) tanlang va bilimingizni sinab ko'ring. Har bir to'g'ri javob uchun ball olasiz!\n"
        "3. <b>🏆 O‘quvchilar reytingi:</b> Eng bilimdon va faol tengdoshlaringiz ro'yxatini hamda o'zingizning o'rningizni ko'ring.\n"
        "4. <b>💡 Kunlik bilim:</b> Har kuni bitta yangi ilmiy fakt va bitta kunlik savolga javob berib, qo'shimcha ball jamg'aring.\n"
        "5. <b>👤 Mening profilim:</b> O'z ismingiz, sinfingiz va natijalaringizni ko'ring yoki tahrirlang.\n"
        "6. <b>📩 Admin bilan bog‘lanish:</b> Taklif va savollaringiz bo'lsa, adminga xabar qoldiring.\n\n"
        "<i>Har qanday muammo yoki taklif bo'lsa, bemalol murojaat qilishingiz mumkin!</i>"
    )
    await message.answer(help_text, parse_mode="HTML")


@router.message(F.text == "❌ Bekor qilish")
async def cancel_action(message: Message, state: FSMContext):
    """Joriy FSM jarayonini bekor qilish va bosh menyuga qaytish."""
    await state.clear()
    admin_flag = is_admin(message.from_user.id)
    await message.answer(
        "Amal bekor qilindi. Asosiy menyudasiz:",
        reply_markup=get_main_keyboard(is_admin=admin_flag)
    )


@router.callback_query(F.data == "back_to_main")
async def callback_back_to_main(call: CallbackQuery, state: FSMContext):
    """Inline tugma orqali asosiy menyuga qaytish."""
    await state.clear()
    admin_flag = is_admin(call.from_user.id)
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.message.answer(
        "Bosh sahifadasiz. Bo'limni tanlang:",
        reply_markup=get_main_keyboard(is_admin=admin_flag)
    )
    await call.answer()


# ==================== MENING PROFILIM ====================

@router.message(F.text == "👤 Mening profilim")
async def show_profile(message: Message):
    """Foydalanuvchi profilini ko'rsatish."""
    user = await get_user(message.from_user.id)
    if not user:
        user = await get_or_create_user(
            user_id=message.from_user.id,
            full_name=message.from_user.full_name or "O'quvchi",
            username=message.from_user.username
        )

    rank_info = await get_user_rank(message.from_user.id)
    text = format_user_profile(user, rank_info)
    await message.answer(text, reply_markup=get_profile_keyboard(), parse_mode="HTML")


@router.callback_query(F.data == "edit_profile:name")
async def start_edit_name(call: CallbackQuery, state: FSMContext):
    """Ismni o'zgartirishni boshlash."""
    await state.set_state(EditProfileStates.waiting_for_name)
    await call.message.answer(
        "Iltimos, yangi <b>ism va familiyangizni</b> kiriting:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()


@router.message(EditProfileStates.waiting_for_name)
async def process_new_name(message: Message, state: FSMContext):
    """Yangi ismni saqlash."""
    new_name = message.text.strip()
    if len(new_name) < 2 or len(new_name) > 60:
        await message.answer("Ism juda qisqa yoki juda uzun. Qaytadan kiriting:")
        return

    await update_user_profile(user_id=message.from_user.id, full_name=new_name)
    await state.clear()

    admin_flag = is_admin(message.from_user.id)
    await message.answer(
        f"✅ Ismingiz muvaffaqiyatli o'zgartirildi: <b>{escape_html(new_name)}</b>",
        reply_markup=get_main_keyboard(is_admin=admin_flag),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "edit_profile:grade")
async def start_edit_grade(call: CallbackQuery, state: FSMContext):
    """Sinfni o'zgartirish (tugma orqali tanlash)."""
    await state.clear()
    classes = await get_school_classes(only_active=True)
    await call.message.answer(
        "🎓 <b>SINFINGIZNI TANLANG</b>\n\n"
        "Tanlangan sinf profilingizda saqlanadi va testlar shu sinf bo‘yicha chiqariladi:",
        reply_markup=get_test_classes_keyboard(classes, action_prefix="set_prof_grade", include_general=False),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("set_prof_grade:"))
async def process_set_prof_grade_cb(call: CallbackQuery):
    """Profildagi sinfni tugma orqali yangilash."""
    cls_id = int(call.data.split(":")[1])
    cls = await get_school_class_by_id(cls_id)
    if not cls:
        await call.answer("Sinf topilmadi!", show_alert=True)
        return
    await update_user_profile(user_id=call.from_user.id, grade=cls["name"])
    user = await get_user(call.from_user.id)
    rank_info = await get_user_rank(call.from_user.id)
    try:
        await call.message.edit_text(
            f"✅ Sinfingiz muvaffaqiyatli saqlandi: <b>{escape_html(cls['name'])}</b>\n\n"
            + format_user_profile(user, rank_info),
            reply_markup=get_profile_keyboard(),
            parse_mode="HTML"
        )
    except Exception:
        await call.message.answer(
            f"✅ Sinfingiz muvaffaqiyatli saqlandi: <b>{escape_html(cls['name'])}</b>",
            reply_markup=get_profile_keyboard(),
            parse_mode="HTML"
        )
    await call.answer(f"🎓 {cls['name']} saqlandi!")


@router.message(EditProfileStates.waiting_for_grade)
async def process_new_grade(message: Message, state: FSMContext):
    """Yangi sinfni saqlash."""
    new_grade = message.text.strip()
    if len(new_grade) > 30:
        await message.answer("Sinf nomi juda uzun. Qaytadan kiriting:")
        return

    await update_user_profile(user_id=message.from_user.id, grade=new_grade)
    await state.clear()

    admin_flag = is_admin(message.from_user.id)
    await message.answer(
        f"✅ Sinfingiz muvaffaqiyatli saqlandi: <b>{escape_html(new_grade)}</b>",
        reply_markup=get_main_keyboard(is_admin=admin_flag),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "edit_profile:region")
async def start_edit_region(call: CallbackQuery):
    """Viloyatni tanlash menyusi."""
    await call.message.answer(
        "🌍 <b>VILOYAT YOKI HUDUDINGIZNI TANLANG</b>\n\n"
        "Bu «Viloyatlar TOP-10» reytingida qatnashishingiz uchun zarur:",
        reply_markup=get_regions_keyboard(action_prefix="set_region"),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("set_region:"))
async def process_set_region(call: CallbackQuery):
    """Tanlangan viloyatni bazaga saqlash."""
    idx = int(call.data.split(":")[1])
    if idx < 0 or idx >= len(UZBEKISTAN_REGIONS):
        await call.answer("Noto'g'ri hudud!", show_alert=True)
        return
    region = UZBEKISTAN_REGIONS[idx]
    await update_user_region(user_id=call.from_user.id, region=region)
    user = await get_user(call.from_user.id)
    rank_info = await get_user_rank(call.from_user.id)

    try:
        await call.message.edit_text(
            f"✅ Hududingiz muvaffaqiyatli saqlandi: <b>{escape_html(region)}</b>\n\n"
            + format_user_profile(user, rank_info),
            reply_markup=get_profile_keyboard(),
            parse_mode="HTML"
        )
    except Exception:
        await call.message.answer(
            f"✅ Hududingiz saqlandi: <b>{escape_html(region)}</b>",
            reply_markup=get_profile_keyboard(),
            parse_mode="HTML"
        )
    await call.answer(f"📍 {region} tanlandi!")


# ==================== MENING NATIJALARIM ====================

async def _render_my_results(user_id: int, state: Optional[FSMContext] = None):
    summary = await get_user_stats_summary(user_id)
    recent = await get_user_test_results(user_id=user_id, limit=8)
    user = summary.get("user", {})
    rank_info = await get_user_rank(user_id)

    tests_done = summary.get("tests_done", 0)
    total_q = summary.get("total_q", 0)
    total_corr = summary.get("total_corr", 0)
    avg_pct = summary.get("avg_percent", 0)
    best_pct = summary.get("best_percent", 0)
    total_score = user.get("total_score", 0)
    streak = user.get("streak_days", 0) or 0
    active_grade = escape_html(user.get("grade") or "Tanlanmagan")
    cert = get_certificate_grade(avg_pct)

    lines = [
        "<b>📊 MENING NATIJALARIM — MILLIY SERTIFIKAT AI</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"🎓 <b>Faol sinf:</b> {active_grade}",
        f"🏆 <b>Umumiy o‘rningiz:</b> {rank_info.get('rank', 0)}-o‘rin (jami {rank_info.get('total_users', 0)} nafar)",
        f"⭐️ <b>Umumiy ball:</b> {total_score} ball",
        f"📝 <b>Ishlangan testlar:</b> {tests_done} ta ({total_corr}/{total_q} to‘g‘ri)",
        f"📈 <b>O‘rtacha natija:</b> {avg_pct}%  |  🌟 <b>Eng yaxshi:</b> {best_pct}%",
        f"🎖 <b>O‘rtacha daraja:</b> {cert['badge']}",
        f"🔥 <b>Kunlik mashq seriyasi:</b> {streak} kun",
    ]

    by_sub = summary.get("by_subject", [])
    if by_sub:
        lines.append("\n<b>📚 Sinf va fanlar bo‘yicha natijalar:</b>")
        for s in by_sub[:8]:
            gr_lbl = f" ({escape_html(s['grade'])})" if s.get("grade") else ""
            lines.append(
                f"  {s['subject_icon']} <b>{escape_html(s['subject_name'])}{gr_lbl}:</b> "
                f"{s['tests_done']} ta test • o‘rtacha {round(s['avg_percent'] or 0, 1)}% • {s['total_score']} ball"
            )

    weak_topics = summary.get("weak_topics", [])
    builder = InlineKeyboardBuilder()
    if weak_topics:
        lines.append("\n<b>⚠️ Ko‘p xato qilingan mavzular (tahlil):</b>")
        if state:
            await state.update_data(weak_topics_list=[w["topic"] for w in weak_topics])
        for idx, w in enumerate(weak_topics[:4]):
            lines.append(
                f"  • {w['subject_icon']} <b>{escape_html(w['topic'])}</b> ({escape_html(w.get('grade') or '')}): "
                f"{w['wrong_count']} ta xato ({w['error_rate']}%)"
            )
            builder.button(
                text=f"🎯 Mashq: {w['topic'][:28]}",
                callback_data=f"practice_weak:{w['subject_id']}:{idx}"
            )

    if recent:
        lines.append("\n<i>👇 Batafsil yechim va tahlilni ko‘rish uchun testni tanlang:</i>")
        for r in recent[:6]:
            pct = r.get("percent", 0)
            cat_info = TEST_CATEGORY_MAP.get(r.get("category", ""), {})
            cat_icon = cat_info.get("icon", "📝")
            gr_tag = f" [{r['grade']}]" if r.get("grade") and r.get("grade") != "Ko'rsatilmagan" else ""
            builder.button(
                text=f"{r['subject_icon']} {r['subject_name']}{gr_tag} {cat_icon} {r['correct_answers']}/{r['total_questions']} ({pct}%)",
                callback_data=f"view_result:{r['id']}"
            )
    else:
        lines.append("\n<i>Hozircha ishlangan testlar yo‘q. Istalgan fanni tanlab test boshlang!</i>")

    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))
    return "\n".join(lines), builder.as_markup()


@router.message(F.text == "📊 Mening natijalarim")
async def show_my_results_msg(message: Message, state: FSMContext):
    """Mening natijalarim bo'limi."""
    await state.clear()
    text, markup = await _render_my_results(message.from_user.id, state=state)
    await message.answer(text, reply_markup=markup, parse_mode="HTML")


@router.callback_query(F.data.startswith("my_results:"))
async def show_my_results_cb(call: CallbackQuery, state: FSMContext):
    """Inline orqali Mening natijalarim bo'limini ochish."""
    text, markup = await _render_my_results(call.from_user.id, state=state)
    try:
        await call.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
    except Exception:
        await call.message.answer(text, reply_markup=markup, parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data.startswith("view_result:"))
async def view_single_result(call: CallbackQuery):
    """Bitta ishlangan test natijasini batafsil ko'rish."""
    result_id = int(call.data.split(":")[1])
    res = await get_test_result_by_id(result_id, user_id=call.from_user.id)
    if not res:
        await call.answer("Natija topilmadi!", show_alert=True)
        return

    total_q = res["total_questions"]
    corr = res["correct_answers"]
    wrong = res.get("wrong_answers") or max(0, total_q - corr)
    pct = res.get("percent") or round((corr / max(1, total_q)) * 100, 1)
    cert = get_certificate_grade(pct)
    cat_title = TEST_CATEGORY_MAP.get(res.get("category", ""), {}).get("title", res.get("category", "Test"))

    text = (
        f"{res['subject_icon']} <b>{escape_html(res['subject_name'])} — {escape_html(cat_title)}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"⭐️ <b>Umumiy ball:</b> +{res['score']} ball\n"
        f"✅ <b>To‘g‘ri javoblar:</b> {corr} ta\n"
        f"❌ <b>Noto‘g‘ri javoblar:</b> {wrong} ta\n"
        f"📈 <b>Natija foizi:</b> {pct}%\n"
        f"🎖 <b>Sertifikat darajasi:</b> {cert['badge']} ({cert['label']})\n"
        f"🕒 <b>Sana:</b> {str(res.get('completed_at', ''))[:16]}\n"
    )

    builder = InlineKeyboardBuilder()
    if res.get("answers"):
        builder.button(text="📖 Batafsil tahlil va yechimlar", callback_data=f"review_q:{result_id}:0")
    builder.button(text="🔄 Qayta test topshirish", callback_data=f"cert_sub:{res['subject_id']}")
    builder.button(text="📊 Barcha natijalarim", callback_data="my_results:0")
    builder.button(text="🏠 Asosiy menyu", callback_data="back_to_main")
    builder.adjust(1)

    await call.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data.startswith("review_q:"))
async def review_result_questions(call: CallbackQuery):
    """Har bir savolning to'g'ri javobi va batafsil yechimini sahifalab ko'rsatish."""
    parts = call.data.split(":")
    result_id = int(parts[1])
    page = int(parts[2])

    res = await get_test_result_by_id(result_id, user_id=call.from_user.id)
    if not res or not res.get("answers"):
        await call.answer("Bu test uchun batafsil tahlil mavjud emas.", show_alert=True)
        return

    answers = res["answers"]
    per_page = 3
    start = page * per_page
    chunk = answers[start:start + per_page]

    lines = [
        f"📖 <b>BATAFSIL TAHLIL VA YECHIMLAR</b> ({res['subject_icon']} {escape_html(res['subject_name'])})",
        f"<i>Savollar {start + 1}–{min(start + per_page, len(answers))} / {len(answers)}</i>\n"
    ]

    for idx, item in enumerate(chunk, start=start + 1):
        status_icon = "✅" if item.get("is_correct") else "❌"
        sel = item.get("selected") or "—"
        corr = item.get("correct", "?")
        q_text = escape_html(item.get("question_text") or item.get("question", ""))
        expl = escape_html(item.get("explanation") or "Izoh kiritilmagan.")
        opts = item.get("options", {})
        corr_txt = escape_html(opts.get(corr, "")) if isinstance(opts, dict) else ""
        corr_display = f"{corr} ({corr_txt})" if corr_txt else corr

        lines.append(
            f"<b>{idx}. {status_icon} {q_text}</b>\n"
            f"   👤 Sizning javobingiz: <b>{escape_html(sel)}</b>\n"
            f"   🎯 To‘g‘ri javob: <b>{corr_display}</b>\n"
            f"   💡 <i>Yechim: {expl}</i>\n"
        )

    builder = InlineKeyboardBuilder()
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"review_q:{result_id}:{page - 1}"))
    if start + per_page < len(answers):
        nav.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"review_q:{result_id}:{page + 1}"))
    if nav:
        builder.row(*nav)
    builder.row(InlineKeyboardButton(text="🔙 Natijaga qaytish", callback_data=f"view_result:{result_id}"))
    builder.row(InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_main"))

    await call.message.edit_text("\n".join(lines), reply_markup=builder.as_markup(), parse_mode="HTML")
    await call.answer()
