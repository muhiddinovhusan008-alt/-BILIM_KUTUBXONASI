"""
SINF BO'YICHA TEST TIZIMI — TO'LIQ TIZIM SINOVI:
- Sinf tanlash va profilga saqlash (5-11-sinflar)
- Qat'iy sinf izolyatsiyasi (boshqa sinf savollari aralashmasligi va soxta savol chiqmasligi)
- Boblar, mavzular, aralashtirish, dublikatsiz saqlash
- CSV va Excel (.xlsx) import / eksport shablonlari
- Admin sinf/fan/bob/mavzu boshqaruvi
- Natijalar sinf+fan kesimida saqlanishi va ko'p xato qilingan mavzular tahlili
- WebApp API sinf filtrlari
"""

import asyncio
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from database import (
    init_db,
    get_db,
    get_or_create_user,
    update_user_profile,
    get_school_classes,
    add_school_class,
    rename_school_class,
    toggle_school_class_active,
    get_question_counts_by_grade,
    get_grade_subject_breakdown,
    get_chapters_by_grade_subject,
    get_topics_by_grade_subject,
    add_curriculum_unit,
    rename_curriculum_unit,
    add_question,
    bulk_import_questions,
    get_questions_filtered,
    get_grade_subject_matrix_report,
    save_detailed_test_result,
    get_user_stats_summary,
    get_user_weak_topics,
    delete_question,
)
from utils.importers import (
    generate_csv_template_bytes,
    generate_xlsx_template_bytes,
    generate_gap_report_csv_bytes,
    parse_csv_questions,
    parse_xlsx_questions,
    parse_bulk_text_questions,
)
from webapp.server import register_webapp_routes


