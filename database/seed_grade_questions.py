"""
Sinflar (5-sinf — 11-sinf) bo'yicha o'quv dasturiga mos haqiqiy,
bob, mavzu, qiyinlik darajasi, manba va batafsil izohli savollar bazasi.
"""

import logging
import aiosqlite
from utils.constants import compute_question_hash

logger = logging.getLogger(__name__)


def _build_grade_curriculum_questions(sub_map: dict):
    """
    Tuple formati:
    (subject_id, grade, category, chapter, topic, difficulty, source, points,
     question_text, option_a, option_b, option_c, option_d, correct_option, explanation)
    """
    m = sub_map.get("math", 1)
    p = sub_map.get("physics", 2)
    c = sub_map.get("chemistry", 3)
    b = sub_map.get("biology", 4)
    h = sub_map.get("history", 5)
    u = sub_map.get("uzbek_lang", 6)
    e = sub_map.get("english", 8)

    return [
        # ==================== 5-SINF ====================
        # Matematika (5-sinf)
        (m, "5-sinf", "mavzulashtirilgan", "1-bob. Natural sonlar", "Natural sonlarni qo'shish va ayirish", "oson", "5-sinf Matematika darsligi", 2,
         "485 + 315 - 250 ifodaning qiymatini toping.",
         "500", "550", "600", "450", "B",
         "Avval 485 + 315 = 800, so'ngra 800 - 250 = 550."),
        (m, "5-sinf", "boblar", "2-bob. Oddiy kasrlar", "Kasrlarni qo'shish", "o'rta", "5-sinf Matematika darsligi", 2,
         "3/8 + 2/8 yig'indini hisoblang.",
         "5/16", "5/8", "1/8", "6/8", "B",
         "Bir xil maxrajli kasrlarni qo'shishda suratlar qo'shiladi, maxraj o'zgarishsiz qoladi: (3+2)/8 = 5/8."),
        (m, "5-sinf", "namunaviy", "3-bob. O'nli kasrlar", "O'nli kasrlar ustida amallar", "oson", "5-sinf Matematika darsligi", 2,
         "2.45 + 1.55 yig'indisi nechaga teng?",
         "3.9", "4.0", "4.1", "3.0", "B",
         "2.45 + 1.55 = 4.00 = 4.0."),
        (m, "5-sinf", "murakkab", "4-bob. Geometriya elementlari", "To'g'ri to'rtburchak yuzi va perimetri", "qiyin", "5-sinf Olimpia masala", 3,
         "To'g'ri to'rtburchakning perimetri 36 sm, eni esa 7 sm. Uning yuzini toping.",
         "77 sm²", "84 sm²", "70 sm²", "63 sm²", "A",
         "Yarim perimetr a + b = 36/2 = 18 sm. Bo'yi a = 18 - 7 = 11 sm. Yuzi S = 11 · 7 = 77 sm²."),
        (m, "5-sinf", "takrorlash", "1-bob. Natural sonlar", "Bo'linish belgilari", "o'rta", "5-sinf Matematika darsligi", 2,
         "Qaysi son ham 2 ga, ham 5 ga qoldiqsiz bo'linadi?",
         "125", "134", "240", "315", "C",
         "2 ga va 5 ga bo'linadigan sonlar 0 raqami bilan tugaydi (10 ga bo'linadi): 240."),
        (m, "5-sinf", "imtihon", "2-bob. Oddiy kasrlar", "Butunning qismini topish", "o'rta", "5-sinf Nazorat ishi", 3,
         "60 ning 2/5 qismini toping.",
         "12", "24", "30", "15", "B",
         "60 : 5 · 2 = 12 · 2 = 24."),

        # Biologiya / Tabiatshunoslik (5-sinf)
        (b, "5-sinf", "mavzulashtirilgan", "1-bob. Tirik tabiat", "O'simlik va hayvonot olami", "oson", "5-sinf Tabiatshunoslik", 2,
         "Yashil o'simliklar quyosh nuri yordamida qaysi jarayon orqali oziq modda hosil qiladi?",
         "Nafas olish", "Fotosintez", "Bug'lanish", "Hazm qilish", "B",
         "O'simliklar yorug'likda karbonat angidrid va suvdan fotosintez orqali organik modda sintezlaydi."),
        (b, "5-sinf", "namunaviy", "2-bob. Yer va koinot", "Quyosh sistemasi", "oson", "5-sinf Tabiatshunoslik", 2,
         "Quyoshga eng yaqin joylashgan sayyora qaysi?",
         "Venera", "Merkuriy", "Mars", "Yer", "B",
         "Quyosh sistemasidagi birinchi va eng yaqin sayyora — Merkuriy."),

        # Tarix (5-sinf)
        (h, "5-sinf", "mavzulashtirilgan", "1-bob. Tarix fani", "Manbalar va yil hisobi", "oson", "5-sinf Tarixdan hikoyalar", 2,
         "Bir asr necha yildan iborat?",
         "10 yil", "50 yil", "100 yil", "1000 yil", "C",
         "Tarixda 100 yil bir asrni, 1000 yil esa bir ming yillikni tashkil etadi."),
        (h, "5-sinf", "namunaviy", "2-bob. Buyuk ajdodlar", "Abu Rayhon Beruniy", "o'rta", "5-sinf Tarixdan hikoyalar", 2,
         "O'rta asrlarda ilk bor Yer shari globusini yasagan buyuk o'zbek olimi kim?",
         "Al-Xorazmiy", "Abu Rayhon Beruniy", "Ibn Sino", "Al-Forobiy", "B",
         "Abu Rayhon Beruniy Xorazmda 5 metrli ilk globusni yaratgan."),

        # Ona tili (5-sinf)
        (u, "5-sinf", "mavzulashtirilgan", "1-bob. Fonetika", "Unli va undosh tovushlar", "oson", "5-sinf Ona tili", 2,
         "O'zbek adabiy tilida nechta unli tovush mavjud?",
         "5 ta", "6 ta", "7 ta", "8 ta", "B",
         "O'zbek tilida 6 ta unli tovush bor: a, o, i, u, o', e."),
        (u, "5-sinf", "boblar", "2-bob. Leksikologiya", "Sinonim va antonimlar", "oson", "5-sinf Ona tili", 2,
         "«Do'st» so'zining antonimi qaysi?",
         "O'rtoq", "Dushman", "Birodar", "Hamroh", "B",
         "Zid ma'noli so'zlar antonim deyiladi: do'st — dushman."),

        # Ingliz tili (5-sinf)
        (e, "5-sinf", "mavzulashtirilgan", "Unit 1. Greetings & Family", "To be (am/is/are)", "oson", "5-sinf Guess What", 2,
         "Choose the correct form: 'My sister _____ a student.'",
         "am", "is", "are", "be", "B",
         "'My sister' birlikda (she) bo'lgani uchun 'is' ishlatiladi."),
        (e, "5-sinf", "namunaviy", "Unit 2. Numbers & Days", "Plural nouns", "oson", "5-sinf Guess What", 2,
         "Choose the plural of 'book':",
         "bookes", "books", "book", "book's", "B",
         "Oddiy otlarning ko'pligi -s qo'shimchasi bilan yasaladi: books."),

        # ==================== 6-SINF ====================
        # Matematika (6-sinf)
        (m, "6-sinf", "mavzulashtirilgan", "1-bob. Bo'linish va nisbat", "Proporsiya", "o'rta", "6-sinf Matematika", 2,
         "x : 4 = 15 : 20 proporsiyadan x ni toping.",
         "2", "3", "4", "5", "B",
         "Chetki hadlar ko'paytmasi o'rta hadlar ko'paytmasiga teng: 20x = 4·15 = 60 => x = 3."),
        (m, "6-sinf", "boblar", "2-bob. Ratsional sonlar", "Manfiy sonlarni qo'shish", "o'rta", "6-sinf Matematika", 2,
         "-12 + (-8) + 5 ifodaning qiymatini toping.",
         "-25", "-15", "15", "-5", "B",
         "-12 + (-8) = -20. Keyin -20 + 5 = -15."),
        (m, "6-sinf", "murakkab", "3-bob. Foizlar", "Foiz masalalari", "qiyin", "6-sinf Matematika", 3,
         "Sinfdagi 30 nafar o'quvchining 60% i a'lochi. Nechta o'quvchi a'lochi?",
         "12 ta", "15 ta", "18 ta", "20 ta", "C",
         "30 · 60 / 100 = 18 ta o'quvchi."),
        (m, "6-sinf", "imtihon", "2-bob. Ratsional sonlar", "Sonning moduli", "o'rta", "6-sinf Nazorat ishi", 3,
         "|-14| + |6| - |-5| qiymatini hisoblang.",
         "15", "25", "13", "-15", "A",
         "|-14| = 14, |6| = 6, |-5| = 5. Natija: 14 + 6 - 5 = 15."),

        # Fizika (6-sinf)
        (p, "6-sinf", "mavzulashtirilgan", "1-bob. Fizik kattaliklar", "O'lchov birliklari", "oson", "6-sinf Fizika darsligi", 2,
         "Uzunlikning xalqaro birliklar sistemasidagi (SI) asosiy birligi qaysi?",
         "Santimetr", "Metr", "Kilometr", "Millimetr", "B",
         "SI tizimida uzunlikning asosiy o'lchov birligi — metr (m)."),
        (p, "6-sinf", "boblar", "2-bob. Modda tuzilishi", "Zichlik", "o'rta", "6-sinf Fizika darsligi", 2,
         "Hajmi 2 m³, massasi 1600 kg bo'lgan jismning zichligini toping.",
         "800 kg/m³", "3200 kg/m³", "400 kg/m³", "1600 kg/m³", "A",
         "Zichlik ρ = m / V = 1600 / 2 = 800 kg/m³."),
        (p, "6-sinf", "namunaviy", "3-bob. Mexanik harakat", "Tekis harakat tezligi", "oson", "6-sinf Fizika darsligi", 2,
         "Avtomobil 2 soatda 140 km yo'l bosdi. Uning tezligi necha km/soat?",
         "60 km/soat", "70 km/soat", "80 km/soat", "280 km/soat", "B",
         "v = S / t = 140 / 2 = 70 km/soat."),

        # Biologiya (6-sinf - Botanika)
        (b, "6-sinf", "mavzulashtirilgan", "1-bob. O'simliklar organlari", "Ildiz turlari", "oson", "6-sinf Botanika", 2,
         "O'simlikni tuproqqa biriktirib, suv va mineral tuzlarni so'radigan organ qaysi?",
         "Barg", "Poya", "Ildiz", "Gul", "C",
         "Ildiz o'simlikning vegetativ organi bo'lib, suv va mineral tuzlarni shimib oladi."),
        (b, "6-sinf", "boblar", "2-bob. Gulli o'simliklar", "Changlanish", "o'rta", "6-sinf Botanika", 2,
         "Gulning changdonidan chang zarralarining urug'chi tumshuqchasiga tushish jarayoni nima deyiladi?",
         "Urug'lanish", "Changlanish", "Nafas olish", "Unib chiqish", "B",
         "Chang zarralarining urug'chi tumshuqchasiga tushishi changlanish deb ataladi."),

        # Tarix (6-sinf)
        (h, "6-sinf", "mavzulashtirilgan", "1-bob. Qadimgi Sharq", "Qadimgi Misr", "oson", "6-sinf Qadimgi dunyo tarixi", 2,
         "Qadimgi Misr sivilizatsiyasi qaysi daryo bo'yida vujudga kelgan?",
         "Dajla", "Nil", "Frot", "Hind", "B",
         "Qadimgi Misr Nil daryosi vodiysida shakllangan."),

        # Ona tili (6-sinf)
        (u, "6-sinf", "mavzulashtirilgan", "1-bob. So'z yasalishi", "So'z yasovchi qo'shimchalar", "o'rta", "6-sinf Ona tili", 2,
         "«Ishchi» so'zidagi «-chi» qo'shimchasi qanday qo'shimcha hisoblanadi?",
         "Kelishik qo'shimchasi", "Shaxs-son qo'shimchasi", "So'z yasovchi qo'shimcha", "Egalik qo'shimchasi", "C",
         "«Ish» otidan «ishchi» (kasb egasi) yangi ma'noli so'zini yasagani uchun so'z yasovchi qo'shimcha."),

        # Ingliz tili (6-sinf)
        (e, "6-sinf", "mavzulashtirilgan", "Unit 3. Past Simple", "Regular & Irregular verbs", "o'rta", "6-sinf English", 2,
         "Choose the correct past form: 'Yesterday we _____ to the museum.'",
         "go", "went", "gone", "going", "B",
         "'Yesterday' o'tgan zamonni bildiradi; 'go' ning o'tgan zamon shakli — 'went'."),

        # ==================== 7-SINF ====================
        # Matematika / Algebra (7-sinf)
        (m, "7-sinf", "mavzulashtirilgan", "1-bob. Chiziqli tenglamalar", "Bir noma'lumli tenglamalar", "oson", "7-sinf Algebra", 2,
         "5x - 10 = 3x + 6 tenglamani yeching.",
         "x = 4", "x = 6", "x = 8", "x = 2", "C",
         "5x - 3x = 6 + 10 => 2x = 16 => x = 8."),
        (m, "7-sinf", "boblar", "2-bob. Qisqa ko'paytirish formulalari", "Kvadratlar ayirmasi", "o'rta", "7-sinf Algebra", 2,
         "65² - 35² ifodaning qiymatini hisoblang.",
         "2000", "3000", "2500", "3500", "B",
         "a² - b² = (a-b)(a+b) = (65-35)(65+35) = 30 · 100 = 3000."),
        (m, "7-sinf", "murakkab", "3-bob. Chiziqli funksiya", "Grafiklar kesishishi", "qiyin", "7-sinf Algebra", 3,
         "y = 2x - 3 va y = -x + 6 to'g'ri chiziqlar qaysi nuqtada kesishadi?",
         "(3; 3)", "(2; 4)", "(3; 6)", "(4; 5)", "A",
         "2x - 3 = -x + 6 => 3x = 9 => x = 3. y = 2(3) - 3 = 3. Nuqta: (3; 3)."),
        (m, "7-sinf", "imtihon", "4-bob. Geometriya boshlang'ich tushunchalari", "Qo'shni burchaklar", "o'rta", "7-sinf Geometriya", 3,
         "Qo'shni burchaklardan biri ikkinchisidan 40° ga katta. Kichik burchakni toping.",
         "60°", "70°", "80°", "110°", "B",
         "x + (x + 40°) = 180° => 2x = 140° => x = 70°."),

        # Fizika (7-sinf)
        (p, "7-sinf", "mavzulashtirilgan", "1-bob. Kuch va massa", "Nyuton qonunlari boshlang'ich", "o'rta", "7-sinf Fizika", 2,
         "Massasi 10 kg bo'lgan jismga 50 N kuch ta'sir etsa, u qanday tezlanish oladi?",
         "0.2 m/s²", "5 m/s²", "40 m/s²", "500 m/s²", "B",
         "a = F / m = 50 / 10 = 5 m/s²."),
        (p, "7-sinf", "boblar", "2-bob. Bosim", "Suyuqlik bosimi", "o'rta", "7-sinf Fizika", 2,
         "Suv ostida 3 m chuqurlikdagi gidrostatik bosimni toping (ρ=1000 kg/m³, g=10 m/s²).",
         "3000 Pa", "30000 Pa", "300 Pa", "30 Pa", "B",
         "p = ρ·g·h = 1000 · 10 · 3 = 30 000 Pa (30 kPa)."),

        # Kimyo (7-sinf — ilk sinf!)
        (c, "7-sinf", "mavzulashtirilgan", "1-bob. Kimyoga kirish", "Sof modda va aralashmalar", "oson", "7-sinf Kimyo darsligi", 2,
         "Quyidagilardan qaysi biri toza (sof) modda hisoblanadi?",
         "Dengiz suvi", "Havo", "Distillangan suv", "Tuproq", "C",
         "Distillangan suv faqat H₂O molekulalaridan tashkil topgan sof moddadir."),
        (c, "7-sinf", "boblar", "2-bob. Kimyoviy belgilar va formulalar", "Valentlik", "o'rta", "7-sinf Kimyo darsligi", 2,
         "Alyuminiy oksidi (Al₂O₃) tarkibida alyuminiyning valentligi necha?",
         "I", "II", "III", "IV", "C",
         "Kislorod II valentli: 3·2 = 6; 6 / 2 = III. Demak Al valentligi III."),
        (c, "7-sinf", "namunaviy", "1-bob. Kimyoga kirish", "Kimyoviy elementlar", "oson", "7-sinf Kimyo darsligi", 2,
         "Temir elementining kimyoviy belgisi qaysi?",
         "Cu", "Fe", "Ag", "Au", "B",
         "Temir (Ferrum) kimyoviy belgisi — Fe."),

        # Biologiya (7-sinf - Zoologiya)
        (b, "7-sinf", "mavzulashtirilgan", "1-bob. Bir hujayralilar", "Amyoba va infuzoriya", "oson", "7-sinf Zoologiya", 2,
         "Soxta oyoqlari yordamida harakatlanadigan sodda hayvon qaysi?",
         "Yashil evglena", "Oddiy amyoba", "Tufelka infuzoriya", "Gidra", "B",
         "Oddiy amyoba sitoplazma o'simtalari — soxta oyoqlari yordamida harakatlanadi."),
        (b, "7-sinf", "boblar", "2-bob. Hasharotlar", "Hasharotlar tuzilishi", "o'rta", "7-sinf Zoologiya", 2,
         "Hasharotlarning ko'krak qismida nechta yurish oyog'i bo'ladi?",
         "4 ta", "6 ta (3 juft)", "8 ta (4 juft)", "10 ta", "B",
         "Barcha hasharotlarda 3 juft (6 ta) yurish oyog'i bo'ladi (o'rgimchaksimonlarda esa 8 ta)."),

        # Tarix (7-sinf)
        (h, "7-sinf", "mavzulashtirilgan", "1-bob. Somoniylar va Qoraxoniylar", "Markazlashgan davlatlar", "o'rta", "7-sinf O'zbekiston tarixi", 2,
         "Somoniylar davlatining asoschisi kim?",
         "Ismoil Somoniy", "Nasr II", "Mahmud G'aznaviy", "Jaloliddin Manguberdi", "A",
         "IX asr oxirida Ismoil Somoniy Movarounnahrda qudratli Somoniylar davlatini barpo etgan."),

        # Ona tili (7-sinf)
        (u, "7-sinf", "mavzulashtirilgan", "1-bob. Fe'l", "Fe'l zamonlari", "o'rta", "7-sinf Ona tili", 2,
         "«O'qiyapman» fe'li qaysi zamonda?",
         "O'tgan zamon", "Hozirgi zamon", "Kelasi zamon", "Buyruq mayli", "B",
         "«-yap» qo'shimchasi hozirgi zamon davom fe'lini hosil qiladi."),

        # Ingliz tili (7-sinf)
        (e, "7-sinf", "mavzulashtirilgan", "Unit 1. Modal Verbs", "Can / Should / Must", "o'rta", "7-sinf Teen World", 2,
         "Choose the best advice: 'You look tired. You _____ get some rest.'",
         "should", "mustn't", "can't", "did", "A",
         "Maslahat berish uchun 'should' (kerak) modal fe'li ishlatiladi."),

        # ==================== 8-SINF ====================
        # Matematika (8-sinf)
        (m, "8-sinf", "mavzulashtirilgan", "1-bob. Kvadrat ildizlar", "Arifmetik kvadrat ildiz", "o'rta", "8-sinf Algebra", 2,
         "√144 + √81 - √25 ifodani hisoblang.",
         "14", "16", "18", "20", "B",
         "12 + 9 - 5 = 16."),
        (m, "8-sinf", "boblar", "2-bob. Kvadrat tenglamalar", "Diskriminant usuli", "o'rta", "8-sinf Algebra", 2,
         "x² - 5x + 6 = 0 tenglamaning katta ildizini toping.",
         "1", "2", "3", "6", "C",
         "D = 25 - 24 = 1. x₁ = 2, x₂ = 3. Katta ildizi — 3."),
        (m, "8-sinf", "murakkab", "3-bob. To'rtburchaklar", "Trapetsiya yuzi", "qiyin", "8-sinf Geometriya", 3,
         "Asoslari 8 sm va 14 sm, balandligi 5 sm bo'lgan trapetsiya yuzini toping.",
         "45 sm²", "55 sm²", "65 sm²", "110 sm²", "B",
         "S = ((a + b) / 2) · h = ((8 + 14) / 2) · 5 = 11 · 5 = 55 sm²."),

        # Fizika (8-sinf)
        (p, "8-sinf", "mavzulashtirilgan", "1-bob. Issiqlik hodisalari", "Issiqlik miqdori", "o'rta", "8-sinf Fizika", 2,
         "2 kg suvni 20°C dan 70°C gacha isitish uchun qancha issiqlik kerak? (c = 4200 J/(kg·°C))",
         "210 kJ", "420 kJ", "840 kJ", "105 kJ", "B",
         "Q = c·m·Δt = 4200 · 2 · (70 - 20) = 8400 · 50 = 420 000 J = 420 kJ."),
        (p, "8-sinf", "boblar", "2-bob. Elektr toki", "Elektr quvvati", "o'rta", "8-sinf Fizika", 2,
         "220 V kuchlanishli tarmoqda 0.5 A tok iste'mol qiluvchi lampaning quvvati qancha?",
         "110 Vt", "440 Vt", "220 Vt", "55 Vt", "A",
         "P = U · I = 220 · 0.5 = 110 Vt."),

        # Kimyo (8-sinf)
        (c, "8-sinf", "mavzulashtirilgan", "1-bob. Oksidlar, asoslar, kislotalar, tuzlar", "Oksidlar tasnifi", "o'rta", "8-sinf Kimyo", 2,
         "Qaysi modda kislotali oksid hisoblanadi?",
         "CaO", "SO₃", "Na₂O", "MgO", "B",
         "SO₃ (oltingugurt VI-oksidi) suv bilan H₂SO₄ kislota hosil qiluvchi kislotali oksiddir."),
        (c, "8-sinf", "boblar", "2-bob. Davriy jadval", "Izotoplar", "o'rta", "8-sinf Kimyo", 2,
         "Bir xil proton soniga, lekin har xil neytron soniga ega bo'lgan bir element atomlari nima deyiladi?",
         "Allotroplar", "Izotoplar", "Izomerlar", "Ionlar", "B",
         "Protonlar soni teng, massa soni (neytronlar) har xil atomlar izotoplar deb ataladi."),

        # Biologiya (8-sinf - Odam anatomiyasi)
        (b, "8-sinf", "mavzulashtirilgan", "1-bob. Tayanch-harakat sistemasi", "Umurtqa pog'onasi", "o'rta", "8-sinf Odam va uning salomatligi", 2,
         "Odamning bo'yin umurtqalari nechta?",
         "5 ta", "7 ta", "12 ta", "4 ta", "B",
         "Barcha sutemizuvchilar va odamda bo'yin umurtqalari 7 ta bo'ladi."),

        # Tarix (8-sinf)
        (h, "8-sinf", "mavzulashtirilgan", "1-bob. Xonliklar davri", "Buxoro va Xiva xonliklari", "o'rta", "8-sinf O'zbekiston tarixi", 2,
         "Xiva xonligiga 1511-yilda kim asos solgan?",
         "Muhammad Shayboniyxon", "Elbarsxon", "Shohruxbiy", "Ubaydullaxon", "B",
         "1511-yilda Xorazmda shayboniylardan Elbarsxon Xiva xonligiga asos solgan."),

        # Ona tili (8-sinf)
        (u, "8-sinf", "mavzulashtirilgan", "1-bob. Sintaksis", "So'z birikmasi va ega", "o'rta", "8-sinf Ona tili", 2,
         "«Kitob — bilim manbai» gapida «kitob» qaysi gap bo'lagi?",
         "Kesim", "Ega", "To'ldiruvchi", "Aniqlovchi", "B",
         "Bosh kelishikda kelib, kim? nima? so'rog'iga javob bo'lgan asosiy bo'lak — ega."),

        # Ingliz tili (8-sinf)
        (e, "8-sinf", "mavzulashtirilgan", "Unit 2. Present Perfect", "Since / For", "o'rta", "8-sinf English", 2,
         "Complete: 'I have lived in Tashkent _____ ten years.'",
         "since", "for", "ago", "during", "B",
         "Vaqt davomiyligi ('ten years') bilan 'for' predlogi qo'llaniladi."),

        # ==================== 9-SINF ====================
        # Matematika (9-sinf)
        (m, "9-sinf", "mavzulashtirilgan", "1-bob. Tengsizliklar", "Kvadrat tengsizliklar", "o'rta", "9-sinf Algebra", 2,
         "x² - 9 < 0 tengsizlikning butun yechimlari nechta?",
         "3 ta", "5 ta", "6 ta", "7 ta", "B",
         "-3 < x < 3 oraliqdagi butun sonlar: -2, -1, 0, 1, 2 — jami 5 ta."),
        (m, "9-sinf", "boblar", "2-bob. Progressiyalar", "Arifmetik progressiya", "o'rta", "9-sinf Algebra", 2,
         "Arifmetik progressiyada a₁ = 3, a₅ = 19 bo'lsa, ayirmasi d ni toping.",
         "3", "4", "5", "6", "B",
         "a₅ = a₁ + 4d => 19 = 3 + 4d => 4d = 16 => d = 4."),
        (m, "9-sinf", "imtihon", "3-bob. Trigonometriya asoslari", "To'g'ri burchakli uchburchak", "o'rta", "9-sinf Geometriya", 3,
         "sin(30°) + cos(60°) yig'indisi nechaga teng?",
         "0", "0.5", "1", "√3", "C",
         "sin(30°) = 0.5 va cos(60°) = 0.5. Yig'indisi 0.5 + 0.5 = 1."),

        # Fizika (9-sinf)
        (p, "9-sinf", "mavzulashtirilgan", "1-bob. Kinematika", "Tekis tezlanuvchan harakat", "o'rta", "9-sinf Fizika", 2,
         "Tinch holatdan 3 m/s² tezlanish bilan harakatlangan avtomobil 4 s dan keyin qanday tezlikka erishadi?",
         "7 m/s", "12 m/s", "16 m/s", "24 m/s", "B",
         "v = v₀ + a·t = 0 + 3 · 4 = 12 m/s."),
        (p, "9-sinf", "boblar", "2-bob. Saqlanish qonunlari", "Impulsning saqlanishi", "qiyin", "9-sinf Fizika", 3,
         "Massasi 4 kg jism 5 m/s tezlikda harakatlanib, tinch turgan 1 kg jism bilan noelastik to'qnashdi. Umumiy tezlikni toping.",
         "2 m/s", "4 m/s", "5 m/s", "3 m/s", "B",
         "m₁v₁ = (m₁+m₂)u => 4·5 = (4+1)u => 20 = 5u => u = 4 m/s."),

        # Kimyo (9-sinf)
        (c, "9-sinf", "mavzulashtirilgan", "1-bob. Elektrolitik dissotsilanish", "Kuchli elektrolitlar", "o'rta", "9-sinf Kimyo", 2,
         "Qaysi modda suvli eritmasida to'liq ionlarga ajraladi (kuchli elektrolit)?",
         "Sirka kislota", "Xlorid kislota (HCl)", "Uglerod (IV) oksid", "Distillangan suv", "B",
         "HCl kuchli mineral kislota bo'lib, suvda to'liq H⁺ va Cl⁻ ionlariga dissotsilanadi."),

        # Biologiya (9-sinf)
        (b, "9-sinf", "mavzulashtirilgan", "1-bob. Sitologiya", "Hujayra yadrosi", "o'rta", "9-sinf Biologiya", 2,
         "Hujayradagi irsiy axborot (xromosomalar) asosan qayerda saqlanadi?",
         "Ribosomada", "Yadroda", "Vakuolada", "Lizosomada", "B",
         "Eukariot hujayralarda DNK va xromosomalar yadro ichida saqlanadi."),

        # Tarix (9-sinf)
        (h, "9-sinf", "mavzulashtirilgan", "1-bob. Jahon tarixi", "Sanoat inqilobi", "o'rta", "9-sinf Jahon tarixi", 2,
         "Sanoat inqilobi dastlab XVIII asrning ikkinchi yarmida qaysi mamlakatda boshlangan?",
         "Fransiya", "Angliya (Buyuk Britaniya)", "Germaniya", "Rossiya", "B",
         "Bug' mashinasi ixtirosi va to'qimachilik fabrikalari bilan sanoat inqilobi ilk bor Angliyada boshlangan."),

        # Ona tili (9-sinf)
        (u, "9-sinf", "mavzulashtirilgan", "1-bob. Qo'shma gaplar", "Bog'langan qo'shma gap", "o'rta", "9-sinf Ona tili", 2,
         "«Quyosh botdi va atrofga qorong'ilik tushdi» gapi qo'shma gapning qaysi turiga kiradi?",
         "Ergashgan qo'shma gap", "Bog'langan qo'shma gap", "Bog'lovchisiz qo'shma gap", "Sodda gap", "B",
         "Teng bog'lovchi («va») yordamida bog'langan ikki sodda gapdan iborat bog'langan qo'shma gap."),

        # Ingliz tili (9-sinf)
        (e, "9-sinf", "mavzulashtirilgan", "Unit 4. First Conditional", "If + Present Simple", "o'rta", "9-sinf Prepare!", 2,
         "Choose the right verb: 'If it rains tomorrow, we _____ at home.'",
         "stay", "will stay", "stayed", "would stay", "B",
         "1-tip shart gapda (real kelajak) bosh gapda 'will + V1' ishlatiladi."),

        # ==================== 10-SINF ====================
        # Matematika (10-sinf)
        (m, "10-sinf", "mavzulashtirilgan", "1-bob. Trigonometrik funksiyalar", "Asosiy qiymatlar", "o'rta", "10-sinf Algebra va analiz asoslari", 2,
         "sin(π/6) + tg(π/4) + cos(0) qiymatini toping.",
         "1.5", "2.5", "2", "3", "B",
         "sin(π/6) = 0.5, tg(π/4) = 1, cos(0) = 1. Yig'indisi: 0.5 + 1 + 1 = 2.5."),
        (m, "10-sinf", "boblar", "2-bob. Hosila", "Funksiyalar hosilasi", "qiyin", "10-sinf Algebra va analiz asoslari", 3,
         "f(x) = x⁴ - 2x² + 5 funksiyaning hosilasini toping.",
         "4x³ - 4x", "x³ - 2x", "4x³ - 2x + 5", "4x³ - 4", "A",
         "(xⁿ)' = n·xⁿ⁻¹ qoidasiga ko'ra: 4x³ - 4x + 0 = 4x³ - 4x."),

        # Fizika (10-sinf)
        (p, "10-sinf", "mavzulashtirilgan", "1-bob. Molekulyar fizika", "Mendeleyev-Klapeyron tenglamasi", "qiyin", "10-sinf Fizika", 3,
         "Ideal gazning mutlaq harorati 2 marta oshirilib, hajmi o'zgarmas qoldirilsa, bosimi qanday o'zgaradi?",
         "2 marta ortadi", "2 marta kamayadi", "4 marta ortadi", "O'zgarmaydi", "A",
         "Izoxorik jarayonda (V=const) p ~ T, demak T 2 marta oshsa bosim ham 2 marta ortadi."),

        # Kimyo (10-sinf - Organik kimyo)
        (c, "10-sinf", "mavzulashtirilgan", "1-bob. Alkenlar va alkinlar", "Atsetilen", "o'rta", "10-sinf Organik kimyo", 2,
         "Atsetilen (etin) molekulasining kimyoviy formulasi qaysi?",
         "C₂H₆", "C₂H₄", "C₂H₂", "CH₄", "C",
         "Alkinlar sinfining birinchi vakili atsetilen (etin) formulasi — C₂H₂."),

        # Biologiya (10-sinf)
        (b, "10-sinf", "mavzulashtirilgan", "1-bob. Molekulyar biologiya", "Transkripsiya", "qiyin", "10-sinf Biologiya", 3,
         "DNK matritsasidan i-RNK (informatsion RNK) sintezlanish jarayoni nima deb ataladi?",
         "Replikatsiya", "Transkripsiya", "Translyatsiya", "Denaturatsiya", "B",
         "DNK dan i-RNK ga genetik axborot ko'chirilishi — transkripsiya deyiladi."),

        # Tarix (10-sinf)
        (h, "10-sinf", "mavzulashtirilgan", "1-bob. Jadidchilik harakati", "Turkiston muxtoriyati", "o'rta", "10-sinf O'zbekiston tarixi", 2,
         "1917-yil noyabr oyida Turkiston Muxtoriyati qaysi shaharda e'lon qilingan?",
         "Toshkent", "Qo'qon", "Samarqand", "Buxoro", "B",
         "1917-yil 27-noyabrda Qo'qon shahrida Turkiston Muxtoriyati e'lon qilingan."),

        # Ona tili (10-sinf)
        (u, "10-sinf", "mavzulashtirilgan", "1-bob. Uslubiyat", "Nutq uslublari", "o'rta", "10-sinf Ona tili", 2,
         "Gazeta maqolalari, teleko'rsatuvlar va ijtimoiy-siyosiy chiqishlar qaysi uslubga xos?",
         "Ilmiy uslub", "Publitsistik uslub", "Badiiy uslub", "Rasmiy uslub", "B",
         "Ommaviy axborot vositalari tili — publitsistik uslubdir."),

        # Ingliz tili (10-sinf)
        (e, "10-sinf", "mavzulashtirilgan", "Unit 5. Second Conditional", "Unreal present", "o'rta", "10-sinf English", 2,
         "Complete: 'If I _____ you, I would apply for that scholarship.'",
         "am", "was", "were", "will be", "C",
         "2-tip shart gapda barcha shaxslar uchun 'were' shakli ishlatiladi ('If I were you...')."),

        # ==================== 11-SINF ====================
        # Matematika (11-sinf)
        (m, "11-sinf", "mavzulashtirilgan", "1-bob. Integral", "Aniqmas integral", "qiyin", "11-sinf Algebra va analiz asoslari", 3,
         "∫ (4x³ + 3x²) dx integralini toping.",
         "x⁴ + x³ + C", "12x² + 6x + C", "x⁴ + 3x³ + C", "4x⁴ + 3x³ + C", "A",
         "∫4x³ dx = x⁴, ∫3x² dx = x³. Demak x⁴ + x³ + C."),
        (m, "11-sinf", "boblar", "2-bob. Ehtimollar nazariyasi", "Klassik ehtimollik", "o'rta", "11-sinf Matematika", 2,
         "O'yin soqqasi (kubik) bir marta tashlanganda juft son tushish ehtimoli qancha?",
         "1/6", "1/3", "1/2", "2/3", "C",
         "Jami 6 ta natijadan 3 tasi juft (2, 4, 6). P = 3/6 = 1/2."),
        (m, "11-sinf", "imtihon", "3-bob. Stereometriya", "Silindr hajmi", "qiyin", "11-sinf Milliy sertifikat tayyorgarlik", 4,
         "Asosining radiusi 3 sm, balandligi 5 sm bo'lgan silindrning hajmini toping.",
         "15π sm³", "30π sm³", "45π sm³", "75π sm³", "C",
         "V = πR²h = π · 3² · 5 = 45π sm³."),

        # Fizika (11-sinf)
        (p, "11-sinf", "mavzulashtirilgan", "1-bob. Atom va yadro fizikasi", "Yadro reaksiyalari", "qiyin", "11-sinf Fizika", 3,
         "Radioaktiv yemirilishda α-zarra (alfa zarra) qaysi element yadrosidir?",
         "Vodorod yadrosi", "Geliy (⁴₂He) yadrosi", "Elektron", "Neytron", "B",
         "Alfa zarra 2 ta proton va 2 ta neytrondan iborat Geliy (⁴₂He) atomi yadrosidir."),

        # Kimyo (11-sinf)
        (c, "11-sinf", "mavzulashtirilgan", "1-bob. Polimerlar", "Polimerlanish reaksiyasi", "o'rta", "11-sinf Kimyo", 2,
         "Polietilen qaysi monomerni polimerlash orqali olinadi?",
         "Metan", "Etilen (C₂H₄)", "Propilen", "Stirol", "B",
         "Polietilen etilen (CH₂=CH₂) molekulalarining polimerlanishidan hosil bo'ladi."),

        # Biologiya (11-sinf)
        (b, "11-sinf", "mavzulashtirilgan", "1-bob. Ekologiya", "Biosfera", "o'rta", "11-sinf Biologiya", 2,
         "Biosfera haqidagi yaxlit ta'limotni yaratgan buyuk olim kim?",
         "V.I. Vernadskiy", "K. Linney", "I.P. Pavlov", "L. Paster", "A",
         "Akademik V.I. Vernadskiy Yerning tirik qobig'i — biosfera ta'limotiga asos solgan."),

        # Tarix (11-sinf)
        (h, "11-sinf", "mavzulashtirilgan", "1-bob. Yangi O'zbekiston", "Xalqaro tashkilotlar", "o'rta", "11-sinf O'zbekistonning eng yangi tarixi", 2,
         "O'zbekiston Shanxay Hamkorlik Tashkilotiga (SHHT) qachon a'zo bo'lgan?",
         "1996-yil", "2001-yil", "2005-yil", "2010-yil", "B",
         "2001-yil 15-iyunda Shanxayda O'zbekiston SHHTning ta'sischi a'zolaridan biri bo'lgan."),

        # Ona tili (11-sinf)
        (u, "11-sinf", "mavzulashtirilgan", "1-bob. Matn tilshunosligi", "Matn turlari", "o'rta", "11-sinf Ona tili", 2,
         "Hodisalar sababini dalillar bilan asoslab, xulosa chiqaruvchi matn turi qaysi?",
         "Tasviriy matn", "Hikoya matn", "Muhokama matn", "E'lon matni", "C",
         "Muhokama matnida tezis, dalil va xulosa orqali fikr isbotlanadi."),

        # Ingliz tili (11-sinf)
        (e, "11-sinf", "mavzulashtirilgan", "Unit 6. C1 Grammar", "Third Conditional", "qiyin", "11-sinf English B2", 3,
         "Complete: 'If she had left earlier, she _____ the train.'",
         "wouldn't miss", "wouldn't have missed", "didn't miss", "won't miss", "B",
         "O'tmishdagi amalga oshmagan shart (3rd Conditional): 'would(n't) have + V3'."),
    ]


