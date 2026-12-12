"""
Ma'lumotlar bazasi so'rovlari va modellari (CRUD operatsiyalari).
"""

import json
import re
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from utils.constants import compute_question_hash
from .db import get_db


# ==================== FOYDALANUVCHILAR ====================

async def get_or_create_user(user_id: int, full_name: str, username: Optional[str] = None) -> Dict[str, Any]:
    """Foydalanuvchini oladi yoki yangisini ro'yxatdan o'tkazadi."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = await cursor.fetchone()
        if user:
            # Ma'lumotlarni yangilash (agar ism yoki username o'zgargan bo'lsa)
            await db.execute(
                """UPDATE users 
                   SET full_name = ?, username = ?, updated_at = CURRENT_TIMESTAMP 
                   WHERE user_id = ?""",
                (full_name, username, user_id)
            )
            await db.commit()
            cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            user = await cursor.fetchone()
            return dict(user)
        else:
            await db.execute(
                """INSERT INTO users (user_id, full_name, username) 
                   VALUES (?, ?, ?)""",
                (user_id, full_name, username)
            )
            await db.commit()
            cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            user = await cursor.fetchone()
            return dict(user)


async def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    """Foydalanuvchi ma'lumotlarini ID orqali olish."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = await cursor.fetchone()
        return dict(user) if user else None


async def update_user_profile(
    user_id: int,
    full_name: Optional[str] = None,
    grade: Optional[str] = None,
    region: Optional[str] = None
):
    """Profilni tahrirlash (ism, sinf yoki viloyat)."""
    fields = []
    values: List[Any] = []
    if full_name:
        fields.append("full_name = ?")
        values.append(full_name)
    if grade:
        fields.append("grade = ?")
        values.append(grade)
    if region:
        fields.append("region = ?")
        values.append(region)
    if not fields:
        return
    fields.append("updated_at = CURRENT_TIMESTAMP")
    values.append(user_id)
    async with get_db() as db:
        await db.execute(f"UPDATE users SET {', '.join(fields)} WHERE user_id = ?", tuple(values))
        await db.commit()


async def update_user_region(user_id: int, region: str):
    """Foydalanuvchi viloyatini yangilash."""
    await update_user_profile(user_id=user_id, region=region)


