"""
Admin uchun Excel (.xlsx), CSV (.csv) va ommaviy matndan test savollarini
import qilish hamda namuna shablon fayllarini generatsiya qilish moduli.
"""

import csv
import io
import zipfile
import xml.etree.ElementTree as ET
from typing import List, Dict, Any

TEMPLATE_HEADERS = [
    "grade",
    "subject",
    "category",
    "chapter",
    "topic",
    "question_text",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "correct_option",
    "difficulty",
    "source",
    "explanation",
]

SAMPLE_ROWS = [
    [
        "7-sinf",
        "Matematika",
        "mavzulashtirilgan",
        "1-bob. Chiziqli tenglamalar",
        "Bir noma'lumli tenglamalar",
        "2x + 6 = 14 tenglamani yeching.",
        "x = 2",
        "x = 4",
        "x = 6",
        "x = 8",
        "B",
        "oson",
        "7-sinf Algebra darsligi",
        "2x = 14 - 6 => 2x = 8 => x = 4.",
    ],
    [
        "9-sinf",
        "Fizika",
        "boblar",
        "1-bob. Kinematika",
        "Tekis tezlanuvchan harakat",
        "Tezligi 20 m/s bo'lgan jism 4 s da to'xtasa, tezlanishi moduli necha m/s²?",
        "4 m/s²",
        "5 m/s²",
        "10 m/s²",
        "80 m/s²",
        "B",
        "o'rta",
        "9-sinf Fizika darsligi",
        "a = Δv / t = 20 / 4 = 5 m/s².",
    ],
]


def generate_csv_template_bytes() -> bytes:
    """UTF-8 BOM formatida namuna CSV shablonini qaytaradi (Excelda to'g'ri ochiladi)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(TEMPLATE_HEADERS)
    for row in SAMPLE_ROWS:
        writer.writerow(row)
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def generate_xlsx_template_bytes() -> bytes:
    """Minimal, to'liq valid Excel (.xlsx) namuna shablon faylini generatsiya qiladi."""
    def _col_letter(idx: int) -> str:
        res = ""
        n = idx + 1
        while n > 0:
            n, rem = divmod(n - 1, 26)
            res = chr(65 + rem) + res
        return res

    def _xml_escape(val: str) -> str:
        return (
            str(val)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    all_rows = [TEMPLATE_HEADERS] + SAMPLE_ROWS
    rows_xml = []
    for r_idx, row in enumerate(all_rows, start=1):
        cells_xml = []
        for c_idx, val in enumerate(row):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            cells_xml.append(
                f'<c r="{ref}" t="inlineStr"><is><t>{_xml_escape(val)}</t></is></c>'
            )
        rows_xml.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(rows_xml)}</sheetData>'
        '</worksheet>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Savollar" sheetId="1" r:id="rId1"/></sheets>'
        '</workbook>'
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '</Relationships>'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-officedocument.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '</Types>'
    )

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return out.getvalue()


