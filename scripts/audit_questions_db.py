"""
Mavjud testlar bazasini tekshirish va 5-11-sinf x 7 fan bo'yicha
yetishmovchilik hamda sifat auditi hisobotini chiqaruvchi skript.
"""

import sqlite3
from config import DB_PATH


def run_audit():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cols = {r["name"] for r in cur.execute("PRAGMA table_info(questions)").fetchall()}
    has_grade = "grade" in cols
    has_verified = "is_verified" in cols
    has_hash = "question_hash" in cols

    total = cur.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    print("=" * 72)
    print("BOSQICH 1: MAVJUD TESTLAR BAZASI AUDITI VA YETISHMOVCHILIK HISOBOTI")
    print("=" * 72)
    print(f"Baza fayli: {DB_PATH}")
    print(f"Jami savollar soni (barcha): {total} ta")

    if has_verified:
        ver_cnt = cur.execute("SELECT COUNT(*) FROM questions WHERE is_verified = 1").fetchone()[0]
        print(f"Tekshirilgan savollar: {ver_cnt} ta | Tekshirilmagan: {total - ver_cnt} ta")

    # Sifat tekshiruvi: bo'sh maydonlar, noto'g'ri kalitlar, bir xil variantlar, dublikatlar
    bad_keys = cur.execute(
        "SELECT COUNT(*) FROM questions WHERE UPPER(TRIM(correct_option)) NOT IN ('A','B','C','D')"
    ).fetchone()[0]
    empty_expl = cur.execute(
        "SELECT COUNT(*) FROM questions WHERE explanation IS NULL OR TRIM(explanation) = ''"
    ).fetchone()[0]
    dup_opts = cur.execute(
        """SELECT COUNT(*) FROM questions
           WHERE LOWER(TRIM(option_a)) = LOWER(TRIM(option_b))
              OR LOWER(TRIM(option_a)) = LOWER(TRIM(option_c))
              OR LOWER(TRIM(option_a)) = LOWER(TRIM(option_d))
              OR LOWER(TRIM(option_b)) = LOWER(TRIM(option_c))
              OR LOWER(TRIM(option_b)) = LOWER(TRIM(option_d))
              OR LOWER(TRIM(option_c)) = LOWER(TRIM(option_d))"""
    ).fetchone()[0]

    print(f"Sifat tekshiruvi: Noto'g'ri kalitlar={bad_keys}, Bo'sh izoh={empty_expl}, Takroriy variant={dup_opts}")

    if has_grade:
        print("\n--- Sinf kesimida savollar ---")
        for r in cur.execute(
            "SELECT COALESCE(NULLIF(grade,''), 'Umumiy') as g, COUNT(*) as cnt FROM questions GROUP BY g ORDER BY cnt DESC"
        ):
            print(f"  {r['g']}: {r['cnt']} ta")

    print("\n--- 5-11-sinf x 7 fan bo'yicha hisobot (Maqsad: 500 ta / har bir katak) ---")
    grades = [f"{i}-sinf" for i in range(5, 12)]
    subs = cur.execute(
        "SELECT id, name FROM subjects WHERE id IN (1,2,3,4,5,6,8) ORDER BY id"
    ).fetchall()

    if has_grade:
        rows = cur.execute(
            "SELECT grade, subject_id, COUNT(*) as cnt FROM questions GROUP BY grade, subject_id"
        ).fetchall()
        cnt_map = {(r["grade"], r["subject_id"]): r["cnt"] for r in rows}
    else:
        cnt_map = {}

    total_grade_q = 0
    total_target = 7 * 7 * 500  # 24,500
    for g in grades:
        g_sum = 0
        parts = []
        for s in subs:
            c = cnt_map.get((g, s["id"]), 0)
            missing = max(0, 500 - c)
            g_sum += c
            parts.append(f"{s['name']}: {c} (yetishmaydi: {missing})")
        total_grade_q += g_sum
        print(f"\n[{g}] Jami: {g_sum} / 3500 | Yetishmayapti: {max(0, 3500 - g_sum)}")
        print("  " + " | ".join(parts))

    print("\n" + "=" * 72)
    print(f"5-11-sinflar jami savollar: {total_grade_q} / {total_target}")
    print(f"Umumiy yetishmayotgan savollar: {max(0, total_target - total_grade_q)} ta")
    print("=" * 72)
    conn.close()


if __name__ == "__main__":
    run_audit()
