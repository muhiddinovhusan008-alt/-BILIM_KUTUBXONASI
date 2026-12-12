"""
Milliy Sertifikat AI — Reyting tizimi moduli:
- Barcha foydalanuvchilar reytingi (Umumiy TOP-10)
- Har bir fan bo'yicha reyting
- Viloyatlar bo'yicha TOP-10 (hududlar reytingi va tanlangan viloyat ichidagi TOP-10)
- Eng yaxshi natijalar (rekordlar)
- Foydalanuvchining reytingdagi o'rni (umumiy va viloyat kesimida)
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database import (
    get_top_users,
    get_weekly_top_users,
    get_most_active_users,
    get_user,
    get_user_full_ranks,
    get_subject_top_users,
    get_regions_leaderboard,
    get_region_top_users,
    get_best_test_results,
    get_subject_by_id,
)
from keyboards import (
    get_rating_menu_keyboard,
    get_cert_subjects_keyboard,
    get_regions_keyboard,
)
from utils import (
    format_rating_list,
    escape_html,
    UZBEKISTAN_REGIONS,
    CERT_SUBJECT_BY_ID,
)

router = Router()

MEDALS = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]


@router.message(F.text == "🏆 O‘quvchilar reytingi")
@router.message(F.text == "🏆 Umumiy reyting")
async def show_rating_menu(message: Message):
    """Umumiy reyting va reyting bo'limi menyusi."""
    users = await get_top_users(limit=10)
    rank_info = await get_user_full_ranks(message.from_user.id)
    text = format_rating_list(users, "🏆 UMUMIY REYTING — TOP-10", is_weekly=False)
    text += (
        f"\n\n📍 <b>Sizning o‘rningiz:</b> <b>{rank_info.get('rank', 0)}-o‘rin</b> "
        f"(jami {rank_info.get('total_users', 0)} nafar o‘quvchi ichida)"
    )
    await message.answer(text, reply_markup=get_rating_menu_keyboard(), parse_mode="HTML")


@router.message(F.text == "🌍 Viloyatlar TOP-10")
async def show_regions_top_msg(message: Message):
    """Viloyatlar TOP-10 reytingini ko'rsatish."""
    regions = await get_regions_leaderboard(limit=10)
    lines = ["<b>🌍 VILOYATLAR BO‘YICHA TOP-10 REYTING</b>", "━━━━━━━━━━━━━━━━━━━━"]

    if regions:
        for idx, r in enumerate(regions):
            medal = MEDALS[idx] if idx < len(MEDALS) else f"{idx+1}."
            lines.append(
                f"{medal} <b>{escape_html(r['region'])}</b> — "
                f"<b>{r['total_score']} ball</b> "
                f"(<i>{r['users_count']} o‘quvchi, o‘rtacha {r['avg_score']}</i>)"
            )
    else:
        lines.append("<i>Hozircha hududini belgilagan o‘quvchilar kam. Profilingizdan viloyatingizni tanlang!</i>")

    lines.append("\n👇 <i>Muayyan viloyatning TOP-10 o‘quvchilarini ko‘rish uchun hududni tanlang:</i>")
    await message.answer(
        "\n".join(lines),
        reply_markup=get_regions_keyboard(action_prefix="view_region"),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "rating:top")
async def callback_top_rating(call: CallbackQuery):
    """Umumiy Top-10 o'quvchilar."""
    users = await get_top_users(limit=10)
    rank_info = await get_user_full_ranks(call.from_user.id)
    text = format_rating_list(users, "🏆 UMUMIY TOP-10 O‘QUVCHILAR", is_weekly=False)
    text += f"\n\n📍 <b>Sizning o‘rningiz:</b> {rank_info.get('rank', 0)}-o‘rin"
    await call.message.edit_text(text, reply_markup=get_rating_menu_keyboard(), parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data == "rating:subjects")
async def callback_rating_subjects(call: CallbackQuery):
    """Fanlar bo'yicha reyting uchun fan tanlash."""
    await call.message.edit_text(
        "<b>📚 FANLAR BO‘YICHA REYTING</b>\n\n"
        "Qaysi fan bo‘yicha TOP-10 reytingni ko‘rmoqchisiz?",
        reply_markup=get_cert_subjects_keyboard(action_prefix="rating_sub"),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("rating_sub:"))
