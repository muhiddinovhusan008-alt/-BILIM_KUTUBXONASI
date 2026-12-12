"""
Milliy Sertifikat AI — Dark Mode Telegram Mini App (WebApp) backend API va server moduli.
"""

import hmac
import hashlib
import json
import urllib.parse
from pathlib import Path
from typing import Optional, Dict, Any
from aiohttp import web

from config import BOT_TOKEN
from database import (
    get_db,
    get_or_create_user,
    get_user,
    update_user_profile,
    update_user_region,
    get_school_classes,
    get_subjects,
    get_subject_by_id,
    get_grade_subject_breakdown,
    get_questions_filtered,
    get_chapters_by_grade_subject,
    get_topics_by_grade_subject,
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
    get_daily_5_status,
    submit_daily_5_answer,
)
from utils.constants import (
    CERT_SUBJECTS,
    CERT_SUBJECT_BY_ID,
    GRADE_TEST_TYPES,
    TEST_CATEGORIES,
    UZBEKISTAN_REGIONS,
    get_certificate_grade,
)

WEBAPP_DIR = Path(__file__).resolve().parent


def verify_telegram_init_data(init_data: str) -> Optional[Dict[str, Any]]:
    """Telegram WebApp initData HMAC-SHA256 imzosini tekshiradi."""
    if not init_data or not BOT_TOKEN:
        return None
    try:
        parsed = urllib.parse.parse_qs(init_data, strict_parsing=True)
        received_hash = parsed.get("hash", [None])[0]
        if not received_hash:
            return None

        data_check_pairs = []
        for key in sorted(parsed.keys()):
            if key == "hash":
                continue
            data_check_pairs.append(f"{key}={parsed[key][0]}")
        data_check_string = "\n".join(data_check_pairs)

        secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode("utf-8"), hashlib.sha256).digest()
        computed_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(computed_hash, received_hash):
            return None

        user_raw = parsed.get("user", [None])[0]
        if not user_raw:
            return None
        return json.loads(user_raw)
    except Exception:
        return None


async def _resolve_user(request: web.Request) -> Optional[Dict[str, Any]]:
    """So'rovdan foydalanuvchini aniqlaydi (Telegram initData orqali)."""
    init_data = request.headers.get("X-Telegram-Init-Data") or request.query.get("initData", "")
    tg_user = verify_telegram_init_data(init_data)
    if tg_user and tg_user.get("id"):
        full_name = " ".join(
            part for part in [tg_user.get("first_name", ""), tg_user.get("last_name", "")] if part
        ).strip() or "O'quvchi"
        user = await get_or_create_user(
            user_id=int(tg_user["id"]),
            full_name=full_name,
            username=tg_user.get("username")
        )
        return user
    return None


async def serve_webapp_index(request: web.Request) -> web.Response:
    """Dark Mode Mini App HTML sahifasini uzatish."""
    html_path = WEBAPP_DIR / "index.html"
    if not html_path.exists():
        return web.Response(text="WebApp topilmadi.", status=404)
    return web.Response(text=html_path.read_text(encoding="utf-8"), content_type="text/html")


