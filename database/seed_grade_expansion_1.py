"""
BOSQICH 4 (1-bosqich kengaytirish):
5-11-sinflar x 7 ta fan uchun darsliklar, DTM va Milliy sertifikat manbalari asosida
tekshirilgan, dublikatsiz va batafsil yechimli sifatli savollar to'plami.
"""

import logging
import aiosqlite
from utils.constants import compute_question_hash

logger = logging.getLogger(__name__)


def _build_expansion_stage_1(sub_map: dict):
    m = sub_map.get("math", 1)
    p = sub_map.get("physics", 2)
    c = sub_map.get("chemistry", 3)
    b = sub_map.get("biology", 4)
    h = sub_map.get("history", 5)
    u = sub_map.get("uzbek_lang", 6)
    e = sub_map.get("english", 8)

    return [
        # ==================== 5-SINF KENGAYTIRISH ====================
        # Matematika (5-sinf)
        (m, "5-sinf", "nazorat", "1-bob. Natural sonlar", "Ko'paytirish va bo'lish", "oson", "5-sinf Matematika (M. Mirzaxmedov)", 2,
         "360 : 12 + 15 · 4 ifodaning qiymatini toping.",
         "80", "90", "100", "75", "B",
         "360 : 12 = 30, 15 · 4 = 60. Yig'indisi: 30 + 60 = 90."),
        (m, "5-sinf", "mavzulashtirilgan", "2-bob. Oddiy kasrlar", "Kasrlarni taqqoslash", "o'rta", "5-sinf Matematika (M. Mirzaxmedov)", 2,
         "Quyidagi kasrlardan qaysi biri eng katta?",
         "3/7", "5/7", "2/7", "4/7", "B",
         "Bir xil maxrajli kasrlardan surati katta bo'lgani kattadir: 5/7 eng katta."),
        (m, "5-sinf", "boblar", "3-bob. O'nli kasrlar", "O'nli kasrlarni ko'paytirish", "o'rta", "5-sinf Matematika (M. Mirzaxmedov)", 2,
         "2.5 · 0.4 ko'paytma nechaga teng?",
         "0.1", "1.0", "10", "0.01", "B",
         "25 · 4 = 100, verguldan keyin jami 2 ta xona ajratiladi: 1.00 = 1.0."),
        (m, "5-sinf", "imtihon", "4-bob. Geometriya elementlari", "Hajm (To'g'ri burchakli parallelepiped)", "qiyin", "5-sinf Yakuniy nazorat to'plami", 3,
         "O'lchamlari 4 sm, 5 sm va 6 sm bo'lgan to'g'ri burchakli parallelepipedning hajmini toping.",
         "100 sm³", "120 sm³", "148 sm³", "60 sm³", "B",
         "V = a · b · c = 4 · 5 · 6 = 120 sm³."),

        # Biologiya / Tabiatshunoslik (5-sinf)
        (b, "5-sinf", "boblar", "1-bob. Tirik organizmlar", "Hujayra haqida tushuncha", "oson", "5-sinf Tabiatshunoslik darsligi", 2,
         "Kichik zarrachalar va hujayralarni ko'rish uchun qaysi asbobdan foydalaniladi?",
         "Termometr", "Mikroskop", "Barometr", "Kompas", "B",
         "Ko'zga ko'rinmaydigan mikroorganizmlar va hujayralar mikroskop yordamida kuzatiladi."),
        (b, "5-sinf", "nazorat", "3-bob. Ekologiya", "Tabiatni muhofaza qilish", "o'rta", "5-sinf Tabiatshunoslik darsligi", 2,
         "Yo'qolib ketish xavfi ostidagi noyob o'simlik va hayvonlar qaysi kitobga kiritiladi?",
         "Ensiklopediyaga", "Qizil kitobga", "Atlasga", "Lug'atga", "B",
         "Kamayib borayotgan va muhofazaga muhtoj turlar O'zbekiston Qizil kitobiga kiritiladi."),

        # Tarix (5-sinf)
        (h, "5-sinf", "boblar", "1-bob. Tarix fani", "Arxeologiya va etnografiya", "o'rta", "5-sinf Tarixdan hikoyalar", 2,
         "Qadimgi odamlar yashagan manzilgohlarni qazib o'rganuvchi fan nima deb ataladi?",
         "Astronomiya", "Arxeologiya", "Geografiya", "Biologiya", "B",
         "Moddiy manbalar va qadimiy qazilmalar asosida tarixni o'rganuvchi fan — arxeologiya."),
        (h, "5-sinf", "imtihon", "2-bob. Buyuk ajdodlar", "Alisher Navoiy", "oson", "5-sinf Tarixdan hikoyalar", 2,
         "Buyuk o'zbek shoiri va mutafakkiri Alisher Navoiy qaysi shaharda tug'ilgan?",
         "Samarqand", "Hirot", "Buxoro", "Toshkent", "B",
         "Alisher Navoiy 1441-yil 9-fevralda Hirot shahrida tavallud topgan."),

        # Ona tili (5-sinf)
        (u, "5-sinf", "nazorat", "1-bob. Fonetika", "Jarangli va jarangsiz undoshlar", "o'rta", "5-sinf Ona tili (N. Mahmudov)", 2,
         "Qaysi qatorda faqat jarangsiz undoshlar berilgan?",
         "b, d, g, z", "p, t, k, s", "m, n, l, r", "v, j, y, z", "B",
         "p, t, k, s — shovqinli jarangsiz undosh tovushlardir."),
        (u, "5-sinf", "imtihon", "3-bob. Morfologiya", "Son so'z turkumi", "oson", "5-sinf Ona tili (N. Mahmudov)", 2,
         "«Beshinchi» so'zi sonning qaysi ma'no turiga kiradi?",
         "Sanoq son", "Tartib son", "Dona son", "Chama son", "B",
         "Nechinchi? so'rog'iga javob bo'lib, tartibni bildiruvchi son (-inchi) — tartib sondir."),

        # Ingliz tili (5-sinf)
        (e, "5-sinf", "boblar", "Unit 3. Daily Routine", "Present Simple", "oson", "5-sinf Guess What!", 2,
         "Choose the correct option: 'Ali _____ up at 7 o'clock every morning.'",
         "get", "gets", "getting", "got", "B",
         "Present Simple da 3-shaxs birlik ('Ali' = he) uchun fe'lga -s qo'shiladi: gets."),
        (e, "5-sinf", "imtihon", "Unit 4. Possessives", "Possessive Pronouns", "o'rta", "5-sinf Guess What!", 2,
         "Complete: 'We have a big house. _____ house has five rooms.'",
         "We", "Us", "Our", "Ours", "C",
         "Otdan ('house') oldin egalik olmoshi sifatlovchisi 'Our' (bizning) qo'yiladi."),

        # ==================== 6-SINF KENGAYTIRISH ====================
        # Matematika (6-sinf)
        (m, "6-sinf", "nazorat", "1-bob. Bo'linish va kasrlar", "EKUB va EKUK", "o'rta", "6-sinf Matematika (M. Mirzaxmedov)", 2,
         "24 va 36 sonlarining eng katta umumiy bo'luvchisini (EKUB) toping.",
         "6", "12", "18", "72", "B",
         "24 = 2³·3, 36 = 2²·3². Umumiy ko'paytuvchilar: 2²·3 = 12."),
        (m, "6-sinf", "mavzulashtirilgan", "3-bob. Koordinatalar sistemasi", "Koordinata tekisligi", "oson", "6-sinf Matematika", 2,
         "A(-3; 5) nuqta koordinata tekisligining qaysi choragida joylashgan?",
         "I chorakda", "II chorakda", "III chorakda", "IV chorakda", "B",
         "x < 0 (-3) va y > 0 (5) bo'lgan barcha nuqtalar II chorakda yotadi."),
        (m, "6-sinf", "takrorlash", "2-bob. Ratsional sonlar", "Ratsional sonlarni ko'paytirish", "o'rta", "6-sinf Matematika", 2,
         "(-4) · (-5) + (-6) · 2 ifodaning qiymatini toping.",
         "8", "32", "-8", "-32", "A",
         "(-4)·(-5) = 20, (-6)·2 = -12. Yig'indisi: 20 + (-12) = 8."),

        # Fizika (6-sinf)
        (p, "6-sinf", "nazorat", "2-bob. Modda tuzilishi", "Diffuziya hodisasi", "oson", "6-sinf Fizika darsligi", 2,
         "Bir modda molekulalarining ikkinchi modda molekulalari orasiga o'z-o'zidan kirib borish hodisasi nima deyiladi?",
         "Inersiya", "Diffuziya", "Gravitatsiya", "Deformatsiya", "B",
         "Molekulalarning tartibsiz issiqlik harakati natijasida o'zaro aralashishi — diffuziya."),
        (p, "6-sinf", "murakkab", "3-bob. Mexanik harakat", "O'rtacha tezlik", "qiyin", "6-sinf Fizika masalalar to'plami", 3,
         "Velosipedchi dastlabki 2 soatda 30 km, keyingi 1 soatda 15 km yo'l yurdi. Butun yo'ldagi o'rtacha tezlikni toping.",
         "15 km/soat", "20 km/soat", "22.5 km/soat", "45 km/soat", "A",
         "Umumiy yo'l S = 30 + 15 = 45 km. Umumiy vaqt t = 2 + 1 = 3 soat. v_o'rt = 45 / 3 = 15 km/soat."),
        (p, "6-sinf", "imtihon", "4-bob. Kuchlar", "Ishqalanish va og'irlik kuchi", "o'rta", "6-sinf Fizika darsligi", 2,
         "Kuchning o'lchov birligi nima?",
         "Kilogramm", "Nyuton", "Metr", "Sekund", "B",
         "SI sistemasida kuch Nyuton (N) da o'lchanadi."),

        # Biologiya (6-sinf)
        (b, "6-sinf", "nazorat", "3-bob. O'simliklar sistematikasi", "Suv o'tlari va yo'sinlar", "o'rta", "6-sinf Botanika (O'. Pratov)", 2,
         "Qaysi tuban o'simlik guruhi vakillarida ildiz, poya va barg bo'lmaydi (tanasi qattana)?",
         "Qirqquloqlar", "Suv o'tlari", "Ochiq urug'lilar", "Yopiq urug'lilar", "B",
         "Suv o'tlari tuban o'simliklar bo'lib, tanasi vegetativ organlarga ajralmagan (tallom)."),
        (b, "6-sinf", "imtihon", "4-bob. Gulli o'simliklar", "Meva va urug'", "oson", "6-sinf Botanika (O'. Pratov)", 2,
         "Gulning qaysi qismidan urug' rivojlanadi?",
         "Changdon", "Urug'kurtak", "Gultojibarg", "Kosachabarg", "B",
         "Urug'lanishdan keyin urug'kurtakdan urug', tugunchadan esa meva hosil bo'ladi."),

        # Tarix (6-sinf)
        (h, "6-sinf", "boblar", "2-bob. Qadimgi Yunoniston", "Afina va Sparta", "o'rta", "6-sinf Qadimgi dunyo tarixi", 2,
         "Qadimgi Olimpiya o'yinlari miloddan avvalgi 776-yilda qaysi mamlakatda boshlangan?",
         "Misr", "Yunoniston", "Xitoy", "Rim", "B",
         "Ilk Olimpiya o'yinlari Qadimgi Yunonistonning Olimpiya shahrida Zevs sharafiga o'tkazilgan."),
        (h, "6-sinf", "nazorat", "3-bob. Qadimgi O'rta Osiyo", "Baqtriya va So'g'diyona", "o'rta", "6-sinf Qadimgi dunyo tarixi", 2,
         "Qadimgi So'g'diyonaning markaziy shahri (Afrosiyob) hozirgi qaysi shahar o'rnida bo'lgan?",
         "Buxoro", "Samarqand", "Termiz", "Xiva", "B",
         "Marokanda (Afrosiyob) qadimgi So'g'diyonaning poytaxti — hozirgi Samarqanddir."),

        # Ona tili (6-sinf)
        (u, "6-sinf", "nazorat", "2-bob. Otlardagi qo'shimchalar", "Kelishik va egalik", "o'rta", "6-sinf Ona tili", 2,
         "«Maktabga» so'zida qaysi kelishik qo'shimchasi qo'llangan?",
         "Tushum kelishigi", "Jo'nalish kelishigi", "O'rin-payt kelishigi", "Chiqish kelishigi", "B",
         "«-ga» qo'shimchasi qayerga? kimga? so'rog'iga javob bo'luvchi jo'nalish kelishigidir."),
        (u, "6-sinf", "imtihon", "3-bob. Sifat va ravish", "Sifat darajalari", "oson", "6-sinf Ona tili", 2,
         "«Eng chiroyli» birikmasi sifatning qaysi darajasida?",
         "Oddiy daraja", "Qiyosiy daraja", "Orttirma daraja", "Ozaytirma daraja", "C",
         "«Eng», «juda», «nihoyatda» so'zlari yordamida sifatning orttirma darajasi hosil bo'ladi."),

        # Ingliz tili (6-sinf)
        (e, "6-sinf", "nazorat", "Unit 4. Adjectives", "Comparatives", "oson", "6-sinf English", 2,
         "Complete: 'An elephant is _____ than a mouse.'",
         "big", "bigger", "biggest", "more big", "B",
         "Bir bo'g'inli sifatning qiyosiy darajasi -er qo'shimchasi bilan yasaladi (big -> bigger)."),
        (e, "6-sinf", "imtihon", "Unit 5. Countable & Uncountable", "Much / Many", "o'rta", "6-sinf English", 2,
         "Choose the correct word: 'How _____ water do you drink every day?'",
         "many", "much", "few", "a few", "B",
         "'Water' sanalmaydigan ot (uncountable) bo'lgani uchun 'How much' ishlatiladi."),

        # ==================== 7-SINF KENGAYTIRISH ====================
        # Matematika (7-sinf)
        (m, "7-sinf", "nazorat", "1-bob. Birhad va ko'phad", "Ko'phadni ko'paytuvchilarga ajratish", "o'rta", "7-sinf Algebra", 2,
         "x² - 16 ifodani ko'paytuvchilarga ajrating:",
         "(x - 8)(x + 2)", "(x - 4)(x + 4)", "(x - 4)²", "(x + 4)²", "B",
         "Kvadratlar ayirmasi formulasi: a² - b² = (a - b)(a + b) => x² - 4² = (x - 4)(x + 4)."),
        (m, "7-sinf", "mavzulashtirilgan", "4-bob. Uchburchaklar", "Uchburchak burchaklari", "oson", "7-sinf Geometriya", 2,
         "Uchburchakning ikkita burchagi 45° va 65° ga teng. Uchinchi burchagini toping.",
         "60°", "70°", "80°", "90°", "B",
         "Uchburchak ichki burchaklari yig'indisi 180°. Uchinchi burchak: 180° - (45° + 65°) = 70°."),

        # Fizika (7-sinf)
        (p, "7-sinf", "nazorat", "3-bob. Ish va energiya", "Mexanik ish", "oson", "7-sinf Fizika (P. Habibullayev)", 2,
         "Jismga 25 N kuch ta'sirida u kuch yo'nalishida 8 m ko'chdi. Bajarilgan ishni toping.",
         "33 J", "17 J", "200 J", "3.125 J", "C",
         "Mexanik ish A = F · s = 25 · 8 = 200 J."),
        (p, "7-sinf", "murakkab", "4-bob. Oddiy mexanizmlar", "Richag muvozanati", "qiyin", "7-sinf Fizika", 3,
         "Richagning kichik yelkasiga (0.4 m) 150 N kuch qo'yilgan. Katta yelkasi 1.2 m bo'lsa, muvozanat uchun unga necha N kuch qo'yish kerak?",
         "50 N", "100 N", "450 N", "60 N", "A",
         "F₁·l₁ = F₂·l₂ => 150 · 0.4 = F₂ · 1.2 => 60 = 1.2·F₂ => F₂ = 50 N."),

        # Kimyo (7-sinf)
        (c, "7-sinf", "murakkab", "3-bob. Kimyoviy reaksiyalar", "Massaning saqlanish qonuni", "qiyin", "7-sinf Kimyo (I. Asqarov)", 3,
         "24 g magniy (Mg) 16 g kislorod (O₂) bilan to'liq reaksiyaga kirishsa, necha gramm magniy oksidi (MgO) hosil bo'ladi?",
         "24 g", "32 g", "40 g", "48 g", "C",
         "Massaning saqlanish qonuniga ko'ra reaksiya mahsuloti massasi reagentlar massalari yig'indisiga teng: 24 + 16 = 40 g."),
        (c, "7-sinf", "imtihon", "2-bob. Nisbiy atom va molekulyar massa", "Nisbiy molekulyar massa", "o'rta", "7-sinf Kimyo (I. Asqarov)", 2,
         "Kaltsiy oksidi (CaO) ning nisbiy molekulyar massasini (Mᵣ) toping (Ca=40, O=16).",
         "40", "56", "72", "32", "B",
         "Mᵣ(CaO) = Aᵣ(Ca) + Aᵣ(O) = 40 + 16 = 56."),

        # Biologiya (7-sinf)
        (b, "7-sinf", "nazorat", "3-bob. Qushlar va sutemizuvchilar", "Issiqqonli hayvonlar", "o'rta", "7-sinf Zoologiya (O. Mavlonov)", 2,
         "Qaysi sutemizuvchi hayvon uchish qobiliyatiga ega?",
         "Tuyaqush", "Ko'rshapalak", "Pingvin", "Kivi", "B",
         "Ko'rshapalaklar faol uchishga moslashgan yagona sutemizuvchilar turkumidir."),
        (b, "7-sinf", "imtihon", "2-bob. Baliqlar", "Baliqlarning nafas olishi", "oson", "7-sinf Zoologiya", 2,
         "Baliqlar suvda erigan kislorod bilan qaysi a'zosi yordamida nafas oladi?",
         "O'pka", "Jabra", "Traxeya", "Teri", "B",
         "Baliqlar jabra varaqlari orqali suvda erigan kislorodni qonga singdiradi."),

        # Tarix (7-sinf)
        (h, "7-sinf", "nazorat", "2-bob. Temuriylar davlati", "Amir Temur tuzuklari", "o'rta", "7-sinf O'zbekiston tarixi", 2,
         "Amir Temur davlatida «Kuch — adolatdadir» shiori nimani anglatgan?",
         "Faqat harbiy kuchni", "Qonun ustuvorligi va adolatli boshqaruvni", "Soliqlarni oshirishni", "Savdoni taqiqlashni", "B",
         "Amir Temur saltanatining asosiy tayanchi adolat va qonun ustuvorligi ekanligini bildirgan."),
        (h, "7-sinf", "imtihon", "3-bob. Xorazmshohlar", "Najmiddin Kubro", "o'rta", "7-sinf O'zbekiston tarixi", 2,
         "Mo'g'ullar bosqiniga qarshi Urganch mudofaasida qahramonlarcha halok bo'lgan buyuk mutasavvif shayx kim?",
         "Bahouddin Naqshband", "Najmiddin Kubro", "Ahmad Yassaviy", "Xoja Ahror Valiy", "B",
         "1221-yilda Urganch mudofaasida Shayx Najmiddin Kubro vatan himoyasida shahid bo'lgan."),

        # Ona tili (7-sinf)
        (u, "7-sinf", "nazorat", "2-bob. Sifatdosh va ravishdosh", "Fe'l shakllari", "o'rta", "7-sinf Ona tili", 2,
         "«O'qilgan kitob» birikmasida «o'qilgan» so'zi fe'lning qaysi vazifa shakli?",
         "Harakat nomi", "Sifatdosh", "Ravishdosh", "Buyruq fe'li", "B",
         "«-gan» qo'shimchasi bilan yasalib, narsaning belgisini (qanday kitob?) bildiruvchi shakl — sifatdosh."),

        # Ingliz tili (7-sinf)
        (e, "7-sinf", "nazorat", "Unit 3. Future Simple", "Will / Going to", "oson", "7-sinf Teen World", 2,
         "Choose the correct option: 'I think it _____ sunny tomorrow.'",
         "is being", "will be", "was", "has been", "B",
         "Taxmin va kelajak haqidagi fikr ('I think ... tomorrow') uchun 'will be' ishlatiladi."),

        # ==================== 8-SINF KENGAYTIRISH ====================
        # Matematika (8-sinf)
        (m, "8-sinf", "nazorat", "2-bob. Kvadrat tenglamalar", "Viyet teoremasi", "o'rta", "8-sinf Algebra", 2,
         "x² + 5x - 14 = 0 tenglamaning ildizlari yig'indisini toping.",
         "5", "-5", "14", "-14", "B",
         "Viyet teoremasiga ko'ra keltirilgan kvadrat tenglamada x₁ + x₂ = -p = -5."),
        (m, "8-sinf", "imtihon", "4-bob. Pifagor teoremasi", "To'g'ri burchakli uchburchak", "oson", "8-sinf Geometriya", 2,
         "Katetlari 6 sm va 8 sm bo'lgan to'g'ri burchakli uchburchakning gipotenuzasini toping.",
         "10 sm", "12 sm", "14 sm", "48 sm", "A",
         "c = √(6² + 8²) = √(36 + 64) = √100 = 10 sm."),

        # Fizika (8-sinf)
        (p, "8-sinf", "nazorat", "2-bob. Elektr toki", "Elektr zanjiri", "oson", "8-sinf Fizika", 2,
         "Tok kuchini o'lchaydigan asbob nima deb ataladi va u zanjirga qanday ulanadi?",
         "Voltmetr, ketma-ket", "Ampermetr, ketma-ket", "Ampermetr, parallel", "Ommetr, parallel", "B",
         "Tok kuchini ampermetr o'lchaydi va u iste'molchiga ketma-ket ulanadi."),
        (p, "8-sinf", "murakkab", "1-bob. Issiqlik hodisalari", "Suyuqlikning bug'lanishi", "qiyin", "8-sinf Fizika", 3,
         "Solishtirma bug'lanish issiqligi L = 2.3·10⁶ J/kg bo'lgan 2 kg qaynayotgan suvni bug'ga aylantirish uchun qancha issiqlik kerak?",
         "1.15·10⁶ J", "4.6·10⁶ J", "2.3·10⁶ J", "9.2·10⁶ J", "B",
         "Q = L · m = 2.3·10⁶ · 2 = 4.6·10⁶ J."),

        # Kimyo (8-sinf)
        (c, "8-sinf", "nazorat", "1-bob. Tuzlar va kislotalar", "Neytrallanish reaksiyasi", "o'rta", "8-sinf Kimyo", 2,
         "Kislota va asos o'rtasidagi reaksiya natijasida nimalar hosil bo'ladi?",
         "Faqat gaz", "Tuz va suv", "Oksid va vodorod", "Metall va tuz", "B",
         "Neytrallanish reaksiyasida kislota + asos -> tuz + suv hosil bo'ladi."),
        (c, "8-sinf", "murakkab", "3-bob. Eritmalar", "Molyar konsentratsiya", "qiyin", "8-sinf Kimyo", 3,
         "2 litr eritmada 4 mol erigan modda bo'lsa, eritmaning molyar konsentratsiyasi necha mol/l?",
         "0.5 mol/l", "2 mol/l", "4 mol/l", "8 mol/l", "B",
         "C_M = n / V = 4 / 2 = 2 mol/l."),

        # Biologiya (8-sinf)
        (b, "8-sinf", "boblar", "2-bob. Qon aylanish sistemasi", "Yurak tuzilishi", "oson", "8-sinf Odam va uning salomatligi", 2,
         "Yurakdan chiqadigan eng yirik arterial qon tomiri nima deb ataladi?",
         "Kavak vena", "Aorta", "Kapillyar", "O'pka venasi", "B",
         "Chap qorinchadan boshlanuvchi eng yirik arteriya — aorta."),
        (b, "8-sinf", "murakkab", "3-bob. Nafas olish sistemasi", "O'pka alveolalari", "qiyin", "8-sinf Odam va uning salomatligi", 3,
         "Odam o'pkasidagi gaz almashinuvi bevosita qayerda sodir bo'ladi?",
         "Traxeyada", "Alveolalarda", "Hiqildoqda", "Burun bo'shlig'ida", "B",
         "Yupqa devorli o'pka pufakchalari (alveolalar) va kapillyarlar orasida diffuziya orqali gaz almashinadi."),

        # Tarix (8-sinf)
        (h, "8-sinf", "nazorat", "2-bob. Qo'qon xonligi", "Umarxon va Nodira", "o'rta", "8-sinf O'zbekiston tarixi", 2,
         "XIX asr boshlarida Qo'qon xonligida adabiyot va ilm-fanga homiylik qilgan hukmdor va shoira kimlar edi?",
         "Olimxon va To'maris", "Amir Umarxon va Nodirabegim", "Shayboniyxon va Zebunniso", "Nasrullo va Uvaysiy", "B",
         "Amir Umarxon (Amiriy) va uning rafiqasi Mohlaroyim (Nodira) Qo'qon adabiy muhitini rivojlantirgan."),

        # Ona tili (8-sinf)
        (u, "8-sinf", "nazorat", "2-bob. Ikkinchi darajali bo'laklar", "To'ldiruvchi va hol", "o'rta", "8-sinf Ona tili", 2,
         "«Men do'stimga maktub yozdim» gapida «maktub» so'zi qaysi gap bo'lagi?",
         "Ega", "Vositasiz to'ldiruvchi", "Aniqlovchi", "Payt holi", "B",
         "Nimani? (maktubni / maktub) so'rog'iga javob bo'lib tushum kelishigidagi vositasiz to'ldiruvchi."),

        # Ingliz tili (8-sinf)
        (e, "8-sinf", "nazorat", "Unit 4. Passive Voice", "Present Simple Passive", "o'rta", "8-sinf English", 2,
         "Choose the passive form: 'English _____ in many countries.'",
         "speaks", "is spoken", "spoke", "speaking", "B",
         "Present Simple Passive: 'is/are + V3' => 'English is spoken'."),

        # ==================== 9-SINF KENGAYTIRISH ====================
        # Matematika (9-sinf)
        (m, "9-sinf", "nazorat", "1-bob. Kvadrat funksiya", "Parabola ildizlari", "o'rta", "9-sinf Algebra", 2,
         "y = x² - 9 funksiyaning nollarini (Ox o'qi bilan kesishish nuqtalarini) toping.",
         "0 va 9", "-3 va 3", "-9 va 9", "Faqat 3", "B",
         "x² - 9 = 0 => x² = 9 => x₁ = -3, x₂ = 3."),
        (m, "9-sinf", "murakkab", "2-bob. Progressiyalar", "Cheksiz kamayuvchi geometrik progressiya", "qiyin", "9-sinf Algebra", 3,
         "b₁ = 12, q = 1/3 bo'lgan cheksiz kamayuvchi geometrik progressiyaning barcha hadlari yig'indisini toping.",
         "16", "18", "24", "36", "B",
         "S = b₁ / (1 - q) = 12 / (1 - 1/3) = 12 / (2/3) = 18."),

        # Fizika (9-sinf)
        (p, "9-sinf", "nazorat", "1-bob. Kinematika", "Tekis aylanma harakat", "o'rta", "9-sinf Fizika", 2,
         "Aylanish davri T = 0.5 s bo'lgan jismning aylanish chastotasi necha Hz?",
         "0.5 Hz", "1 Hz", "2 Hz", "4 Hz", "C",
         "Chastota ν = 1 / T = 1 / 0.5 = 2 Hz."),
        (p, "9-sinf", "imtihon", "3-bob. Gravitatsiya", "Butun olam tortishish qonuni", "o'rta", "9-sinf Fizika", 2,
         "Ikki jism orasidagi masofa 2 marta orttirilsa, ular orasidagi tortishish kuchi qanday o'zgaradi?",
         "2 marta ortadi", "4 marta kamayadi", "2 marta kamayadi", "4 marta ortadi", "B",
         "F = G·m₁·m₂ / r². Masofa r 2 marta oshsa, kuch r² = 4 marta kamayadi."),

        # Kimyo (9-sinf)
        (c, "9-sinf", "boblar", "2-bob. Metallar", "Ishqoriy metallar", "oson", "9-sinf Kimyo", 2,
         "Quyidagilardan qaysi biri ishqoriy metallar guruhiga kiradi?",
         "Kalsiy (Ca)", "Natriy (Na)", "Temir (Fe)", "Mis (Cu)", "B",
         "I-A guruh elementlari (Li, Na, K, Rb, Cs) ishqoriy metallar deyiladi."),
        (c, "9-sinf", "murakkab", "3-bob. Azot va fosfor", "Nitrat kislota", "qiyin", "9-sinf Kimyo", 3,
         "HNO₃ molekulasida azot (N) ning oksidlanish darajasi nechaga teng?",
         "+3", "+4", "+5", "-3", "C",
         "H(+1) + x + 3·(-2) = 0 => 1 + x - 6 = 0 => x = +5."),

        # Biologiya (9-sinf)
        (b, "9-sinf", "boblar", "2-bob. Genetika asoslari", "Genotip va fenotip", "o'rta", "9-sinf Biologiya", 2,
         "Organizmning tashqi ko'rinadigan barcha belgilari yig'indisi nima deyiladi?",
         "Genotip", "Fenotip", "Kariotip", "Genofond", "B",
         "Genlar yig'indisi — genotip, tashqi belgilar majmui esa fenotip deb ataladi."),
        (b, "9-sinf", "murakkab", "1-bob. Sitologiya", "Mitoz bo'linish", "qiyin", "9-sinf Biologiya", 3,
         "Mitoz bo'linishning qaysi fazasida xromosomalar hujayraning ekvator tekisligida joylashadi?",
         "Profaza", "Metafaza", "Anafaza", "Telofaza", "B",
         "Metafazada maksimal spirallashgan xromosomalar hujayra markazi (ekvator) da saf tortadi."),

        # Tarix (9-sinf)
        (h, "9-sinf", "nazorat", "2-bob. Birinchi jahon urushi", "Urush yillari", "oson", "9-sinf Jahon tarixi", 2,
         "Birinchi jahon urushi qaysi yillarda bo'lib o'tgan?",
         "1914–1918-yillar", "1939–1945-yillar", "1905–1907-yillar", "1918–1922-yillar", "A",
         "Birinchi jahon urushi 1914-yil 28-iyuldan 1918-yil 11-noyabrgacha davom etgan."),

        # Ona tili (9-sinf)
        (u, "9-sinf", "imtihon", "2-bob. Ergashgan qo'shma gap", "Shart ergash gap", "o'rta", "9-sinf Ona tili", 2,
         "«Agar vaqting bo'lsa, kutubxonaga boramiz» gapi qanday ergash gapli qo'shma gap?",
         "Sabab ergash gapli", "Shart ergash gapli", "To'siqsiz ergash gapli", "Payt ergash gapli", "B",
         "«Agar ... -sa» vositasida bosh gapdagi ish-harakatning sharti bildirilgan — shart ergash gap."),

        # Ingliz tili (9-sinf)
        (e, "9-sinf", "imtihon", "Unit 6. Reported Speech", "Backshift of tenses", "qiyin", "9-sinf Prepare!", 3,
         "Choose the correct reported sentence: Tom said, 'I am reading a book.'",
         "Tom said he is reading a book.", "Tom said he was reading a book.", "Tom said I was reading a book.", "Tom told he read a book.", "B",
         "O'zlashtirma gapda 'am reading' -> 'was reading', 'I' -> 'he' ga o'zgaradi."),

        # ==================== 10-SINF KENGAYTIRISH ====================
        # Matematika (10-sinf)
        (m, "10-sinf", "nazorat", "1-bob. Trigonometriya", "Keltirish formulalari", "o'rta", "10-sinf Algebra", 2,
         "cos(180° - α) ifodasi nimaga teng?",
         "cos α", "-cos α", "sin α", "-sin α", "B",
         "II chorakda kosinus manfiy ishorali, nomi o'zgarmaydi: cos(180° - α) = -cos α."),
        (m, "10-sinf", "imtihon", "3-bob. Ko'rsatkichli va logarifmik funksiyalar", "Logarifm xossalari", "qiyin", "10-sinf Algebra", 3,
         "log₃(27) + log₂(16) qiymatini hisoblang.",
         "5", "7", "9", "12", "B",
         "log₃(3³) = 3, log₂(2⁴) = 4. Yig'indisi: 3 + 4 = 7."),

        # Fizika (10-sinf)
        (p, "10-sinf", "nazorat", "2-bob. Termodinamika", "Termodinamikaning 1-qonuni", "o'rta", "10-sinf Fizika", 2,
         "Gazga 300 J issiqlik berildi va u 120 J tashqi ish bajardi. Gazning ichki energiyasi qanchaga o'zgardi?",
         "420 J ga ortdi", "180 J ga ortdi", "180 J ga kamaydi", "300 J ga ortdi", "B",
         "Q = ΔU + A => ΔU = Q - A = 300 - 120 = 180 J ga ortdi."),
        (p, "10-sinf", "imtihon", "3-bob. Elektrostatika", "Kulon qonuni", "qiyin", "10-sinf Fizika", 3,
         "Har birining zaryadi 2 marta oshirilgan ikki nuqtaviy zaryad orasidagi masofa o'zgarmasa, Kulon kuchi necha marta ortadi?",
         "2 marta", "4 marta", "8 marta", "O'zgarmaydi", "B",
         "F = k·|q₁·q₂|/r². Ikkala zaryad 2 martadan oshsa, kuch 2·2 = 4 marta ortadi."),

        # Kimyo (10-sinf)
        (c, "10-sinf", "nazorat", "2-bob. Kislorodli organik birikmalar", "Karbon kislotalar", "o'rta", "10-sinf Organik kimyo", 2,
         "Sirka kislotasining kimyoviy formulasi qaysi?",
         "HCOOH", "CH₃COOH", "C₂H₅OH", "CH₃CHO", "B",
         "Etan (sirka) kislota formulasi — CH₃COOH (metan/chumoli kislotasi esa HCOOH)."),
        (c, "10-sinf", "imtihon", "1-bob. Uglevodorodlar", "Alkanlarning yonishi", "qiyin", "10-sinf Organik kimyo", 3,
         "Etanni (C₂H₆) to'liq yondirish reaksiyasida 1 mol etanga necha mol kislorod (O₂) sarflanadi?",
         "2.5 mol", "3.5 mol", "4 mol", "5 mol", "B",
         "C₂H₆ + 3.5 O₂ -> 2 CO₂ + 3 H₂O (yoki 2C₂H₆ + 7O₂ -> 4CO₂ + 6H₂O). Demak 3.5 mol."),

        # Biologiya (10-sinf)
        (b, "10-sinf", "nazorat", "2-bob. Evolyutsiya", "Tabiiy tanlanish", "o'rta", "10-sinf Biologiya", 2,
         "Evolyutsiyaning harakatlantiruvchi kuchlarini ko'rsatgan buyuk olim kim?",
         "Charlz Darvin", "Karl Linney", "Gregor Mendel", "Lui Paster", "A",
         "Ch. Darvin yashash uchun kurash va tabiiy tanlanish nazariyasini yaratgan."),

        # Tarix (10-sinf)
        (h, "10-sinf", "imtihon", "2-bob. O'zbekiston SSR tarixi", "Ikkinchi jahon urushi yillarida O'zbekiston", "o'rta", "10-sinf O'zbekiston tarixi", 2,
         "Ikkinchi jahon urushi yillarida O'zbekistondan frontga taxminan necha millionga yaqin kishi safarbar qilingan?",
         "0.5 million", "1.95 million (deyarli 2 million)", "5 million", "300 ming", "B",
         "Urush yillarida O'zbekistondan ~1 million 951 ming kishi frontga safarbar etilgan."),

        # Ona tili (10-sinf)
        (u, "10-sinf", "nazorat", "2-bob. Nutq madaniyati", "Orfoepiya", "oson", "10-sinf Ona tili", 2,
         "So'zlarni adabiy til me'yorlariga mos ravishda to'g'ri talaffuz qilish qoidalarini qaysi bo'lim o'rganadi?",
         "Orfografiya", "Orfoepiya", "Punktuatsiya", "Grafika", "B",
         "Orfografiya — to'g'ri yozish, orfoepiya esa to'g'ri talaffuz qilish qoidalaridir."),

        # Ingliz tili (10-sinf)
        (e, "10-sinf", "imtihon", "Unit 6. Modal Deductions", "Must have / Can't have", "qiyin", "10-sinf English", 3,
         "Choose the logical deduction: 'His car isn't outside. He _____ gone to work already.'",
         "must have", "can't have", "shouldn't have", "needn't have", "A",
         "O'tmishdagi mantiqiy kuchli ishonch ('u ishga ketgan bo'lishi kerak') uchun 'must have + V3' ishlatiladi."),

        # ==================== 11-SINF KENGAYTIRISH ====================
        # Matematika (11-sinf)
        (m, "11-sinf", "nazorat", "1-bob. Aniq integral", "Egri chiziqli trapetsiya yuzi", "qiyin", "11-sinf Algebra va analiz asoslari", 3,
         "y = x² chizig'i, x = 0, x = 3 va y = 0 chiziqlar bilan chegaralangan shakl yuzini toping.",
         "3", "6", "9", "27", "C",
         "S = ∫₀³ x² dx = [x³/3]₀³ = 27/3 - 0 = 9."),
        (m, "11-sinf", "mavzulashtirilgan", "4-bob. Kompleks sonlar", "Mavhum birlik i", "oson", "11-sinf Algebra", 2,
         "Kompleks sonlarda i² + i⁴ ifodaning qiymati nechaga teng?",
         "-2", "0", "2", "1", "B",
         "i² = -1, i⁴ = (i²)² = 1. Yig'indisi: -1 + 1 = 0."),

        # Fizika (11-sinf)
        (p, "11-sinf", "nazorat", "2-bob. Yorug'lik optikasi", "Sindirish qonuni", "o'rta", "11-sinf Fizika", 2,
         "Vakuumdagi yorug'lik tezligi c sindirish ko'rsatkichi n = 1.5 bo'lgan shishaga kirganda tezlik necha marta kamayadi?",
         "1.5 marta", "2 marta", "3 marta", "O'zgarmaydi", "A",
         "Muhitdagi yorug'lik tezligi v = c / n bo'lgani uchun 1.5 marta kamayadi."),
        (p, "11-sinf", "imtihon", "3-bob. Atom fizikasi", "Fotoeffekt", "qiyin", "11-sinf Milliy sertifikat tayyorgarlik", 3,
         "Yorug'lik ta'sirida metall sirtidan elektronlarning uchib chiqish hodisasi nima deyiladi?",
         "Interferensiya", "Difraksiya", "Fotoeffekt", "Dispersiya", "C",
         "Fotonlar energiyasi hisobiga moddadan elektronlar ajralib chiqishi — fotoeffekt."),

        # Kimyo (11-sinf)
        (c, "11-sinf", "nazorat", "2-bob. Elektrokimyo", "Metallarning aktivlik qatori", "o'rta", "11-sinf Kimyo", 2,
         "Quyidagi metallardan qaysi biri suyultirilgan sulfat kislotadan vodorod (H₂) ni siqib chiqara olmaydi?",
         "Rux (Zn)", "Temir (Fe)", "Mis (Cu)", "Magniy (Mg)", "C",
         "Aktivlik qatorida vodoroddan keyin turuvchi metallar (Cu, Ag, Au) suyultirilgan kislotalardan H₂ chiqara olmaydi."),
        (c, "11-sinf", "imtihon", "3-bob. Kimyoviy muvozanat", "Katalizator ta'siri", "o'rta", "11-sinf Kimyo", 2,
         "Katalizator kimyoviy reaksiyada nimani o'zgartiradi?",
         "Faqat reaksiya issiqligini", "Reaksiya tezligini (aktivlanish energiyasini kamaytirib)", "Muvozanat unumini", "Reagentlar massasini", "B",
         "Katalizator muqobil yo'l ochib aktivlanish energiyasini pasaytiradi va reaksiya tezligini oshiradi."),

        # Biologiya (11-sinf)
        (b, "11-sinf", "nazorat", "2-bob. Biotexnologiya", "Gen muhandisligi", "o'rta", "11-sinf Biologiya", 2,
         "Bakteriya DNK siga inson insulin genini kiritish orqali insulin ishlab chiqarish qaysi sohaga kiradi?",
         "Paleontologiya", "Gen muhandisligi (Biotexnologiya)", "Sistematika", "Anatomiya", "B",
         "Organizm genotipini maqsadli o'zgartirish — gen muhandisligi va biotexnologiya yutug'idir."),

        # Tarix (11-sinf)
        (h, "11-sinf", "nazorat", "2-bob. Yangi O'zbekiston", "Ma'naviy meros va YuNESKO", "oson", "11-sinf O'zbekiston tarixi", 2,
         "O'zbekistondagi birinchi bo'lib YuNESKO Butunjahon merosi ro'yxatiga kiritilgan tarixiy majmua qaysi?",
         "Registon", "Ichan-qal'a (Xiva)", "Ark qo'rg'oni", "Oqsaroy", "B",
         "1990-yilda Xivadagi Ichan-qal'a Markaziy Osiyoda ilk bor YuNESKO ro'yxatiga kiritilgan."),

        # Ona tili (11-sinf)
        (u, "11-sinf", "imtihon", "2-bob. Punktuatsiya tahlili", "Undalma va kirish so'zlar", "o'rta", "11-sinf Ona tili", 2,
         "«Shubhasiz, bilim — kelajak kalitidir» gapida «shubhasiz» so'zi qanday vazifada kelgan?",
         "Ega", "Hol", "Kirish so'z", "Undalma", "C",
         "So'zlovchining fikrga bo'lgan ishonchini bildirib, vergul bilan ajratiladigan bo'lakka kirmaydigan so'z — kirish so'z."),

        # Ingliz tili (11-sinf)
        (e, "11-sinf", "nazorat", "Unit 7. Academic Vocabulary", "C1 Collocations", "qiyin", "11-sinf English B2/C1", 3,
         "Choose the most suitable word: 'The government launched a new program to _____ literacy among youth.'",
         "promote", "prevent", "avoid", "refuse", "A",
         "'Promote literacy' (savodxonlikni oshirish/targ'ib qilish) to'g'ri akademik kolokatsiyadir."),
    ]