async def seed_grade_curriculum_questions(db: aiosqlite.Connection):
    """5-11-sinflar uchun dastur savollarini dublikatsiz va xavfsiz tarzda kiritadi."""
    sub_map = {}
    async with await db.execute("SELECT id, code FROM subjects") as cur:
        async for row in cur:
            sub_map[row["code"]] = row["id"]

    rows = _build_grade_curriculum_questions(sub_map)
    inserted = 0

    for item in rows:
        (sub_id, grade, cat, chapter, topic, diff, source, pts,
         q_text, a, b_opt, c_opt, d_opt, corr, expl) = item
        q_hash = compute_question_hash(sub_id, grade, q_text)

        await db.execute(
            """INSERT OR IGNORE INTO curriculum_units (grade, subject_id, chapter, topic)
               VALUES (?, ?, ?, ?)""",
            (grade, sub_id, chapter, topic)
        )

        chk = await db.execute(
            "SELECT id FROM questions WHERE question_hash = ?",
            (q_hash,)
        )
        if await chk.fetchone():
            continue

        await db.execute(
            """INSERT OR IGNORE INTO questions
               (subject_id, grade, category, chapter, topic, difficulty, source, points,
                question_text, option_a, option_b, option_c, option_d, correct_option, explanation, question_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (sub_id, grade, cat, chapter, topic, diff, source, pts,
             q_text, a, b_opt, c_opt, d_opt, corr, expl, q_hash)
        )
        inserted += 1

    if inserted:
        logger.info(f"Sinflar bo'yicha {inserted} ta dastur savoli bazaga yuklandi.")
    await db.commit()