async def api_bootstrap(request: web.Request) -> web.Response:
    """Ilova ochilganda boshlang'ich ma'lumotlarni (faol sinf kesimida) qaytaradi."""
    user = await _resolve_user(request)
    user_id = user["user_id"] if user else None
    classes = await get_school_classes(only_active=True)
    valid_class_names = {c["name"] for c in classes}

    requested_grade = request.query.get("grade", "").strip()
    user_grade = (user.get("grade") or "").strip() if user else ""
    active_grade = requested_grade if requested_grade in valid_class_names else (user_grade if user_grade in valid_class_names else "")

    subjects_out = []
    if active_grade:
        db_subs = await get_grade_subject_breakdown(active_grade)
        for s in db_subs:
            counts = await get_question_count_by_category(s["id"], grade=active_grade)
            subjects_out.append({
                **s,
                "counts": counts,
                "total_questions": counts.get("__total__", 0)
            })
    else:
        for s in CERT_SUBJECTS:
            counts = await get_question_count_by_category(s["id"])
            subjects_out.append({
                **s,
                "counts": counts,
                "total_questions": counts.get("__total__", sum(counts.values()))
            })

    ranks = await get_user_full_ranks(user_id) if user_id else {"rank": 0, "total_users": 0, "region_rank": 0}
    daily_status = await get_daily_5_status(user_id) if user_id else None

    return web.json_response({
        "ok": True,
        "authenticated": bool(user),
        "active_grade": active_grade,
        "classes": [{"id": c["id"], "name": c["name"]} for c in classes],
        "user": {
            "user_id": user["user_id"],
            "full_name": user["full_name"],
            "grade": user.get("grade", "Ko'rsatilmagan"),
            "region": user.get("region", "Ko'rsatilmagan"),
            "total_score": user.get("total_score", 0),
            "tests_count": user.get("tests_count", 0),
            "streak_days": user.get("streak_days", 0) or 0,
            "rank": ranks.get("rank", 0),
            "total_users": ranks.get("total_users", 0),
            "region_rank": ranks.get("region_rank", 0),
        } if user else None,
        "subjects": subjects_out,
        "categories": GRADE_TEST_TYPES if active_grade else TEST_CATEGORIES,
        "regions": UZBEKISTAN_REGIONS,
        "daily5": {
            "is_completed": bool(daily_status["session"].get("is_completed")) if daily_status else False,
            "current_index": daily_status["session"].get("current_index", 0) if daily_status else 0,
            "correct_count": daily_status["session"].get("correct_count", 0) if daily_status else 0,
            "streak_days": daily_status.get("streak_days", 0) if daily_status else 0,
            "completed_days": daily_status.get("completed_days", 0) if daily_status else 0,
        }
    })


async def api_subject_detail(request: web.Request) -> web.Response:
    """Tanlangan sinf va fan ichidagi bo'limlar, boblar, mavzular va ishlangan testlar."""
    subject_id = int(request.match_info["subject_id"])
    grade = request.query.get("grade", "").strip() or None
    user = await _resolve_user(request)
    if not grade and user and (user.get("grade") or "") != "Ko'rsatilmagan":
        classes = await get_school_classes(only_active=True)
        if user["grade"] in {c["name"] for c in classes}:
            grade = user["grade"]

    counts = await get_question_count_by_category(subject_id, grade=grade)
    chapters = [c for c in await get_chapters_by_grade_subject(subject_id, grade) if c["cnt"] > 0] if grade else []
    topics = (
        [t for t in await get_topics_by_grade_subject(subject_id, grade) if t["cnt"] > 0]
        if grade
        else await get_topics_by_subject_and_category(subject_id, "mavzulashtirilgan")
    )
    completed = await get_user_test_results(user["user_id"], subject_id=subject_id, grade=grade, limit=15) if user else []
    db_sub = await get_subject_by_id(subject_id)
    sub_obj = (
        {"id": db_sub["id"], "name": db_sub["name"], "icon": db_sub.get("icon", "📘")}
        if db_sub else CERT_SUBJECT_BY_ID.get(subject_id, {"id": subject_id, "name": "Fan", "icon": "📘"})
    )

    return web.json_response({
        "ok": True,
        "grade": grade or "",
        "subject": sub_obj,
        "counts": counts,
        "chapters": chapters,
        "topics": topics,
        "completed": [
            {
                "id": r["id"],
                "grade": r.get("grade", ""),
                "category": r.get("category", "umumiy"),
                "test_title": r.get("test_title", ""),
                "correct_answers": r["correct_answers"],
                "total_questions": r["total_questions"],
                "percent": r.get("percent", 0),
                "score": r["score"],
                "completed_at": str(r.get("completed_at", ""))[:16],
            }
            for r in completed
        ]
    })


