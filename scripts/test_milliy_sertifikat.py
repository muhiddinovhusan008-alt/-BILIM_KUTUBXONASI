"""
MILLIY SERTIFIKAT AI platformasini to'liq tizimli sinovdan o'tkazish skripti.
"""

import asyncio
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from database import (
    init_db,
    get_or_create_user,
    update_user_region,
    get_questions_filtered,
    get_topics_by_subject_and_category,
    get_question_count_by_category,
    save_detailed_test_result,
    get_user_test_results,
    get_test_result_by_id,
    get_user_stats_summary,
    get_top_users,
    get_subject_top_users,
    get_regions_leaderboard,
    get_region_top_users,
    get_best_test_results,
    get_user_full_ranks,
    get_or_create_daily_5_session,
    submit_daily_5_answer,
    add_question,
    get_question_by_id,
    update_question,
    delete_question,
)
from keyboards import (
    get_main_keyboard,
    get_subject_sections_keyboard,
    get_regions_keyboard,
    get_admin_main_keyboard,
)
from utils import CERT_SUBJECTS, TEST_CATEGORIES
from webapp.server import register_webapp_routes


async def run_all_tests():
    print("=" * 60)
    print("MILLIY SERTIFIKAT AI — TO'LIQ TIZIM SINOVI")
    print("=" * 60)

    await init_db()
    print("[OK] 1. Ma'lumotlar bazasi migratsiyasi va seed muvaffaqiyatli.")

    # 2. 7 ta fan va 5 ta Milliy sertifikat kategoriyasi savollari borligini tekshirish
    ms_categories = ["milliy_sertifikat", "namunaviy", "murakkab", "repetitsion", "mavzulashtirilgan"]
    for s in CERT_SUBJECTS:
        counts = await get_question_count_by_category(s["id"])
        for cat_key in ms_categories:
            cnt = counts.get(cat_key, 0)
            assert cnt >= 5, f"Fan {s['name']} / {cat_key} savollari yetarli emas: {cnt}"
        topics = await get_topics_by_subject_and_category(s["id"], "mavzulashtirilgan")
        assert len(topics) >= 1, f"Fan {s['name']} uchun mavzular topilmadi"
    print(f"[OK] 2. Barcha {len(CERT_SUBJECTS)} ta fan x {len(ms_categories)} ta kategoriya to'liq savollar bilan ta'minlangan.")

    # 3. Asosiy menyu tugmalari tekshiruvi
    kb_user = get_main_keyboard(is_admin=False)
    all_texts = [btn.text for row in kb_user.keyboard for btn in row]
    required_btns = [
        "📐 Matematika", "⚛️ Fizika", "📜 Tarix", "🧪 Kimyo",
        "📚 Ona tili", "🧬 Biologiya", "🇬🇧 Ingliz tili",
        "🏆 Umumiy reyting", "🌍 Viloyatlar TOP-10",
        "📊 Mening natijalarim", "📅 Kunlik 5 ta savol",
        "📚 Elektron kutubxona", "👤 Mening profilim"
    ]
    for rb in required_btns:
        assert rb in all_texts, f"Tugma topilmadi: {rb}"
    assert "⚙️ Admin panel" not in all_texts
    kb_admin = get_main_keyboard(is_admin=True)
    admin_texts = [btn.text for row in kb_admin.keyboard for btn in row]
    assert "⚙️ Admin panel" in admin_texts
    print("[OK] 3. Asosiy menyu tugmalari va admin huquqi tekshirildi.")

    # 4. Sinov foydalanuvchisi, viloyat va test natijasi saqlash
    test_uid = 999888777
    await get_or_create_user(test_uid, "Test O'quvchi", "test_cert_user")
    await update_user_region(test_uid, "Samarqand viloyati")

    qs = await get_questions_filtered(subject_id=1, category="milliy_sertifikat", limit=5)
    assert len(qs) == 5
    detailed = []
    corr = 0
    for idx, q in enumerate(qs):
        sel = q["correct_option"] if idx < 4 else ("A" if q["correct_option"] != "A" else "B")
        is_c = sel == q["correct_option"]
        if is_c:
            corr += 1
        detailed.append({
            "question_id": q["id"],
            "question_text": q["question_text"],
            "options": {"A": q["option_a"], "B": q["option_b"], "C": q["option_c"], "D": q["option_d"]},
            "selected": sel,
            "correct": q["correct_option"],
            "is_correct": is_c,
            "points": q.get("points", 2),
            "explanation": q.get("explanation", "")
        })

    saved = await save_detailed_test_result(
        user_id=test_uid,
        subject_id=1,
        total_questions=5,
        correct_answers=corr,
        wrong_answers=5 - corr,
        category="milliy_sertifikat",
        test_title="Milliy sertifikat testlari",
        answers=detailed,
        duration_seconds=45
    )
    assert saved["percent"] == 80.0
    fetched = await get_test_result_by_id(saved["id"], user_id=test_uid)
    assert fetched and len(fetched["answers"]) == 5
    assert fetched["answers"][0]["explanation"]
    print("[OK] 4. Batafsil test natijalari va yechimlar tahlili DB da saqlandi va o'qildi.")

    # 5. Reyting tizimi tekshiruvi
    top_users = await get_top_users(10)
    sub_top = await get_subject_top_users(1, 10)
    reg_lb = await get_regions_leaderboard(10)
    reg_top = await get_region_top_users("Samarqand viloyati", 10)
    best_res = await get_best_test_results(10)
    my_ranks = await get_user_full_ranks(test_uid)
    assert len(top_users) >= 1 and len(sub_top) >= 1 and len(reg_lb) >= 1 and len(reg_top) >= 1 and len(best_res) >= 1
    assert my_ranks["region"] == "Samarqand viloyati" and my_ranks["region_rank"] >= 1
    print("[OK] 5. Reyting tizimi (umumiy, fan, viloyat TOP-10, rekordlar, shaxsiy o'rin) tasdiqlandi.")

    # 6. Kunlik 5 ta savol + streak sinovi
    test_date = "2099-01-01"
    sess = await get_or_create_daily_5_session(test_uid, date_str=test_date)
    assert len(sess["questions"]) == 5
    for step_q in sess["questions"]:
        res = await submit_daily_5_answer(test_uid, step_q["correct_option"], date_str=test_date)
    assert res["completed"] is True and res["streak_days"] >= 1
    print("[OK] 6. Kunlik 5 ta savol va streak seriyasi to'g'ri ishladi.")

    # 7. Admin test savolini qo'shish, tahrirlash va o'chirish
    new_qid = await add_question(
        subject_id=1,
        question_text="Sinov savol: 2 + 2 = ?",
        option_a="3", option_b="4", option_c="5", option_d="6",
        correct_option="B",
        explanation="2 + 2 = 4",
        category="namunaviy",
        topic="Arifmetika"
    )
    assert await update_question(new_qid, question_text="Yangilangan sinov savol: 3 + 3 = ?", correct_option="D")
    q_obj = await get_question_by_id(new_qid)
    assert q_obj["correct_option"] == "D"
    assert await delete_question(new_qid)
    print("[OK] 7. Admin test qo'shish, tahrirlash va o'chirish funksiyalari tasdiqlandi.")

    # 8. WebApp aiohttp API va HTML sinovi
    app = web.Application()
    register_webapp_routes(app)
    async with TestClient(TestServer(app)) as client:
        r_html = await client.get("/webapp")
        assert r_html.status == 200
        html_body = await r_html.text()
        assert "MILLIY SERTIFIKAT AI" in html_body

        r_boot = await client.get("/api/bootstrap")
        assert r_boot.status == 200
        boot_json = await r_boot.json()
        assert boot_json["ok"] and len(boot_json["subjects"]) == 7

        r_qs = await client.get("/api/questions?subject_id=1&category=milliy_sertifikat&limit=5")
        assert r_qs.status == 200
        qs_json = await r_qs.json()
        assert len(qs_json["questions"]) == 5

        r_sub = await client.post("/api/submit_test", json={
            "subject_id": 1,
            "category": "milliy_sertifikat",
            "test_title": "Test",
            "duration_seconds": 30,
            "answers": [{"question_id": q["id"], "selected": "B"} for q in qs_json["questions"]]
        })
        assert r_sub.status == 200
        sub_json = await r_sub.json()
        assert sub_json["ok"] and len(sub_json["result"]["answers"]) == 5

        r_rank = await client.get("/api/rankings?tab=regions")
        assert r_rank.status == 200
        assert (await r_rank.json())["ok"]

        r_d5 = await client.get("/api/daily5")
        assert r_d5.status == 200
        assert len((await r_d5.json())["questions"]) == 5
    print("[OK] 8. Dark Mode WebApp (/webapp) va barcha API endpointlar tasdiqlandi.")

    # Sinov test natijalarini va foydalanuvchisini tozalash
    from database import get_db
    async with get_db() as db:
        await db.execute("DELETE FROM daily_5_sessions WHERE user_id = ?", (test_uid,))
        await db.execute("DELETE FROM test_results WHERE user_id = ?", (test_uid,))
        await db.execute("DELETE FROM users WHERE user_id = ?", (test_uid,))
        await db.commit()

    print("=" * 60)
    print("BARCHA SINOVLAR MUVAFFAQIYATLI YAKUNLANDI!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_all_tests())