async def run_grade_system_tests():
    print("=" * 60)
    print("SINF BO'YICHA TEST TIZIMI — TIZIMLI SINOV")
    print("=" * 60)

    await init_db()

    # 1. Sinflar mavjudligini tekshirish
    classes = await get_school_classes(only_active=True)
    cls_names = [c["name"] for c in classes]
    for expected in ["5-sinf", "6-sinf", "7-sinf", "8-sinf", "9-sinf", "10-sinf", "11-sinf"]:
        assert expected in cls_names, f"{expected} topilmadi!"
    print(f"[OK] 1. Barcha 5-11-sinflar bazada mavjud ({len(classes)} ta).")

    # 2. Qat'iy sinf izolyatsiyasi va soxta savol yo'qligi
    for g in ["5-sinf", "6-sinf", "7-sinf", "8-sinf", "9-sinf", "10-sinf", "11-sinf"]:
        qs = await get_questions_filtered(subject_id=1, grade=g, limit=50)
        assert len(qs) >= 1, f"{g} Matematika savollari topilmadi"
        for q in qs:
            assert q["grade"] == g, f"Izolyatsiya buzildi: {g} da {q['grade']} chiqdi!"

    # 6-sinf Kimyo (maktabda 7-sinfdan boshlanadi) — bo'sh bo'lsa 0 qaytishi shart (soxta savol yo'q!)
    chem_6 = await get_questions_filtered(subject_id=3, grade="6-sinf", limit=20)
    assert len(chem_6) == 0, f"Bo'sh bo'limda soxta savol qaytdi: {len(chem_6)}"
    chem_7 = await get_questions_filtered(subject_id=3, grade="7-sinf", limit=20)
    assert len(chem_7) >= 2, "7-sinf Kimyo savollari topilmadi"
    print("[OK] 2. Qat'iy sinf izolyatsiyasi va bo'sh bo'limda soxta savol chiqmasligi tasdiqlandi.")

    # 3. Boblar va mavzular
    chaps = await get_chapters_by_grade_subject(1, "5-sinf")
    tops = await get_topics_by_grade_subject(1, "5-sinf")
    assert len(chaps) >= 2 and len(tops) >= 2
    print(f"[OK] 3. Boblar ({len(chaps)}) va Mavzular ({len(tops)}) to'g'ri yuklandi.")

    # 4. Dublikatlarni rad etish (question_hash)
    q1_id = await add_question(
        subject_id=1,
        grade="5-sinf",
        category="namunaviy",
        chapter="Sinov bob",
        topic="Sinov mavzu",
        difficulty="oson",
        source="Test skript",
        question_text="Sinov unikal savol: 123 + 456 = ?",
        option_a="579", option_b="580", option_c="570", option_d="600",
        correct_option="A",
        explanation="123 + 456 = 579"
    )
    assert q1_id > 0
    dup_id = await add_question(
        subject_id=1,
        grade="5-sinf",
        category="namunaviy",
        chapter="Sinov bob",
        topic="Sinov mavzu",
        difficulty="oson",
        source="Test skript",
        question_text="  Sinov   unikal savol: 123 + 456 = ? ",
        option_a="579", option_b="580", option_c="570", option_d="600",
        correct_option="A",
        explanation="Dublikat"
    )
    assert dup_id == 0, f"Dublikat bloklanmadi! Returned: {dup_id}"
    await delete_question(q1_id)
    print("[OK] 4. Bir xil savollarning takroran kiritilishi (dedup) muvaffaqiyatli bloklandi.")

    # 5. CSV va Excel (.xlsx) shablon + import sinovi
    csv_bytes = generate_csv_template_bytes()
    xlsx_bytes = generate_xlsx_template_bytes()
    sub_map = {"Matematika": 1, "Fizika": 2}
    parsed_csv = parse_csv_questions(csv_bytes, sub_map)
    parsed_xlsx = parse_xlsx_questions(xlsx_bytes, sub_map)
    assert len(parsed_csv) == 2 and len(parsed_xlsx) == 2
    assert parsed_xlsx[0]["grade"] == "7-sinf" and parsed_xlsx[1]["grade"] == "9-sinf"

    bulk_text = "Ommaviy test: 10*10=? | 50 | 100 | 150 | 200 | B | 10*10=100"
    parsed_txt = parse_bulk_text_questions(bulk_text, subject_id=1, grade="5-sinf")
    assert len(parsed_txt) == 1
    imp_res = await bulk_import_questions(parsed_txt)
    assert imp_res["added"] == 1
    imp_dup = await bulk_import_questions(parsed_txt)
    assert imp_dup["duplicates"] == 1 and imp_dup["added"] == 0
    async with get_db() as db:
        await db.execute("DELETE FROM questions WHERE question_text LIKE 'Ommaviy test: 10*10=%'")
        await db.commit()
    print("[OK] 5. CSV, Excel (.xlsx) va ommaviy matn importi dublikatsiz ishladi.")

    # 6. Admin sinf qo'shish/tahrirlash va bob/mavzu boshqaruvi
    new_cls_id = await add_school_class("12-sinf-test")
    assert new_cls_id > 0
    assert await rename_school_class(new_cls_id, "12-sinf-renamed")
    toggled = await toggle_school_class_active(new_cls_id)
    assert toggled == 0
    async with get_db() as db:
        await db.execute("DELETE FROM school_classes WHERE id = ?", (new_cls_id,))
        await db.commit()

    await add_curriculum_unit("9-sinf", 1, "Sinov Bob", "Sinov Mavzu")
    await rename_curriculum_unit("9-sinf", 1, "Sinov Mavzu", "Yangilangan Mavzu", unit_type="topic")
    async with get_db() as db:
        await db.execute("DELETE FROM curriculum_units WHERE grade = '9-sinf' AND chapter = 'Sinov Bob'")
        await db.commit()

    g_counts = await get_question_counts_by_grade()
    assert len(g_counts) >= 7
    print("[OK] 6. Admin sinf, bob, mavzu boshqaruvi va sinf statistikasi tekshirildi.")

    # 7. Natijalar sinf+fan kesimida va xato qilingan mavzular tahlili
    uid = 888777666
    await get_or_create_user(uid, "Sinf Sinovchi", "grade_tester")
    await update_user_profile(uid, grade="8-sinf")
    qs_8 = await get_questions_filtered(subject_id=1, grade="8-sinf", limit=3)
    answers_payload = []
    for i, q in enumerate(qs_8):
        is_c = (i == 0)
        answers_payload.append({
            "question_id": q["id"],
            "grade": "8-sinf",
            "chapter": q.get("chapter", ""),
            "topic": q.get("topic", "Kvadrat tenglama"),
            "question_text": q["question_text"],
            "options": {"A": q["option_a"], "B": q["option_b"], "C": q["option_c"], "D": q["option_d"]},
            "selected": q["correct_option"] if is_c else "Z",
            "correct": q["correct_option"],
            "is_correct": is_c,
            "points": 2,
            "explanation": q.get("explanation", "")
        })
    await save_detailed_test_result(
        user_id=uid, subject_id=1, total_questions=len(qs_8),
        correct_answers=1, wrong_answers=len(qs_8) - 1,
        category="aralash", test_title="8-sinf Matematika",
        answers=answers_payload, grade="8-sinf"
    )
    summary = await get_user_stats_summary(uid, grade="8-sinf")
    weak = await get_user_weak_topics(uid, grade="8-sinf")
    assert summary["tests_done"] == 1 and len(weak) >= 1
    assert weak[0]["wrong_count"] >= 1
    async with get_db() as db:
        await db.execute("DELETE FROM question_attempts WHERE user_id = ?", (uid,))
        await db.execute("DELETE FROM test_results WHERE user_id = ?", (uid,))
        await db.execute("DELETE FROM users WHERE user_id = ?", (uid,))
        await db.commit()
    print("[OK] 7. Natijalar sinf+fan kesimida va xato qilingan mavzular tahlili to'g'ri ishladi.")

    # 8. WebApp API sinf filtrlari sinovi
    app = web.Application()
    register_webapp_routes(app)
    async with TestClient(TestServer(app)) as client:
        r_b = await client.get("/api/bootstrap?grade=7-sinf")
        assert r_b.status == 200
        jb = await r_b.json()
        assert jb["active_grade"] == "7-sinf" and len(jb["classes"]) >= 7

        r_sub = await client.get("/api/subject/1?grade=7-sinf")
        assert r_sub.status == 200
        jsub = await r_sub.json()
        assert jsub["grade"] == "7-sinf" and len(jsub["chapters"]) >= 1

        r_q = await client.get("/api/questions?subject_id=3&grade=6-sinf&category=aralash")
        assert r_q.status == 200
        assert len((await r_q.json())["questions"]) == 0
    print("[OK] 8. WebApp API sinf filtrlari muvaffaqiyatli tasdiqlandi.")

    # 9. 8 ta test tasnifi va Admin yetishmovchilik hisoboti (CSV eksport)
    for cat_code in ["mavzulashtirilgan", "boblar", "oson", "o'rta", "murakkab", "aralash", "nazorat", "imtihon"]:
        res_cat = await get_questions_filtered(subject_id=1, grade="5-sinf", category=cat_code, limit=10)
        assert isinstance(res_cat, list), f"{cat_code} filtr xatosi!"
    easy_5 = await get_questions_filtered(subject_id=1, grade="5-sinf", category="oson", limit=10)
    assert len(easy_5) >= 1 and all(q.get("difficulty") == "oson" for q in easy_5)
    exam_qs = await get_questions_filtered(subject_id=1, grade="9-sinf", category="imtihon", limit=10)
    assert len(exam_qs) >= 1

    rep = await get_grade_subject_matrix_report(target_per_cell=500)
    assert rep["overall_target"] == 24500
    assert rep["grade_questions_total"] >= 158
    assert rep["missing_total"] == rep["overall_target"] - rep["grade_questions_total"]
    gap_csv = generate_gap_report_csv_bytes(rep).decode("utf-8-sig")
    assert "Yetishmayotgan savollar" in gap_csv and "5-sinf" in gap_csv and "11-sinf" in gap_csv
    print(f"[OK] 9. 8 ta test tasnifi va yetishmovchilik hisoboti (5-11-sinf: {rep['grade_questions_total']}/{rep['overall_target']}) tasdiqlandi.")

    print("=" * 60)
    print("BARCHA SINF TEST TIZIMI SINOVLARI 100% O'TDI!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_grade_system_tests())