async def api_get_questions(request: web.Request) -> web.Response:
    """Sinf, fan, test turi, bob va mavzu bo'yicha savollarni berish (to'g'ri javobsiz)."""
    subject_id = int(request.query.get("subject_id", "1"))
    grade = request.query.get("grade", "").strip() or None
    category = request.query.get("category", "namunaviy")
    chapter = request.query.get("chapter") or None
    topic = request.query.get("topic") or None
    shuffle = request.query.get("shuffle", "true").lower() != "false"
    limit = min(50, max(1, int(request.query.get("limit", "10"))))

    questions = await get_questions_filtered(
        subject_id=subject_id,
        grade=grade,
        category=category if category != "umumiy" else None,
        chapter=chapter,
        topic=topic,
        limit=limit,
        shuffle=shuffle,
    )

    safe_questions = [
        {
            "id": q["id"],
            "grade": q.get("grade", ""),
            "chapter": q.get("chapter", ""),
            "topic": q.get("topic", "Umumiy"),
            "difficulty": q.get("difficulty", "o'rta"),
            "source": q.get("source", ""),
            "points": q.get("points", 2),
            "question_text": q["question_text"],
            "options": {
                "A": q["option_a"],
                "B": q["option_b"],
                "C": q["option_c"],
                "D": q["option_d"],
            }
        }
        for q in questions
    ]
    return web.json_response({"ok": True, "questions": safe_questions})


async def api_submit_test(request: web.Request) -> web.Response:
    """Test javoblarini tekshiradi, batafsil yechimlarni qaytaradi va sinf/fan kesimida saqlaydi."""
    user = await _resolve_user(request)
    body = await request.json()

    subject_id = int(body.get("subject_id", 1))
    grade = str(body.get("grade", "")).strip()
    category = str(body.get("category", "namunaviy"))
    test_title = str(body.get("test_title", "Test"))
    duration_seconds = int(body.get("duration_seconds", 0))
    submitted = body.get("answers", [])  # [{question_id: int, selected: str|None}]

    q_ids = [int(item["question_id"]) for item in submitted if item.get("question_id")]
    if not q_ids:
        return web.json_response({"ok": False, "error": "Savollar topilmadi"}, status=400)

    placeholders = ",".join("?" for _ in q_ids)
    async with get_db() as db:
        cur = await db.execute(f"SELECT * FROM questions WHERE id IN ({placeholders})", tuple(q_ids))
        q_map = {r["id"]: dict(r) for r in await cur.fetchall()}

    detailed = []
    correct_count = 0
    wrong_count = 0
    points_earned = 0

    for item in submitted:
        qid = int(item["question_id"])
        q = q_map.get(qid)
        if not q:
            continue
        sel = (item.get("selected") or "").upper() or None
        corr = q["correct_option"].upper()
        is_corr = (sel == corr)
        pts = q.get("points", 2)
        if is_corr:
            correct_count += 1
            points_earned += pts
        else:
            wrong_count += 1

        detailed.append({
            "question_id": qid,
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
            "points": pts,
            "explanation": q.get("explanation", "")
        })

    total_q = max(1, len(detailed))
    percent = round((correct_count / total_q) * 100, 1)
    cert = get_certificate_grade(percent)

    result_id = None
    if user:
        saved = await save_detailed_test_result(
            user_id=user["user_id"],
            subject_id=subject_id,
            total_questions=len(detailed),
            correct_answers=correct_count,
            wrong_answers=wrong_count,
            category=category,
            test_title=test_title,
            answers=detailed,
            points_earned=points_earned,
            duration_seconds=duration_seconds,
            grade=grade
        )
        result_id = saved["id"]

    return web.json_response({
        "ok": True,
        "result": {
            "id": result_id,
            "score": points_earned,
            "correct_answers": correct_count,
            "wrong_answers": wrong_count,
            "total_questions": len(detailed),
            "percent": percent,
            "cert": cert,
            "answers": detailed,
            "saved_to_db": bool(user),
        }
    })