async def is_user_subscribed_insta(user_id: int) -> bool:
    """Foydalanuvchi Instagramga obuna bo'lganligini tekshiradi."""
    async with get_db() as db:
        cursor = await db.execute("SELECT is_subscribed_insta FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        if row and row["is_subscribed_insta"]:
            return True
        return False


async def set_user_subscribed_insta(user_id: int, is_sub: bool = True):
    """Foydalanuvchi Instagram obunasi holatini o'zgartiradi."""
    async with get_db() as db:
        val = 1 if is_sub else 0
        await db.execute("UPDATE users SET is_subscribed_insta = ? WHERE user_id = ?", (val, user_id))
        await db.commit()


# ==================== FANLAR ====================

async def get_subjects(only_active: bool = True) -> List[Dict[str, Any]]:
    """Fanlar ro'yxatini olish."""
    async with get_db() as db:
        query = "SELECT * FROM subjects"
        if only_active:
            query += " WHERE is_active = 1"
        query += " ORDER BY id ASC"
        cursor = await db.execute(query)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_subject_by_id(subject_id: int) -> Optional[Dict[str, Any]]:
    """Fan ma'lumotlarini olish."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def add_subject(name: str, code: Optional[str] = None, icon: str = "📖") -> int:
    """Yangi fan qo'shish (agar code berilmasa avtomatik hosil qilinadi)."""
    if not code:
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "sub"
        code = f"{slug}_{int(datetime.now().timestamp())}"
    async with get_db() as db:
        cursor = await db.execute(
            "INSERT INTO subjects (name, code, icon, is_active) VALUES (?, ?, ?, 1)",
            (name.strip(), code, icon)
        )
        await db.commit()
        return cursor.lastrowid


# ==================== SINFLAR VA MAVZU/BOBLAR BOSHQARUVI ====================

async def get_school_classes(only_active: bool = True) -> List[Dict[str, Any]]:
    """Mavjud sinflar ro'yxatini olish."""
    async with get_db() as db:
        query = "SELECT * FROM school_classes"
        if only_active:
            query += " WHERE is_active = 1"
        query += " ORDER BY sort_order ASC, id ASC"
        cursor = await db.execute(query)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_school_class_by_id(class_id: int) -> Optional[Dict[str, Any]]:
    async with get_db() as db:
        cur = await db.execute("SELECT * FROM school_classes WHERE id = ?", (class_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def add_school_class(name: str, sort_order: Optional[int] = None) -> int:
    """Yangi sinf qo'shish."""
    clean = name.strip()
    if sort_order is None:
        m = re.search(r"\d+", clean)
        sort_order = int(m.group(0)) if m else 99
    async with get_db() as db:
        cursor = await db.execute(
            "INSERT OR IGNORE INTO school_classes (name, sort_order, is_active) VALUES (?, ?, 1)",
            (clean, sort_order)
        )
        await db.commit()
        if cursor.lastrowid:
            return cursor.lastrowid
        cur = await db.execute("SELECT id FROM school_classes WHERE name = ?", (clean,))
        r = await cur.fetchone()
        if r:
            await db.execute("UPDATE school_classes SET is_active = 1 WHERE id = ?", (r["id"],))
            await db.commit()
            return r["id"]
        return 0


async def rename_school_class(class_id: int, new_name: str) -> bool:
    """Sinf nomini tahrirlash (barcha savollar va foydalanuvchilarda ham yangilanadi)."""
    clean_new = new_name.strip()
    async with get_db() as db:
        cur = await db.execute("SELECT name FROM school_classes WHERE id = ?", (class_id,))
        row = await cur.fetchone()
        if not row:
            return False
        old_name = row["name"]
        await db.execute("UPDATE school_classes SET name = ? WHERE id = ?", (clean_new, class_id))
        await db.execute("UPDATE curriculum_units SET grade = ? WHERE grade = ?", (clean_new, old_name))
        await db.execute("UPDATE users SET grade = ? WHERE grade = ?", (clean_new, old_name))
        await db.execute("UPDATE test_results SET grade = ? WHERE grade = ?", (clean_new, old_name))
        # Savollarda grade va question_hash ni yangilash
        q_cur = await db.execute("SELECT id, subject_id, question_text FROM questions WHERE grade = ?", (old_name,))
        for q in await q_cur.fetchall():
            qh = compute_question_hash(q["subject_id"], clean_new, q["question_text"])
            await db.execute("UPDATE OR IGNORE questions SET grade = ?, question_hash = ? WHERE id = ?", (clean_new, qh, q["id"]))
        await db.commit()
        return True


async def toggle_school_class_active(class_id: int) -> Optional[int]:
    """Sinfni faollashtirish yoki o'chirish."""
    async with get_db() as db:
        cur = await db.execute("SELECT is_active FROM school_classes WHERE id = ?", (class_id,))
        row = await cur.fetchone()
        if not row:
            return None
        new_val = 0 if row["is_active"] else 1
        await db.execute("UPDATE school_classes SET is_active = ? WHERE id = ?", (new_val, class_id))
        await db.commit()
        return new_val


async def get_question_counts_by_grade() -> List[Dict[str, Any]]:
    """Har bir sinf bo'yicha testlar soni statistikasi."""
    async with get_db() as db:
        cur = await db.execute(
            """SELECT sc.id, sc.name as grade, sc.is_active,
                      COUNT(q.id) as questions_count
               FROM school_classes sc
               LEFT JOIN questions q ON q.grade = sc.name
               GROUP BY sc.id
               ORDER BY sc.sort_order ASC, sc.id ASC"""
        )
        rows = [dict(r) for r in await cur.fetchall()]
        # Umumiy (sinfsiz) savollar sonini ham tekshirish
        u_cur = await db.execute("SELECT COUNT(*) as cnt FROM questions WHERE grade = 'Umumiy' OR grade IS NULL OR grade = ''")
        u_cnt = (await u_cur.fetchone())["cnt"]
        if u_cnt:
            rows.append({"id": 0, "grade": "Umumiy (Milliy sertifikat)", "is_active": 1, "questions_count": u_cnt})
        return rows


async def get_grade_subject_breakdown(grade: str) -> List[Dict[str, Any]]:
    """Tanlangan sinf ichida har bir fan bo'yicha savollar soni."""
    async with get_db() as db:
        cur = await db.execute(
            """SELECT s.id, s.name, s.icon,
                      COUNT(q.id) as questions_count
               FROM subjects s
               LEFT JOIN questions q ON q.subject_id = s.id AND q.grade = ?
               WHERE s.is_active = 1
               GROUP BY s.id
               ORDER BY s.id ASC""",
            (grade,)
        )
        return [dict(r) for r in await cur.fetchall()]


async def get_chapters_by_grade_subject(subject_id: int, grade: str) -> List[Dict[str, Any]]:
    """Tanlangan sinf va fan ichidagi boblar ro'yxati."""
    async with get_db() as db:
        cur = await db.execute(
            """SELECT chapter, COUNT(*) as cnt
               FROM questions
               WHERE subject_id = ? AND grade = ? AND chapter IS NOT NULL AND chapter != ''
               GROUP BY chapter
               ORDER BY chapter ASC""",
            (subject_id, grade)
        )
        from_q = {r["chapter"]: r["cnt"] for r in await cur.fetchall()}

        u_cur = await db.execute(
            "SELECT DISTINCT chapter FROM curriculum_units WHERE subject_id = ? AND grade = ? ORDER BY chapter ASC",
            (subject_id, grade)
        )
        for r in await u_cur.fetchall():
            from_q.setdefault(r["chapter"], 0)

        return [{"chapter": k, "cnt": v} for k, v in from_q.items()]


async def get_topics_by_grade_subject(
    subject_id: int,
    grade: str,
    chapter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Tanlangan sinf va fan ichidagi mavzular ro'yxati."""
    async with get_db() as db:
        query = """SELECT topic, COUNT(*) as cnt
                   FROM questions
                   WHERE subject_id = ? AND grade = ? AND topic IS NOT NULL AND topic != ''"""
        params: List[Any] = [subject_id, grade]
        if chapter:
            query += " AND chapter = ?"
            params.append(chapter)
        query += " GROUP BY topic ORDER BY cnt DESC, topic ASC"
        cur = await db.execute(query, tuple(params))
        from_q = {r["topic"]: r["cnt"] for r in await cur.fetchall()}

        if not chapter:
            u_cur = await db.execute(
                "SELECT DISTINCT topic FROM curriculum_units WHERE subject_id = ? AND grade = ? ORDER BY topic ASC",
                (subject_id, grade)
            )
            for r in await u_cur.fetchall():
                from_q.setdefault(r["topic"], 0)

        return [{"topic": k, "cnt": v} for k, v in from_q.items()]


async def add_curriculum_unit(grade: str, subject_id: int, chapter: str, topic: str) -> bool:
    """Admin uchun yangi bob va mavzu qo'shish."""
    async with get_db() as db:
        await db.execute(
            """INSERT OR IGNORE INTO curriculum_units (grade, subject_id, chapter, topic)
               VALUES (?, ?, ?, ?)""",
            (grade.strip(), subject_id, chapter.strip(), topic.strip())
        )
        await db.commit()
        return True


async def rename_curriculum_unit(
    grade: str,
    subject_id: int,
    old_name: str,
    new_name: str,
    unit_type: str = "topic"
) -> int:
    """Mavzu yoki bob nomini tahrirlash (katalog va savollarda)."""
    col = "chapter" if unit_type == "chapter" else "topic"
    clean_new = new_name.strip()
    async with get_db() as db:
        cur = await db.execute(
            f"UPDATE questions SET {col} = ? WHERE grade = ? AND subject_id = ? AND {col} = ?",
            (clean_new, grade, subject_id, old_name)
        )
        await db.execute(
            f"UPDATE OR IGNORE curriculum_units SET {col} = ? WHERE grade = ? AND subject_id = ? AND {col} = ?",
            (clean_new, grade, subject_id, old_name)
        )
        await db.commit()
        return cur.rowcount


# ==================== KITOBLAR VA DARSLIKLAR ====================

async def get_books_by_subject(subject_id: int) -> List[Dict[str, Any]]:
    """Fanga tegishli barcha kitoblar ro'yxati."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT b.*, s.name as subject_name 
               FROM books b 
               JOIN subjects s ON b.subject_id = s.id 
               WHERE b.subject_id = ? 
               ORDER BY b.id DESC""",
            (subject_id,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_books_by_subject_and_grade(subject_id: int, grade: str) -> List[Dict[str, Any]]:
    """Aynan bitta fan va bitta sinfga tegishli kitoblar ro'yxati."""
    async with get_db() as db:
        grade_clean = grade.strip()
        grade_num = grade_clean.replace("-sinf", "").replace(" sinf", "").strip()
        grade_pattern = f"{grade_num}-sinf"
        cursor = await db.execute(
            """SELECT b.*, s.name as subject_name 
               FROM books b 
               JOIN subjects s ON b.subject_id = s.id 
               WHERE b.subject_id = ? AND (b.grade = ? OR b.grade = ? OR b.grade = ?)
               ORDER BY b.id DESC""",
            (subject_id, grade_clean, grade_pattern, grade_num)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_book_by_id(book_id: int) -> Optional[Dict[str, Any]]:
    """Aynan bitta kitob ma'lumotlari."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT b.*, s.name as subject_name 
               FROM books b 
               JOIN subjects s ON b.subject_id = s.id 
               WHERE b.id = ?""",
            (book_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def search_books(query: str) -> List[Dict[str, Any]]:
    """Kitoblar orasidan nom yoki muallif bo'yicha qidirish."""
    async with get_db() as db:
        param = f"%{query}%"
        cursor = await db.execute(
            """SELECT b.*, s.name as subject_name, s.icon as subject_icon
               FROM books b 
               JOIN subjects s ON b.subject_id = s.id 
               WHERE b.title LIKE ? OR b.author LIKE ? OR b.description LIKE ?
               ORDER BY b.id DESC LIMIT 20""",
            (param, param, param)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def add_book(
    subject_id: int,
    title: str,
    author: str = "Noma'lum",
    grade: str = "Barcha sinflar",
    description: str = "",
    file_id: Optional[str] = None,
    file_url: Optional[str] = None
) -> int:
    """Yangi kitob yoki PDF qo'shish."""
    async with get_db() as db:
        cursor = await db.execute(
            """INSERT INTO books (subject_id, title, author, grade, description, file_id, file_url)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (subject_id, title, author, grade, description, file_id, file_url)
        )
        await db.commit()
        return cursor.lastrowid


async def increment_book_downloads(book_id: int):
    """Kitob yuklab olinish hisoblagichini 1 taga oshirish."""
    async with get_db() as db:
        await db.execute("UPDATE books SET downloads_count = downloads_count + 1 WHERE id = ?", (book_id,))
        await db.commit()


async def delete_book(book_id: int) -> bool:
    """Kitobni bazadan o'chirish."""
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        await db.commit()
        return cursor.rowcount > 0


async def update_book(
    book_id: int,
    title: Optional[str] = None,
    grade: Optional[str] = None,
    description: Optional[str] = None,
    file_id: Optional[str] = None,
    file_url: Optional[str] = None,
    subject_id: Optional[int] = None
) -> bool:
    """Kitob ma'lumotlarini yangilash."""
    async with get_db() as db:
        fields = []
        values = []
        if title is not None:
            fields.append("title = ?")
            values.append(title)
        if grade is not None:
            fields.append("grade = ?")
            values.append(grade)
        if description is not None:
            fields.append("description = ?")
            values.append(description)
        if file_id is not None:
            fields.append("file_id = ?")
            values.append(file_id)
        if file_url is not None:
            fields.append("file_url = ?")
            values.append(file_url)
        if subject_id is not None:
            fields.append("subject_id = ?")
            values.append(subject_id)

        if not fields:
            return False

        values.append(book_id)
        query = f"UPDATE books SET {', '.join(fields)} WHERE id = ?"
        cursor = await db.execute(query, tuple(values))
        await db.commit()
        return cursor.rowcount > 0


async def get_all_books(limit: int = 30, offset: int = 0, subject_id: Optional[int] = None, grade: Optional[str] = None) -> List[Dict[str, Any]]:
    """Barcha kitoblarni olish (admin va katalog uchun)."""
    async with get_db() as db:
        query = """SELECT b.*, s.name as subject_name, s.icon as subject_icon 
                   FROM books b 
                   JOIN subjects s ON b.subject_id = s.id """
        conditions = []
        params = []
        if subject_id:
            conditions.append("b.subject_id = ?")
            params.append(subject_id)
        if grade:
            conditions.append("(b.grade = ? OR b.grade LIKE ?)")
            params.extend([grade, f"%{grade}%"])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY b.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor = await db.execute(query, tuple(params))
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


# ==================== TEST SAVOLLARI VA TEST TIZIMI ====================

async def get_questions_by_subject(subject_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """Fanga doir tasodifiy test savollarini olish."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT * FROM questions 
               WHERE subject_id = ? 
               ORDER BY RANDOM() LIMIT ?""",
            (subject_id, limit)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_all_questions_by_subject(subject_id: int) -> List[Dict[str, Any]]:
    """Fanning barcha savollari (admin uchun)."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM questions WHERE subject_id = ? ORDER BY id DESC",
            (subject_id,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def add_question(
    subject_id: int,
    question_text: str,
    option_a: str,
    option_b: str,
    option_c: str,
    option_d: str,
    correct_option: str,
    explanation: str = "",
    category: str = "namunaviy",
    topic: str = "Umumiy",
    difficulty: str = "o'rta",
    points: int = 2,
    grade: str = "Umumiy",
    chapter: str = "Umumiy bob",
    source: str = "Milliy sertifikat bazasi"
) -> int:
    """Yangi test savoli qo'shish (takrorlanuvchi savollarni rad etadi, dublikatda 0 qaytaradi)."""
    q_hash = compute_question_hash(subject_id, grade, question_text)
    async with get_db() as db:
        chk = await db.execute("SELECT id FROM questions WHERE question_hash = ?", (q_hash,))
        if await chk.fetchone():
            return 0

        await db.execute(
            """INSERT OR IGNORE INTO curriculum_units (grade, subject_id, chapter, topic)
               VALUES (?, ?, ?, ?)""",
            (grade, subject_id, chapter, topic)
        )
        cursor = await db.execute(
            """INSERT INTO questions 
               (subject_id, grade, category, chapter, topic, difficulty, source, points,
                question_text, option_a, option_b, option_c, option_d, correct_option, explanation, question_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                subject_id, grade, category, chapter, topic, difficulty, source, points,
                question_text.strip(), option_a.strip(), option_b.strip(),
                option_c.strip(), option_d.strip(), correct_option.upper().strip(),
                explanation.strip(), q_hash
            )
        )
        await db.commit()
        return cursor.lastrowid


def _normalize_difficulty(diff: str) -> str:
    d = (diff or "o'rta").strip().lower().replace("’", "'").replace("‘", "'")
    if d in ("oson", "easy"):
        return "oson"
    if d in ("qiyin", "hard", "murakkab"):
        return "qiyin"
    return "o'rta"


async def bulk_import_questions(
    rows_list: List[Dict[str, Any]],
    filename: str = "",
    source_type: str = "import",
    batch_tag: str = "import"
) -> Dict[str, Any]:
    """
    Ommaviy savol import qilish (CSV/Excel/Matn).
    Qat'iy sifat tekshiruvi va dublikatsiz saqlash + import jurnaliga yozish.
    """
    added = 0
    duplicates = 0
    errors = 0
    error_details: List[str] = []
    affected_grades = set()
    affected_subs = set()

    async with get_db() as db:
        for idx, item in enumerate(rows_list, start=1):
            try:
                sub_id = int(item["subject_id"])
                grade = str(item.get("grade") or "Umumiy").strip()
                category = str(item.get("category") or "namunaviy").strip().lower()
                chapter = str(item.get("chapter") or "Umumiy bob").strip()
                topic = str(item.get("topic") or "Umumiy").strip()
                diff = _normalize_difficulty(str(item.get("difficulty") or "o'rta"))
                source = str(item.get("source") or "").strip()
                q_text = str(item.get("question_text") or "").strip()
                op_a = str(item.get("option_a") or "").strip()
                op_b = str(item.get("option_b") or "").strip()
                op_c = str(item.get("option_c") or "").strip()
                op_d = str(item.get("option_d") or "").strip()
                corr = str(item.get("correct_option") or "").strip().upper()
                expl = str(item.get("explanation") or "").strip()
                is_verified = int(item.get("is_verified", 1))
                pts = int(item.get("points") or (3 if diff == "qiyin" else 2))

                if len(q_text) < 4 or not op_a or not op_b or not op_c or not op_d or corr not in ("A", "B", "C", "D"):
                    errors += 1
                    if len(error_details) < 5:
                        error_details.append(f"{idx}-qator: savol/variantlar bo'sh yoki to'g'ri javob A/B/C/D emas")
                    continue

                if len({op_a, op_b, op_c, op_d}) < 4:
                    errors += 1
                    if len(error_details) < 5:
                        error_details.append(f"{idx}-qator: A, B, C, D variantlar orasida bir xil javob bor")
                    continue

                if not expl:
                    errors += 1
                    if len(error_details) < 5:
                        error_details.append(f"{idx}-qator: batafsil yechim/izoh (explanation) bo'sh")
                    continue

                if not source:
                    source = "Admin import"

                q_hash = compute_question_hash(sub_id, grade, q_text)
                chk = await db.execute("SELECT id FROM questions WHERE question_hash = ?", (q_hash,))
                if await chk.fetchone():
                    duplicates += 1
                    affected_grades.add(grade)
                    affected_subs.add(sub_id)
                    continue

                await db.execute(
                    """INSERT OR IGNORE INTO curriculum_units (grade, subject_id, chapter, topic)
                       VALUES (?, ?, ?, ?)""",
                    (grade, sub_id, chapter, topic)
                )
                await db.execute(
                    """INSERT INTO questions
                       (subject_id, grade, category, chapter, topic, difficulty, source, points,
                        question_text, option_a, option_b, option_c, option_d, correct_option,
                        explanation, question_hash, is_verified, batch_tag)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (sub_id, grade, category, chapter, topic, diff, source, pts,
                     q_text, op_a, op_b, op_c, op_d, corr, expl, q_hash, is_verified, batch_tag)
                )
                added += 1
                affected_grades.add(grade)
                affected_subs.add(sub_id)
            except Exception as exc:
                errors += 1
                if len(error_details) < 5:
                    error_details.append(f"{idx}-qator: {exc}")

        log_grade = next(iter(affected_grades)) if len(affected_grades) == 1 else "Ko'p sinfli"
        log_sub = next(iter(affected_subs)) if len(affected_subs) == 1 else None
        await db.execute(
            """INSERT INTO question_import_logs
               (filename, source_type, grade, subject_id, total_rows, added_count, duplicate_count, error_count)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (filename, source_type, log_grade, log_sub, len(rows_list), added, duplicates, errors)
        )
        await db.commit()

    return {
        "added": added,
        "duplicates": duplicates,
        "errors": errors,
        "error_details": error_details,
    }


async def get_question_by_id(question_id: int) -> Optional[Dict[str, Any]]:
    """ID bo'yicha bitta test savolini olish."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT q.*, s.name as subject_name, s.icon as subject_icon
               FROM questions q
               JOIN subjects s ON q.subject_id = s.id
               WHERE q.id = ?""",
            (question_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_question(
    question_id: int,
    question_text: Optional[str] = None,
    option_a: Optional[str] = None,
    option_b: Optional[str] = None,
    option_c: Optional[str] = None,
    option_d: Optional[str] = None,
    correct_option: Optional[str] = None,
    explanation: Optional[str] = None,
    category: Optional[str] = None,
    topic: Optional[str] = None,
    grade: Optional[str] = None,
    chapter: Optional[str] = None,
    difficulty: Optional[str] = None,
    source: Optional[str] = None,
) -> bool:
    """Mavjud test savolini tahrirlash."""
    fields = []
    values: List[Any] = []
    mapping = {
        "question_text": question_text,
        "option_a": option_a,
        "option_b": option_b,
        "option_c": option_c,
        "option_d": option_d,
        "correct_option": correct_option.upper() if correct_option else None,
        "explanation": explanation,
        "category": category,
        "topic": topic,
        "grade": grade,
        "chapter": chapter,
        "difficulty": difficulty,
        "source": source,
    }
    for col, val in mapping.items():
        if val is not None:
            fields.append(f"{col} = ?")
            values.append(val)
    if not fields:
        return False

    async with get_db() as db:
        if question_text is not None or grade is not None:
            cur = await db.execute("SELECT subject_id, grade, question_text FROM questions WHERE id = ?", (question_id,))
            existing = await cur.fetchone()
            if existing:
                new_q_text = question_text if question_text is not None else existing["question_text"]
                new_grade = grade if grade is not None else existing["grade"]
                fields.append("question_hash = ?")
                values.append(compute_question_hash(existing["subject_id"], new_grade, new_q_text))

        values.append(question_id)
        cursor = await db.execute(f"UPDATE questions SET {', '.join(fields)} WHERE id = ?", tuple(values))
        await db.commit()
        return cursor.rowcount > 0


async def get_questions_paginated(
    subject_id: Optional[int] = None,
    category: Optional[str] = None,
    grade: Optional[str] = None,
    limit: int = 8,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Admin uchun savollarni sahifalab olish."""
    async with get_db() as db:
        query = """SELECT q.*, s.name as subject_name, s.icon as subject_icon
                   FROM questions q
                   JOIN subjects s ON q.subject_id = s.id"""
        conds = []
        params: List[Any] = []
        if subject_id:
            conds.append("q.subject_id = ?")
            params.append(subject_id)
        if category:
            conds.append("q.category = ?")
            params.append(category)
        if grade:
            conds.append("q.grade = ?")
            params.append(grade)
        if conds:
            query += " WHERE " + " AND ".join(conds)
        query += " ORDER BY q.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor = await db.execute(query, tuple(params))
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_questions_filtered(
    subject_id: int,
    category: Optional[str] = None,
    topic: Optional[str] = None,
    limit: int = 10,
    grade: Optional[str] = None,
    chapter: Optional[str] = None,
    shuffle: bool = True
) -> List[Dict[str, Any]]:
    """Sinf, fan, test turi, bob va mavzu bo'yicha savollarni qat'iy filtrlab olish."""
    async with get_db() as db:
        query = "SELECT * FROM questions WHERE subject_id = ?"
        params: List[Any] = [subject_id]

        if grade:
            query += " AND grade = ?"
            params.append(grade)

        if category and category != "aralash":
            cat_norm = category.strip().lower().replace("’", "'").replace("‘", "'")
            if cat_norm == "oson":
                query += " AND LOWER(difficulty) IN ('oson', 'easy')"
            elif cat_norm in ("o'rta", "orta"):
                query += " AND LOWER(REPLACE(REPLACE(difficulty, '’', ''''), '‘', '''')) IN ('o''rta', 'medium')"
            elif cat_norm == "murakkab":
                query += " AND (category = 'murakkab' OR LOWER(difficulty) IN ('qiyin', 'hard'))"
            elif cat_norm == "nazorat":
                query += " AND category IN ('nazorat', 'namunaviy', 'takrorlash')"
            elif cat_norm in ("imtihon", "yakuniy_imtihon"):
                query += " AND category IN ('imtihon', 'yakuniy_imtihon', 'milliy_sertifikat', 'repetitsion')"
            elif cat_norm in ("boblar", "mavzulashtirilgan"):
                if not chapter and not topic:
                    query += " AND category = ?"
                    params.append(category)
            else:
                query += " AND category = ?"
                params.append(category)

        if chapter:
            query += " AND chapter = ?"
            params.append(chapter)
        if topic:
            query += " AND topic = ?"
            params.append(topic)

        order_clause = "ORDER BY RANDOM()" if shuffle else "ORDER BY id ASC"
        query += f" {order_clause} LIMIT ?"
        params.append(limit)
        cursor = await db.execute(query, tuple(params))
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_topics_by_subject_and_category(
    subject_id: int,
    category: str = "mavzulashtirilgan",
    grade: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Tanlangan fan (va ixtiyoriy sinf) ichidagi mavzular ro'yxati."""
    async with get_db() as db:
        query = "SELECT topic, COUNT(*) as cnt FROM questions WHERE subject_id = ?"
        params: List[Any] = [subject_id]
        if grade:
            query += " AND grade = ?"
            params.append(grade)
        elif category:
            query += " AND category = ?"
            params.append(category)
        query += " GROUP BY topic ORDER BY cnt DESC, topic ASC"
        cursor = await db.execute(query, tuple(params))
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_question_count_by_category(subject_id: int, grade: Optional[str] = None) -> Dict[str, int]:
    """Fan (va ixtiyoriy sinf) bo'yicha har bir test bo'limidagi haqiqiy savollar soni."""
    async with get_db() as db:
        base_cond = "WHERE subject_id = ?"
        params: List[Any] = [subject_id]
        if grade:
            base_cond += " AND grade = ?"
            params.append(grade)

        cursor = await db.execute(
            f"SELECT category, COUNT(*) as cnt FROM questions {base_cond} GROUP BY category",
            tuple(params)
        )
        counts = {row["category"]: row["cnt"] for row in await cursor.fetchall()}

        # Sinf kesimidagi qo'shimcha agregatsiyalar (8 ta tasnif bo'yicha)
        tot_cur = await db.execute(f"SELECT COUNT(*) as cnt FROM questions {base_cond}", tuple(params))
        total_cnt = (await tot_cur.fetchone())["cnt"]
        counts["__total__"] = total_cnt
        counts["aralash"] = total_cnt
        if grade:
            easy_cur = await db.execute(
                f"SELECT COUNT(*) as cnt FROM questions {base_cond} AND LOWER(difficulty) IN ('oson', 'easy')",
                tuple(params)
            )
            counts["oson"] = (await easy_cur.fetchone())["cnt"]

            med_cur = await db.execute(
                f"SELECT COUNT(*) as cnt FROM questions {base_cond} AND LOWER(REPLACE(REPLACE(difficulty, '’', ''''), '‘', '''')) IN ('o''rta', 'medium')",
                tuple(params)
            )
            counts["o'rta"] = (await med_cur.fetchone())["cnt"]

            hard_cur = await db.execute(
                f"SELECT COUNT(*) as cnt FROM questions {base_cond} AND (category = 'murakkab' OR LOWER(difficulty) IN ('qiyin', 'hard'))",
                tuple(params)
            )
            counts["murakkab"] = (await hard_cur.fetchone())["cnt"]

            naz_cur = await db.execute(
                f"SELECT COUNT(*) as cnt FROM questions {base_cond} AND category IN ('nazorat', 'namunaviy', 'takrorlash')",
                tuple(params)
            )
            counts["nazorat"] = (await naz_cur.fetchone())["cnt"]

            imt_cur = await db.execute(
                f"SELECT COUNT(*) as cnt FROM questions {base_cond} AND category IN ('imtihon', 'yakuniy_imtihon', 'milliy_sertifikat', 'repetitsion')",
                tuple(params)
            )
            counts["imtihon"] = (await imt_cur.fetchone())["cnt"]

            chap_cur = await db.execute(
                f"SELECT COUNT(*) as cnt FROM questions {base_cond} AND chapter IS NOT NULL AND chapter != ''",
                tuple(params)
            )
            counts["boblar"] = max(counts.get("boblar", 0), (await chap_cur.fetchone())["cnt"])

            top_cur = await db.execute(
                f"SELECT COUNT(*) as cnt FROM questions {base_cond} AND topic IS NOT NULL AND topic != ''",
                tuple(params)
            )
            counts["mavzulashtirilgan"] = max(counts.get("mavzulashtirilgan", 0), (await top_cur.fetchone())["cnt"])
        return counts


async def get_grade_subject_matrix_report(target_per_cell: int = 500) -> Dict[str, Any]:
    """
    Har bir sinf (5-11) va 7 ta fan bo'yicha to'liq hisobot:
    - Jami savollar soni
    - Tekshirilgan savollar
    - Yangi savollar (oxirgi qo'shilgan/import qilingan)
    - Takrorlangan savollar (importlarda aniqlangan dublikatlar)
    - Yetishmayotgan savollar
    """
    grades = [f"{i}-sinf" for i in range(5, 12)]
    async with get_db() as db:
        sub_rows = await (await db.execute(
            "SELECT id, name, icon FROM subjects WHERE id IN (1,2,3,4,5,6,8) ORDER BY id ASC"
        )).fetchall()
        subjects = [dict(r) for r in sub_rows]

        q_rows = await (await db.execute(
            """SELECT grade, subject_id,
                      COUNT(*) as total,
                      SUM(CASE WHEN COALESCE(is_verified, 1) = 1 THEN 1 ELSE 0 END) as verified,
                      SUM(CASE WHEN batch_tag != 'initial' AND created_at >= datetime('now', '-1 day') THEN 1 ELSE 0 END) as new_count
               FROM questions
               WHERE grade IN ('5-sinf','6-sinf','7-sinf','8-sinf','9-sinf','10-sinf','11-sinf')
               GROUP BY grade, subject_id"""
        )).fetchall()
        cell_map = {(r["grade"], r["subject_id"]): dict(r) for r in q_rows}

        log_agg = await (await db.execute(
            """SELECT COALESCE(SUM(added_count), 0) as total_imported,
                      COALESCE(SUM(duplicate_count), 0) as total_duplicates,
                      COALESCE(SUM(error_count), 0) as total_errors
               FROM question_import_logs"""
        )).fetchone()

        sub_dup_rows = await (await db.execute(
            """SELECT grade, subject_id, COALESCE(SUM(duplicate_count), 0) as dups
               FROM question_import_logs
               GROUP BY grade, subject_id"""
        )).fetchall()
        dup_map = {(r["grade"], r["subject_id"]): r["dups"] for r in sub_dup_rows}

        all_total = (await (await db.execute("SELECT COUNT(*) FROM questions")).fetchone())[0]
        all_verified = (await (await db.execute("SELECT COUNT(*) FROM questions WHERE COALESCE(is_verified, 1) = 1")).fetchone())[0]
        all_new = (await (await db.execute("SELECT COUNT(*) FROM questions WHERE batch_tag != 'initial' AND created_at >= datetime('now', '-1 day')")).fetchone())[0]

        grade_summaries = []
        matrix = []
        total_grade_questions = 0
        total_grade_verified = 0

        for g in grades:
            g_total = 0
            g_verified = 0
            g_new = 0
            g_dups = 0
            cells = []
            for s in subjects:
                info = cell_map.get((g, s["id"]), {})
                cnt = info.get("total", 0) or 0
                ver = info.get("verified", 0) or 0
                new_c = info.get("new_count", 0) or 0
                dups = dup_map.get((g, s["id"]), 0) or 0
                missing = max(0, target_per_cell - cnt)
                g_total += cnt
                g_verified += ver
                g_new += new_c
                g_dups += dups
                cells.append({
                    "grade": g,
                    "subject_id": s["id"],
                    "subject_name": s["name"],
                    "subject_icon": s["icon"],
                    "total": cnt,
                    "verified": ver,
                    "new_count": new_c,
                    "duplicates": dups,
                    "missing": missing,
                })
            total_grade_questions += g_total
            total_grade_verified += g_verified
            g_target = target_per_cell * len(subjects)
            grade_summaries.append({
                "grade": g,
                "total": g_total,
                "verified": g_verified,
                "new_count": g_new,
                "duplicates": g_dups,
                "target": g_target,
                "missing": max(0, g_target - g_total),
                "cells": cells,
            })
            matrix.extend(cells)

        overall_target = target_per_cell * len(grades) * len(subjects)
        return {
            "target_per_cell": target_per_cell,
            "overall_target": overall_target,
            "all_questions_total": all_total,
            "all_verified": all_verified,
            "all_new": all_new,
            "grade_questions_total": total_grade_questions,
            "grade_verified_total": total_grade_verified,
            "missing_total": max(0, overall_target - total_grade_questions),
            "import_duplicates_total": log_agg["total_duplicates"] if log_agg else 0,
            "import_added_total": log_agg["total_imported"] if log_agg else 0,
            "import_errors_total": log_agg["total_errors"] if log_agg else 0,
            "subjects": subjects,
            "grades": grade_summaries,
            "matrix": matrix,
        }


async def delete_question(question_id: int) -> bool:
    """Savolni o'chirish."""
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM questions WHERE id = ?", (question_id,))
        await db.commit()
        return cursor.rowcount > 0


async def save_test_result(user_id: int, subject_id: int, total_questions: int, correct_answers: int) -> int:
    """Test natijasini saqlaydi va foydalanuvchining umumiy ballini oshiradi."""
    res = await save_detailed_test_result(
        user_id=user_id,
        subject_id=subject_id,
        total_questions=total_questions,
        correct_answers=correct_answers,
        wrong_answers=max(0, total_questions - correct_answers),
        category="umumiy",
        test_title="",
        answers=[],
    )
    return res["score"]


async def save_detailed_test_result(
    user_id: int,
    subject_id: int,
    total_questions: int,
    correct_answers: int,
    wrong_answers: int = 0,
    category: str = "umumiy",
    test_title: str = "",
    answers: Optional[List[Dict[str, Any]]] = None,
    points_earned: Optional[int] = None,
    duration_seconds: int = 0,
    grade: str = ""
) -> Dict[str, Any]:
    """Batafsil test natijasini (sinf, fan, bob, mavzu va har bir savol tahlillari bilan) bazaga saqlaydi."""
    total_q = max(1, total_questions)
    percent = round((correct_answers / total_q) * 100, 1)
    if points_earned is None:
        if answers:
            score = sum(a.get("points", 2) for a in answers if a.get("is_correct"))
        else:
            score = correct_answers * 2
    else:
        score = points_earned

    answers_json = json.dumps(answers or [], ensure_ascii=False)

    async with get_db() as db:
        resolved_grade = grade.strip()
        if not resolved_grade:
            u_cur = await db.execute("SELECT grade FROM users WHERE user_id = ?", (user_id,))
            u_row = await u_cur.fetchone()
            resolved_grade = (u_row["grade"] if u_row else "") or ""

        cursor = await db.execute(
            """INSERT INTO test_results
               (user_id, subject_id, grade, category, test_title, total_questions, correct_answers,
                wrong_answers, percent, score, duration_seconds, answers_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id, subject_id, resolved_grade, category, test_title, total_questions,
                correct_answers, wrong_answers, percent, score, duration_seconds, answers_json
            )
        )
        result_id = cursor.lastrowid

        # Mavzular bo'yicha xatolar tahlili uchun question_attempts jadvaliga yozish
        for ans in (answers or []):
            qid = ans.get("question_id")
            if not qid:
                continue
            await db.execute(
                """INSERT INTO question_attempts
                   (user_id, result_id, question_id, grade, subject_id, chapter, topic, is_correct)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    result_id,
                    int(qid),
                    ans.get("grade") or resolved_grade,
                    subject_id,
                    ans.get("chapter") or "",
                    ans.get("topic") or "",
                    1 if ans.get("is_correct") else 0
                )
            )

        await db.execute(
            """UPDATE users
               SET total_score = total_score + ?,
                   tests_count = tests_count + 1,
                   updated_at = CURRENT_TIMESTAMP
               WHERE user_id = ?""",
            (score, user_id)
        )
        await db.commit()

    return {
        "id": result_id,
        "grade": resolved_grade,
        "score": score,
        "percent": percent,
        "correct_answers": correct_answers,
        "wrong_answers": wrong_answers,
        "total_questions": total_questions,
    }


async def get_user_test_results(
    user_id: int,
    subject_id: Optional[int] = None,
    limit: int = 15,
    grade: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Foydalanuvchining ishlangan testlari ro'yxati (sinf va fan bo'yicha)."""
    async with get_db() as db:
        query = """SELECT tr.*, s.name as subject_name, s.icon as subject_icon
                   FROM test_results tr
                   JOIN subjects s ON tr.subject_id = s.id
                   WHERE tr.user_id = ?"""
        params: List[Any] = [user_id]
        if subject_id:
            query += " AND tr.subject_id = ?"
            params.append(subject_id)
        if grade:
            query += " AND tr.grade = ?"
            params.append(grade)
        query += " ORDER BY tr.id DESC LIMIT ?"
        params.append(limit)
        cursor = await db.execute(query, tuple(params))
        rows = await cursor.fetchall()
        results = []
        for r in rows:
            d = dict(r)
            if not d.get("percent") and d.get("total_questions"):
                d["percent"] = round((d["correct_answers"] / d["total_questions"]) * 100, 1)
            results.append(d)
        return results


async def get_test_result_by_id(result_id: int, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """Bitta test natijasi va uning barcha savol tahlillarini olish."""
    async with get_db() as db:
        query = """SELECT tr.*, s.name as subject_name, s.icon as subject_icon
                   FROM test_results tr
                   JOIN subjects s ON tr.subject_id = s.id
                   WHERE tr.id = ?"""
        params: List[Any] = [result_id]
        if user_id is not None:
            query += " AND tr.user_id = ?"
            params.append(user_id)
        cursor = await db.execute(query, tuple(params))
        row = await cursor.fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["answers"] = json.loads(d.get("answers_json") or "[]")
        except Exception:
            d["answers"] = []
        return d


async def get_user_weak_topics(
    user_id: int,
    grade: Optional[str] = None,
    subject_id: Optional[int] = None,
    limit: int = 8
) -> List[Dict[str, Any]]:
    """O'quvchi qaysi mavzularda ko'p xato qilayotganini aniqlaydi."""
    async with get_db() as db:
        query = """SELECT qa.subject_id, s.name as subject_name, s.icon as subject_icon,
                          qa.grade, qa.topic,
                          COUNT(*) as total_attempts,
                          SUM(CASE WHEN qa.is_correct = 0 THEN 1 ELSE 0 END) as wrong_count
                   FROM question_attempts qa
                   JOIN subjects s ON qa.subject_id = s.id
                   WHERE qa.user_id = ? AND qa.topic IS NOT NULL AND qa.topic != ''"""
        params: List[Any] = [user_id]
        if grade:
            query += " AND qa.grade = ?"
            params.append(grade)
        if subject_id:
            query += " AND qa.subject_id = ?"
            params.append(subject_id)
        query += """ GROUP BY qa.subject_id, qa.grade, qa.topic
                     HAVING wrong_count > 0
                     ORDER BY wrong_count DESC, (CAST(wrong_count AS REAL) / total_attempts) DESC
                     LIMIT ?"""
        params.append(limit)
        cur = await db.execute(query, tuple(params))
        rows = []
        for r in await cur.fetchall():
            d = dict(r)
            d["error_rate"] = round((d["wrong_count"] / max(1, d["total_attempts"])) * 100, 1)
            rows.append(d)
        return rows


async def get_user_stats_summary(user_id: int, grade: Optional[str] = None) -> Dict[str, Any]:
    """Foydalanuvchining natijalari bo'yicha sinf va fan kesimidagi statistika."""
    async with get_db() as db:
        u_cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        u_row = await u_cur.fetchone()
        user_data = dict(u_row) if u_row else {}

        grade_cond = " AND tr.grade = ?" if grade else ""
        agg_params: List[Any] = [user_id] + ([grade] if grade else [])

        agg_cur = await db.execute(
            f"""SELECT COUNT(*) as tests_done,
                       COALESCE(SUM(total_questions), 0) as total_q,
                       COALESCE(SUM(correct_answers), 0) as total_corr,
                       COALESCE(MAX(percent), 0) as best_percent,
                       COALESCE(AVG(percent), 0) as avg_percent
                FROM test_results tr WHERE tr.user_id = ? {grade_cond}""",
            tuple(agg_params)
        )
        agg = dict(await agg_cur.fetchone())

        sub_cur = await db.execute(
            f"""SELECT s.id as subject_id, s.name as subject_name, s.icon as subject_icon,
                       COALESCE(NULLIF(tr.grade, ''), 'Umumiy') as grade,
                       COUNT(tr.id) as tests_done,
                       COALESCE(SUM(tr.score), 0) as total_score,
                       COALESCE(MAX(tr.percent), 0) as best_percent,
                       COALESCE(AVG(tr.percent), 0) as avg_percent
                FROM test_results tr
                JOIN subjects s ON tr.subject_id = s.id
                WHERE tr.user_id = ? {grade_cond}
                GROUP BY s.id, COALESCE(NULLIF(tr.grade, ''), 'Umumiy')
                ORDER BY total_score DESC""",
            tuple(agg_params)
        )
        by_subject = [dict(r) for r in await sub_cur.fetchall()]

        weak_topics = await get_user_weak_topics(user_id, grade=grade, limit=5)

        return {
            "user": user_data,
            "tests_done": agg.get("tests_done", 0),
            "total_q": agg.get("total_q", 0),
            "total_corr": agg.get("total_corr", 0),
            "best_percent": round(agg.get("best_percent", 0) or 0, 1),
            "avg_percent": round(agg.get("avg_percent", 0) or 0, 1),
            "by_subject": by_subject,
            "weak_topics": weak_topics,
        }


# ==================== O'QUVCHILAR REYTINGI ====================

async def get_top_users(limit: int = 10) -> List[Dict[str, Any]]:
    """Umumiy eng yuqori ball to'plagan o'quvchilar."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT user_id, full_name, grade, region, total_score, tests_count, streak_days
               FROM users
               ORDER BY total_score DESC, tests_count DESC
               LIMIT ?""",
            (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_subject_top_users(subject_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """Tanlangan fan bo'yicha eng yuqori ball olgan Top-10 o'quvchi."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT u.user_id, u.full_name, u.grade, u.region,
                      SUM(tr.score) as subject_score,
                      COUNT(tr.id) as subject_tests,
                      ROUND(MAX(tr.percent), 1) as best_percent
               FROM test_results tr
               JOIN users u ON tr.user_id = u.user_id
               WHERE tr.subject_id = ?
               GROUP BY u.user_id
               ORDER BY subject_score DESC, best_percent DESC
               LIMIT ?""",
            (subject_id, limit)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_regions_leaderboard(limit: int = 14) -> List[Dict[str, Any]]:
    """Viloyatlar bo'yicha umumiy reyting (TOP-10 viloyat)."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT region,
                      COUNT(*) as users_count,
                      COALESCE(SUM(total_score), 0) as total_score,
                      ROUND(AVG(total_score), 1) as avg_score,
                      COALESCE(SUM(tests_count), 0) as total_tests
               FROM users
               WHERE region IS NOT NULL AND region != '' AND region != 'Ko''rsatilmagan'
               GROUP BY region
               ORDER BY total_score DESC, users_count DESC
               LIMIT ?""",
            (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_region_top_users(region: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Ma'lum bir viloyatdagi TOP-10 o'quvchi."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT user_id, full_name, grade, region, total_score, tests_count
               FROM users
               WHERE region = ?
               ORDER BY total_score DESC, tests_count DESC
               LIMIT ?""",
            (region, limit)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_best_test_results(limit: int = 10) -> List[Dict[str, Any]]:
    """Platformadagi eng yaxshi yagona test natijalari (rekordlar)."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT tr.id, tr.user_id, u.full_name, u.region,
                      s.name as subject_name, s.icon as subject_icon,
                      tr.correct_answers, tr.total_questions, tr.percent, tr.score, tr.completed_at
               FROM test_results tr
               JOIN users u ON tr.user_id = u.user_id
               JOIN subjects s ON tr.subject_id = s.id
               ORDER BY tr.percent DESC, tr.score DESC, tr.id DESC
               LIMIT ?""",
            (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_user_full_ranks(user_id: int) -> Dict[str, Any]:
    """Foydalanuvchining umumiy va viloyat reytingidagi o'rni."""
    global_info = await get_user_rank(user_id)
    async with get_db() as db:
        u_cur = await db.execute("SELECT total_score, region FROM users WHERE user_id = ?", (user_id,))
        u_row = await u_cur.fetchone()
        if not u_row:
            return {**global_info, "region": "Ko'rsatilmagan", "region_rank": 0, "region_users": 0}
        region = u_row["region"] or "Ko'rsatilmagan"
        score = u_row["total_score"]
        if region == "Ko'rsatilmagan":
            return {**global_info, "region": region, "region_rank": 0, "region_users": 0}

        r_cur = await db.execute(
            "SELECT COUNT(*) as cnt FROM users WHERE region = ? AND total_score > ?",
            (region, score)
        )
        higher_reg = (await r_cur.fetchone())["cnt"]
        t_cur = await db.execute("SELECT COUNT(*) as cnt FROM users WHERE region = ?", (region,))
        total_reg = (await t_cur.fetchone())["cnt"]
        return {
            **global_info,
            "region": region,
            "region_rank": higher_reg + 1,
            "region_users": total_reg,
        }


async def get_weekly_top_users(limit: int = 10) -> List[Dict[str, Any]]:
    """Oxirgi 7 kundagi eng yaxshi natijaga ega o'quvchilar."""
    one_week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT u.user_id, u.full_name, u.grade, 
                      SUM(tr.score) as weekly_score,
                      COUNT(tr.id) as weekly_tests
               FROM test_results tr
               JOIN users u ON tr.user_id = u.user_id
               WHERE tr.completed_at >= ?
               GROUP BY u.user_id
               ORDER BY weekly_score DESC, weekly_tests DESC
               LIMIT ?""",
            (one_week_ago, limit)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_most_active_users(limit: int = 10) -> List[Dict[str, Any]]:
    """Eng ko'p test ishlagan faol o'quvchilar."""
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT user_id, full_name, grade, total_score, tests_count 
               FROM users 
               ORDER BY tests_count DESC, total_score DESC 
               LIMIT ?""",
            (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_user_rank(user_id: int) -> Dict[str, Any]:
    """Foydalanuvchining umumiy reytingdagi o'rni."""
    async with get_db() as db:
        # Foydalanuvchining o'z balli
        user_cursor = await db.execute("SELECT total_score FROM users WHERE user_id = ?", (user_id,))
        user_row = await user_cursor.fetchone()
        if not user_row:
            return {"rank": 0, "total_users": 0}

        score = user_row["total_score"]

        # Undan yuqoriroq ball olganlar soni
        rank_cursor = await db.execute("SELECT COUNT(*) as higher_count FROM users WHERE total_score > ?", (score,))
        rank_row = await rank_cursor.fetchone()
        higher_count = rank_row["higher_count"] if rank_row else 0

        # Jami foydalanuvchilar
        total_cursor = await db.execute("SELECT COUNT(*) as total FROM users")
        total_row = await total_cursor.fetchone()
        total_users = total_row["total"] if total_row else 0

        return {
            "rank": higher_count + 1,
            "total_users": total_users
        }


# ==================== KUNLIK BILIM ====================

async def get_daily_fact(subject_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """Tasodifiy ilmiy fakt olish (yoki ma'lum fanga oid)."""
    async with get_db() as db:
        if subject_id:
            cursor = await db.execute(
                """SELECT df.*, s.name as subject_name, s.icon as subject_icon
                   FROM daily_facts df
                   LEFT JOIN subjects s ON df.subject_id = s.id
                   WHERE df.subject_id = ?
                   ORDER BY RANDOM() LIMIT 1""",
                (subject_id,)
            )
        else:
            cursor = await db.execute(
                """SELECT df.*, s.name as subject_name, s.icon as subject_icon
                   FROM daily_facts df
                   LEFT JOIN subjects s ON df.subject_id = s.id
                   ORDER BY RANDOM() LIMIT 1"""
            )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def add_daily_fact(title: str, content: str, subject_id: Optional[int] = None) -> int:
    """Yangi fakt qo'shish."""
    async with get_db() as db:
        cursor = await db.execute(
            "INSERT INTO daily_facts (subject_id, title, content) VALUES (?, ?, ?)",
            (subject_id, title, content)
        )
        await db.commit()
        return cursor.lastrowid


async def get_daily_question(date_str: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Bugungi kunlik bilim savolini olish."""
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM daily_questions WHERE date_str = ? AND is_active = 1",
            (date_str,)
        )
        row = await cursor.fetchone()
        if not row:
            # Agar bugungi sana uchun savol bo'lmasa, eng so'nggi faol savolni olish
            cursor = await db.execute(
                "SELECT * FROM daily_questions WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
            )
            row = await cursor.fetchone()
        return dict(row) if row else None


async def has_user_answered_daily(user_id: int, daily_question_id: int) -> bool:
    """Foydalanuvchi ushbu kunlik savolga javob berganmi?"""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT id FROM daily_answers WHERE user_id = ? AND daily_question_id = ?",
            (user_id, daily_question_id)
        )
        row = await cursor.fetchone()
        return bool(row)


async def record_daily_answer(
    user_id: int,
    daily_question_id: int,
    answered_option: str,
    is_correct: bool,
    points: int = 5
) -> bool:
    """Kunlik savol javobini qayd qilish va to'g'ri bo'lsa ball berish."""
    async with get_db() as db:
        await db.execute(
            """INSERT OR IGNORE INTO daily_answers 
               (user_id, daily_question_id, answered_option, is_correct)
               VALUES (?, ?, ?, ?)""",
            (user_id, daily_question_id, answered_option, 1 if is_correct else 0)
        )
        if is_correct:
            await db.execute(
                "UPDATE users SET total_score = total_score + ? WHERE user_id = ?",
                (points, user_id)
            )
        await db.commit()
    return is_correct


async def add_daily_question(
    question_text: str,
    option_a: str,
    option_b: str,
    option_c: str,
    option_d: str,
    correct_option: str,
    points: int = 5,
    date_str: Optional[str] = None
) -> int:
    """Yangi kunlik savol qo'shish."""
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    async with get_db() as db:
        cursor = await db.execute(
            """INSERT INTO daily_questions 
               (question_text, option_a, option_b, option_c, option_d, correct_option, points, date_str)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (question_text, option_a, option_b, option_c, option_d, correct_option.upper(), points, date_str)
        )
        await db.commit()
        return cursor.lastrowid


# ==================== ADMIN BILAN BOG'LANISH VA STATISTIKA ====================

async def save_contact_message(user_id: int, message_text: str) -> int:
    """Admin uchun yuborilgan murojaatni saqlash."""
    async with get_db() as db:
        cursor = await db.execute(
            "INSERT INTO contact_messages (user_id, message_text) VALUES (?, ?)",
            (user_id, message_text)
        )
        await db.commit()
        return cursor.lastrowid


async def get_bot_statistics() -> Dict[str, Any]:
    """Botning to'liq statistikasi."""
    async with get_db() as db:
        # Foydalanuvchilar soni
        u_cur = await db.execute("SELECT COUNT(*) as cnt FROM users")
        users_count = (await u_cur.fetchone())["cnt"]

        # Kitoblar soni
        b_cur = await db.execute("SELECT COUNT(*) as cnt FROM books")
        books_count = (await b_cur.fetchone())["cnt"]

        # Fanlar soni
        s_cur = await db.execute("SELECT COUNT(*) as cnt FROM subjects WHERE is_active = 1")
        subjects_count = (await s_cur.fetchone())["cnt"]

        # Savollar soni
        q_cur = await db.execute("SELECT COUNT(*) as cnt FROM questions")
        questions_count = (await q_cur.fetchone())["cnt"]

        # Ishlangan testlar soni
        tr_cur = await db.execute("SELECT COUNT(*) as cnt FROM test_results")
        tests_count = (await tr_cur.fetchone())["cnt"]

        # Umumiy berilgan ballar
        sc_cur = await db.execute("SELECT SUM(total_score) as sm FROM users")
        sc_row = await sc_cur.fetchone()
        total_scores = sc_row["sm"] if sc_row and sc_row["sm"] else 0

        # Kitoblar yuklab olinishlar soni
        dl_cur = await db.execute("SELECT SUM(downloads_count) as dl FROM books")
        dl_row = await dl_cur.fetchone()
        total_downloads = dl_row["dl"] if dl_row and dl_row["dl"] else 0

        return {
            "users_count": users_count,
            "books_count": books_count,
            "subjects_count": subjects_count,
            "questions_count": questions_count,
            "tests_count": tests_count,
            "total_scores": total_scores,
            "total_downloads": total_downloads
        }


async def get_all_user_ids() -> List[int]:
    """Barcha foydalanuvchilar ID lari (broadcast uchun)."""
    async with get_db() as db:
        cursor = await db.execute("SELECT user_id FROM users")
        rows = await cursor.fetchall()
        return [row["user_id"] for row in rows]


# ==================== KUNLIK 5 TA SAVOL (SERIYA BILAN) ====================

async def _load_questions_by_ids(db, q_ids: List[int]) -> List[Dict[str, Any]]:
    if not q_ids:
        return []
    placeholders = ",".join("?" for _ in q_ids)
    cur = await db.execute(
        f"""SELECT q.*, s.name as subject_name, s.icon as subject_icon
            FROM questions q
            JOIN subjects s ON q.subject_id = s.id
            WHERE q.id IN ({placeholders})""",
        tuple(q_ids)
    )
    by_id = {r["id"]: dict(r) for r in await cur.fetchall()}
    return [by_id[qid] for qid in q_ids if qid in by_id]


async def get_or_create_daily_5_session(user_id: int, date_str: Optional[str] = None) -> Dict[str, Any]:
    """Bugungi 'Kunlik 5 ta savol' sessiyasini oladi yoki yaratadi."""
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    async with get_db() as db:
        cur = await db.execute(
            "SELECT * FROM daily_5_sessions WHERE user_id = ? AND date_str = ?",
            (user_id, date_str)
        )
        session = await cur.fetchone()

        if not session:
            # 7 ta asosiy fandan 5 ta turli xil savol tanlash
            q_cur = await db.execute(
                """SELECT id FROM questions
                   WHERE subject_id IN (1, 2, 3, 4, 5, 6, 8)
                   ORDER BY RANDOM() LIMIT 5"""
            )
            q_rows = await q_cur.fetchall()
            q_ids = [r["id"] for r in q_rows]
            await db.execute(
                """INSERT OR IGNORE INTO daily_5_sessions
                   (user_id, date_str, question_ids_json, answers_json, current_index, correct_count, score_earned, is_completed)
                   VALUES (?, ?, ?, '[]', 0, 0, 0, 0)""",
                (user_id, date_str, json.dumps(q_ids))
            )
            await db.commit()
            cur = await db.execute(
                "SELECT * FROM daily_5_sessions WHERE user_id = ? AND date_str = ?",
                (user_id, date_str)
            )
            session = await cur.fetchone()

        s_dict = dict(session)
        q_ids = json.loads(s_dict.get("question_ids_json") or "[]")
        answers = json.loads(s_dict.get("answers_json") or "[]")
        questions = await _load_questions_by_ids(db, q_ids)

        u_cur = await db.execute(
            "SELECT streak_days, last_daily_date FROM users WHERE user_id = ?",
            (user_id,)
        )
        u_row = await u_cur.fetchone()
        streak_days = u_row["streak_days"] if u_row else 0

        return {
            **s_dict,
            "questions": questions,
            "answers": answers,
            "streak_days": streak_days or 0,
        }


async def submit_daily_5_answer(
    user_id: int,
    selected_option: str,
    date_str: Optional[str] = None
) -> Dict[str, Any]:
    """Kunlik 5 ta savolning joriy savoliga javobni saqlaydi va 5-savolda seriyani yangilaydi."""
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    session = await get_or_create_daily_5_session(user_id, date_str=date_str)
    if session["is_completed"]:
        return {"already_completed": True, "session": session}

    questions = session["questions"]
    idx = session["current_index"]
    answers = session["answers"]
    correct_count = session["correct_count"]

    if idx >= len(questions):
        return {"already_completed": True, "session": session}

    q = questions[idx]
    sel = selected_option.upper()
    corr = q["correct_option"].upper()
    is_correct = sel == corr
    if is_correct:
        correct_count += 1

    answers.append({
        "question_id": q["id"],
        "subject_name": q.get("subject_name", ""),
        "subject_icon": q.get("subject_icon", "📝"),
        "question_text": q["question_text"],
        "option_a": q["option_a"],
        "option_b": q["option_b"],
        "option_c": q["option_c"],
        "option_d": q["option_d"],
        "selected": sel,
        "correct": corr,
        "is_correct": is_correct,
        "explanation": q.get("explanation", ""),
    })

    next_idx = idx + 1
    completed = next_idx >= len(questions)
    score_earned = 0
    new_streak = session["streak_days"]

    async with get_db() as db:
        if completed:
            # Har bir to'g'ri javobga 3 ball + yakunlash bonusi 5 ball
            score_earned = correct_count * 3 + 5

            u_cur = await db.execute(
                "SELECT streak_days, last_daily_date FROM users WHERE user_id = ?",
                (user_id,)
            )
            u_row = await u_cur.fetchone()
            prev_streak = (u_row["streak_days"] or 0) if u_row else 0
            last_date = u_row["last_daily_date"] if u_row else None

            yesterday_str = (datetime.strptime(date_str, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
            if last_date == date_str:
                new_streak = max(1, prev_streak)
            elif last_date == yesterday_str:
                new_streak = prev_streak + 1
            else:
                new_streak = 1

            await db.execute(
                """UPDATE daily_5_sessions
                   SET answers_json = ?, current_index = ?, correct_count = ?,
                       score_earned = ?, is_completed = 1, completed_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (json.dumps(answers, ensure_ascii=False), next_idx, correct_count, score_earned, session["id"])
            )
            await db.execute(
                """UPDATE users
                   SET total_score = total_score + ?,
                       streak_days = ?,
                       last_daily_date = ?,
                       updated_at = CURRENT_TIMESTAMP
                   WHERE user_id = ?""",
                (score_earned, new_streak, date_str, user_id)
            )
        else:
            await db.execute(
                """UPDATE daily_5_sessions
                   SET answers_json = ?, current_index = ?, correct_count = ?
                   WHERE id = ?""",
                (json.dumps(answers, ensure_ascii=False), next_idx, correct_count, session["id"])
            )
        await db.commit()

    updated = await get_or_create_daily_5_session(user_id, date_str=date_str)
    return {
        "already_completed": False,
        "completed": completed,
        "last_answer_correct": is_correct,
        "correct_option": corr,
        "explanation": q.get("explanation", ""),
        "score_earned": score_earned,
        "streak_days": new_streak,
        "session": updated,
    }


async def get_daily_5_status(user_id: int) -> Dict[str, Any]:
    """Foydalanuvchining kunlik mashq seriyasi va tarixi haqida qisqa ma'lumot."""
    today_str = datetime.now().strftime("%Y-%m-%d")
    session = await get_or_create_daily_5_session(user_id, date_str=today_str)
    async with get_db() as db:
        cur = await db.execute(
            "SELECT COUNT(*) as completed_days FROM daily_5_sessions WHERE user_id = ? AND is_completed = 1",
            (user_id,)
        )
        row = await cur.fetchone()
        completed_days = row["completed_days"] if row else 0
    return {
        "session": session,
        "completed_days": completed_days,
        "streak_days": session.get("streak_days", 0),
    }
