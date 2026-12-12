"""
Milliy Sertifikat AI platformasi uchun asosiy konstantalar:
fanlar, test bo'limlari, viloyatlar va baholash darajalari.
"""

# 7 ta asosiy Milliy sertifikat fani (DB dagi subject_id lar bilan mos)
CERT_SUBJECTS = [
    {"id": 1, "code": "math", "name": "Matematika", "icon": "📐", "btn_text": "📐 Matematika"},
    {"id": 2, "code": "physics", "name": "Fizika", "icon": "⚛️", "btn_text": "⚛️ Fizika"},
    {"id": 5, "code": "history", "name": "Tarix", "icon": "📜", "btn_text": "📜 Tarix"},
    {"id": 3, "code": "chemistry", "name": "Kimyo", "icon": "🧪", "btn_text": "🧪 Kimyo"},
    {"id": 6, "code": "uzbek_lang", "name": "Ona tili", "icon": "📚", "btn_text": "📚 Ona tili"},
    {"id": 4, "code": "biology", "name": "Biologiya", "icon": "🧬", "btn_text": "🧬 Biologiya"},
    {"id": 8, "code": "english", "name": "Ingliz tili", "icon": "🇬🇧", "btn_text": "🇬🇧 Ingliz tili"},
]

CERT_SUBJECT_BY_BTN = {s["btn_text"]: s for s in CERT_SUBJECTS}
CERT_SUBJECT_BY_ID = {s["id"]: s for s in CERT_SUBJECTS}

# Har bir fan ichidagi 6 ta bo'lim
TEST_CATEGORIES = [
    {"key": "milliy_sertifikat", "title": "Milliy sertifikat testlari", "icon": "🎓", "desc": "Rasmiy Milliy sertifikat imtihon standartidagi testlar"},
    {"key": "namunaviy", "title": "Namunaviy testlar", "icon": "📝", "desc": "Boshlang'ich va o'rta darajadagi namunaviy mashqlar"},
    {"key": "murakkab", "title": "Murakkab testlar", "icon": "🔥", "desc": "Yuqori ball (A / A+) uchun chuqurlashtirilgan testlar"},
    {"key": "repetitsion", "title": "Repetitsion testlar", "icon": "⏱", "desc": "Real imtihon muhitidagi repetitsion sinovlar"},
    {"key": "mavzulashtirilgan", "title": "Mavzulashtirilgan testlar", "icon": "📚", "desc": "Aniq mavzular bo'yicha saralangan test to'plamlari"},
]

TEST_CATEGORY_MAP = {c["key"]: c for c in TEST_CATEGORIES}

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