async def api_rankings(request: web.Request) -> web.Response:
    """Reyting ma'lumotlari (umumiy, fanlar bo'yicha, viloyatlar TOP-10, eng yaxshi natijalar)."""
    tab = request.query.get("tab", "top")
    if tab == "subject":
        subject_id = int(request.query.get("subject_id", "1"))
        rows = await get_subject_top_users(subject_id, limit=10)
        return web.json_response({"ok": True, "tab": tab, "items": rows})
    elif tab == "regions":
        rows = await get_regions_leaderboard(limit=14)
        return web.json_response({"ok": True, "tab": tab, "items": rows})
    elif tab == "region":
        region = request.query.get("region", "")
        rows = await get_region_top_users(region, limit=10)
        return web.json_response({"ok": True, "tab": tab, "region": region, "items": rows})
    elif tab == "best":
        rows = await get_best_test_results(limit=10)
        return web.json_response({"ok": True, "tab": tab, "items": rows})
    else:
        rows = await get_top_users(limit=10)
        return web.json_response({"ok": True, "tab": "top", "items": rows})


async def api_daily5_get(request: web.Request) -> web.Response:
    """Kunlik 5 ta savol holatini olish."""
    user = await _resolve_user(request)
    if not user:
        # Demo/preview uchun 5 ta namunaviy savol
        async with get_db() as db:
            cur = await db.execute(
                """SELECT q.*, s.name as subject_name, s.icon as subject_icon
                   FROM questions q
                   JOIN subjects s ON q.subject_id = s.id
                   WHERE q.subject_id IN (1, 2, 3, 4, 5, 6, 8)
                   ORDER BY RANDOM() LIMIT 5"""
            )
            qs = [dict(r) for r in await cur.fetchall()]
        return web.json_response({
            "ok": True,
            "demo": True,
            "is_completed": False,
            "current_index": 0,
            "correct_count": 0,
            "streak_days": 0,
            "questions": [
                {
                    "id": q["id"],
                    "subject_name": q["subject_name"],
                    "subject_icon": q["subject_icon"],
                    "question_text": q["question_text"],
                    "options": {"A": q["option_a"], "B": q["option_b"], "C": q["option_c"], "D": q["option_d"]},
                } for q in qs
            ],
            "answers": []
        })

    status = await get_daily_5_status(user["user_id"])
    sess = status["session"]
    safe_qs = [
        {
            "id": q["id"],
            "subject_name": q.get("subject_name", ""),
            "subject_icon": q.get("subject_icon", "📝"),
            "question_text": q["question_text"],
            "options": {"A": q["option_a"], "B": q["option_b"], "C": q["option_c"], "D": q["option_d"]},
        }
        for q in sess.get("questions", [])
    ]
    return web.json_response({
        "ok": True,
        "demo": False,
        "is_completed": bool(sess.get("is_completed")),
        "current_index": sess.get("current_index", 0),
        "correct_count": sess.get("correct_count", 0),
        "score_earned": sess.get("score_earned", 0),
        "streak_days": status.get("streak_days", 0),
        "completed_days": status.get("completed_days", 0),
        "questions": safe_qs,
        "answers": sess.get("answers", [])
    })


async def api_daily5_answer(request: web.Request) -> web.Response:
    """Kunlik 5 ta savoldan biriga javob berish."""
    user = await _resolve_user(request)
    if not user:
        return web.json_response({"ok": False, "error": "Telegram orqali oching"}, status=401)
    body = await request.json()
    selected = str(body.get("selected", "A")).upper()
    res = await submit_daily_5_answer(user["user_id"], selected)
    sess = res["session"]
    return web.json_response({
        "ok": True,
        "already_completed": res.get("already_completed", False),
        "completed": res.get("completed", False),
        "last_answer_correct": res.get("last_answer_correct", False),
        "correct_option": res.get("correct_option", ""),
        "explanation": res.get("explanation", ""),
        "score_earned": res.get("score_earned", 0),
        "streak_days": res.get("streak_days", 0),
        "current_index": sess.get("current_index", 0),
        "correct_count": sess.get("correct_count", 0),
        "answers": sess.get("answers", []),
    })