async def seed_grade_expansion_stage_1(db: aiosqlite.Connection):
    """Bosqich 4: 5-11-sinf x 7 fan bo'yicha tekshirilgan qo'shimcha savollarni dublikatsiz qo'shadi."""
    sub_map = {}
    async with await db.execute("SELECT id, code FROM subjects") as cur:
        async for row in cur:
            sub_map[row["code"]] = row["id"]

    rows = _build_expansion_stage_1(sub_map)
    added = 0
    dups = 0

    for item in rows:
        (sub_id, grade, cat, chapter, topic, diff, source, pts,
         q_text, a, b_opt, c_opt, d_opt, corr, expl) = item
        q_hash = compute_question_hash(sub_id, grade, q_text)

        await db.execute(
            """INSERT OR IGNORE INTO curriculum_units (grade, subject_id, chapter, topic)
               VALUES (?, ?, ?, ?)""",
            (grade, sub_id, chapter, topic)
        )

        chk = await db.execute("SELECT id FROM questions WHERE question_hash = ?", (q_hash,))
        if await chk.fetchone():
            dups += 1
            continue

        await db.execute(
            """INSERT OR IGNORE INTO questions
               (subject_id, grade, category, chapter, topic, difficulty, source, points,
                question_text, option_a, option_b, option_c, option_d, correct_option,
                explanation, question_hash, is_verified, batch_tag)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'expansion_stage_1')""",
            (sub_id, grade, cat, chapter, topic, diff, source, pts,
             q_text, a, b_opt, c_opt, d_opt, corr, expl, q_hash)
        )
        added += 1

    if added > 0:
        await db.execute(
            """INSERT INTO question_import_logs
               (filename, source_type, grade, subject_id, total_rows, added_count, duplicate_count, error_count)
               VALUES ('seed_grade_expansion_1', 'verified_seed', '5-11-sinf', NULL, ?, ?, ?, 0)""",
            (len(rows), added, dups)
        )
        logger.info(f"Bosqich 4 kengaytirish: {added} ta yangi tekshirilgan savol bazaga qo'shildi (dublikatlar: {dups}).")
    await db.commit()