def _decode_bytes(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1251", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def parse_csv_questions(raw_bytes: bytes, subjects_by_name: Dict[str, int], default_grade: str = "Umumiy") -> List[Dict[str, Any]]:
    """CSV baytlaridan savollar ro'yxatini ajratib oladi."""
    text = _decode_bytes(raw_bytes)
    sample = text[:2048]
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    return _normalize_dict_rows(list(reader), subjects_by_name, default_grade=default_grade)


def parse_xlsx_questions(raw_bytes: bytes, subjects_by_name: Dict[str, int], default_grade: str = "Umumiy") -> List[Dict[str, Any]]:
    """Excel (.xlsx) faylidan qo'shimcha kutubxonalarsiz savollarni o'qiydi."""
    def _col_index(cell_ref: str) -> int:
        letters = "".join(ch for ch in cell_ref if ch.isalpha()).upper()
        idx = 0
        for ch in letters:
            idx = idx * 26 + (ord(ch) - ord("A") + 1)
        return max(0, idx - 1)

    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            for si in ss_root.findall(f"{ns}si"):
                parts = [t.text or "" for t in si.iter(f"{ns}t")]
                shared_strings.append("".join(parts))

        sheet_names = sorted(n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
        if not sheet_names:
            return []

        ws_root = ET.fromstring(zf.read(sheet_names[0]))
        ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        table_rows: List[List[str]] = []
        for row_el in ws_root.iter(f"{ns}row"):
            row_vals: Dict[int, str] = {}
            max_col = -1
            for c_el in row_el.findall(f"{ns}c"):
                ref = c_el.attrib.get("r", "A1")
                col_idx = _col_index(ref)
                max_col = max(max_col, col_idx)
                ctype = c_el.attrib.get("t", "")
                val = ""
                if ctype == "s":
                    v_el = c_el.find(f"{ns}v")
                    if v_el is not None and v_el.text is not None:
                        s_idx = int(v_el.text)
                        val = shared_strings[s_idx] if s_idx < len(shared_strings) else ""
                elif ctype == "inlineStr":
                    val = "".join(t.text or "" for t in c_el.iter(f"{ns}t"))
                else:
                    v_el = c_el.find(f"{ns}v")
                    val = (v_el.text or "") if v_el is not None else ""
                row_vals[col_idx] = val.strip()
            if max_col >= 0:
                table_rows.append([row_vals.get(i, "") for i in range(max_col + 1)])

    if len(table_rows) < 2:
        return []

    headers = [h.strip().lower() for h in table_rows[0]]
    dict_rows = []
    for row in table_rows[1:]:
        if not any(cell.strip() for cell in row):
            continue
        item = {}
        for i, h in enumerate(headers):
            item[h] = row[i] if i < len(row) else ""
        dict_rows.append(item)

    return _normalize_dict_rows(dict_rows, subjects_by_name, default_grade=default_grade)


def parse_bulk_text_questions(
    text: str,
    subject_id: int,
    grade: str,
    category: str = "namunaviy",
    chapter: str = "Umumiy bob",
    topic: str = "Umumiy",
    difficulty: str = "o'rta",
    source: str = "Ommaviy matn importi"
) -> List[Dict[str, Any]]:
    """
    Ommaviy matn formatini o'qiydi (har bir savol '|' bilan yoki alohida qatorlarda):
    1) Savol | A | B | C | D | To'g'ri(A/B/C/D) | Izoh
    """
    rows = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 6:
            rows.append({
                "subject_id": subject_id,
                "grade": grade,
                "category": category,
                "chapter": chapter,
                "topic": topic,
                "difficulty": difficulty,
                "source": source,
                "question_text": parts[0],
                "option_a": parts[1],
                "option_b": parts[2],
                "option_c": parts[3],
                "option_d": parts[4],
                "correct_option": parts[5].upper(),
                "explanation": parts[6] if len(parts) > 6 else "",
            })
    return rows


def _normalize_dict_rows(
    dict_rows: List[Dict[str, Any]],
    subjects_by_name: Dict[str, int],
    default_grade: str = "Umumiy"
) -> List[Dict[str, Any]]:
    normalized = []
    lower_sub_map = {k.strip().lower(): v for k, v in subjects_by_name.items()}
    for row in dict_rows:
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        sub_raw = r.get("subject") or r.get("fan") or ""
        if sub_raw.isdigit():
            sub_id = int(sub_raw)
        else:
            sub_id = lower_sub_map.get(sub_raw.lower(), 0)
        if not sub_id:
            continue

        grade = r.get("grade") or r.get("sinf") or default_grade
        if grade.isdigit():
            grade = f"{grade}-sinf"

        normalized.append({
            "subject_id": sub_id,
            "grade": grade,
            "category": (r.get("category") or r.get("tur") or "namunaviy").lower(),
            "chapter": r.get("chapter") or r.get("bob") or "Umumiy bob",
            "topic": r.get("topic") or r.get("mavzu") or "Umumiy",
            "difficulty": (r.get("difficulty") or r.get("qiyinlik") or "o'rta").lower(),
            "source": r.get("source") or r.get("manba") or "CSV/Excel import",
            "question_text": r.get("question_text") or r.get("savol") or "",
            "option_a": r.get("option_a") or r.get("a") or "",
            "option_b": r.get("option_b") or r.get("b") or "",
            "option_c": r.get("option_c") or r.get("c") or "",
            "option_d": r.get("option_d") or r.get("d") or "",
            "correct_option": (r.get("correct_option") or r.get("togri") or r.get("javob") or "").upper(),
            "explanation": r.get("explanation") or r.get("izoh") or "",
        })
    return normalized


def generate_gap_report_csv_bytes(report: Dict[str, Any]) -> bytes:
    """Har bir sinf va fan bo'yicha yetishmovchilik hisobotini CSV formatida tayyorlaydi."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Sinf",
        "Fan",
        "Jami savollar",
        "Tekshirilgan savollar",
        "Yangi savollar",
        "Takrorlangan savollar",
        "Maqsad",
        "Yetishmayotgan savollar",
    ])
    for row in report.get("matrix", []):
        writer.writerow([
            row["grade"],
            row["subject_name"],
            row["total"],
            row["verified"],
            row["new_count"],
            row["duplicates"],
            report.get("target_per_cell", 500),
            row["missing"],
        ])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")