async def callback_subject_leaderboard(call: CallbackQuery):
    """Tanlangan fan bo'yicha TOP-10 o'quvchi."""
    subject_id = int(call.data.split(":")[1])
    sub_meta = CERT_SUBJECT_BY_ID.get(subject_id)
    db_sub = await get_subject_by_id(subject_id)
    sub_name = (db_sub["name"] if db_sub else None) or (sub_meta["name"] if sub_meta else "Fan")
    sub_icon = (sub_meta["icon"] if sub_meta else None) or (db_sub["icon"] if db_sub else "📘")

    users = await get_subject_top_users(subject_id=subject_id, limit=10)
    lines = [f"{sub_icon} <b>{escape_html(sub_name).upper()} BO‘YICHA TOP-10</b>", "━━━━━━━━━━━━━━━━━━━━"]

    if not users:
        lines.append("\n<i>Hozircha bu fan bo‘yicha ishlangan testlar mavjud emas.</i>")
    else:
        for idx, u in enumerate(users):
            medal = MEDALS[idx] if idx < len(MEDALS) else f"{idx+1}."
            name = escape_html(u.get("full_name", "O'quvchi"))
            reg = escape_html(u.get("region", ""))
            reg_txt = f" ({reg})" if reg and reg != "Ko'rsatilmagan" else ""
            lines.append(
                f"{medal} <b>{name}</b>{reg_txt} — <b>{u['subject_score']} ball</b> "
                f"(<i>{u['subject_tests']} test • max {u['best_percent']}%</i>)"
            )

    builder = InlineKeyboardBuilder()
    builder.button(text="📚 Boshqa fanlar", callback_data="rating:subjects")
    builder.button(text="🏆 Reyting menyusi", callback_data="rating:top")
    builder.button(text="🏠 Asosiy menyu", callback_data="back_to_main")
    builder.adjust(1)

    await call.message.edit_text("\n".join(lines), reply_markup=builder.as_markup(), parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data == "rating:regions")
async def callback_regions_rating(call: CallbackQuery):
    """Viloyatlar TOP-10 reytingi."""
    regions = await get_regions_leaderboard(limit=10)
    lines = ["<b>🌍 VILOYATLAR BO‘YICHA TOP-10</b>", "━━━━━━━━━━━━━━━━━━━━"]

    if regions:
        for idx, r in enumerate(regions):
            medal = MEDALS[idx] if idx < len(MEDALS) else f"{idx+1}."
            lines.append(
                f"{medal} <b>{escape_html(r['region'])}</b> — "
                f"<b>{r['total_score']} ball</b> "
                f"(<i>{r['users_count']} o‘quvchi</i>)"
            )
    else:
        lines.append("<i>Hozircha hudud bo‘yicha ma'lumotlar to‘planmoqda.</i>")

    lines.append("\n👇 <i>Viloyat ichidagi TOP-10 ni ko‘rish uchun hududni tanlang:</i>")
    await call.message.edit_text(
        "\n".join(lines),
        reply_markup=get_regions_keyboard(action_prefix="view_region"),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("view_region:"))
async def callback_view_region_top(call: CallbackQuery):
    """Tanlangan viloyatdagi TOP-10 o'quvchilar."""
    idx = int(call.data.split(":")[1])
    if idx < 0 or idx >= len(UZBEKISTAN_REGIONS):
        await call.answer("Hudud topilmadi!", show_alert=True)
        return
    region = UZBEKISTAN_REGIONS[idx]
    users = await get_region_top_users(region=region, limit=10)

    lines = [f"<b>📍 {escape_html(region).upper()} — TOP-10</b>", "━━━━━━━━━━━━━━━━━━━━"]
    if not users:
        lines.append(
            "\n<i>Ushbu viloyatdan hozircha ro‘yxatdan o‘tgan o‘quvchilar yo‘q.</i>\n"
            "<i>Birinchilardan bo‘lib o‘z profilingizda ushbu hududni tanlang!</i>"
        )
    else:
        for i, u in enumerate(users):
            medal = MEDALS[i] if i < len(MEDALS) else f"{i+1}."
            lines.append(
                f"{medal} <b>{escape_html(u['full_name'])}</b> — "
                f"<b>{u['total_score']} ball</b> (<i>{u['tests_count']} test</i>)"
            )

    builder = InlineKeyboardBuilder()
    builder.button(text="📍 Bu mening viloyatim", callback_data=f"set_region:{idx}")
    builder.button(text="🌍 Barcha viloyatlar", callback_data="rating:regions")
    builder.button(text="🏆 Umumiy reyting", callback_data="rating:top")
    builder.button(text="🏠 Asosiy menyu", callback_data="back_to_main")
    builder.adjust(1)

    await call.message.edit_text("\n".join(lines), reply_markup=builder.as_markup(), parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data == "rating:best")
