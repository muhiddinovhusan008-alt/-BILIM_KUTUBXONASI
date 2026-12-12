"""
Milliy Sertifikat AI platformasi uchun asosiy konstantalar:
fanlar, test bo'limlari, viloyatlar va baholash darajalari.
"""

import hashlib
import re

# 7 ta asosiy Milliy sertifikat fani (DB dagi subject_id lar bilan mos)
CERT_SUBJECTS = [
    {"id": 1, "code": "math", "name": "Matematika", "icon": "📐", "btn_text": "📐 Matematika"},
    {"id": 2, "code": "physics", "name": "Fizika", "icon": "⚛️", "btn_text": "⚛️ Fizika"},
    {"id": 3, "code": "chemistry", "name": "Kimyo", "icon": "🧪", "btn_text": "🧪 Kimyo"},
    {"id": 4, "code": "biology", "name": "Biologiya", "icon": "🧬", "btn_text": "🧬 Biologiya"},
    {"id": 6, "code": "uzbek_lang", "name": "Ona tili", "icon": "📚", "btn_text": "📚 Ona tili"},
    {"id": 5, "code": "history", "name": "Tarix", "icon": "📜", "btn_text": "📜 Tarix"},
    {"id": 8, "code": "english", "name": "Ingliz tili", "icon": "🇬🇧", "btn_text": "🇬🇧 Ingliz tili"},
]

CERT_SUBJECT_BY_BTN = {s["btn_text"]: s for s in CERT_SUBJECTS}
CERT_SUBJECT_BY_ID = {s["id"]: s for s in CERT_SUBJECTS}

# Standart maktab sinflari
DEFAULT_CLASSES = [
    ("5-sinf", 5),
    ("6-sinf", 6),
    ("7-sinf", 7),
    ("8-sinf", 8),
    ("9-sinf", 9),
    ("10-sinf", 10),
    ("11-sinf", 11),
]

# Har bir sinf va fan ichidagi 8 ta test tasnifi
GRADE_TEST_TYPES = [
    {"key": "mavzulashtirilgan", "title": "Mavzulashtirilgan testlar", "icon": "📚", "desc": "Aniq mavzular bo'yicha saralangan testlar"},
    {"key": "boblar", "title": "Boblar bo‘yicha testlar", "icon": "🗂", "desc": "Darslik boblari kesimidagi testlar"},
    {"key": "oson", "title": "Oson testlar", "icon": "🟢", "desc": "Boshlang'ich bilimni tekshiruvchi oson savollar"},
    {"key": "o'rta", "title": "O‘rta testlar", "icon": "🟡", "desc": "Asosiy dastur darajasidagi o'rta qiyinlikdagi savollar"},
    {"key": "murakkab", "title": "Murakkab testlar", "icon": "🔴", "desc": "Chuqurlashtirilgan va olimpiada darajasidagi savollar"},
    {"key": "aralash", "title": "Aralash testlar", "icon": "🎲", "desc": "Tanlangan sinf va fandan aralash savollar"},
    {"key": "nazorat", "title": "Nazorat testlari", "icon": "📝", "desc": "Choraklik va joriy nazorat ishlari formati"},
    {"key": "imtihon", "title": "Yakuniy imtihonlar", "icon": "🎓", "desc": "Yakuniy imtihon va Milliy sertifikat formati"},
]

# Eski kod bilan to'liq moslik uchun TEST_CATEGORIES + barcha kalitlar xaritasi
TEST_CATEGORIES = GRADE_TEST_TYPES + [
    {"key": "namunaviy", "title": "Namunaviy testlar", "icon": "📝", "desc": "Asosiy bilimni mustahkamlovchi namunaviy testlar"},
    {"key": "takrorlash", "title": "Takrorlash testlari", "icon": "🔁", "desc": "O'tilgan mavzularni mustahkamlash va takrorlash"},
    {"key": "milliy_sertifikat", "title": "Milliy sertifikat testlari", "icon": "🏅", "desc": "Rasmiy Milliy sertifikat imtihon standartidagi testlar"},
    {"key": "repetitsion", "title": "Repetitsion testlar", "icon": "⏱", "desc": "Real imtihon muhitidagi repetitsion sinovlar"},
]

TARGET_QUESTIONS_PER_CELL = 500
TARGET_TOTAL_QUESTIONS = 7 * 7 * TARGET_QUESTIONS_PER_CELL  # 24,500

TEST_CATEGORY_MAP = {c["key"]: c for c in TEST_CATEGORIES}

DIFFICULTY_LEVELS = [
    {"key": "oson", "title": "Oson", "icon": "🟢"},
    {"key": "o'rta", "title": "O'rta", "icon": "🟡"},
    {"key": "qiyin", "title": "Qiyin", "icon": "🔴"},
]


def compute_question_hash(subject_id: int, grade: str, question_text: str) -> str:
    """Bir xil savollar bazaga takroran tushmasligi uchun normallashtirilgan SHA-256 xesh."""
    norm_grade = (grade or "Umumiy").strip().lower()
    norm_text = re.sub(r"\s+", " ", (question_text or "").strip().lower())
    raw = f"{subject_id}|{norm_grade}|{norm_text}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

# O'zbekiston Respublikasining 14 ta hududi
UZBEKISTAN_REGIONS = [
    "Toshkent shahri",
    "Toshkent viloyati",
    "Samarqand viloyati",
    "Farg‘ona viloyati",
    "Andijon viloyati",
    "Namangan viloyati",
    "Buxoro viloyati",
    "Xorazm viloyati",
    "Qashqadaryo viloyati",
    "Surxondaryo viloyati",
    "Jizzax viloyati",
    "Sirdaryo viloyati",
    "Navoiy viloyati",
    "Qoraqalpog‘iston Res.",
]


def get_certificate_grade(percent: float) -> dict:
    """Foizga qarab O'zbekiston Milliy sertifikat darajasini aniqlaydi."""
    if percent >= 86:
        return {"level": "A+", "label": "A+ (Oliy natija)", "badge": "💎 A+"}
    elif percent >= 70:
        return {"level": "A", "label": "A (A'lo daraja)", "badge": "🥇 A"}
    elif percent >= 65:
        return {"level": "B+", "label": "B+ (Yuqori daraja)", "badge": "🥈 B+"}
    elif percent >= 60:
        return {"level": "B", "label": "B (Yaxshi daraja)", "badge": "🥉 B"}
    elif percent >= 50:
        return {"level": "C+", "label": "C+ (O'rta daraja)", "badge": "✅ C+"}
    elif percent >= 40:
        return {"level": "C", "label": "C (Qoniqarli)", "badge": "📘 C"}
    else:
        return {"level": "Tayyorgarlik", "label": "Sertifikat darajasidan past", "badge": "💪 Mashq kerak"}