async def api_results_list(request: web.Request) -> web.Response:
    """Foydalanuvchi natijalari va statistikasi."""
    user = await _resolve_user(request)
    if not user:
        return web.json_response({"ok": True, "summary": None, "results": []})
    summary = await get_user_stats_summary(user["user_id"])
    results = await get_user_test_results(user["user_id"], limit=20)
    return web.json_response({
        "ok": True,
        "summary": {
            "tests_done": summary["tests_done"],
            "total_q": summary["total_q"],
            "total_corr": summary["total_corr"],
            "best_percent": summary["best_percent"],
            "avg_percent": summary["avg_percent"],
            "by_subject": summary["by_subject"],
            "weak_topics": summary.get("weak_topics", []),
        },
        "results": [
            {
                "id": r["id"],
                "grade": r.get("grade", ""),
                "subject_id": r["subject_id"],
                "subject_name": r["subject_name"],
                "subject_icon": r["subject_icon"],
                "category": r.get("category", ""),
                "test_title": r.get("test_title", ""),
                "correct_answers": r["correct_answers"],
                "total_questions": r["total_questions"],
                "percent": r.get("percent", 0),
                "score": r["score"],
                "completed_at": str(r.get("completed_at", ""))[:16],
            }
            for r in results
        ]
    })


async def api_result_detail(request: web.Request) -> web.Response:
    """Bitta ishlangan test natijasining batafsil yechimlarini olish."""
    user = await _resolve_user(request)
    result_id = int(request.match_info["result_id"])
    res = await get_test_result_by_id(result_id, user_id=user["user_id"] if user else None)
    if not res:
        return web.json_response({"ok": False, "error": "Topilmadi"}, status=404)
    return web.json_response({
        "ok": True,
        "result": {
            "id": res["id"],
            "subject_name": res["subject_name"],
            "subject_icon": res["subject_icon"],
            "category": res.get("category", ""),
            "test_title": res.get("test_title", ""),
            "correct_answers": res["correct_answers"],
            "wrong_answers": res.get("wrong_answers", 0),
            "total_questions": res["total_questions"],
            "percent": res.get("percent", 0),
            "score": res["score"],
            "cert": get_certificate_grade(res.get("percent", 0)),
            "answers": res.get("answers", []),
        }
    })


async def api_update_region(request: web.Request) -> web.Response:
    """Foydalanuvchi viloyatini yangilash."""
    user = await _resolve_user(request)
    if not user:
        return web.json_response({"ok": False, "error": "Telegram orqali oching"}, status=401)
    body = await request.json()
    region = str(body.get("region", "")).strip()
    if region not in UZBEKISTAN_REGIONS:
        return web.json_response({"ok": False, "error": "Noto'g'ri viloyat"}, status=400)
    await update_user_region(user["user_id"], region)
    return web.json_response({"ok": True, "region": region})


async def api_update_grade(request: web.Request) -> web.Response:
    """Foydalanuvchi sinfini yangilash."""
    user = await _resolve_user(request)
    if not user:
        return web.json_response({"ok": False, "error": "Telegram orqali oching"}, status=401)
    body = await request.json()
    grade = str(body.get("grade", "")).strip()
    classes = await get_school_classes(only_active=True)
    if grade not in {c["name"] for c in classes}:
        return web.json_response({"ok": False, "error": "Noto'g'ri sinf"}, status=400)
    await update_user_profile(user["user_id"], grade=grade)
    return web.json_response({"ok": True, "grade": grade})


def register_webapp_routes(app: web.Application):
    """WebApp va API yo'nalishlarini aiohttp ilovasiga ulash."""
    app.router.add_get("/webapp", serve_webapp_index)
    app.router.add_get("/webapp/", serve_webapp_index)
    app.router.add_get("/api/bootstrap", api_bootstrap)
    app.router.add_get("/api/subject/{subject_id}", api_subject_detail)
    app.router.add_get("/api/questions", api_get_questions)
    app.router.add_post("/api/submit_test", api_submit_test)
    app.router.add_get("/api/rankings", api_rankings)
    app.router.add_get("/api/daily5", api_daily5_get)
    app.router.add_post("/api/daily5/answer", api_daily5_answer)
    app.router.add_get("/api/results", api_results_list)
    app.router.add_get("/api/results/{result_id}", api_result_detail)
    app.router.add_post("/api/profile/region", api_update_region)
    app.router.add_post("/api/profile/grade", api_update_grade)