async def callback_best_results(call: CallbackQuery):
    """Platformadagi eng yaxshi test natijalari."""
    rows = await get_best_test_results(limit=10)
    lines = ["<b>🌟 ENG YAXSHI NATIJALAR (REKORDLAR)</b>", "━━━━━━━━━━━━━━━━━━━━"]
    if not rows:
        lines.append("\n<i>Hozircha test natijalari mavjud emas.</i>")
    else:
        for i, r in enumerate(rows):
            medal = MEDALS[i] if i < len(MEDALS) else f"{i+1}."
            lines.append(
                f"{medal} <b>{escape_html(r['full_name'])}</b> — "
                f"{r['subject_icon']} {escape_html(r['subject_name'])}: "
                f"<b>{r['percent']}%</b> ({r['correct_answers']}/{r['total_questions']}, +{r['score']} ball)"
            )

    await call.message.edit_text("\n".join(lines), reply_markup=get_rating_menu_keyboard(), parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data == "rating:weekly")
async def callback_weekly_rating(call: CallbackQuery):
    """Haftalik Top-10 o'quvchilar."""
    users = await get_weekly_top_users(limit=10)
    text = format_rating_list(users, "📅 HAFTALIK TOP-10 O‘QUVCHILAR", is_weekly=True)
    await call.message.edit_text(text, reply_markup=get_rating_menu_keyboard(), parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data == "rating:active")
async def callback_active_rating(call: CallbackQuery):
    """Eng ko'p test yechgan o'quvchilar."""
    users = await get_most_active_users(limit=10)
    text = format_rating_list(users, "⚡️ ENG FAOL O‘QUVCHILAR", is_active=True)
    await call.message.edit_text(text, reply_markup=get_rating_menu_keyboard(), parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data == "rating:my_rank")
async def callback_my_rank(call: CallbackQuery):
    """Foydalanuvchining umumiy va viloyat reytingidagi o'rni."""
    user = await get_user(call.from_user.id)
    rank_info = await get_user_full_ranks(call.from_user.id)

    full_name = escape_html(user.get("full_name", "O'quvchi")) if user else "O'quvchi"
    score = user.get("total_score", 0) if user else 0
    tests = user.get("tests_count", 0) if user else 0
    streak = (user.get("streak_days", 0) or 0) if user else 0
    grade = escape_html(user.get("grade", "Ko'rsatilmagan")) if user else "Ko'rsatilmagan"
    region = escape_html(rank_info.get("region", "Ko'rsatilmagan"))

    rank = rank_info.get("rank", 0)
    total = rank_info.get("total_users", 0)
    reg_rank = rank_info.get("region_rank", 0)
    reg_total = rank_info.get("region_users", 0)

    reg_line = (
        f"🌍 <b>Viloyatdagi o‘rningiz ({region}):</b> <b>{reg_rank}-o‘rin</b> ({reg_total} o‘quvchi ichida)\n"
        if reg_rank > 0
        else "🌍 <b>Hudud:</b> Belgilanmagan (Profilingizda tanlang)\n"
    )

    text = (
        "<b>📍 SIZNING REYTINGDAGI O‘RNINGIZ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>O‘quvchi:</b> {full_name}\n"
        f"🎓 <b>Sinf:</b> {grade}\n"
        f"⭐️ <b>Umumiy ball:</b> {score} ball\n"
        f"📝 <b>Yechilgan testlar:</b> {tests} ta\n"
        f"🔥 <b>Kunlik mashq seriyasi:</b> {streak} kun\n\n"
        f"🏆 <b>Umumiy o‘rningiz:</b> <b>{rank}-o‘rin</b> (Jami {total} nafar o‘quvchi orasida)\n"
        f"{reg_line}\n"
        "<i>Har kuni 5 ta kunlik savol va fan testlarini yechib, 1-o‘ringa chiqing!</i>"
    )
    await call.message.edit_text(text, reply_markup=get_rating_menu_keyboard(), parse_mode="HTML")
    await call.answer()
