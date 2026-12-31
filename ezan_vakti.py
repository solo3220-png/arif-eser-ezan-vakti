# -*- coding: utf-8 -*-
"""
Arif ESER Ezan Vakti — Windows için namaz vakitleri uygulaması
---------------------------------------------------------------
• Vakitler : Diyanet İşleri Başkanlığı verisi (ezanvakti.emushaf.net üzerinden)
• Kur'an   : Arapça metin + meal (api.alquran.cloud — Türkçe: Diyanet İşleri meali)
• Kıraat   : Mişari Raşid el-Afasi (cdn.islamic.network)
• Kıble    : Konumdan hesaplanır (OpenStreetMap / internet konumu)
• Diller   : Türkçe, English, Deutsch, Русский, العربية

Hazırlayan: Arif ESER — Claude (Anthropic) ile birlikte geliştirildi
Çalıştırma : python ezan_vakti.py
Gizli başlat: python ezan_vakti.py --gizli   (sadece widget + sistem tepsisi)
"""

import sys
import os
import re
import json
import math
import time
import random
import tempfile
import subprocess
import datetime as dt
import plistlib
from xml.sax.saxutils import escape as xml_kacis

import requests
from PySide6.QtCore import (Qt, QTimer, QObject, Signal, QRunnable, QThreadPool,
                            QUrl, QPointF, QRectF, QSize, QMarginsF, QLocale, QDate, QProcess)
from PySide6.QtGui import (QPainter, QColor, QPen, QFont, QIcon, QPixmap,
                           QPainterPath, QLinearGradient, QPolygonF,
                           QDesktopServices, QTextDocument, QPageLayout, QPageSize)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QFrame,
                               QHBoxLayout, QVBoxLayout, QGridLayout, QToolButton,
                               QPushButton, QProgressBar, QSizeGrip, QSystemTrayIcon,
                               QMenu, QDialog, QComboBox, QCheckBox,
                               QSpinBox, QLineEdit, QFileDialog, QDialogButtonBox,
                               QScrollArea, QMessageBox, QStackedWidget, QButtonGroup,
                               QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget,
                               QSlider, QAbstractItemView, QListWidget, QListWidgetItem,
                               QTextBrowser)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtNetwork import QLocalServer, QLocalSocket, QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PySide6.QtPrintSupport import QPrinter, QPrintDialog

import diller

try:
    import winsound
except ImportError:
    winsound = None
try:
    import winreg
except ImportError:
    winreg = None

# ──────────────────────────────────────────────────────────────
#  Sabitler
# ──────────────────────────────────────────────────────────────
APP_ADI = "Arif ESER Ezan Vakti"
KISA_AD = "Ezan Vakti"  # uygulama içinde görünen ad (tam ad sadece widget ve Hakkımızda'da)
SURUM = "1.3.2"
EPOSTA = ""   # ← İletişim e-posta adresini tırnakların arasına yaz (Hakkımızda'da görünür)
GITHUB_REPO = "solo3220-png/arif-eser-ezan-vakti"   # güncellemeler bu deponun "Releases" bölümünden gelir

# İslami renk paleti
YESIL_KOYU = "#06281E"
YESIL = "#0E4D3A"
YESIL_ACIK = "#1B6B50"
ALTIN = "#D4AF37"
ALTIN_ACIK = "#E9D58A"
KREM = "#F5EFD9"
FIRUZE = "#2BB3A3"

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
if os.environ.get("APPDATA"):
    _TABAN = os.environ["APPDATA"]
elif IS_MAC:
    _TABAN = os.path.expanduser("~/Library/Application Support")
else:
    _TABAN = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
VERI_DIZINI = os.path.join(_TABAN, "EzanVakti")
KURAN_DIZINI = os.path.join(VERI_DIZINI, "kuran")
os.makedirs(KURAN_DIZINI, exist_ok=True)
AYAR_DOSYASI = os.path.join(VERI_DIZINI, "ayarlar.json")

DIYANET = "https://ezanvakti.emushaf.net"
KURAN_API = "https://api.alquran.cloud/v1"
KIRAAT_URL = "https://cdn.islamic.network/quran/audio/128/ar.alafasy/{}.mp3"
KONUM_API = "http://ip-api.com/json/?fields=status,country,countryCode,regionName,city,lat,lon"
HARITA_API = "https://nominatim.openstreetmap.org/search"
TOPLAM_AYET = 6236
KABE = (21.4225, 39.8262)
BESMELE_UTHMANI = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ "
BESMELE = "بِسْمِ اللّٰهِ الرَّحْمٰنِ الرَّحِيمِ"

DILLER = [("tr", "Türkçe"), ("en", "English"), ("de", "Deutsch"), ("ru", "Русский"), ("ar", "العربية")]
MEAL_EDISYON = {"tr": "tr.diyanet", "en": "en.sahih", "de": "de.aburida", "ru": "ru.kuliev", "ar": None}
DIL = "tr"


def t(metin):
    """Arayüz çevirisi: Türkçe metin anahtardır, seçili dilde karşılığı döner."""
    if DIL == "tr":
        return metin
    return diller.CEVIRI.get(DIL, {}).get(metin, metin)


def dil_ayarla(kod):
    global DIL
    DIL = kod if kod in dict(DILLER) else "tr"


def yerel():
    return QLocale({"tr": "tr_TR", "en": "en_US", "de": "de_DE", "ru": "ru_RU", "ar": "ar_SA"}[DIL])


VAKIT_ANAHTAR = ["Imsak", "Gunes", "Ogle", "Ikindi", "Aksam", "Yatsi"]
_VAKIT_TR = {"Imsak": "İmsak", "Gunes": "Güneş", "Ogle": "Öğle", "Ikindi": "İkindi", "Aksam": "Akşam", "Yatsi": "Yatsı"}


def vakit_ad(anahtar):
    return t(_VAKIT_TR[anahtar])


def bildirim_metni(anahtar):
    return t({
        "Imsak": "İmsak vakti girdi. Sahur sona erdi, sabah namazı vakti başladı.",
        "Gunes": "Güneş doğdu. Sabah namazı vakti sona erdi.",
        "Ogle": "Öğle namazı vakti girdi.",
        "Ikindi": "İkindi namazı vakti girdi.",
        "Aksam": "Akşam namazı vakti girdi.",
        "Yatsi": "Yatsı namazı vakti girdi.",
    }[anahtar])


HICRI_AYLAR_TR = ["Muharrem", "Safer", "Rebiülevvel", "Rebiülahir", "Cemaziyelevvel", "Cemaziyelahir",
                  "Recep", "Şaban", "Ramazan", "Şevval", "Zilkade", "Zilhicce"]

# Diyanet İşleri Başkanlığı dini günler takvimi (kandil tarihi = kandil gecesinin başladığı akşam)
DINI_GUNLER = [
    ("2026-12-10", "Üç Ayların Başlangıcı"),
    ("2026-12-10", "Regaip Kandili"),
    ("2027-01-04", "Miraç Kandili"),
    ("2027-01-22", "Berat Kandili"),
    ("2027-02-08", "Ramazan Başlangıcı"),
    ("2027-03-05", "Kadir Gecesi"),
    ("2027-03-08", "Ramazan Bayramı Arefesi"),
    ("2027-03-09", "Ramazan Bayramı 1. Gün"),
    ("2027-03-10", "Ramazan Bayramı 2. Gün"),
    ("2027-03-11", "Ramazan Bayramı 3. Gün"),
    ("2027-05-15", "Kurban Bayramı Arefesi"),
    ("2027-05-16", "Kurban Bayramı 1. Gün"),
    ("2027-05-17", "Kurban Bayramı 2. Gün"),
    ("2027-05-18", "Kurban Bayramı 3. Gün"),
    ("2027-05-19", "Kurban Bayramı 4. Gün"),
    ("2027-06-06", "Hicri Yılbaşı (1449)"),
    ("2027-06-15", "Aşure Günü"),
    ("2027-08-13", "Mevlid Kandili"),
    ("2027-11-29", "Üç Ayların Başlangıcı"),
    ("2027-12-02", "Regaip Kandili"),
    ("2027-12-24", "Miraç Kandili"),
]


def dini_ad(ad):
    """Türkçe dini gün adını seçili dile çevirir ('Kurban Bayramı 2. Gün', 'Hicri Yılbaşı (1449)' dahil)."""
    m = re.match(r"^(.*) (\d)\. Gün$", ad)
    if m:
        return t(m.group(1) + " {n}. Gün").format(n=m.group(2))
    m = re.match(r"^Hicri Yılbaşı \((\d+)\)$", ad)
    if m:
        return t("Hicri Yılbaşı ({yil})").format(yil=m.group(1))
    return t(ad)


SURELER = [
    "Fâtiha", "Bakara", "Âl-i İmrân", "Nisâ", "Mâide", "En'âm", "A'râf", "Enfâl", "Tevbe", "Yûnus",
    "Hûd", "Yûsuf", "Ra'd", "İbrâhîm", "Hicr", "Nahl", "İsrâ", "Kehf", "Meryem", "Tâhâ",
    "Enbiyâ", "Hac", "Mü'minûn", "Nûr", "Furkân", "Şuarâ", "Neml", "Kasas", "Ankebût", "Rûm",
    "Lokmân", "Secde", "Ahzâb", "Sebe'", "Fâtır", "Yâsîn", "Sâffât", "Sâd", "Zümer", "Mü'min",
    "Fussilet", "Şûrâ", "Zuhruf", "Duhân", "Câsiye", "Ahkâf", "Muhammed", "Fetih", "Hucurât", "Kâf",
    "Zâriyât", "Tûr", "Necm", "Kamer", "Rahmân", "Vâkıa", "Hadîd", "Mücâdele", "Haşr", "Mümtehine",
    "Saf", "Cuma", "Münâfikûn", "Tegâbün", "Talâk", "Tahrîm", "Mülk", "Kalem", "Hâkka", "Meâric",
    "Nûh", "Cin", "Müzzemmil", "Müddessir", "Kıyâme", "İnsân", "Mürselât", "Nebe'", "Nâziât", "Abese",
    "Tekvîr", "İnfitâr", "Mutaffifîn", "İnşikâk", "Bürûc", "Târık", "A'lâ", "Gâşiye", "Fecr", "Beled",
    "Şems", "Leyl", "Duhâ", "İnşirâh", "Tîn", "Alak", "Kadir", "Beyyine", "Zilzâl", "Âdiyât",
    "Kâria", "Tekâsür", "Asr", "Hümeze", "Fîl", "Kureyş", "Mâûn", "Kevser", "Kâfirûn", "Nasr",
    "Tebbet", "İhlâs", "Felak", "Nâs",
]
AYET_SAYILARI = [
    7, 286, 200, 176, 120, 165, 206, 75, 129, 109, 123, 111, 43, 52, 99, 128, 111, 110, 98, 135,
    112, 78, 118, 64, 77, 227, 93, 88, 69, 60, 34, 30, 73, 54, 45, 83, 182, 88, 75, 85,
    54, 53, 89, 59, 37, 35, 38, 29, 18, 45, 60, 49, 62, 55, 78, 96, 29, 22, 24, 13,
    14, 11, 11, 18, 12, 12, 30, 52, 52, 44, 28, 28, 20, 56, 40, 31, 50, 40, 46, 42,
    29, 19, 36, 25, 22, 17, 19, 26, 30, 20, 15, 21, 11, 8, 8, 19, 5, 8, 8, 11,
    11, 8, 3, 9, 5, 4, 7, 3, 6, 3, 5, 4, 5, 6,
]

ESMAUL_HUSNA = [
    ("Allah", "الله", "Eşi ve benzeri olmayan, bütün noksan sıfatlardan uzak tek ilah"),
    ("Er-Rahmân", "الرحمن", "Dünyada bütün yaratılmışlara merhamet eden"),
    ("Er-Rahîm", "الرحيم", "Ahirette müminlere sonsuz rahmet eden"),
    ("El-Melik", "الملك", "Mülkün ve bütün kâinatın sahibi"),
    ("El-Kuddûs", "القدوس", "Her türlü eksiklikten uzak, tertemiz"),
    ("Es-Selâm", "السلام", "Kullarını tehlikelerden selamete çıkaran"),
    ("El-Mü'min", "المؤمن", "Güven veren, kalplere iman nuru veren"),
    ("El-Müheymin", "المهيمن", "Her şeyi görüp gözeten"),
    ("El-Azîz", "العزيز", "İzzet sahibi, her şeye galip olan"),
    ("El-Cebbâr", "الجبار", "Dilediğini yaptırmaya gücü yeten"),
    ("El-Mütekebbir", "المتكبر", "Büyüklükte eşi olmayan"),
    ("El-Hâlık", "الخالق", "Yaratan, yoktan var eden"),
    ("El-Bâri'", "البارئ", "Her şeyi kusursuz ve uyumlu yaratan"),
    ("El-Musavvir", "المصور", "Her şeye bir şekil veren"),
    ("El-Gaffâr", "الغفار", "Günahları çokça örten ve bağışlayan"),
    ("El-Kahhâr", "القهار", "Her şeye, her istediğini yapacak surette galip olan"),
    ("El-Vehhâb", "الوهاب", "Karşılıksız, bol bol nimet veren"),
    ("Er-Rezzâk", "الرزاق", "Bütün yaratılmışların rızkını veren"),
    ("El-Fettâh", "الفتاح", "Her türlü darlığı açan, hayır kapılarını açan"),
    ("El-Alîm", "العليم", "Gizli açık her şeyi en iyi bilen"),
    ("El-Kâbıd", "القابض", "Dilediğine darlık veren"),
    ("El-Bâsıt", "الباسط", "Dilediğine bolluk veren"),
    ("El-Hâfıd", "الخافض", "Dilediğini alçaltan"),
    ("Er-Râfi'", "الرافع", "Dilediğini yükselten"),
    ("El-Muizz", "المعز", "Dilediğine izzet ve şeref veren"),
    ("El-Müzill", "المذل", "Dilediğini zillete düşüren"),
    ("Es-Semî'", "السميع", "Her şeyi işiten"),
    ("El-Basîr", "البصير", "Her şeyi gören"),
    ("El-Hakem", "الحكم", "Mutlak hakim, hakkı batıldan ayıran"),
    ("El-Adl", "العدل", "Mutlak adaletli"),
    ("El-Latîf", "اللطيف", "Lütuf ve ihsan sahibi, en ince işleri bilen"),
    ("El-Habîr", "الخبير", "Her şeyin iç yüzünden haberdar olan"),
    ("El-Halîm", "الحليم", "Cezalandırmada acele etmeyen, yumuşak davranan"),
    ("El-Azîm", "العظيم", "Büyüklükte benzeri olmayan, pek yüce"),
    ("El-Gafûr", "الغفور", "Affı ve mağfireti bol olan"),
    ("Eş-Şekûr", "الشكور", "Az amele çok sevap veren"),
    ("El-Aliyy", "العلي", "Yüceler yücesi"),
    ("El-Kebîr", "الكبير", "Büyüklükte benzeri olmayan"),
    ("El-Hafîz", "الحفيظ", "Her şeyi koruyup gözeten"),
    ("El-Mukît", "المقيت", "Her yaratılmışın gıdasını veren"),
    ("El-Hasîb", "الحسيب", "Kullarının hesabını en iyi gören"),
    ("El-Celîl", "الجليل", "Celal ve azamet sahibi"),
    ("El-Kerîm", "الكريم", "Pek cömert, ikramı bol"),
    ("Er-Rakîb", "الرقيب", "Bütün varlıkları gözetleyen"),
    ("El-Mucîb", "المجيب", "Duaları kabul eden"),
    ("El-Vâsi'", "الواسع", "Rahmeti ve ilmi her şeyi kuşatan"),
    ("El-Hakîm", "الحكيم", "Her işi hikmetli olan"),
    ("El-Vedûd", "الودود", "Kullarını seven, sevilmeye layık olan"),
    ("El-Mecîd", "المجيد", "Şanı ve şerefi pek yüce"),
    ("El-Bâis", "الباعث", "Ölüleri dirilten"),
    ("Eş-Şehîd", "الشهيد", "Her zaman her yerde hazır ve nazır"),
    ("El-Hakk", "الحق", "Varlığı hiç değişmeden duran, gerçek ilah"),
    ("El-Vekîl", "الوكيل", "Kendisine tevekkül edilen"),
    ("El-Kaviyy", "القوي", "Kuvvetli, pek güçlü"),
    ("El-Metîn", "المتين", "Çok sağlam"),
    ("El-Veliyy", "الولي", "İnananların dostu ve yardımcısı"),
    ("El-Hamîd", "الحميد", "Her türlü övgüye layık olan"),
    ("El-Muhsî", "المحصي", "Her şeyin sayısını bilen"),
    ("El-Mübdi'", "المبدئ", "Maddesiz ve örneksiz yaratan"),
    ("El-Muîd", "المعيد", "Yarattıklarını yok edip tekrar dirilten"),
    ("El-Muhyî", "المحيي", "Can veren, hayat bahşeden"),
    ("El-Mümît", "المميت", "Ölümü yaratan"),
    ("El-Hayy", "الحي", "Diri, ezeli ve ebedi hayat sahibi"),
    ("El-Kayyûm", "القيوم", "Her şeyi ayakta tutan"),
    ("El-Vâcid", "الواجد", "İstediği her şeyi bulan"),
    ("El-Mâcid", "الماجد", "Kadri ve şanı büyük, keremi bol"),
    ("El-Vâhid", "الواحد", "Zatında, sıfatlarında ve fiillerinde tek"),
    ("Es-Samed", "الصمد", "Hiçbir şeye muhtaç olmayan, her şeyin O'na muhtaç olduğu"),
    ("El-Kâdir", "القادر", "Dilediğini dilediği gibi yaratmaya gücü yeten"),
    ("El-Muktedir", "المقتدر", "Kudret sahipleri üzerinde dilediği gibi tasarruf eden"),
    ("El-Mukaddim", "المقدم", "Dilediğini öne alan"),
    ("El-Muahhir", "المؤخر", "Dilediğini geriye bırakan"),
    ("El-Evvel", "الأول", "Varlığının başlangıcı olmayan"),
    ("El-Âhir", "الآخر", "Varlığının sonu olmayan"),
    ("Ez-Zâhir", "الظاهر", "Varlığı açık, delilleri apaçık"),
    ("El-Bâtın", "الباطن", "Zatının mahiyeti akıllarca idrak edilemeyen"),
    ("El-Vâlî", "الوالي", "Bütün kâinatı idare eden"),
    ("El-Müteâlî", "المتعالي", "Son derece yüce"),
    ("El-Berr", "البر", "İyiliği ve ihsanı bol"),
    ("Et-Tevvâb", "التواب", "Tövbeleri kabul eden"),
    ("El-Müntekım", "المنتقم", "Suçluları adaletle cezalandıran"),
    ("El-Afüvv", "العفو", "Affı çok olan"),
    ("Er-Raûf", "الرؤوف", "Çok şefkatli"),
    ("Mâlikü'l-Mülk", "مالك الملك", "Mülkün ebedi sahibi"),
    ("Zü'l-Celâli ve'l-İkrâm", "ذو الجلال والإكرام", "Azamet ve ikram sahibi"),
    ("El-Muksit", "المقسط", "Bütün işlerini denk ve adaletle yapan"),
    ("El-Câmi'", "الجامع", "Dilediğini dilediği yerde bir araya getiren"),
    ("El-Ganiyy", "الغني", "Hiçbir şeye muhtaç olmayan"),
    ("El-Mugnî", "المغني", "Dilediğini zengin eden"),
    ("El-Mâni'", "المانع", "Dilemediği şeye engel olan"),
    ("Ed-Dârr", "الضار", "Elem ve zarar verenleri yaratan"),
    ("En-Nâfi'", "النافع", "Fayda veren şeyleri yaratan"),
    ("En-Nûr", "النور", "Alemleri nurlandıran"),
    ("El-Hâdî", "الهادي", "Hidayet veren"),
    ("El-Bedî'", "البديع", "Eşi benzeri olmayan güzellikte yaratan"),
    ("El-Bâkî", "الباقي", "Varlığının sonu olmayan, ebedi"),
    ("El-Vâris", "الوارث", "Her şeyin asıl sahibi"),
    ("Er-Reşîd", "الرشيد", "İrşada muhtaç olmayan, doğru yolu gösteren"),
    ("Es-Sabûr", "الصبور", "Çok sabırlı"),
]


def esma_anlam(i):
    """Türkçe'de Türkçe anlam; diğer dillerde İngilizce anlam (diller.ESMA_EN)."""
    if DIL == "tr":
        return ESMAUL_HUSNA[i][2]
    if DIL == "ar":
        return ""
    return diller.ESMA_EN[i]


ZIKIRLER = [
    ("Sübhânallah", "سُبْحَانَ اللّٰهِ", "Allah'ı her türlü eksiklikten tenzih ederim"),
    ("Elhamdülillâh", "اَلْحَمْدُ لِلّٰهِ", "Hamd Allah'a mahsustur"),
    ("Allâhu Ekber", "اَللّٰهُ اَكْبَرُ", "Allah en büyüktür"),
    ("Lâ ilâhe illallâh", "لَا اِلٰهَ اِلَّا اللّٰهُ", "Allah'tan başka ilah yoktur"),
    ("Estağfirullâh", "اَسْتَغْفِرُ اللّٰهَ", "Allah'tan bağışlanma dilerim"),
    ("Salavât", "اَللّٰهُمَّ صَلِّ عَلٰى مُحَمَّدٍ", "Allah'ım, Muhammed'e salât eyle"),
    ("Lâ havle velâ kuvvete illâ billâh", "لَا حَوْلَ وَلَا قُوَّةَ اِلَّا بِاللّٰهِ",
     "Güç ve kuvvet ancak Allah'ındır"),
    ("Sübhânallâhi ve bihamdihî", "سُبْحَانَ اللّٰهِ وَبِحَمْدِهِ", "Allah'ı hamd ile tesbih ederim"),
    ("Sübhânallâhi'l-azîm", "سُبْحَانَ اللّٰهِ الْعَظِيمِ", "Yüce Allah'ı her türlü eksiklikten tenzih ederim"),
    ("Hasbünallâh", "حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ", "Allah bize yeter, O ne güzel vekildir"),
    ("Yûnus duası", "لَا اِلٰهَ اِلَّا اَنْتَ سُبْحَانَكَ اِنِّي كُنْتُ مِنَ الظَّالِمِينَ",
     "Senden başka ilah yoktur, Seni tenzih ederim; ben gerçekten zalimlerden oldum"),
]

# Zikirlerin Türkçe okunuşu (mobilde Arapçanın altında gösterilir)
ZIKIR_OKUNUS = {
    "Sübhânallah": "Sübhânallâh",
    "Elhamdülillâh": "Elhamdülillâh",
    "Allâhu Ekber": "Allâhu ekber",
    "Lâ ilâhe illallâh": "Lâ ilâhe illallâh",
    "Estağfirullâh": "Estağfirullâh",
    "Salavât": "Allâhümme salli alâ Muhammed",
    "Lâ havle velâ kuvvete illâ billâh": "Lâ havle ve lâ kuvvete illâ billâh",
    "Sübhânallâhi ve bihamdihî": "Sübhânallâhi ve bihamdihî",
    "Sübhânallâhi'l-azîm": "Sübhânallâhi'l-azîm",
    "Hasbünallâh": "Hasbünallâhu ve ni'me'l-vekîl",
    "Yûnus duası": "Lâ ilâhe illâ ente sübhâneke innî küntü mine'z-zâlimîn",
}

VARSAYILAN_AYAR = {
    "dil": "",
    "ulke_id": "2", "ulke_adi": "TÜRKİYE",
    "sehir_id": "", "sehir_adi": "",
    "ilce_id": "", "ilce_adi": "",
    "gorunen_ad": "",
    "koordinat": None,
    "bildirim": {k: True for k in VAKIT_ANAHTAR},
    "sesler": {k: "" for k in VAKIT_ANAHTAR},     # "" = Windows bildirim sesi
    "on_uyari_aktif": True,
    "on_uyari_dk": 15,
    "cuma_aktif": True,
    "cuma_dk": 45,
    "dini_bildirim": True,
    "dini_bildirim_son": "",
    "kapali_bildirim": True,
    "widget_acik": True,
    "widget_ustte": True,
    "widget_kucuk": False,
    "widget_boyut": "normal",
    "zikir_widget_acik": False,
    "zikir_sayi": 0,
    "zikir_konum": None,
    "widget_saydamlik": 100,
    "widget_konum": None,
    "baslangicta_ac": False,
    "guncelleme_denetle": True,
    "atlanan_surum": "",
    "tepsi_bilgisi_gosterildi": False,
    "gunun_ayeti": None,
    "zikir": {},
    "zikir_secili": 0,
    "zikir_hedef": 33,
    "kuran_son": {"sure": 1, "ayet": 1},
    "kuran_yazi": 30,
    "kuran_meal": True,
}


# ──────────────────────────────────────────────────────────────
#  Yardımcılar
# ──────────────────────────────────────────────────────────────
def ayar_yukle():
    ayar = json.loads(json.dumps(VARSAYILAN_AYAR))
    try:
        with open(AYAR_DOSYASI, encoding="utf-8") as f:
            kayit = json.load(f)
        for k, v in kayit.items():
            if isinstance(v, dict) and isinstance(ayar.get(k), dict):
                ayar[k].update(v)
            else:
                ayar[k] = v
    except Exception:
        pass
    if not ayar.get("dil"):
        sistem = QLocale.system().name()[:2]
        ayar["dil"] = sistem if sistem in dict(DILLER) else "tr"
    return ayar


def ayar_kaydet(ayar):
    try:
        with open(AYAR_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(ayar, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Ayar kaydedilemedi:", e)


_TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")
_ARAP_RAKAM = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def sadelestir(s):
    """Karşılaştırma için: Türkçe harfleri sadeleştir, büyük harf, boşluksuz."""
    return (s or "").translate(_TR_ASCII).upper().replace(" ", "").replace("-", "").strip()


def tr_baslik(s):
    """'SİNCAN' -> 'Sincan', 'ISPARTA' -> 'Isparta'"""
    kelimeler = []
    for w in (s or "").replace("I", "ı").replace("İ", "i").lower().split():
        ilk = w[:1]
        ilk = {"i": "İ", "ı": "I"}.get(ilk, ilk.upper())
        kelimeler.append(ilk + w[1:])
    return " ".join(kelimeler)


def sure_yaz(td):
    s = max(int(td.total_seconds()), 0)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def miladi_yaz(gun, gun_adi_ile=True):
    return yerel().toString(QDate(gun.year, gun.month, gun.day),
                            "d MMMM yyyy, dddd" if gun_adi_ile else "d MMMM yyyy")


def gun_adi(gun):
    return yerel().toString(QDate(gun.year, gun.month, gun.day), "dddd")


def windows_bildirim_sesi():
    if winsound:
        try:
            winsound.PlaySound("SystemNotification", winsound.SND_ALIAS | winsound.SND_ASYNC)
            return
        except Exception:
            pass
    if IS_MAC:
        try:
            subprocess.Popen(["afplay", "/System/Library/Sounds/Glass.aiff"])
            return
        except Exception:
            pass
    QApplication.beep()


def surum_tuple(s):
    return tuple(int(x) for x in re.findall(r"\d+", s or "")[:3]) or (0,)


def sure_adi(no, bilgi=None):
    if DIL == "tr" or not bilgi:
        return SURELER[no - 1]
    if DIL == "ar":
        ad = bilgi.get("name", SURELER[no - 1])
        parca = ad.split(" ", 1)
        return parca[1] if len(parca) == 2 and parca[0] in ("سُورَةُ", "سورة") else ad
    return bilgi.get("englishName", SURELER[no - 1])


# ──────────────────────────────────────────────────────────────
#  İnternet: Diyanet vakitleri, Kur'an, konum, güncelleme
# ──────────────────────────────────────────────────────────────
OTURUM = requests.Session()
OTURUM.headers["User-Agent"] = f"ArifEserEzanVakti/{SURUM} (Windows; github.com/{GITHUB_REPO})"


def api_json(url, **kw):
    r = OTURUM.get(url, timeout=15, **kw)
    r.raise_for_status()
    return r.json()


HAVA_KODLARI = {
    0: ("Açık", "☀️"), 1: ("Çoğunlukla açık", "🌤️"), 2: ("Parçalı bulutlu", "⛅"), 3: ("Kapalı", "☁️"),
    45: ("Sisli", "🌫️"), 48: ("Sisli", "🌫️"), 51: ("Çiseleyen", "🌦️"), 53: ("Çiseleyen", "🌦️"),
    55: ("Çiseleyen", "🌦️"), 56: ("Donan çisenti", "🌧️"), 57: ("Donan çisenti", "🌧️"),
    61: ("Hafif yağmur", "🌦️"), 63: ("Yağmurlu", "🌧️"), 65: ("Şiddetli yağmur", "🌧️"),
    66: ("Donan yağmur", "🌧️"), 67: ("Donan yağmur", "🌧️"), 71: ("Hafif kar", "🌨️"),
    73: ("Karlı", "🌨️"), 75: ("Yoğun kar", "❄️"), 77: ("Kar taneleri", "❄️"),
    80: ("Sağanak", "🌦️"), 81: ("Sağanak", "🌧️"), 82: ("Şiddetli sağanak", "⛈️"),
    85: ("Kar sağanağı", "🌨️"), 86: ("Kar sağanağı", "🌨️"), 95: ("Gök gürültülü", "⛈️"),
    96: ("Dolulu fırtına", "⛈️"), 99: ("Dolulu fırtına", "⛈️"),
}


def hava_getir(lat, lon):
    """Open-Meteo'dan anlık hava durumu (anahtar gerektirmez)."""
    d = api_json("https://api.open-meteo.com/v1/forecast", params={
        "latitude": lat, "longitude": lon, "current": "temperature_2m,weather_code",
        "timezone": "Europe/Istanbul"})
    c = d["current"]
    ad, simge = HAVA_KODLARI.get(int(c.get("weather_code", 0)), ("", "🌡️"))
    return {"sicaklik": round(float(c["temperature_2m"])), "aciklama": t(ad), "simge": simge}


def hava_tam(ayar):
    """İlçe adını koordinata çevirir (kayıtlıysa onu kullanır), sonra hava durumunu alır."""
    k = ayar.get("hava_koord") or {}
    if not (k.get("ilce") == ayar.get("ilce_id") and "lat" in k):
        sorgu = f"{ayar.get('ilce_adi') or ''}, Türkiye"
        d = api_json(HARITA_API, params={"q": sorgu, "format": "json", "limit": 1, "accept-language": "tr"})
        if not d:
            raise RuntimeError("konum bulunamadı")
        k = {"ilce": ayar.get("ilce_id"), "lat": float(d[0]["lat"]), "lon": float(d[0]["lon"])}
    return {"koord": k, "hava": hava_getir(k["lat"], k["lon"])}


def ulkeleri_getir():
    return api_json(f"{DIYANET}/ulkeler")


def sehirleri_getir(ulke_id):
    return api_json(f"{DIYANET}/sehirler/{ulke_id}")


def ilceleri_getir(sehir_id):
    return api_json(f"{DIYANET}/ilceler/{sehir_id}")


def _onbellek_yolu(ilce_id):
    return os.path.join(VERI_DIZINI, f"vakitler_{ilce_id}.json")


def vakitleri_getir(ilce_id):
    """Diyanet'ten ~30 günlük vakitleri çeker ve diske kaydeder (internetsiz kullanım için)."""
    veri = api_json(f"{DIYANET}/vakitler/{ilce_id}")
    if not isinstance(veri, list) or not veri:
        raise RuntimeError("Diyanet boş veri döndürdü")
    with open(_onbellek_yolu(ilce_id), "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False)
    return veri


def onbellekten_vakitler(ilce_id):
    try:
        with open(_onbellek_yolu(ilce_id), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def tarih_coz(s):
    s = (s or "")[:10]
    for bicim in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(s, bicim).date()
        except ValueError:
            pass
    return None


def gun_kaydi(liste, gun):
    for k in liste:
        if tarih_coz(k.get("MiladiTarihKisa")) == gun:
            return k
    return None


def hicri_coz(kayit):
    """Diyanet kaydından (gün, ay, yıl). Ör: 4 Recep 1448 -> (4, 7, 1448)"""
    if not kayit:
        return None
    try:
        g, a, y = (int(x) for x in str(kayit.get("HicriTarihKisa", "")).split("."))
        if 1 <= a <= 12:
            return g, a, y
    except Exception:
        pass
    parca = str(kayit.get("HicriTarihUzun", "")).split()
    if len(parca) >= 3:
        aylar = [sadelestir(a) for a in HICRI_AYLAR_TR]
        ay = sadelestir(parca[1])
        if ay in aylar:
            try:
                return int(parca[0]), aylar.index(ay) + 1, int(parca[2])
            except ValueError:
                pass
    return None


def hicri_metin(kayit):
    if not kayit:
        return ""
    if DIL == "tr":
        return kayit.get("HicriTarihUzun", "")
    h = hicri_coz(kayit)
    if not h:
        return kayit.get("HicriTarihUzun", "")
    metin = f"{h[0]} {diller.HICRI_AYLAR[DIL][h[1] - 1]} {h[2]}"
    return metin.translate(_ARAP_RAKAM) if DIL == "ar" else metin


def gun_saatleri(kayit, gun):
    saatler = {}
    if not kayit:
        return saatler
    for anahtar in VAKIT_ANAHTAR:
        try:
            s, d = map(int, kayit[anahtar].split(":"))
            saatler[anahtar] = dt.datetime.combine(gun, dt.time(s, d))
        except Exception:
            pass
    return saatler


def vakit_durumu(liste, simdi, anahtarlar=None):
    """(önceki, sonraki) -> her biri (anahtar, datetime) ya da None"""
    olaylar = []
    for fark in (-1, 0, 1, 2):
        gun = simdi.date() + dt.timedelta(days=fark)
        for a, z in gun_saatleri(gun_kaydi(liste, gun), gun).items():
            if anahtarlar is None or a in anahtarlar:
                olaylar.append((a, z))
    olaylar.sort(key=lambda x: x[1])
    onceki = sonraki = None
    for anahtar, zaman in olaylar:
        if zaman <= simdi:
            onceki = (anahtar, zaman)
        else:
            sonraki = (anahtar, zaman)
            break
    return onceki, sonraki


def dini_gunler(gun, liste=None):
    """O tarihin dini gün adları (Türkçe). Önce Diyanet takvimi, yoksa Diyanet'in hicri tarihinden hesap."""
    adlar = [ad for tarih, ad in DINI_GUNLER if tarih == gun.isoformat()]
    if adlar or not liste:
        return adlar
    h = hicri_coz(gun_kaydi(liste, gun))
    if not h:
        return adlar
    g, a, _ = h
    kural = {(7, 1): "Üç Ayların Başlangıcı", (7, 26): "Miraç Kandili", (8, 14): "Berat Kandili",
             (9, 1): "Ramazan Başlangıcı", (9, 26): "Kadir Gecesi", (12, 9): "Kurban Bayramı Arefesi",
             (1, 10): "Aşure Günü", (3, 11): "Mevlid Kandili"}
    if (a, g) in kural:
        adlar.append(kural[(a, g)])
    if (a, g) == (1, 1):
        adlar.append(f"Hicri Yılbaşı ({h[2]})")
    if a == 7 and g <= 6 and gun.weekday() == 3:
        adlar.append("Regaip Kandili")
    if a == 10 and g <= 3:
        adlar.append(f"Ramazan Bayramı {g}. Gün")
    if a == 12 and 10 <= g <= 13:
        adlar.append(f"Kurban Bayramı {g - 9}. Gün")
    if a == 9:
        yarin = hicri_coz(gun_kaydi(liste, gun + dt.timedelta(days=1)))
        if yarin and yarin[1] == 10:
            adlar.append("Ramazan Bayramı Arefesi")
    return adlar


def ayet_getir(numara, edisyon):
    edisyonlar = "quran-uthmani" + (f",{edisyon}" if edisyon else "")
    veri = api_json(f"{KURAN_API}/ayah/{numara}/editions/{edisyonlar}")["data"]
    if isinstance(veri, dict):
        veri = [veri]
    arapca = veri[0]
    meal = veri[1] if len(veri) > 1 else None
    return {
        "numara": numara,
        "arapca": arapca["text"],
        "meal": meal["text"] if meal else "",
        "meal_adi": meal["edition"]["name"] if meal else "",
        "edisyon": edisyon or "",
        "sure_no": arapca["surah"]["number"],
        "sure_bilgi": {"name": arapca["surah"]["name"], "englishName": arapca["surah"]["englishName"]},
        "ayet_no": arapca["numberInSurah"],
    }


def sure_listesi_getir():
    yol = os.path.join(KURAN_DIZINI, "sureler.json")
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        pass
    veri = api_json(f"{KURAN_API}/surah")["data"]
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False)
    return veri


def sure_getir(no, edisyon):
    """Sureyi Arapça + meal olarak getirir; diske kaydeder (sonra internetsiz okunur)."""
    yol = os.path.join(KURAN_DIZINI, f"{no}_{edisyon or 'ar'}.json")
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        pass
    edisyonlar = "quran-uthmani" + (f",{edisyon}" if edisyon else "")
    veri = api_json(f"{KURAN_API}/surah/{no}/editions/{edisyonlar}")["data"]
    if isinstance(veri, dict):
        veri = [veri]
    ar = veri[0]
    ml = veri[1] if len(veri) > 1 else None
    sonuc = {
        "no": no,
        "ad_ar": ar["name"],
        "ad_en": ar["englishName"],
        "tur": ar.get("revelationType", ""),
        "meal_adi": ml["edition"]["name"] if ml else "",
        "ayetler": [{"numara": a["number"], "no": a["numberInSurah"], "arapca": a["text"],
                     "meal": ml["ayahs"][i]["text"] if ml else ""} for i, a in enumerate(ar["ayahs"])],
    }
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False)
    return sonuc


def konum_bul():
    """İnternet bağlantısından (IP) konumu bulur ve Diyanet'in ülke/il/ilçe listesiyle eşleştirir."""
    ip = OTURUM.get(KONUM_API, timeout=10).json()
    if ip.get("status") != "success":
        raise RuntimeError("Konum bulunamadı")

    ulkeler = ulkeleri_getir()
    if ip.get("countryCode") == "TR":
        ulke = next((u for u in ulkeler if str(u["UlkeID"]) == "2"), None)
    else:
        hedef = sadelestir(ip.get("country"))
        ulke = next((u for u in ulkeler if hedef in (sadelestir(u.get("UlkeAdiEn")),
                                                     sadelestir(u.get("UlkeAdi")))), None)
    if not ulke:
        raise RuntimeError(f"Ülke eşleşmedi: {ip.get('country')}")

    sehirler = sehirleri_getir(ulke["UlkeID"])
    adaylar = [sadelestir(ip.get("regionName")), sadelestir(ip.get("city"))]
    sehir = next((s for a in adaylar for s in sehirler
                  if a and a in (sadelestir(s.get("SehirAdiEn")), sadelestir(s.get("SehirAdi")))), None)
    sehir = sehir or sehirler[0]

    ilceler = ilceleri_getir(sehir["SehirID"])
    adaylar = [sadelestir(ip.get("city")), sadelestir(sehir.get("SehirAdi")), sadelestir(sehir.get("SehirAdiEn"))]
    ilce = next((i for a in adaylar for i in ilceler
                 if a and a in (sadelestir(i.get("IlceAdiEn")), sadelestir(i.get("IlceAdi")))), None)
    ilce = ilce or ilceler[0]

    sonuc = {
        "ulke_id": str(ulke["UlkeID"]), "ulke_adi": ulke["UlkeAdi"],
        "sehir_id": str(sehir["SehirID"]), "sehir_adi": sehir["SehirAdi"],
        "ilce_id": str(ilce["IlceID"]), "ilce_adi": ilce["IlceAdi"],
    }
    sehir_ici = ip.get("city") or ""
    if sehir_ici and sadelestir(sehir_ici) not in (sadelestir(ilce["IlceAdi"]), sadelestir(ilce.get("IlceAdiEn"))):
        sonuc["gorunen_ad"] = sehir_ici
    return sonuc


def koordinat_bul(sorgu):
    """Kıble için enlem/boylam: önce haritadan (OpenStreetMap), olmazsa internet konumundan."""
    try:
        d = api_json(HARITA_API, params={"q": sorgu, "format": "json", "limit": 1, "accept-language": "tr"})
        if d:
            return {"lat": float(d[0]["lat"]), "lon": float(d[0]["lon"]), "sorgu": sorgu}
    except Exception:
        pass
    ip = OTURUM.get(KONUM_API, timeout=10).json()
    if ip.get("status") == "success":
        return {"lat": float(ip["lat"]), "lon": float(ip["lon"]), "sorgu": sorgu}
    raise RuntimeError("Koordinat bulunamadı")


def kible_acisi(lat, lon):
    f1, f2 = math.radians(lat), math.radians(KABE[0])
    dl = math.radians(KABE[1] - lon)
    a = math.degrees(math.atan2(math.sin(dl), math.cos(f1) * math.tan(f2) - math.sin(f1) * math.cos(dl)))
    return (a + 360) % 360


def kabe_mesafesi(lat, lon):
    f1, f2 = math.radians(lat), math.radians(KABE[0])
    df, dl = f2 - f1, math.radians(KABE[1] - lon)
    a = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def yon_adi(aci):
    yonler = ["Kuzey", "Kuzeydoğu", "Doğu", "Güneydoğu", "Güney", "Güneybatı", "Batı", "Kuzeybatı"]
    return t(yonler[int((aci + 22.5) // 45) % 8])


def son_surumu_getir():
    r = OTURUM.get(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest", timeout=10)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    d = r.json()
    uzanti = ".exe" if IS_WIN else (".dmg" if IS_MAC else None)
    dosya = next((a for a in d.get("assets", []) if uzanti and a["name"].lower().endswith(uzanti)), None)
    return {"surum": d.get("tag_name", ""), "notlar": d.get("body") or "",
            "dosya": dosya["browser_download_url"] if dosya else None,
            "dosya_adi": dosya["name"] if dosya else "", "boyut": dosya["size"] if dosya else 0,
            "sayfa": d.get("html_url", f"https://github.com/{GITHUB_REPO}/releases")}


def dosya_indir(url, hedef):
    with OTURUM.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(hedef, "wb") as f:
            for parca in r.iter_content(1 << 16):
                f.write(parca)
    return hedef


# ──────────────────────────────────────────────────────────────
#  Arka plan işleri (arayüz donmasın diye)
# ──────────────────────────────────────────────────────────────
class _Sinyal(QObject):
    bitti = Signal(object)
    hata = Signal(str)


class _Is(QRunnable):
    def __init__(self, fn, args):
        super().__init__()
        self.fn, self.args = fn, args
        self.sinyal = _Sinyal()

    def run(self):
        try:
            sonuc = self.fn(*self.args)
        except Exception as e:
            self.sinyal.hata.emit(str(e))
        else:
            self.sinyal.bitti.emit(sonuc)


_aktif_isler = set()


def arkaplanda(fn, *args, bitti=None, hata=None):
    is_ = _Is(fn, args)
    is_.setAutoDelete(False)
    _aktif_isler.add(is_)
    if bitti:
        is_.sinyal.bitti.connect(bitti)
    if hata:
        is_.sinyal.hata.connect(hata)
    is_.sinyal.bitti.connect(lambda *_: _aktif_isler.discard(is_))
    is_.sinyal.hata.connect(lambda *_: _aktif_isler.discard(is_))
    QThreadPool.globalInstance().start(is_)


# ──────────────────────────────────────────────────────────────
#  Çizimler: ikonlar ve İslami geometrik desen
# ──────────────────────────────────────────────────────────────
def yildiz_poligon(merkez, dis, ic, uc, baslangic=-90.0):
    noktalar = []
    for i in range(uc * 2):
        r = dis if i % 2 == 0 else ic
        a = math.radians(baslangic + i * 180.0 / uc)
        noktalar.append(QPointF(merkez.x() + r * math.cos(a), merkez.y() + r * math.sin(a)))
    return QPolygonF(noktalar)


def ikon_ciz(boyut=256):
    pm = QPixmap(boyut, boyut)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    r = float(boyut)
    grad = QLinearGradient(0, 0, 0, r)
    grad.setColorAt(0, QColor(YESIL_ACIK))
    grad.setColorAt(1, QColor(YESIL_KOYU))
    p.setBrush(grad)
    p.setPen(QPen(QColor(ALTIN), r * 0.045))
    p.drawEllipse(QRectF(r * 0.05, r * 0.05, r * 0.9, r * 0.9))
    hilal = QPainterPath()
    hilal.addEllipse(QRectF(r * 0.20, r * 0.20, r * 0.56, r * 0.56))
    kesik = QPainterPath()
    kesik.addEllipse(QRectF(r * 0.33, r * 0.15, r * 0.50, r * 0.50))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(ALTIN))
    p.drawPath(hilal.subtracted(kesik))
    p.drawPolygon(yildiz_poligon(QPointF(r * 0.66, r * 0.47), r * 0.12, r * 0.05, 5, -72))
    p.end()
    return pm


def widget_ikonu(boyut=40):
    pm = QPixmap(boyut, boyut)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    r = float(boyut)
    p.setPen(QPen(QColor(ALTIN_ACIK), r * 0.07))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(r * 0.12, r * 0.2, r * 0.76, r * 0.6), r * 0.1, r * 0.1)
    p.setBrush(QColor(ALTIN_ACIK))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(r * 0.24, r * 0.32, r * 0.52, r * 0.12), r * 0.04, r * 0.04)
    for i in range(4):
        p.drawEllipse(QRectF(r * (0.24 + i * 0.14), r * 0.56, r * 0.1, r * 0.1))
    p.end()
    return QIcon(pm)


def desen_ciz(p, alan, alfa=26, aralik=74):
    """Sekiz köşeli yıldızlardan oluşan hafif altın desen."""
    kalem = QPen(QColor(212, 175, 55, alfa))
    kalem.setWidthF(1.2)
    p.setPen(kalem)
    p.setBrush(Qt.NoBrush)
    satir = 0
    y = alan.top() - aralik
    while y < alan.bottom() + aralik:
        x = alan.left() - aralik + (aralik / 2 if satir % 2 else 0)
        while x < alan.right() + aralik:
            m = QPointF(x, y)
            p.drawPolygon(yildiz_poligon(m, aralik * 0.36, aralik * 0.26, 8, -90 + 22.5))
            p.drawEllipse(m, aralik * 0.08, aralik * 0.08)
            x += aralik
        y += aralik * 0.75
        satir += 1


ARAPCA_FONTLAR = ["Amiri", "Traditional Arabic", "Arabic Typesetting", "Sakkal Majalla", "Geeza Pro",
                  "Al Bayan", "Damascus", "Segoe UI"]


def arapca_font(boyut, kalin=True):
    f = QFont()
    f.setFamilies(ARAPCA_FONTLAR)
    f.setPointSize(boyut)
    if kalin:
        f.setWeight(QFont.DemiBold)
    return f


# ──────────────────────────────────────────────────────────────
#  Ses
# ──────────────────────────────────────────────────────────────
class SesCalar(QObject):
    def __init__(self):
        super().__init__()
        self.cikis = QAudioOutput()
        self.cikis.setVolume(1.0)
        self.oynatici = QMediaPlayer()
        self.oynatici.setAudioOutput(self.cikis)

    def cal(self, yol):
        self.durdur()
        if yol and os.path.isfile(yol):
            self.oynatici.setSource(QUrl.fromLocalFile(yol))
            self.oynatici.play()
        else:
            windows_bildirim_sesi()

    def url_cal(self, url):
        self.durdur()
        self.oynatici.setSource(QUrl(url))
        self.oynatici.play()

    def caliyor(self):
        return self.oynatici.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    def durdur(self):
        self.oynatici.stop()


# ──────────────────────────────────────────────────────────────
#  Windows ile başlat / yeniden başlat
# ──────────────────────────────────────────────────────────────
def _calistirma_komutu():
    if getattr(sys, "frozen", False):
        return sys.executable, []
    py = sys.executable
    if IS_WIN and py.lower().endswith("python.exe"):
        py = py[:-len("python.exe")] + "pythonw.exe"
    return py, [os.path.abspath(__file__)]


def _gizli_calistir(komut):
    ek = {"creationflags": 0x08000000} if IS_WIN else {}
    try:
        return subprocess.run(komut, capture_output=True, timeout=30, **ek)
    except Exception as e:
        print("Komut çalıştırılamadı:", komut[0], e)


MAC_BASLANGIC = os.path.expanduser("~/Library/LaunchAgents/com.arifeser.ezanvakti.plist")
MAC_BILDIRIM = os.path.expanduser("~/Library/LaunchAgents/com.arifeser.ezanvakti.bildirim.plist")
WIN_GOREV = "ArifESER_EzanVakti_Bildirim"


def _mac_plist_yaz(yol, icerik):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    if os.path.exists(yol):
        _gizli_calistir(["launchctl", "unload", yol])
    with open(yol, "wb") as f:
        plistlib.dump(icerik, f)
    _gizli_calistir(["launchctl", "load", yol])


def _mac_plist_sil(yol):
    if os.path.exists(yol):
        _gizli_calistir(["launchctl", "unload", yol])
        os.remove(yol)


def yaklasan_vakitler(liste, ayar, gun_sayisi=7):
    simdi = dt.datetime.now()
    zamanlar = []
    for fark in range(gun_sayisi + 1):
        gun = simdi.date() + dt.timedelta(days=fark)
        for anahtar, zaman in gun_saatleri(gun_kaydi(liste, gun), gun).items():
            if ayar["bildirim"].get(anahtar, True) and zaman > simdi + dt.timedelta(minutes=1):
                zamanlar.append(zaman)
    return sorted(zamanlar)[:48]


def bildirimleri_zamanla(ayar, liste):
    """Uygulama tamamen kapalıyken de vakit bildirimi gelsin diye vakitleri işletim sistemine bildirir.
    Windows: Görev Zamanlayıcı  •  Mac: launchd (LaunchAgent)"""
    zamanlar = yaklasan_vakitler(liste, ayar) if ayar.get("kapali_bildirim", True) else []
    program, argumanlar = _calistirma_komutu()
    if IS_WIN:
        if not zamanlar:
            _gizli_calistir(["schtasks", "/Delete", "/TN", WIN_GOREV, "/F"])
            return
        tetikler = "".join(f"<TimeTrigger><StartBoundary>{z.strftime('%Y-%m-%dT%H:%M:%S')}</StartBoundary>"
                           "<Enabled>true</Enabled></TimeTrigger>" for z in zamanlar)
        arg = " ".join(f'"{a}"' for a in argumanlar + ["--bildirim"])
        xml = ('<?xml version="1.0" encoding="UTF-16"?>\n'
               '<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">'
               '<RegistrationInfo><Description>Arif ESER Ezan Vakti - namaz vakti bildirimi</Description>'
               f'</RegistrationInfo><Triggers>{tetikler}</Triggers>'
               '<Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType>'
               '<RunLevel>LeastPrivilege</RunLevel></Principal></Principals>'
               '<Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>'
               '<DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>'
               '<StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>'
               '<StartWhenAvailable>false</StartWhenAvailable><ExecutionTimeLimit>PT10M</ExecutionTimeLimit>'
               '<Enabled>true</Enabled></Settings>'
               f'<Actions Context="Author"><Exec><Command>{xml_kacis(program)}</Command>'
               f'<Arguments>{xml_kacis(arg)}</Arguments></Exec></Actions></Task>')
        yol = os.path.join(VERI_DIZINI, "bildirim_gorevi.xml")
        with open(yol, "w", encoding="utf-16") as f:
            f.write(xml)
        _gizli_calistir(["schtasks", "/Create", "/TN", WIN_GOREV, "/XML", yol, "/F"])
    elif IS_MAC:
        if not zamanlar:
            _mac_plist_sil(MAC_BILDIRIM)
            return
        _mac_plist_yaz(MAC_BILDIRIM, {
            "Label": "com.arifeser.ezanvakti.bildirim",
            "ProgramArguments": [program, *argumanlar, "--bildirim"],
            "StartCalendarInterval": [{"Month": z.month, "Day": z.day, "Hour": z.hour, "Minute": z.minute}
                                      for z in zamanlar],
        })


def baslangic_ayarla(acik):
    if IS_MAC:
        try:
            if acik:
                program, argumanlar = _calistirma_komutu()
                _mac_plist_yaz(MAC_BASLANGIC, {"Label": "com.arifeser.ezanvakti",
                                               "ProgramArguments": [program, *argumanlar, "--gizli"],
                                               "RunAtLoad": True})
            else:
                _mac_plist_sil(MAC_BASLANGIC)
        except Exception as e:
            print("Başlangıç ayarı yapılamadı:", e)
        return
    if not winreg:
        return
    yol = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol, 0, winreg.KEY_SET_VALUE) as anahtar:
            if acik:
                if getattr(sys, "frozen", False):
                    komut = f'"{sys.executable}" --gizli'
                else:
                    pyw = sys.executable.replace("python.exe", "pythonw.exe")
                    komut = f'"{pyw}" "{os.path.abspath(__file__)}" --gizli'
                winreg.SetValueEx(anahtar, "EzanVakti", 0, winreg.REG_SZ, komut)
            else:
                try:
                    winreg.DeleteValue(anahtar, "EzanVakti")
                except FileNotFoundError:
                    pass
    except Exception as e:
        print("Başlangıç ayarı yapılamadı:", e)


# ──────────────────────────────────────────────────────────────
#  Stil
# ──────────────────────────────────────────────────────────────
STIL = f"""
QWidget {{ color: {KREM}; font-family: 'Segoe UI', 'SF Pro Text', 'Helvetica Neue', 'Arial'; font-size: 14px; }}
QToolButton#baslikBtn {{ background: transparent; color: {ALTIN_ACIK}; border: none;
    font-size: 17px; padding: 4px 12px; border-radius: 6px; }}
QToolButton#baslikBtn:hover {{ background: rgba(212,175,55,0.20); }}
QToolButton#kapatBtn {{ background: transparent; color: {ALTIN_ACIK}; border: none;
    font-size: 17px; padding: 4px 12px; border-radius: 6px; }}
QToolButton#kapatBtn:hover {{ background: #B3261E; color: white; }}
QPushButton#sekme {{ background: transparent; border: none; border-bottom: 2px solid transparent;
    border-radius: 0; padding: 7px 12px; color: {ALTIN_ACIK}; font-size: 14px; }}
QPushButton#sekme:hover {{ background: rgba(212,175,55,0.10); }}
QPushButton#sekme:checked {{ color: {ALTIN}; border-bottom: 2px solid {ALTIN}; font-weight: bold; }}
QFrame#kart {{ background: rgba(6,40,30,0.78); border: 1px solid rgba(212,175,55,0.35);
    border-radius: 14px; }}
QFrame#kart[durum="simdiki"] {{ background: rgba(212,175,55,0.18); border: 2px solid {ALTIN}; }}
QFrame#kart[durum="sonraki"] {{ border: 2px solid {FIRUZE}; }}
QFrame#sayacKutu {{ background: rgba(6,40,30,0.80); border: 1px solid {ALTIN}; border-radius: 18px; }}
QLabel#afis {{ background: rgba(212,175,55,0.16); border: 1px solid {ALTIN}; border-radius: 10px;
    color: {ALTIN_ACIK}; font-size: 14px; padding: 5px 12px; }}
QProgressBar {{ background: rgba(255,255,255,0.08); border: none; border-radius: 4px; height: 8px; }}
QProgressBar::chunk {{ border-radius: 4px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
    stop:0 {FIRUZE}, stop:1 {ALTIN}); }}
QPushButton {{ background: {YESIL_ACIK}; border: 1px solid {ALTIN}; border-radius: 8px;
    padding: 6px 14px; color: {KREM}; }}
QPushButton:hover {{ background: #237A5C; }}
QPushButton:disabled {{ color: #8FA89E; border-color: #5E7A6E; }}
QPushButton#zikirBtn {{ border-radius: 110px; border: 4px solid {ALTIN}; color: {ALTIN};
    font-size: 64px; font-weight: bold;
    background: qradialgradient(cx:0.5, cy:0.4, radius:0.7, fx:0.5, fy:0.3, stop:0 #2A8A66, stop:1 {YESIL_KOYU}); }}
QPushButton#zikirBtn:pressed {{ background: #2E8C6A; }}
QDialog {{ background: {YESIL_KOYU}; }}
QComboBox, QLineEdit, QSpinBox {{ background: #0A3528; border: 1px solid rgba(212,175,55,0.5);
    border-radius: 6px; padding: 4px 8px; min-height: 22px; }}
QSpinBox::up-button, QSpinBox::down-button {{ width: 18px; background: {YESIL_ACIK}; border: none; }}
QSpinBox::up-arrow {{ width: 0; height: 0; border-left: 4px solid transparent;
    border-right: 4px solid transparent; border-bottom: 5px solid {ALTIN}; }}
QSpinBox::down-arrow {{ width: 0; height: 0; border-left: 4px solid transparent;
    border-right: 4px solid transparent; border-top: 5px solid {ALTIN}; }}
QComboBox QAbstractItemView {{ background: #0A3528; selection-background-color: {ALTIN};
    selection-color: {YESIL_KOYU}; }}
QTabWidget::pane {{ border: 1px solid rgba(212,175,55,0.45); border-radius: 10px; top: -1px; }}
QTabBar::tab {{ background: transparent; color: {ALTIN_ACIK}; padding: 8px 16px;
    border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {ALTIN}; border-bottom: 2px solid {ALTIN}; font-weight: bold; }}
QTableWidget, QListWidget {{ background: rgba(6,40,30,0.85); alternate-background-color: rgba(14,77,58,0.6);
    gridline-color: rgba(212,175,55,0.22); border: 1px solid rgba(212,175,55,0.4); border-radius: 10px;
    selection-background-color: rgba(212,175,55,0.35); selection-color: {KREM}; }}
QListWidget::item {{ padding: 6px 8px; }}
QTextBrowser {{ background: rgba(6,40,30,0.85); border: 1px solid rgba(212,175,55,0.4); border-radius: 10px;
    padding: 6px; }}
QHeaderView::section {{ background: {YESIL_KOYU}; color: {ALTIN}; border: none;
    border-bottom: 1px solid {ALTIN}; padding: 6px; font-weight: bold; }}
QTableCornerButton::section {{ background: {YESIL_KOYU}; border: none; }}
QSlider::groove:horizontal {{ height: 6px; background: rgba(255,255,255,0.15); border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {FIRUZE}; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {ALTIN}; width: 16px; margin: -6px 0; border-radius: 8px; }}
QMenu {{ background: {YESIL_KOYU}; border: 1px solid {ALTIN}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: {ALTIN}; color: {YESIL_KOYU}; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; }}
QScrollBar::handle:vertical {{ background: rgba(212,175,55,0.5); border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {YESIL_KOYU}; color: {KREM}; border: 1px solid {ALTIN}; }}
QMessageBox {{ background: {YESIL_KOYU}; }}
"""


def yeniden_cilala(w):
    w.style().unpolish(w)
    w.style().polish(w)
    for c in w.findChildren(QWidget):
        c.style().unpolish(c)
        c.style().polish(c)


def etiket(metin="", boyut=14, renk=None, kalin=False, hiza=None):
    l = QLabel(metin)
    stil = f"font-size:{boyut}px;"
    if renk:
        stil += f"color:{renk};"
    if kalin:
        stil += "font-weight:bold;"
    l.setStyleSheet(stil)
    if hiza is not None:
        l.setAlignment(hiza)
    return l


def tablo_olustur(basliklar):
    tb = QTableWidget(0, len(basliklar))
    tb.setHorizontalHeaderLabels(basliklar)
    tb.verticalHeader().setVisible(False)
    tb.setAlternatingRowColors(True)
    tb.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tb.setSelectionBehavior(QAbstractItemView.SelectRows)
    tb.setShowGrid(False)
    tb.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    return tb


def hucre(metin, hiza=Qt.AlignCenter):
    h = QTableWidgetItem(str(metin))
    h.setTextAlignment(hiza)
    return h


# ──────────────────────────────────────────────────────────────
#  Arayüz parçaları
# ──────────────────────────────────────────────────────────────
class ArkaPlan(QWidget):
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0, QColor(YESIL))
        grad.setColorAt(1, QColor(YESIL_KOYU))
        p.fillRect(self.rect(), grad)
        desen_ciz(p, QRectF(self.rect()))
        if not self.window().isFullScreen() and not self.window().isMaximized():
            p.setPen(QPen(QColor(ALTIN), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75))


class BaslikCubugu(QWidget):
    def __init__(self, pencere):
        super().__init__()
        self.pencere = pencere
        self.setFixedHeight(42)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 4, 6, 0)
        lay.setSpacing(4)

        ikon = QLabel()
        ikon.setPixmap(ikon_ciz(64).scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        baslik = QLabel(f"<b style='color:{ALTIN}'>{KISA_AD}</b>")
        baslik.setStyleSheet("font-size:15px;")
        self.lbl_konum = QLabel("")
        self.lbl_konum.setStyleSheet(f"color:{ALTIN_ACIK}; font-size:13px; margin-left:10px;")
        lay.addWidget(ikon)
        lay.addWidget(baslik)
        lay.addWidget(self.lbl_konum)
        lay.addStretch()

        def dugme(metin, ipucu, fn, ad="baslikBtn", ikon_=None):
            b = QToolButton()
            if ikon_:
                b.setIcon(ikon_)
                b.setIconSize(QSize(22, 22))
            else:
                b.setText(metin)
            b.setToolTip(ipucu)
            b.setObjectName(ad)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(fn)
            lay.addWidget(b)
            return b

        dugme("ⓘ", t("Hakkımızda ve özellikler"), lambda: pencere.bilgi_ac(0))
        dugme("⚙", t("Ayarlar"), pencere.ayarlari_ac)
        dugme("", t("Masaüstü widget'ını göster / gizle"), pencere.widget_degistir, ikon_=widget_ikonu())
        dugme("—", t("Küçült"), pencere.showMinimized)
        self.btn_tam = dugme("⛶", t("Tam ekran (F11)"), pencere.tam_ekran_degistir)
        dugme("✕", t("Kapat (arka planda çalışmaya devam eder)"), pencere.close, "kapatBtn")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and not self.pencere.isFullScreen():
            self.pencere.windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, _):
        self.pencere.tam_ekran_degistir()


class VakitKarti(QFrame):
    def __init__(self, ad):
        super().__init__()
        self.setObjectName("kart")
        self.setProperty("durum", "normal")
        self.setMinimumHeight(112)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 10)
        lay.setSpacing(2)
        self.lbl_etiket = etiket("", 11, ALTIN, True, Qt.AlignCenter)
        self.lbl_ad = etiket(ad, 16, ALTIN_ACIK, hiza=Qt.AlignCenter)
        self.lbl_saat = etiket("--:--", 30, None, True, Qt.AlignCenter)
        lay.addWidget(self.lbl_etiket)
        lay.addWidget(self.lbl_ad)
        lay.addWidget(self.lbl_saat)

    def durum_ayarla(self, durum):
        if self.property("durum") == durum:
            return
        self.setProperty("durum", durum)
        self.lbl_etiket.setText({"simdiki": t("ŞU AN"), "sonraki": t("SIRADAKİ")}.get(durum, ""))
        yeniden_cilala(self)


class KiblePusulasi(QWidget):
    def __init__(self):
        super().__init__()
        self.aci = None
        self.setMinimumSize(300, 300)
        self.setLayoutDirection(Qt.LeftToRight)

    def aci_ayarla(self, aci):
        self.aci = aci
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        boyut = min(self.width(), self.height()) - 20
        m = QPointF(self.width() / 2, self.height() / 2)
        r = boyut / 2

        grad = QLinearGradient(0, m.y() - r, 0, m.y() + r)
        grad.setColorAt(0, QColor(YESIL_ACIK))
        grad.setColorAt(1, QColor(YESIL_KOYU))
        p.setBrush(grad)
        p.setPen(QPen(QColor(ALTIN), 3))
        p.drawEllipse(m, r, r)
        p.setPen(QPen(QColor(212, 175, 55, 90), 1))
        p.drawEllipse(m, r * 0.72, r * 0.72)

        for derece in range(0, 360, 5):
            a = math.radians(derece - 90)
            uzun = derece % 45 == 0
            ic = r * (0.86 if uzun else 0.92)
            p.setPen(QPen(QColor(ALTIN if uzun else ALTIN_ACIK), 2.2 if uzun else 1))
            p.drawLine(QPointF(m.x() + ic * math.cos(a), m.y() + ic * math.sin(a)),
                       QPointF(m.x() + r * 0.97 * math.cos(a), m.y() + r * 0.97 * math.sin(a)))

        f = QFont("Segoe UI", max(9, int(r * 0.09)))
        f.setBold(True)
        p.setFont(f)
        for harf, derece in ((t("K"), 0), (t("D"), 90), (t("G"), 180), (t("B"), 270)):
            a = math.radians(derece - 90)
            nokta = QPointF(m.x() + r * 0.76 * math.cos(a), m.y() + r * 0.76 * math.sin(a))
            p.setPen(QColor("#FF6B5E") if derece == 0 else QColor(KREM))
            p.drawText(QRectF(nokta.x() - 20, nokta.y() - 14, 40, 28), Qt.AlignCenter, harf)

        if self.aci is None:
            p.setPen(QColor(ALTIN_ACIK))
            p.drawText(self.rect(), Qt.AlignCenter, t("Hesaplanıyor…"))
            return

        p.save()
        p.translate(m)
        p.rotate(self.aci)
        ok = QPolygonF([QPointF(0, -r * 0.58), QPointF(r * 0.07, -r * 0.30), QPointF(0, -r * 0.36),
                        QPointF(-r * 0.07, -r * 0.30)])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ALTIN))
        p.drawPolygon(ok)
        p.setPen(QPen(QColor(ALTIN), 4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(0, -r * 0.33), QPointF(0, r * 0.25))
        k = r * 0.10
        p.setPen(QPen(QColor(ALTIN), 1.5))
        p.setBrush(QColor("#111111"))
        p.drawRect(QRectF(-k, -r * 0.62 - 2 * k, 2 * k, 2 * k))
        p.setPen(QPen(QColor(ALTIN), 2.5))
        p.drawLine(QPointF(-k, -r * 0.62 - 1.45 * k), QPointF(k, -r * 0.62 - 1.45 * k))
        p.restore()

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ALTIN))
        p.drawEllipse(m, r * 0.05, r * 0.05)


# ──────────────────────────────────────────────────────────────
#  Masaüstü widget'ı
# ──────────────────────────────────────────────────────────────
WIDGET_BOYUTLARI = {
    "kucuk": (QSize(250, 176), 26),
    "normal": (QSize(330, 300), 34),
    "buyuk": (QSize(420, 384), 44),
}


def _widget_zemini_ciz(w, p, yaricap):
    p.setRenderHint(QPainter.Antialiasing)
    alan = QRectF(w.rect()).adjusted(1, 1, -1, -1)
    yol = QPainterPath()
    yol.addRoundedRect(alan, yaricap, yaricap)
    grad = QLinearGradient(0, 0, 0, w.height())
    grad.setColorAt(0, QColor(14, 77, 58, 240))
    grad.setColorAt(1, QColor(6, 40, 30, 245))
    p.fillPath(yol, grad)
    p.setClipPath(yol)
    desen_ciz(p, alan, alfa=30, aralik=56)
    p.setClipping(False)
    p.setPen(QPen(QColor(ALTIN), 1.6))
    p.drawPath(yol)


def masaustu_on_planda():
    """Masaüstü (ya da bu uygulamanın kendi pencereleri) ön plandaysa True.
    Başka bir uygulama (YouTube, oyun, tarayıcı…) ön plandaysa False.
    Windows dışında her zaman True: widget olduğu gibi görünür."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        hwnd = u.GetForegroundWindow()
        if not hwnd:
            return True
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid():
            return True
        sinif = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(hwnd, sinif, 64)
        # Progman/WorkerW: masaüstü; Shell_TrayWnd: görev çubuğu
        return sinif.value in ("Progman", "WorkerW", "Shell_TrayWnd")
    except Exception:
        return True


class MasaustuWidget(QWidget):
    """Masaüstü widget'ı: hava durumu üstte, sonra normal saat, altında vakte kalan süre."""

    def __init__(self, ana):
        super().__init__()
        self.ana = ana
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(f"{APP_ADI} Widget")
        self.setWindowIcon(QIcon(ikon_ciz()))
        self._bayraklari_ayarla()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 12, 18, 14)
        lay.setSpacing(2)
        self.lbl_hava = etiket("", 13, KREM, hiza=Qt.AlignCenter)
        self.lbl_saat = etiket("--:--:--", 34, KREM, True, Qt.AlignCenter)
        self.lbl_sonraki = etiket("", 12, ALTIN_ACIK, hiza=Qt.AlignCenter)
        self.lbl_sayac = etiket("--:--:--", 34, ALTIN, True, Qt.AlignCenter)
        self.lbl_hicri = etiket("", 11, ALTIN_ACIK, hiza=Qt.AlignCenter)
        self.lbl_afis = etiket("", 12, KREM, hiza=Qt.AlignCenter)
        self.lbl_afis.setWordWrap(True)
        for w in (self.lbl_hava, self.lbl_saat, self.lbl_sonraki, self.lbl_sayac, self.lbl_hicri, self.lbl_afis):
            lay.addWidget(w)
        lay.addStretch()

        self.alt = QWidget()
        al = QHBoxLayout(self.alt)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(4)
        self.mini = {}
        for anahtar in VAKIT_ANAHTAR:
            l = QLabel(f"{vakit_ad(anahtar)}\n--:--")
            l.setAlignment(Qt.AlignCenter)
            al.addWidget(l)
            self.mini[anahtar] = l
        lay.addWidget(self.alt)
        self.lbl_imza = etiket(f"☪ {APP_ADI}", 10, ALTIN, hiza=Qt.AlignCenter)
        lay.addWidget(self.lbl_imza)

        self.ayarlari_uygula()
        if ana.ayar.get("widget_konum"):
            x, y = ana.ayar["widget_konum"]
            self.move(x, y)
        else:
            ekran = QApplication.primaryScreen().availableGeometry()
            self.move(ekran.right() - self.width() - 24, ekran.top() + 24)

        self._kayit_zamanlayici = QTimer(self, singleShot=True, interval=800)
        self._kayit_zamanlayici.timeout.connect(self._konumu_kaydet)

    def _boyut(self):
        if self.ana.ayar.get("widget_kucuk"):
            return "kucuk"
        b = self.ana.ayar.get("widget_boyut", "normal")
        return b if b in WIDGET_BOYUTLARI else "normal"

    def _bayraklari_ayarla(self):
        bayrak = Qt.FramelessWindowHint | Qt.Tool
        if self.ana.ayar.get("widget_ustte", True):
            bayrak |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(bayrak)

    def ayarlari_uygula(self):
        gorunur = self.isVisible()
        ustte = bool(self.windowFlags() & Qt.WindowStaysOnTopHint)
        if ustte != self.ana.ayar.get("widget_ustte", True):
            self._bayraklari_ayarla()
        boyut = self._boyut()
        kucuk = boyut == "kucuk"
        boy, font = WIDGET_BOYUTLARI[boyut]
        for w in (self.lbl_hicri, self.lbl_afis, self.alt, self.lbl_imza):
            w.setVisible(not kucuk)
        for l in (self.lbl_saat, self.lbl_sayac):
            renk = KREM if l is self.lbl_saat else ALTIN
            l.setStyleSheet(f"color:{renk}; font-size:{font}px; font-weight:bold;")
        hava_px = {"kucuk": 10, "normal": 13, "buyuk": 15}[boyut]
        self.lbl_hava.setStyleSheet(f"color:{KREM}; font-size:{hava_px}px;")
        self.setFixedSize(boy)
        self.setWindowOpacity(max(30, min(100, int(self.ana.ayar.get("widget_saydamlik", 100)))) / 100)
        if gorunur:
            self.show()

    def paintEvent(self, _):
        p = QPainter(self)
        _widget_zemini_ciz(self, p, 18)

    def guncelle(self, simdi, konum, sayac_metni, hedef, saatler, simdiki_anahtar, hicri, afis):
        hava = self.ana.hava_metni
        self.lbl_hava.setText(f"{konum}   {hava}" if hava else konum)
        self.lbl_saat.setText(simdi.strftime("%H:%M:%S"))
        self.lbl_hicri.setText(hicri)
        kucuk = self._boyut() == "kucuk"
        self.lbl_afis.setText("" if kucuk else afis)
        self.lbl_afis.setVisible(bool(afis) and not kucuk)
        if hedef:
            self.lbl_sonraki.setText(sayac_metni)
            self.lbl_sayac.setText(sure_yaz(hedef - simdi))
        for anahtar, l in self.mini.items():
            saat = saatler.get(anahtar)
            l.setText(f"{vakit_ad(anahtar)}\n{saat.strftime('%H:%M') if saat else '--:--'}")
            if anahtar == simdiki_anahtar:
                l.setStyleSheet(f"font-size:11px; color:{YESIL_KOYU}; background:{ALTIN}; border-radius:6px; padding:2px;")
            else:
                l.setStyleSheet("font-size:11px; padding:2px;")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, _):
        self.ana.goster()

    def moveEvent(self, e):
        super().moveEvent(e)
        self._kayit_zamanlayici.start()

    def _konumu_kaydet(self):
        self.ana.ayar["widget_konum"] = [self.x(), self.y()]
        ayar_kaydet(self.ana.ayar)

    def _ayar_degistir(self, anahtar, deger):
        self.ana.ayar[anahtar] = deger
        ayar_kaydet(self.ana.ayar)
        self.ayarlari_uygula()
        self.ana.tik()

    def _boyut_sec(self, anahtar):
        self.ana.ayar["widget_kucuk"] = False
        self._ayar_degistir("widget_boyut", anahtar)

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction(t("Ana pencereyi aç"), self.ana.goster)
        a = m.addAction(t("Her zaman üstte"))
        a.setCheckable(True)
        a.setChecked(bool(self.ana.ayar.get("widget_ustte", True)))
        a.toggled.connect(lambda deger: self._ayar_degistir("widget_ustte", deger))
        boy = m.addMenu(t("Boyut"))
        for anahtar, metin in (("kucuk", t("Küçük")), ("normal", t("Normal")), ("buyuk", t("Büyük"))):
            a = boy.addAction(metin)
            a.setCheckable(True)
            a.setChecked(self._boyut() == anahtar)
            a.triggered.connect(lambda _=False, k=anahtar: self._boyut_sec(k))
        saydam = m.addMenu(t("Saydamlık"))
        for yuzde in (100, 90, 75, 60, 45):
            a = saydam.addAction(f"%{yuzde}")
            a.triggered.connect(lambda _=False, y=yuzde: self._ayar_degistir("widget_saydamlik", y))
        z = m.addAction(t("Zikirmatik widget'ı"))
        z.setCheckable(True)
        z.setChecked(bool(self.ana.ayar.get("zikir_widget_acik", False)))
        z.triggered.connect(lambda _=False: self.ana.zikir_degistir())
        if self.ana.ses.caliyor():
            m.addAction(t("Ezanı durdur"), self.ana.sesi_durdur)
        m.addSeparator()
        m.addAction(t("Widget'ı gizle"), self.ana.widget_degistir)
        m.exec(e.globalPos())


class ZikirWidget(QWidget):
    """Küçük zikirmatik widget'ı: dokunup say, sağ tıkla sıfırla."""

    def __init__(self, ana):
        super().__init__()
        self.ana = ana
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(t("Zikirmatik"))
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setFixedSize(QSize(190, 140))
        self._basili = None
        self._suruklendi = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(0)
        self.lbl_baslik = etiket(t("Zikirmatik"), 12, ALTIN_ACIK, hiza=Qt.AlignCenter)
        self.lbl_sayi = etiket(str(int(ana.ayar.get("zikir_sayi", 0))), 40, ALTIN, True, Qt.AlignCenter)
        self.lbl_ipucu = etiket(t("Dokun: say · Sağ tık: menü"), 9, KREM, hiza=Qt.AlignCenter)
        for w in (self.lbl_baslik, self.lbl_sayi, self.lbl_ipucu):
            lay.addWidget(w)

        konum = ana.ayar.get("zikir_konum")
        if konum:
            self.move(konum[0], konum[1])
        else:
            ekran = QApplication.primaryScreen().availableGeometry()
            self.move(ekran.right() - self.width() - 24, ekran.top() + 330)

    def paintEvent(self, _):
        _widget_zemini_ciz(self, QPainter(self), 16)

    def _say(self):
        n = int(self.ana.ayar.get("zikir_sayi", 0)) + 1
        self.ana.ayar["zikir_sayi"] = n
        ayar_kaydet(self.ana.ayar)
        self.lbl_sayi.setText(str(n))

    def _sifirla(self):
        self.ana.ayar["zikir_sayi"] = 0
        ayar_kaydet(self.ana.ayar)
        self.lbl_sayi.setText("0")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._basili = e.globalPos()
            self._suruklendi = False

    def mouseMoveEvent(self, e):
        if self._basili is not None and not self._suruklendi:
            if (e.globalPos() - self._basili).manhattanLength() > 6:
                self._suruklendi = True
                self.windowHandle().startSystemMove()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._basili is not None:
            if self._suruklendi:
                self.ana.ayar["zikir_konum"] = [self.x(), self.y()]
                ayar_kaydet(self.ana.ayar)
            else:
                self._say()
        self._basili = None

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction(t("Sayacı sıfırla"), self._sifirla)
        m.addAction(t("Widget'ı gizle"), self.ana.zikir_degistir)
        m.exec(e.globalPos())


# ──────────────────────────────────────────────────────────────
#  Ayarlar penceresi
# ──────────────────────────────────────────────────────────────
class AyarlarPenceresi(QDialog):
    def __init__(self, ana, parent=None):
        super().__init__(parent)
        self.ana = ana
        self.ayar = ana.ayar
        self.ses = ana.ses
        ayar = self.ayar
        self.setWindowTitle(f"{KISA_AD} — {t('Ayarlar')}")
        self.setWindowIcon(QIcon(ikon_ciz()))
        self.setMinimumWidth(680)
        self.hedef = {"ulke": str(ayar.get("ulke_id") or "2"),
                      "sehir": str(ayar.get("sehir_id") or ""),
                      "ilce": str(ayar.get("ilce_id") or "")}
        self._sayac = {"sehir": 0, "ilce": 0}

        ana_lay = QVBoxLayout(self)
        self.sekmeler = QTabWidget()
        ana_lay.addWidget(self.sekmeler)

        # ---- Konum ----
        s_konum = QWidget()
        kl = QVBoxLayout(s_konum)
        gl = QGridLayout()
        self.cmb_ulke, self.cmb_sehir, self.cmb_ilce = QComboBox(), QComboBox(), QComboBox()
        for i, (ad, cmb) in enumerate([(t("Ülke"), self.cmb_ulke), (t("İl"), self.cmb_sehir),
                                       (t("İlçe"), self.cmb_ilce)]):
            gl.addWidget(QLabel(ad), i, 0)
            gl.addWidget(cmb, i, 1)
        gl.addWidget(QLabel(t("Görünen ad")), 3, 0)
        self.txt_gorunen = QLineEdit(ayar.get("gorunen_ad", ""))
        self.txt_gorunen.setPlaceholderText(t("İsteğe bağlı — örn. Sincan"))
        gl.addWidget(self.txt_gorunen, 3, 1)
        kl.addLayout(gl)
        bilgi = QLabel(t("ℹ Diyanet büyükşehirlerin merkez ilçelerine (Sincan, Etimesgut, Keçiören, Çankaya…) "
                         "ayrı vakit yayımlamaz; bu ilçeler il merkezinin vaktini kullanır. Listede ilçen yoksa "
                         "il merkezini seç, ekranda görünmesi için ilçe adını \"Görünen ad\" kısmına yaz. "
                         "Görünen ad kıble hesabında da kullanılır."))
        bilgi.setWordWrap(True)
        bilgi.setStyleSheet(f"color:{ALTIN_ACIK}; font-size:12px;")
        kl.addWidget(bilgi)
        sira = QHBoxLayout()
        self.btn_konum = QPushButton(t("📍 Konumumu Bul"))
        self.btn_konum.clicked.connect(self._konum_bul)
        self.lbl_konum_durum = etiket("", 12, ALTIN_ACIK)
        sira.addWidget(self.btn_konum)
        sira.addWidget(self.lbl_konum_durum, 1)
        kl.addLayout(sira)
        kl.addStretch()
        self.sekmeler.addTab(s_konum, t("📍 Konum"))

        # ---- Bildirimler ----
        s_ses = QWidget()
        sl = QGridLayout(s_ses)
        not_ = QLabel("<i>" + t("Ses seçmezsen Windows bildirim sesi çalar. İşareti kaldırırsan o vakitte "
                                "bildirim gelmez.") + "</i>")
        not_.setWordWrap(True)
        sl.addWidget(not_, 0, 0, 1, 5)
        self.chk_bildirim, self.txt_ses = {}, {}
        for satir, anahtar in enumerate(VAKIT_ANAHTAR, start=1):
            chk = QCheckBox(vakit_ad(anahtar))
            chk.setChecked(ayar["bildirim"].get(anahtar, True))
            txt = QLineEdit(ayar["sesler"].get(anahtar, ""))
            txt.setReadOnly(True)
            txt.setPlaceholderText(t("Windows bildirim sesi"))
            b_sec = QPushButton(t("Ses seç…"))
            b_sec.clicked.connect(lambda _=False, a=anahtar: self._ses_sec(a))
            b_dinle = QPushButton("▶")
            b_dinle.setToolTip(t("Dinle"))
            b_dinle.setFixedWidth(40)
            b_dinle.clicked.connect(lambda _=False, a=anahtar: self.ses.cal(self.txt_ses[a].text()))
            b_sifirla = QPushButton("↺")
            b_sifirla.setToolTip(t("Windows sesine döndür"))
            b_sifirla.setFixedWidth(40)
            b_sifirla.clicked.connect(lambda _=False, a=anahtar: self.txt_ses[a].clear())
            for sutun, w in enumerate((chk, txt, b_sec, b_dinle, b_sifirla)):
                sl.addWidget(w, satir, sutun)
            self.chk_bildirim[anahtar], self.txt_ses[anahtar] = chk, txt
        n = len(VAKIT_ANAHTAR)
        alt_sira = QHBoxLayout()
        b_hepsi = QPushButton(t("Tek sesi tüm vakitlere uygula…"))
        b_hepsi.clicked.connect(self._hepsine_ses)
        b_dur = QPushButton(t("■ Durdur"))
        b_dur.clicked.connect(self.ses.durdur)
        alt_sira.addWidget(b_hepsi)
        alt_sira.addStretch()
        alt_sira.addWidget(b_dur)
        sl.addLayout(alt_sira, n + 1, 0, 1, 5)

        def dakika_satiri(chk_metin, aktif, dk):
            s = QHBoxLayout()
            c = QCheckBox(chk_metin)
            c.setChecked(aktif)
            sp = QSpinBox()
            sp.setRange(1, 180)
            sp.setSuffix(" " + t("dakika"))
            sp.setValue(int(dk))
            s.addWidget(c)
            s.addWidget(sp)
            s.addStretch()
            return s, c, sp

        s1, self.chk_on, self.spn_on = dakika_satiri(t("Her vakitten önce hatırlat:"),
                                                     ayar.get("on_uyari_aktif", True), ayar.get("on_uyari_dk", 15))
        s2, self.chk_cuma, self.spn_cuma = dakika_satiri(t("Cuma namazından önce hatırlat:"),
                                                         ayar.get("cuma_aktif", True), ayar.get("cuma_dk", 45))
        sl.addLayout(s1, n + 2, 0, 1, 5)
        sl.addLayout(s2, n + 3, 0, 1, 5)
        self.chk_dini = QCheckBox(t("Kandil, bayram ve mübarek günleri bildir (bir gün önceden ve o gün)"))
        self.chk_dini.setChecked(ayar.get("dini_bildirim", True))
        sl.addWidget(self.chk_dini, n + 4, 0, 1, 5)
        self.chk_kapali = QCheckBox(t("Uygulama tamamen kapalıyken de vakit bildirimi gelsin"))
        self.chk_kapali.setChecked(ayar.get("kapali_bildirim", True))
        self.chk_kapali.setVisible(IS_WIN or IS_MAC)
        sl.addWidget(self.chk_kapali, n + 5, 0, 1, 5)
        sl.setRowStretch(n + 6, 1)
        self.sekmeler.addTab(s_ses, t("🔔 Bildirim ve Sesler"))

        # ---- Widget ----
        s_w = QWidget()
        wl = QVBoxLayout(s_w)
        self.chk_widget = QCheckBox(t("Masaüstü widget'ını göster"))
        self.chk_widget.setChecked(ayar.get("widget_acik", True))
        self.chk_ustte = QCheckBox(t("Widget her zaman üstte dursun"))
        self.chk_ustte.setChecked(ayar.get("widget_ustte", True))
        self.chk_kucuk = QCheckBox(t("Küçük mod (sadece geri sayım)"))
        self.chk_kucuk.setChecked(ayar.get("widget_kucuk", False))
        for c in (self.chk_widget, self.chk_ustte, self.chk_kucuk):
            wl.addWidget(c)
        sd = QHBoxLayout()
        sd.addWidget(QLabel(t("Saydamlık") + ":"))
        self.sld_saydam = QSlider(Qt.Horizontal)
        self.sld_saydam.setRange(30, 100)
        self.sld_saydam.setValue(int(ayar.get("widget_saydamlik", 100)))
        self.lbl_saydam = QLabel(f"%{self.sld_saydam.value()}")
        self.sld_saydam.valueChanged.connect(lambda v: self.lbl_saydam.setText(f"%{v}"))
        sd.addWidget(self.sld_saydam, 1)
        sd.addWidget(self.lbl_saydam)
        wl.addLayout(sd)
        ip = etiket(t("İpucu: widget'ı sürükleyerek taşıyabilir, sağ tıklayarak hızlı ayar yapabilir, "
                      "çift tıklayarak ana pencereyi açabilirsin."), 12, ALTIN_ACIK)
        ip.setWordWrap(True)
        wl.addWidget(ip)
        wl.addStretch()
        self.sekmeler.addTab(s_w, t("▣ Widget"))

        # ---- Genel ----
        s_g = QWidget()
        ggl = QVBoxLayout(s_g)
        dil_sira = QHBoxLayout()
        dil_sira.addWidget(QLabel(t("Dil / Language:")))
        self.cmb_dil = QComboBox()
        for kod, ad in DILLER:
            self.cmb_dil.addItem(ad, kod)
        self.cmb_dil.setCurrentIndex(max(0, self.cmb_dil.findData(ayar.get("dil", "tr"))))
        dil_sira.addWidget(self.cmb_dil)
        dil_sira.addStretch()
        ggl.addLayout(dil_sira)
        self.chk_baslangic = QCheckBox(t("Windows açılınca otomatik başlat (arka planda)"))
        self.chk_baslangic.setChecked(ayar.get("baslangicta_ac", False))
        self.chk_guncelle = QCheckBox(t("Açılışta güncellemeleri denetle"))
        self.chk_guncelle.setChecked(ayar.get("guncelleme_denetle", True))
        ggl.addWidget(self.chk_baslangic)
        ggl.addWidget(self.chk_guncelle)
        gs = QHBoxLayout()
        b_g = QPushButton(t("🔄 Güncellemeler…"))
        b_g.clicked.connect(lambda: GuncellemePenceresi(self.ana).exec())
        gs.addWidget(b_g)
        gs.addWidget(QLabel(t("Sürüm {surum}").format(surum=SURUM)))
        gs.addStretch()
        ggl.addLayout(gs)
        b_bilgi = QPushButton(t("ⓘ Hakkımızda ve özellikler"))
        b_bilgi.clicked.connect(lambda: self.ana.bilgi_ac(0))
        ggl.addWidget(b_bilgi, 0, Qt.AlignLeft)
        ggl.addStretch()
        self.sekmeler.addTab(s_g, t("⚙ Genel"))

        butonlar = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        butonlar.button(QDialogButtonBox.Ok).setText(t("Kaydet"))
        butonlar.button(QDialogButtonBox.Cancel).setText(t("Vazgeç"))
        butonlar.accepted.connect(self._kaydet)
        butonlar.rejected.connect(self.reject)
        ana_lay.addWidget(butonlar)

        self.cmb_ulke.currentIndexChanged.connect(self._ulke_degisti)
        self.cmb_sehir.currentIndexChanged.connect(self._sehir_degisti)
        self._ulkeleri_yukle()

    # ---- konum listeleri ----
    def _yukleniyor(self, cmb):
        cmb.blockSignals(True)
        cmb.clear()
        cmb.addItem(t("Yükleniyor…"), None)
        cmb.blockSignals(False)

    def _doldur(self, cmb, liste, ad_alani, id_alani, hedef_id, oncelikli=None):
        cmb.blockSignals(True)
        cmb.clear()
        liste = sorted(liste, key=lambda x: (str(x[id_alani]) != oncelikli, sadelestir(x[ad_alani])))
        for x in liste:
            cmb.addItem(tr_baslik(x[ad_alani]), (str(x[id_alani]), x[ad_alani]))
        idx = next((i for i in range(cmb.count()) if cmb.itemData(i)[0] == hedef_id), 0)
        cmb.setCurrentIndex(idx)
        cmb.blockSignals(False)

    def _hata(self, mesaj):
        self.lbl_konum_durum.setText(t("⚠ Bağlantı hatası: {hata}").format(hata=mesaj[:60]))

    def _ulkeleri_yukle(self):
        self._yukleniyor(self.cmb_ulke)
        arkaplanda(ulkeleri_getir, bitti=self._ulkeler_geldi, hata=self._hata)

    def _ulkeler_geldi(self, liste):
        self._doldur(self.cmb_ulke, liste, "UlkeAdi", "UlkeID", self.hedef["ulke"], oncelikli="2")
        self._ulke_degisti()

    def _ulke_degisti(self, *_):
        veri = self.cmb_ulke.currentData()
        if not veri:
            return
        self._sayac["sehir"] += 1
        no = self._sayac["sehir"]
        self._yukleniyor(self.cmb_sehir)
        self._yukleniyor(self.cmb_ilce)
        arkaplanda(sehirleri_getir, veri[0],
                   bitti=lambda l, n=no: self._sehirler_geldi(l, n), hata=self._hata)

    def _sehirler_geldi(self, liste, no):
        if no != self._sayac["sehir"]:
            return
        self._doldur(self.cmb_sehir, liste, "SehirAdi", "SehirID", self.hedef["sehir"])
        self._sehir_degisti()

    def _sehir_degisti(self, *_):
        veri = self.cmb_sehir.currentData()
        if not veri:
            return
        self._sayac["ilce"] += 1
        no = self._sayac["ilce"]
        self._yukleniyor(self.cmb_ilce)
        arkaplanda(ilceleri_getir, veri[0],
                   bitti=lambda l, n=no: self._ilceler_geldi(l, n), hata=self._hata)

    def _ilceler_geldi(self, liste, no):
        if no != self._sayac["ilce"]:
            return
        sehir_adi = (self.cmb_sehir.currentData() or ("", ""))[1]
        hedef = self.hedef["ilce"]
        if not any(str(i["IlceID"]) == hedef for i in liste):
            merkez = next((i for i in liste if sadelestir(i["IlceAdi"]) == sadelestir(sehir_adi)), None)
            hedef = str(merkez["IlceID"]) if merkez else ""
        self._doldur(self.cmb_ilce, liste, "IlceAdi", "IlceID", hedef)

    def _konum_bul(self):
        self.btn_konum.setEnabled(False)
        self.lbl_konum_durum.setText(t("Konum aranıyor…"))
        arkaplanda(konum_bul, bitti=self._konum_geldi, hata=self._konum_hata)

    def _konum_geldi(self, k):
        self.btn_konum.setEnabled(True)
        ad = k.get("gorunen_ad") or tr_baslik(k["ilce_adi"])
        self.lbl_konum_durum.setText(t("✓ Bulundu: {yer}").format(yer=f"{ad} / {tr_baslik(k['sehir_adi'])}"))
        if k.get("gorunen_ad"):
            self.txt_gorunen.setText(k["gorunen_ad"])
        self.hedef = {"ulke": k["ulke_id"], "sehir": k["sehir_id"], "ilce": k["ilce_id"]}
        idx = next((i for i in range(self.cmb_ulke.count())
                    if (self.cmb_ulke.itemData(i) or ("",))[0] == k["ulke_id"]), -1)
        if idx == self.cmb_ulke.currentIndex() or idx < 0:
            self._ulke_degisti()
        else:
            self.cmb_ulke.setCurrentIndex(idx)

    def _konum_hata(self, _):
        self.btn_konum.setEnabled(True)
        self.lbl_konum_durum.setText(t("⚠ Konum bulunamadı, listeden seçebilirsin."))

    # ---- sesler ----
    def _ses_dosyasi_sor(self):
        yol, _ = QFileDialog.getOpenFileName(self, t("Ezan sesi seç"), os.path.expanduser("~"),
                                             t("Ses dosyaları") + " (*.mp3 *.wav *.ogg *.m4a *.wma *.aac)")
        return yol

    def _ses_sec(self, anahtar):
        yol = self._ses_dosyasi_sor()
        if yol:
            self.txt_ses[anahtar].setText(yol)

    def _hepsine_ses(self):
        yol = self._ses_dosyasi_sor()
        if yol:
            for anahtar, txt in self.txt_ses.items():
                if anahtar != "Gunes":       # güneş doğuşunda ezan okunmaz
                    txt.setText(yol)

    def _kaydet(self):
        ulke, sehir, ilce = (self.cmb_ulke.currentData(), self.cmb_sehir.currentData(),
                             self.cmb_ilce.currentData())
        if not (ulke and sehir and ilce):
            QMessageBox.warning(self, KISA_AD, t("Lütfen ülke, il ve ilçe seç (liste yüklenmesini bekle)."))
            return
        self.ayar.update({
            "ulke_id": ulke[0], "ulke_adi": ulke[1],
            "sehir_id": sehir[0], "sehir_adi": sehir[1],
            "ilce_id": ilce[0], "ilce_adi": ilce[1],
            "gorunen_ad": self.txt_gorunen.text().strip(),
            "on_uyari_aktif": self.chk_on.isChecked(),
            "on_uyari_dk": self.spn_on.value(),
            "cuma_aktif": self.chk_cuma.isChecked(),
            "cuma_dk": self.spn_cuma.value(),
            "dini_bildirim": self.chk_dini.isChecked(),
            "kapali_bildirim": self.chk_kapali.isChecked(),
            "widget_acik": self.chk_widget.isChecked(),
            "widget_ustte": self.chk_ustte.isChecked(),
            "widget_kucuk": self.chk_kucuk.isChecked(),
            "widget_saydamlik": self.sld_saydam.value(),
            "baslangicta_ac": self.chk_baslangic.isChecked(),
            "guncelleme_denetle": self.chk_guncelle.isChecked(),
            "dil": self.cmb_dil.currentData(),
        })
        for anahtar in self.txt_ses:
            self.ayar["sesler"][anahtar] = self.txt_ses[anahtar].text()
            self.ayar["bildirim"][anahtar] = self.chk_bildirim[anahtar].isChecked()
        ayar_kaydet(self.ayar)
        baslangic_ayarla(self.ayar["baslangicta_ac"])
        self.ses.durdur()
        self.accept()

    def reject(self):
        self.ses.durdur()
        super().reject()


# ──────────────────────────────────────────────────────────────
#  Güncellemeler
# ──────────────────────────────────────────────────────────────
class GuncellemePenceresi(QDialog):
    def __init__(self, ana, sonuc=None):
        super().__init__(ana if ana.isVisible() else None)
        self.ana = ana
        self.sonuc = None
        self.cevap = None
        self.ag = QNetworkAccessManager(self)
        self.setWindowTitle(f"{KISA_AD} — {t('Güncellemeler')}")
        self.setWindowIcon(QIcon(ikon_ciz()))
        self.resize(620, 520)
        lay = QVBoxLayout(self)
        lay.addWidget(etiket(t("🔄 Güncellemeler"), 20, ALTIN, True))
        self.lbl_surum = etiket(t("Kurulu sürüm: v{surum}").format(surum=SURUM), 14)
        self.lbl_yeni = etiket("", 15, ALTIN_ACIK, True)
        lay.addWidget(self.lbl_surum)
        lay.addWidget(self.lbl_yeni)
        lay.addWidget(etiket(t("Sürüm notları"), 13, ALTIN))
        self.notlar = QTextBrowser()
        self.notlar.setOpenExternalLinks(True)
        lay.addWidget(self.notlar, 1)
        self.ilerleme = QProgressBar()
        self.ilerleme.setFixedHeight(10)
        self.ilerleme.setTextVisible(False)
        self.ilerleme.hide()
        lay.addWidget(self.ilerleme)
        self.lbl_durum = etiket("", 12, ALTIN_ACIK)
        self.lbl_durum.setWordWrap(True)
        lay.addWidget(self.lbl_durum)
        sira = QHBoxLayout()
        self.btn_denetle = QPushButton(t("↻ Denetle"))
        self.btn_denetle.clicked.connect(self.denetle)
        self.btn_kur = QPushButton(t("⬇ İndir ve kur"))
        self.btn_kur.clicked.connect(self.indir)
        self.btn_kur.setEnabled(False)
        self.btn_atla = QPushButton(t("Bu sürümü atla"))
        self.btn_atla.clicked.connect(self.atla)
        self.btn_atla.hide()
        b_sayfa = QPushButton("GitHub")
        b_sayfa.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(f"https://github.com/{GITHUB_REPO}/releases")))
        b_kapat = QPushButton(t("Kapat"))
        b_kapat.clicked.connect(self.reject)
        for b in (self.btn_denetle, self.btn_kur, self.btn_atla):
            sira.addWidget(b)
        sira.addStretch()
        sira.addWidget(b_sayfa)
        sira.addWidget(b_kapat)
        lay.addLayout(sira)
        if sonuc:
            self.goster(sonuc)
        else:
            self.denetle()

    def denetle(self):
        self.btn_denetle.setEnabled(False)
        self.lbl_durum.setText(t("Denetleniyor…"))
        arkaplanda(son_surumu_getir, bitti=self.goster, hata=self._hata)

    def _hata(self, mesaj):
        self.btn_denetle.setEnabled(True)
        self.lbl_durum.setText(t("Güncelleme denetlenemedi:") + " " + mesaj[:80])

    def goster(self, s):
        self.btn_denetle.setEnabled(True)
        self.sonuc = s
        if not s:
            self.lbl_yeni.setText(t("Henüz yayınlanmış sürüm yok."))
            self.lbl_durum.setText("")
            return
        self.notlar.setMarkdown(s.get("notlar") or "")
        yeni = surum_tuple(s["surum"]) > surum_tuple(SURUM)
        if yeni:
            self.lbl_yeni.setText(t("Yeni sürüm var: {yeni} (sende v{eski})").format(yeni=s["surum"], eski=SURUM))
        else:
            self.lbl_yeni.setText(t("Uygulama güncel (v{surum}).").format(surum=SURUM))
        self.btn_kur.setEnabled(yeni)
        self.btn_atla.setVisible(yeni)
        if yeni and not s.get("dosya"):
            self.lbl_durum.setText(t("Bu sistem için hazır dosya yok; GitHub sayfasından indirebilirsin."))
        else:
            self.lbl_durum.setText("")

    def atla(self):
        if self.sonuc:
            self.ana.ayar["atlanan_surum"] = self.sonuc["surum"]
            ayar_kaydet(self.ana.ayar)
        self.reject()

    def indir(self):
        s = self.sonuc
        if not s:
            return
        if not s.get("dosya") or not getattr(sys, "frozen", False):
            QDesktopServices.openUrl(QUrl(s["sayfa"]))
            return
        self.btn_kur.setEnabled(False)
        self.btn_denetle.setEnabled(False)
        self.ilerleme.show()
        self.ilerleme.setRange(0, 0)
        self.lbl_durum.setText(t("Güncelleme indiriliyor…"))
        istek = QNetworkRequest(QUrl(s["dosya"]))
        istek.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                           QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy)
        istek.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, OTURUM.headers["User-Agent"])
        self.cevap = self.ag.get(istek)
        self.cevap.downloadProgress.connect(self._ilerleme)
        self.cevap.finished.connect(self._indi)

    def _ilerleme(self, alinan, toplam):
        if toplam > 0:
            self.ilerleme.setRange(0, 1000)
            self.ilerleme.setValue(int(1000 * alinan / toplam))
            self.lbl_durum.setText(t("Güncelleme indiriliyor…") + f"  {alinan / 1048576:.1f} / {toplam / 1048576:.1f} MB")

    def _indi(self):
        cevap = self.cevap
        if cevap.error() != QNetworkReply.NetworkError.NoError:
            self.lbl_durum.setText(t("İndirme başarısız:") + " " + cevap.errorString())
            self.btn_kur.setEnabled(True)
            self.btn_denetle.setEnabled(True)
            return
        hedef = os.path.join(tempfile.gettempdir(), self.sonuc.get("dosya_adi") or "ArifESER_EzanVakti_yeni")
        with open(hedef, "wb") as f:
            f.write(bytes(cevap.readAll()))
        cevap.deleteLater()
        self.ilerleme.setValue(1000)
        if IS_WIN:
            self.lbl_durum.setText(t("Kuruluyor, uygulama yeniden açılacak…"))
            QTimer.singleShot(600, lambda: self.ana._guncellemeyi_kur(hedef))
        elif IS_MAC:
            subprocess.Popen(["open", hedef])
            QMessageBox.information(self, KISA_AD, t("Açılan pencerede uygulamayı Uygulamalar (Applications) "
                                                    "klasörüne sürükle, ardından yeniden aç."))
            self.ana.cikis()


# ──────────────────────────────────────────────────────────────
#  Hakkımızda ve Özellikler
# ──────────────────────────────────────────────────────────────
class BilgiPenceresi(QDialog):
    def __init__(self, parent=None, sekme=0):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_ADI} — {t('Hakkımızda')}")
        self.setWindowIcon(QIcon(ikon_ciz()))
        self.resize(740, 660)
        lay = QVBoxLayout(self)

        ust = QHBoxLayout()
        ikon = QLabel()
        ikon.setPixmap(ikon_ciz(128).scaled(72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        ust.addWidget(ikon)
        baslik = QVBoxLayout()
        baslik.addWidget(etiket(APP_ADI, 24, ALTIN, True))
        baslik.addWidget(etiket(t("Sürüm {surum}").format(surum=SURUM) + "  •  " +
                                t("Ücretsiz ve açık kaynak"), 14, ALTIN_ACIK))
        ust.addLayout(baslik)
        ust.addStretch()
        lay.addLayout(ust)

        github = f"https://github.com/{GITHUB_REPO}"
        if EPOSTA:
            iletisim = f"<a href='mailto:{EPOSTA}' style='color:{ALTIN}'>{EPOSTA}</a>"
        else:
            iletisim = f"<a href='{github}/issues' style='color:{ALTIN}'>{github}/issues</a>"
        degerler = {"surum": SURUM, "iletisim": iletisim, "github": github, "altin": ALTIN, "ad": APP_ADI}

        sekmeler = QTabWidget()
        lay.addWidget(sekmeler, 1)
        for baslik_metni, html in ((t("Hakkımızda"), diller.HAKKIMIZDA), (t("Özellikler"), diller.OZELLIKLER)):
            tb = QTextBrowser()
            tb.setOpenExternalLinks(True)
            tb.setHtml(html.get(DIL, html["tr"]).format(**degerler))
            sekmeler.addTab(tb, baslik_metni)
        sekmeler.setCurrentIndex(sekme)

        alt = QHBoxLayout()
        if EPOSTA:
            b_mail = QPushButton("✉ " + EPOSTA)
            b_mail.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("mailto:" + EPOSTA)))
            alt.addWidget(b_mail)
        b_gh = QPushButton("GitHub")
        b_gh.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(github)))
        b_kapat = QPushButton(t("Kapat"))
        b_kapat.clicked.connect(self.accept)
        alt.addWidget(b_gh)
        alt.addStretch()
        alt.addWidget(b_kapat)
        lay.addLayout(alt)


# ──────────────────────────────────────────────────────────────
#  Sayfalar
# ──────────────────────────────────────────────────────────────
class KuranSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__()
        self.ana = ana
        self.sure = None
        self.sure_bilgileri = {}
        self.calan = None              # çalan ayetin sıra indeksi
        self.oynatici = SesCalar()
        self.oynatici.oynatici.mediaStatusChanged.connect(self._medya_durumu)
        self._yuklenen = 0

        lay = QHBoxLayout(self)
        lay.setContentsMargins(22, 10, 22, 8)

        sol = QVBoxLayout()
        self.ara = QLineEdit()
        self.ara.setPlaceholderText(t("🔍 Sure ara…"))
        self.ara.textChanged.connect(self._suz)
        self.liste = QListWidget()
        self.liste.setFixedWidth(260)
        self.liste.currentRowChanged.connect(lambda i: self.sure_ac(i + 1) if i >= 0 else None)
        self.btn_devam = QPushButton(t("🔖 Kaldığım yerden devam"))
        self.btn_devam.clicked.connect(self.kaldigim_yer)
        sol.addWidget(self.ara)
        sol.addWidget(self.liste, 1)
        sol.addWidget(self.btn_devam)
        lay.addLayout(sol)

        sag = QVBoxLayout()
        ust = QHBoxLayout()
        bilgi = QVBoxLayout()
        self.lbl_ad = etiket("", 22, ALTIN, True)
        self.lbl_bilgi = etiket("", 13, ALTIN_ACIK)
        bilgi.addWidget(self.lbl_ad)
        bilgi.addWidget(self.lbl_bilgi)
        ust.addLayout(bilgi)
        ust.addStretch()
        self.btn_dinle = QPushButton(t("▶ Sureyi dinle"))
        self.btn_dinle.clicked.connect(self.dinle_degistir)
        self.chk_meal = QCheckBox(t("Meal"))
        self.chk_meal.setChecked(bool(ana.ayar.get("kuran_meal", True)) and DIL != "ar")
        self.chk_meal.setVisible(DIL != "ar")
        self.chk_meal.toggled.connect(self._meal_degisti)
        b_kucuk = QPushButton("A−")
        b_kucuk.setFixedWidth(44)
        b_kucuk.clicked.connect(lambda: self._yazi(-2))
        b_buyuk = QPushButton("A+")
        b_buyuk.setFixedWidth(44)
        b_buyuk.clicked.connect(lambda: self._yazi(2))
        for w in (self.btn_dinle, self.chk_meal, b_kucuk, b_buyuk):
            ust.addWidget(w)
        sag.addLayout(ust)
        self.metin = QTextBrowser()
        self.metin.setOpenLinks(False)
        self.metin.anchorClicked.connect(self._baglanti)
        sag.addWidget(self.metin, 1)
        self.lbl_alt = etiket(t("Bir ayetin numarasına tıklarsan oradan itibaren dinlersin. Okunan sureler "
                                "bilgisayara kaydedilir, sonra internetsiz de açılır."), 12, ALTIN_ACIK)
        self.lbl_alt.setWordWrap(True)
        sag.addWidget(self.lbl_alt)
        lay.addLayout(sag, 1)

        self._listeyi_doldur()
        arkaplanda(sure_listesi_getir, bitti=self._bilgiler_geldi)

    def _listeyi_doldur(self):
        self.liste.blockSignals(True)
        secili = self.liste.currentRow()
        self.liste.clear()
        for i in range(114):
            no = i + 1
            b = self.sure_bilgileri.get(no)
            ad = sure_adi(no, b)
            alt = b.get("englishNameTranslation", "") if (b and DIL in ("en", "de", "ru")) else ""
            metin = f"{no}. {ad}" + (f" — {alt}" if alt else "") + f"  ({AYET_SAYILARI[i]})"
            QListWidgetItem(metin, self.liste)
        if secili >= 0:
            self.liste.setCurrentRow(secili)
        self.liste.blockSignals(False)
        self._suz(self.ara.text())

    def _bilgiler_geldi(self, veri):
        self.sure_bilgileri = {s["number"]: s for s in veri}
        self._listeyi_doldur()
        if self.sure:
            self._baslik()

    def _suz(self, metin):
        m = sadelestir(metin)
        for i in range(self.liste.count()):
            it = self.liste.item(i)
            it.setHidden(bool(m) and m not in sadelestir(it.text()) and m != str(i + 1))

    def guncelle(self):
        if self.sure is None:
            son = self.ana.ayar.get("kuran_son", {"sure": 1})
            self.liste.setCurrentRow(int(son.get("sure", 1)) - 1)

    def sure_ac(self, no, kaydir_ayet=None):
        self.durdur()
        self._yuklenen += 1
        sira = self._yuklenen
        self.lbl_ad.setText(f"{no}. {sure_adi(no, self.sure_bilgileri.get(no))}")
        self.lbl_bilgi.setText(t("Yükleniyor…"))
        self.metin.setHtml(f"<p style='color:{ALTIN_ACIK}'>{t('Yükleniyor…')}</p>")

        def geldi(s):
            if sira != self._yuklenen:
                return
            self.sure = s
            self._baslik()
            self.ciz(kaydir_ayet)

        def hata(_):
            if sira == self._yuklenen:
                self.lbl_bilgi.setText(t("⚠ Sure yüklenemedi. İnternet bağlantını kontrol et."))
                self.metin.setHtml("")

        arkaplanda(sure_getir, no, MEAL_EDISYON[DIL], bitti=geldi, hata=hata)

    def _baslik(self):
        s = self.sure
        no = s["no"]
        tur = {"Meccan": t("Mekkî"), "Medinan": t("Medenî")}.get(s.get("tur"), "")
        bilgi = self.sure_bilgileri.get(no) or {"name": s["ad_ar"], "englishName": s["ad_en"]}
        self.lbl_ad.setText(f"{no}. {sure_adi(no, bilgi)}   <span style='font-family:\"Traditional Arabic\"; "
                            f"font-size:26px'>{s['ad_ar']}</span>")
        parcalar = [t("{n} ayet").format(n=len(s["ayetler"]))]
        if tur:
            parcalar.append(tur)
        if s.get("meal_adi") and self.chk_meal.isChecked():
            parcalar.append(t("Meal: {ad}").format(ad=self._meal_adi()))
        self.lbl_bilgi.setText("  •  ".join(parcalar))

    def _meal_adi(self):
        if DIL == "tr":
            return t("Diyanet İşleri Başkanlığı")
        return self.sure.get("meal_adi", "") if self.sure else ""

    def ciz(self, kaydir_ayet=None):
        if not self.sure:
            return
        fs = int(self.ana.ayar.get("kuran_yazi", 30))
        meal = self.chk_meal.isChecked() and DIL != "ar"
        fontlar = ", ".join(f"'{f}'" for f in ARAPCA_FONTLAR)
        parcalar = []
        no = self.sure["no"]
        if no not in (1, 9):
            parcalar.append(f"<p dir='rtl' align='center' style=\"font-family:{fontlar}; font-size:{fs}px; "
                            f"color:{ALTIN}\">{BESMELE}</p>")
        for i, a in enumerate(self.sure["ayetler"]):
            arapca = a["arapca"]
            if no not in (1, 9) and a["no"] == 1 and arapca.startswith(BESMELE_UTHMANI):
                arapca = arapca[len(BESMELE_UTHMANI):]
            renk = "#3B3A16" if i == self.calan else ("#0B3A2C" if i % 2 else "#082F24")
            numara = str(a["no"]).translate(_ARAP_RAKAM)
            parca = (f"<a name='a{i}'></a><table width='100%' cellpadding='10' bgcolor='{renk}'><tr><td>"
                     f"<p dir='rtl' align='right' style=\"font-family:{fontlar}; font-size:{fs}px; "
                     f"color:{ALTIN_ACIK}\">{arapca} <a href='ayet:{i}' style='color:{ALTIN}; "
                     f"text-decoration:none'>﴿{numara}﴾</a></p>")
            if meal and a.get("meal"):
                parca += (f"<p dir='ltr' align='left' style='font-size:{max(14, fs // 2)}px; color:{KREM}'>"
                          f"<a href='ayet:{i}' style='color:{ALTIN}; text-decoration:none'><b>{a['no']}.</b></a> "
                          f"{a['meal']}</p>")
            parca += "</td></tr></table>"
            parcalar.append(parca)
        kaydirma = self.metin.verticalScrollBar().value()
        self.metin.setHtml("".join(parcalar))
        if kaydir_ayet is not None:
            QTimer.singleShot(50, lambda: self.metin.scrollToAnchor(f"a{kaydir_ayet}"))
        else:
            QTimer.singleShot(0, lambda: self.metin.verticalScrollBar().setValue(kaydirma))

    def _yazi(self, fark):
        self.ana.ayar["kuran_yazi"] = max(18, min(64, int(self.ana.ayar.get("kuran_yazi", 30)) + fark))
        ayar_kaydet(self.ana.ayar)
        self.ciz()

    def _meal_degisti(self, acik):
        self.ana.ayar["kuran_meal"] = acik
        ayar_kaydet(self.ana.ayar)
        if self.sure:
            self._baslik()
            self.ciz()

    def _baglanti(self, url):
        metin = url.toString()
        if metin.startswith("ayet:"):
            self.cal(int(metin[5:]))

    def dinle_degistir(self):
        if self.calan is not None:
            self.durdur()
        elif self.sure:
            self.cal(0)

    def cal(self, i):
        if not self.sure or not (0 <= i < len(self.sure["ayetler"])):
            self.durdur()
            return
        self.ana.ses.durdur()
        self.ana.kiraat.durdur()
        self.calan = i
        a = self.sure["ayetler"][i]
        self.ana.ayar["kuran_son"] = {"sure": self.sure["no"], "ayet": a["no"]}
        ayar_kaydet(self.ana.ayar)
        self.oynatici.url_cal(KIRAAT_URL.format(a["numara"]))
        self.btn_dinle.setText(t("■ Durdur"))
        self.ciz(kaydir_ayet=i)

    def durdur(self):
        calan = self.calan
        self.calan = None
        self.oynatici.durdur()
        self.btn_dinle.setText(t("▶ Sureyi dinle"))
        if calan is not None:
            self.ciz()

    def _medya_durumu(self, durum):
        if durum == QMediaPlayer.MediaStatus.EndOfMedia and self.calan is not None:
            self.cal(self.calan + 1)
        elif durum == QMediaPlayer.MediaStatus.InvalidMedia and self.calan is not None:
            self.durdur()
            self.lbl_bilgi.setText(t("⚠ Ses açılamadı. İnternet bağlantını kontrol et."))

    def kaldigim_yer(self):
        son = self.ana.ayar.get("kuran_son", {"sure": 1, "ayet": 1})
        no, ayet = int(son.get("sure", 1)), int(son.get("ayet", 1))
        self.liste.blockSignals(True)
        self.liste.setCurrentRow(no - 1)
        self.liste.blockSignals(False)
        self.sure_ac(no, kaydir_ayet=ayet - 1)


class ImsakiyeSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__()
        self.ana = ana
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 12, 28, 8)
        ust = QHBoxLayout()
        self.lbl_baslik = etiket(t("İmsakiye"), 20, ALTIN, True)
        ust.addWidget(self.lbl_baslik)
        ust.addStretch()
        b_pdf = QPushButton(t("📄 PDF olarak kaydet"))
        b_pdf.clicked.connect(self.pdf_kaydet)
        b_yaz = QPushButton(t("🖨 Yazdır"))
        b_yaz.clicked.connect(self.yazdir)
        ust.addWidget(b_pdf)
        ust.addWidget(b_yaz)
        lay.addLayout(ust)
        self.basliklar = [t("Tarih"), t("Gün"), t("Hicri")] + [vakit_ad(a) for a in VAKIT_ANAHTAR]
        self.tablo = tablo_olustur(self.basliklar)
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        lay.addWidget(self.tablo, 1)
        lay.addWidget(etiket(t("Kaynak: Diyanet İşleri Başkanlığı. Altın renkli satır bugündür."), 12, ALTIN_ACIK))

    def satirlar(self):
        bugun = dt.date.today()
        sonuc = []
        for k in self.ana.vakitler:
            g = tarih_coz(k.get("MiladiTarihKisa"))
            if g and g >= bugun:
                sonuc.append((g, k))
        return sorted(sonuc, key=lambda x: x[0])

    def _degerler(self, g, k):
        return [g.strftime("%d.%m.%Y"), gun_adi(g), hicri_metin(k)] + [k.get(a, "") for a in VAKIT_ANAHTAR]

    def guncelle(self):
        self.lbl_baslik.setText(f"{t('İmsakiye')} — {self.ana.konum_metni()}")
        satirlar = self.satirlar()
        self.tablo.setRowCount(len(satirlar))
        bugun = dt.date.today()
        for i, (g, k) in enumerate(satirlar):
            for j, d in enumerate(self._degerler(g, k)):
                h = hucre(d)
                if g == bugun:
                    h.setBackground(QColor(212, 175, 55, 90))
                    f = h.font()
                    f.setBold(True)
                    h.setFont(f)
                elif g.weekday() == 4:
                    h.setForeground(QColor(ALTIN_ACIK))
                self.tablo.setItem(i, j, h)

    def html(self):
        satir_html = ""
        for g, k in self.satirlar():
            stil = " style='background:#F3E7B9;font-weight:bold'" if g == dt.date.today() else ""
            satir_html += f"<tr{stil}>" + "".join(f"<td>{x}</td>" for x in self._degerler(g, k)) + "</tr>"
        basliklar = "".join(f"<th>{b}</th>" for b in self.basliklar)
        yon = "rtl" if DIL == "ar" else "ltr"
        return f"""<html><body dir="{yon}" style="font-family:'Segoe UI'; color:#06281E">
        <h2 style="color:#0E4D3A; text-align:center">{t('İmsakiye')} — {self.ana.konum_metni()}</h2>
        <table width="100%" cellspacing="0" cellpadding="5" border="1" style="border-collapse:collapse; border-color:#D4AF37; font-size:10pt">
        <tr style="background:#0E4D3A; color:#F5EFD9">{basliklar}</tr>{satir_html}</table>
        <p style="font-size:8pt; color:#555">{t('Kaynak: Diyanet İşleri Başkanlığı')} • {KISA_AD} {SURUM}</p></body></html>"""

    def _belge(self):
        d = QTextDocument()
        d.setHtml(self.html())
        return d

    def pdf_kaydet(self):
        ad = f"Imsakiye_{sadelestir(self.ana.konum_metni()).replace('/', '_')}.pdf"
        yol, _ = QFileDialog.getSaveFileName(self, t("📄 PDF olarak kaydet"),
                                             os.path.join(os.path.expanduser("~"), ad), "PDF (*.pdf)")
        if not yol:
            return
        yazici = QPrinter(QPrinter.HighResolution)
        yazici.setOutputFormat(QPrinter.PdfFormat)
        yazici.setOutputFileName(yol)
        yazici.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF(12, 12, 12, 12)))
        self._belge().print_(yazici)
        QDesktopServices.openUrl(QUrl.fromLocalFile(yol))

    def yazdir(self):
        yazici = QPrinter(QPrinter.HighResolution)
        if QPrintDialog(yazici, self).exec() == QDialog.Accepted:
            self._belge().print_(yazici)


class KibleSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__()
        self.ana = ana
        lay = QHBoxLayout(self)
        lay.setContentsMargins(28, 16, 28, 16)
        self.pusula = KiblePusulasi()
        lay.addWidget(self.pusula, 3)
        sag = QVBoxLayout()
        sag.addWidget(etiket(t("🕋  Kıble Yönü"), 22, ALTIN, True))
        self.lbl_konum = etiket("", 15, ALTIN_ACIK)
        self.lbl_aci = etiket("—", 44, ALTIN, True)
        self.lbl_yon = etiket("", 17)
        self.lbl_mesafe = etiket("", 14, ALTIN_ACIK)
        self.lbl_saat = etiket("", 14)
        self.lbl_saat.setWordWrap(True)
        for w in (self.lbl_konum, self.lbl_aci, self.lbl_yon, self.lbl_mesafe, self.lbl_saat):
            sag.addWidget(w)
        ipucu = QLabel(t("Nasıl kullanılır: Telefonundaki pusula ile <b>kuzeyi</b> (kırmızı harf) bul. Yüzünü "
                         "kuzeye dönüp saat yönünde yukarıdaki açı kadar dön; Kâbe simgesinin gösterdiği yön "
                         "kıbledir.<br><br><b>Kıble saati</b>: o saatte güneşe dönen kişi kıbleye dönmüş olur — "
                         "pusula gerektirmez."))
        ipucu.setWordWrap(True)
        ipucu.setStyleSheet(f"font-size:13px; color:{KREM}; margin-top:10px;")
        sag.addWidget(ipucu)
        b = QPushButton(t("↻ Konumu yeniden hesapla"))
        b.clicked.connect(lambda: self.ana.koordinat_guncelle(zorla=True))
        sag.addWidget(b, 0, Qt.AlignLeft)
        sag.addStretch()
        lay.addLayout(sag, 2)

    def guncelle(self):
        self.lbl_konum.setText(f"📍 {self.ana.konum_metni()}")
        k = self.ana.ayar.get("koordinat")
        if k:
            aci = kible_acisi(k["lat"], k["lon"])
            self.pusula.aci_ayarla(aci)
            self.lbl_aci.setText(f"{aci:.0f}°")
            self.lbl_yon.setText(t("Kuzeyden saat yönünde • {yon}").format(yon=yon_adi(aci)))
            km = f"{kabe_mesafesi(k['lat'], k['lon']):,.0f}".replace(",", ".")
            self.lbl_mesafe.setText(t("Kâbe'ye uzaklık: {km} km").format(km=km))
        else:
            self.pusula.aci_ayarla(None)
            self.lbl_aci.setText("—")
        kayit = gun_kaydi(self.ana.vakitler, dt.date.today())
        if kayit and kayit.get("KibleSaati"):
            self.lbl_saat.setText(t("☀ Bugünün kıble saati: {saat}").format(
                saat=f"<b style='color:{ALTIN}'>{kayit['KibleSaati']}</b>"))


class DiniGunlerSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__()
        self.ana = ana
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 12, 28, 8)
        lay.addWidget(etiket(t("🌙  Mübarek Gün ve Geceler"), 20, ALTIN, True))
        self.lbl_ramazan = etiket("", 18, KREM, True, Qt.AlignCenter)
        self.lbl_ramazan.setObjectName("afis")
        lay.addWidget(self.lbl_ramazan)
        self.tablo = tablo_olustur([t("Tarih"), t("Gün"), t("Mübarek gün / gece"), t("Kalan")])
        self.tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        lay.addWidget(self.tablo, 1)
        notu = etiket(t("Kaynak: Diyanet İşleri Başkanlığı dini günler takvimi. Kandil tarihleri, kandil "
                        "gecesinin başladığı akşamı gösterir."), 12, ALTIN_ACIK)
        notu.setWordWrap(True)
        lay.addWidget(notu)

    def guncelle(self):
        bugun = dt.date.today()
        gelecek = [(dt.date.fromisoformat(tr), ad) for tr, ad in DINI_GUNLER if dt.date.fromisoformat(tr) >= bugun]
        self.tablo.setRowCount(len(gelecek))
        for i, (g, ad) in enumerate(gelecek):
            kalan = (g - bugun).days
            kalan_metin = t("Bugün") if kalan == 0 else (t("Yarın") if kalan == 1 else t("{n} gün").format(n=kalan))
            for j, d in enumerate([miladi_yaz(g, False), gun_adi(g), dini_ad(ad), kalan_metin]):
                h = hucre(d, Qt.AlignLeft | Qt.AlignVCenter if j == 2 else Qt.AlignCenter)
                if kalan <= 1:
                    h.setBackground(QColor(212, 175, 55, 90))
                self.tablo.setItem(i, j, h)
        self.lbl_ramazan.setText(self.ana.ramazan_metni(bugun) or "")
        self.lbl_ramazan.setVisible(bool(self.lbl_ramazan.text()))


class ZikirmatikSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__()
        self.ana = ana
        self.setFocusPolicy(Qt.StrongFocus)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 12, 28, 12)
        ust = QHBoxLayout()
        ust.addWidget(etiket(t("📿  Zikirmatik"), 20, ALTIN, True))
        ust.addStretch()
        ust.addWidget(QLabel(t("Zikir:")))
        self.cmb_zikir = QComboBox()
        for ad, _, _ in ZIKIRLER:
            self.cmb_zikir.addItem(ad)
        self.cmb_zikir.setCurrentIndex(min(int(ana.ayar.get("zikir_secili", 0)), len(ZIKIRLER) - 1))
        ust.addWidget(self.cmb_zikir)
        ust.addWidget(QLabel(t("Hedef:")))
        self.cmb_hedef = QComboBox()
        for h in (33, 99, 100, 500, 1000, 0):
            self.cmb_hedef.addItem(t("Sınırsız") if h == 0 else str(h), h)
        idx = self.cmb_hedef.findData(int(ana.ayar.get("zikir_hedef", 33)))
        self.cmb_hedef.setCurrentIndex(max(idx, 0))
        ust.addWidget(self.cmb_hedef)
        lay.addLayout(ust)
        lay.addStretch()

        self.lbl_arapca = QLabel("")
        self.lbl_arapca.setFont(arapca_font(28))
        self.lbl_arapca.setAlignment(Qt.AlignCenter)
        self.lbl_arapca.setStyleSheet(f"color:{ALTIN};")
        self.lbl_anlam = etiket("", 15, ALTIN_ACIK, hiza=Qt.AlignCenter)
        lay.addWidget(self.lbl_arapca)
        lay.addWidget(self.lbl_anlam)

        self.btn = QPushButton("0")
        self.btn.setObjectName("zikirBtn")
        self.btn.setFixedSize(220, 220)
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.clicked.connect(self.artir)
        lay.addWidget(self.btn, 0, Qt.AlignCenter)
        self.ilerleme = QProgressBar()
        self.ilerleme.setTextVisible(False)
        self.ilerleme.setFixedHeight(8)
        lay.addWidget(self.ilerleme)
        self.lbl_durum = etiket("", 15, KREM, hiza=Qt.AlignCenter)
        lay.addWidget(self.lbl_durum)
        alt = QHBoxLayout()
        alt.addStretch()
        b_geri = QPushButton(t("− Geri al"))
        b_geri.clicked.connect(lambda: self.degistir(-1))
        b_sifir = QPushButton(t("↺ Sıfırla"))
        b_sifir.clicked.connect(self.sifirla)
        alt.addWidget(b_geri)
        alt.addWidget(b_sifir)
        alt.addStretch()
        lay.addLayout(alt)
        lay.addWidget(etiket(t("İpucu: Boşluk veya Enter tuşuyla da sayabilirsin."), 12, ALTIN_ACIK,
                             hiza=Qt.AlignCenter))
        lay.addStretch()

        self._kayit = QTimer(self, singleShot=True, interval=1200)
        self._kayit.timeout.connect(lambda: ayar_kaydet(self.ana.ayar))
        self.cmb_zikir.currentIndexChanged.connect(self._secim_degisti)
        self.cmb_hedef.currentIndexChanged.connect(self._secim_degisti)
        self._secim_degisti()

    def _ad(self):
        return ZIKIRLER[self.cmb_zikir.currentIndex()][0]

    def _sayi(self):
        return int(self.ana.ayar["zikir"].get(self._ad(), 0))

    def _secim_degisti(self, *_):
        _, arapca, anlam = ZIKIRLER[self.cmb_zikir.currentIndex()]
        self.lbl_arapca.setText(arapca)
        self.lbl_anlam.setText(t(anlam))
        self.ana.ayar["zikir_secili"] = self.cmb_zikir.currentIndex()
        self.ana.ayar["zikir_hedef"] = self.cmb_hedef.currentData()
        self._kayit.start()
        self.goster()

    def goster(self):
        sayi = self._sayi()
        hedef = self.cmb_hedef.currentData()
        self.btn.setText(str(sayi))
        if hedef:
            self.ilerleme.setRange(0, hedef)
            kalan = sayi % hedef
            self.ilerleme.setValue(hedef if (sayi and kalan == 0) else kalan)
            tur = sayi // hedef
            metin = f"{kalan} / {hedef}"
            if tur:
                metin += "   •   " + t("{n} tur tamamlandı").format(n=tur)
            self.lbl_durum.setText(metin)
        else:
            self.ilerleme.setRange(0, 1)
            self.ilerleme.setValue(0)
            self.lbl_durum.setText(t("Toplam: {n}").format(n=sayi))

    def degistir(self, fark):
        self.ana.ayar["zikir"][self._ad()] = max(0, self._sayi() + fark)
        self._kayit.start()
        self.goster()

    def artir(self):
        self.degistir(1)
        hedef = self.cmb_hedef.currentData()
        if hedef and self._sayi() % hedef == 0:
            windows_bildirim_sesi()
            self.lbl_durum.setText(t("✓ {n} tamamlandı — Allah kabul etsin").format(n=hedef))

    def sifirla(self):
        self.ana.ayar["zikir"][self._ad()] = 0
        self._kayit.start()
        self.goster()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.artir()
        elif e.key() == Qt.Key_Backspace:
            self.degistir(-1)
        else:
            super().keyPressEvent(e)


class EsmaSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__()
        self.ana = ana
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 12, 28, 8)
        ust = QHBoxLayout()
        ust.addWidget(etiket(t("✦  Esmaül Hüsna — Allah'ın 99 Güzel İsmi"), 20, ALTIN, True))
        ust.addStretch()
        self.ara = QLineEdit()
        self.ara.setPlaceholderText(t("🔍 Ara…"))
        self.ara.setFixedWidth(220)
        self.ara.textChanged.connect(self.suz)
        ust.addWidget(self.ara)
        lay.addLayout(ust)
        self.lbl_gunun = QLabel("")
        self.lbl_gunun.setObjectName("afis")
        self.lbl_gunun.setWordWrap(True)
        lay.addWidget(self.lbl_gunun)
        basliklar = [t("No"), t("İsim"), t("Arapça")] + ([] if DIL == "ar" else [t("Anlamı")])
        self.tablo = tablo_olustur(basliklar)
        hh = self.tablo.horizontalHeader()
        for i in range(3):
            hh.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(len(basliklar) - 1, QHeaderView.Stretch)
        self.tablo.setRowCount(len(ESMAUL_HUSNA))
        for i, (ad, arapca, _) in enumerate(ESMAUL_HUSNA):
            self.tablo.setItem(i, 0, hucre(i + 1))
            isim = hucre(ad, Qt.AlignLeft | Qt.AlignVCenter)
            isim.setForeground(QColor(ALTIN))
            f = isim.font()
            f.setBold(True)
            isim.setFont(f)
            self.tablo.setItem(i, 1, isim)
            ar = hucre(arapca)
            ar.setFont(arapca_font(16))
            ar.setForeground(QColor(ALTIN_ACIK))
            self.tablo.setItem(i, 2, ar)
            if DIL != "ar":
                self.tablo.setItem(i, 3, hucre(esma_anlam(i), Qt.AlignLeft | Qt.AlignVCenter))
        self.tablo.resizeRowsToContents()
        lay.addWidget(self.tablo, 1)

    def guncelle(self):
        i = gunun_esmasi_no()
        ad, arapca, _ = ESMAUL_HUSNA[i]
        anlam = esma_anlam(i)
        self.lbl_gunun.setText(t("Günün ismi ({n}):").format(n=i + 1) +
                               f" <b style='color:{ALTIN}'>{ad}</b> ({arapca})" + (f" — {anlam}" if anlam else ""))
        self.tablo.selectRow(i)

    def suz(self, metin):
        m = sadelestir(metin)
        for i, (ad, arapca, _) in enumerate(ESMAUL_HUSNA):
            self.tablo.setRowHidden(i, bool(m) and m not in sadelestir(ad) and m not in sadelestir(esma_anlam(i))
                                    and metin.strip() not in arapca)


def konum_metni(ayar):
    if not ayar.get("ilce_id"):
        return t("Konum seçilmedi")
    ilce, sehir = tr_baslik(ayar["ilce_adi"]), tr_baslik(ayar["sehir_adi"])
    ad = ayar.get("gorunen_ad") or ilce
    return sehir if sadelestir(ad) == sadelestir(sehir) else f"{ad} / {sehir}"


def gunun_esmasi_no(gun=None):
    return (gun or dt.date.today()).toordinal() % len(ESMAUL_HUSNA)


# ──────────────────────────────────────────────────────────────
#  Ana pencere
# ──────────────────────────────────────────────────────────────
class AnaPencere(QMainWindow):
    def __init__(self, ayar):
        super().__init__()
        self.ayar = ayar
        self.ses = SesCalar()
        self.kiraat = SesCalar()
        self.kiraat.oynatici.playbackStateChanged.connect(self._kiraat_durumu)
        self.vakitler = onbellekten_vakitler(self.ayar["ilce_id"]) if self.ayar.get("ilce_id") else []
        self.bildirilenler = set()
        self.son_gun = None
        self.ayet = None
        self.afis = ""
        self._veri_yukleniyor = False
        self._cikis = False
        self._ayarlar_acik = False

        self.setWindowTitle(APP_ADI)
        self.setWindowIcon(QIcon(ikon_ciz()))
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        ekran = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1140, ekran.width() - 40), min(880, ekran.height() - 40))
        self.setMinimumSize(920, 680)

        self._arayuz_kur()
        self._tepsi_kur()
        self.hava_metni = ""
        self._hava_zaman = 0.0
        self._hava_yukleniyor = False
        self.widget = MasaustuWidget(self)
        self.zikir = ZikirWidget(self)
        if self.ayar.get("widget_acik", True):
            self.widget.show()
        if self.ayar.get("zikir_widget_acik"):
            self.zikir.show()

        self.zamanlayici = QTimer(self, interval=1000)
        self.zamanlayici.timeout.connect(self.tik)
        self.zamanlayici.start()
        self.gorunurluk_zamanlayici = QTimer(self, interval=1000)
        self.gorunurluk_zamanlayici.timeout.connect(self.gorunurluk_kontrol)
        self.gorunurluk_zamanlayici.start()
        self.yenileme = QTimer(self, interval=30 * 60 * 1000)
        self.yenileme.timeout.connect(self.veri_kontrol)
        self.yenileme.start()
        self.guncelleme_zamanlayici = QTimer(self, interval=6 * 3600 * 1000)
        self.guncelleme_zamanlayici.timeout.connect(lambda: self.guncelleme_denetle(sessiz=True))
        self.guncelleme_zamanlayici.start()

        self.konum_yazisini_guncelle()
        if self.ayar.get("ilce_id"):
            self.veri_kontrol()
            self.koordinat_guncelle()
        else:
            self.lbl_durum.setText(t("İlk açılış: konum bulunuyor…"))
            arkaplanda(konum_bul, bitti=self._ilk_konum, hata=lambda _: self.ayarlari_ac())
        if self.ayar.get("guncelleme_denetle", True):
            QTimer.singleShot(8000, lambda: self.guncelleme_denetle(sessiz=True))
        self.tik()

    # ---------- arayüz ----------
    def _arayuz_kur(self):
        kok = ArkaPlan()
        self.setCentralWidget(kok)
        dis = QVBoxLayout(kok)
        dis.setContentsMargins(1, 1, 1, 1)
        dis.setSpacing(0)
        self.baslik = BaslikCubugu(self)
        dis.addWidget(self.baslik)

        sekme_lay = QHBoxLayout()
        sekme_lay.setContentsMargins(18, 0, 18, 0)
        sekme_lay.setSpacing(0)
        self.sekme_grubu = QButtonGroup(self)
        self.sayfalar = QStackedWidget()
        dis.addLayout(sekme_lay)
        dis.addWidget(self.sayfalar, 1)

        self.ana_sayfa = self._ana_sayfa_kur()
        self.kuran = KuranSayfasi(self)
        self.imsakiye = ImsakiyeSayfasi(self)
        self.kible = KibleSayfasi(self)
        self.dini = DiniGunlerSayfasi(self)
        self.zikir = ZikirmatikSayfasi(self)
        self.esma = EsmaSayfasi(self)
        for i, (ad, sayfa) in enumerate([(t("🕌 Vakitler"), self.ana_sayfa), (t("📖 Kur'an-ı Kerim"), self.kuran),
                                         (t("📅 İmsakiye"), self.imsakiye), (t("🕋 Kıble"), self.kible),
                                         (t("🌙 Dini Günler"), self.dini), (t("📿 Zikirmatik"), self.zikir),
                                         (t("✦ Esmaül Hüsna"), self.esma)]):
            b = QPushButton(ad)
            b.setObjectName("sekme")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            self.sekme_grubu.addButton(b, i)
            sekme_lay.addWidget(b)
            self.sayfalar.addWidget(sayfa)
        sekme_lay.addStretch()
        self.sekme_grubu.button(0).setChecked(True)
        self.sekme_grubu.idClicked.connect(self._sekme_degisti)

        alt = QHBoxLayout()
        alt.setContentsMargins(28, 0, 4, 4)
        self.lbl_durum = etiket("", 12, ALTIN_ACIK)
        self.btn_sesi_durdur = QPushButton(t("■ Ezanı durdur"))
        self.btn_sesi_durdur.clicked.connect(self.sesi_durdur)
        self.btn_sesi_durdur.hide()
        alt.addWidget(self.lbl_durum)
        alt.addStretch()
        alt.addWidget(self.btn_sesi_durdur)
        alt.addWidget(QSizeGrip(self), 0, Qt.AlignBottom | Qt.AlignRight)
        dis.addLayout(alt)
        self._yazi_boyutlari()

    def _ana_sayfa_kur(self):
        sayfa = QWidget()
        icerik = QVBoxLayout(sayfa)
        icerik.setContentsMargins(28, 4, 28, 6)
        icerik.setSpacing(10)

        self.lbl_besmele = QLabel(BESMELE)
        self.lbl_besmele.setFont(arapca_font(24))
        self.lbl_besmele.setAlignment(Qt.AlignCenter)
        self.lbl_besmele.setStyleSheet(f"color:{ALTIN};")
        self.lbl_saat = QLabel("--:--:--")
        self.lbl_saat.setAlignment(Qt.AlignCenter)
        tarih_sira = QHBoxLayout()
        self.lbl_tarih = etiket("", 17)
        self.lbl_hicri = etiket("", 17, ALTIN_ACIK)
        tarih_sira.addStretch()
        tarih_sira.addWidget(self.lbl_tarih)
        tarih_sira.addWidget(etiket("  •  ", 17, ALTIN))
        tarih_sira.addWidget(self.lbl_hicri)
        tarih_sira.addStretch()
        self.lbl_afis = QLabel("")
        self.lbl_afis.setObjectName("afis")
        self.lbl_afis.setAlignment(Qt.AlignCenter)
        self.lbl_afis.setWordWrap(True)
        self.lbl_afis.hide()
        icerik.addWidget(self.lbl_besmele)
        icerik.addWidget(self.lbl_saat)
        icerik.addLayout(tarih_sira)
        icerik.addWidget(self.lbl_afis)

        sayac = QFrame()
        sayac.setObjectName("sayacKutu")
        sl = QVBoxLayout(sayac)
        sl.setContentsMargins(24, 10, 24, 12)
        self.lbl_sonraki = etiket("", 16, ALTIN_ACIK, hiza=Qt.AlignCenter)
        self.lbl_sayac = QLabel("--:--:--")
        self.lbl_sayac.setAlignment(Qt.AlignCenter)
        self.ilerleme = QProgressBar()
        self.ilerleme.setRange(0, 1000)
        self.ilerleme.setTextVisible(False)
        self.ilerleme.setFixedHeight(8)
        sl.addWidget(self.lbl_sonraki)
        sl.addWidget(self.lbl_sayac)
        sl.addWidget(self.ilerleme)
        icerik.addWidget(sayac)

        kartlar = QHBoxLayout()
        kartlar.setSpacing(10)
        self.kartlar = {}
        for anahtar in VAKIT_ANAHTAR:
            k = VakitKarti(vakit_ad(anahtar))
            kartlar.addWidget(k)
            self.kartlar[anahtar] = k
        icerik.addLayout(kartlar)

        ayet = QFrame()
        ayet.setObjectName("kart")
        al = QVBoxLayout(ayet)
        al.setContentsMargins(18, 10, 18, 10)
        ust = QHBoxLayout()
        ust.addWidget(etiket(t("📖  Günün Ayeti"), 16, ALTIN, True))
        ust.addStretch()
        self.btn_dinle = QPushButton(t("🔊 Dinle"))
        self.btn_dinle.setToolTip(t("Ayetin Arapça kıraatini dinle (Mişari Raşid el-Afasi)"))
        self.btn_dinle.setCursor(Qt.PointingHandCursor)
        self.btn_dinle.clicked.connect(self.kiraat_degistir)
        self.btn_ayet = QPushButton(t("Başka bir ayet"))
        self.btn_ayet.setCursor(Qt.PointingHandCursor)
        self.btn_ayet.clicked.connect(lambda: self.ayet_yukle(random.randint(1, TOPLAM_AYET), gunluk=False))
        ust.addWidget(self.btn_dinle)
        ust.addWidget(self.btn_ayet)
        al.addLayout(ust)

        kaydir = QScrollArea()
        kaydir.setWidgetResizable(True)
        kaydir.setMinimumHeight(110)
        ic = QWidget()
        il = QVBoxLayout(ic)
        il.setContentsMargins(0, 0, 8, 0)
        self.lbl_arapca = QLabel("")
        self.lbl_arapca.setFont(arapca_font(26))
        self.lbl_arapca.setWordWrap(True)
        self.lbl_arapca.setAlignment(Qt.AlignRight)
        self.lbl_arapca.setLayoutDirection(Qt.RightToLeft)
        self.lbl_arapca.setStyleSheet(f"color:{ALTIN_ACIK};")
        self.lbl_meal = etiket(t("Ayet yükleniyor…"), 16)
        self.lbl_meal.setWordWrap(True)
        self.lbl_ayet_kaynak = etiket("", 13, ALTIN, hiza=Qt.AlignRight)
        for w in (self.lbl_arapca, self.lbl_meal, self.lbl_ayet_kaynak):
            w.setTextInteractionFlags(Qt.TextSelectableByMouse)
            il.addWidget(w)
        il.addStretch()
        kaydir.setWidget(ic)
        al.addWidget(kaydir)
        icerik.addWidget(ayet, 1)

        self.lbl_esma = QLabel("")
        self.lbl_esma.setAlignment(Qt.AlignCenter)
        self.lbl_esma.setStyleSheet(f"font-size:14px; color:{KREM};")
        self.lbl_esma.setCursor(Qt.PointingHandCursor)
        self.lbl_esma.mousePressEvent = lambda _: self.sekmeye_git(6)
        icerik.addWidget(self.lbl_esma)
        return sayfa

    def _tepsi_kur(self):
        self.tepsi = QSystemTrayIcon(QIcon(ikon_ciz()), self)
        m = QMenu()
        m.addAction(t("Göster"), self.goster)
        m.addAction(t("Widget göster / gizle"), self.widget_degistir)
        m.addAction(t("Ezanı durdur"), self.sesi_durdur)
        m.addAction(t("Ayarlar"), self.ayarlari_ac)
        m.addAction(t("Hakkımızda"), lambda: self.bilgi_ac(0))
        m.addAction(t("Özellikler"), lambda: self.bilgi_ac(1))
        m.addAction(t("🔄 Güncellemeler"), lambda: self.guncelleme_denetle(sessiz=False))
        m.addSeparator()
        m.addAction(t("Çıkış"), self.cikis)
        self.tepsi.setContextMenu(m)
        self.tepsi.activated.connect(
            lambda neden: self.goster() if neden == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tepsi.messageClicked.connect(self.goster)
        self.tepsi.show()

    def _yazi_boyutlari(self):
        h = self.height()
        saat_px = max(52, min(int(h * 0.095), 150))
        sayac_px = max(40, min(int(h * 0.065), 110))
        self.lbl_saat.setStyleSheet(f"font-size:{saat_px}px; font-weight:300; letter-spacing:2px;")
        self.lbl_sayac.setStyleSheet(f"color:{ALTIN}; font-size:{sayac_px}px; font-weight:bold;")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._yazi_boyutlari()

    def sekmeye_git(self, i):
        self.sekme_grubu.button(i).setChecked(True)
        self._sekme_degisti(i)

    def _sekme_degisti(self, i):
        self.sayfalar.setCurrentIndex(i)
        sayfa = self.sayfalar.currentWidget()
        if hasattr(sayfa, "guncelle"):
            sayfa.guncelle()
        if sayfa is self.zikir:
            self.zikir.setFocus()

    # ---------- pencere düğmeleri ----------
    def tam_ekran_degistir(self):
        if self.isMaximized():
            self.showNormal()
            self.baslik.btn_tam.setText("⛶")
        else:
            self.showMaximized()
            self.baslik.btn_tam.setText("🗗")
        self.centralWidget().update()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape and self.isMaximized():
            self.tam_ekran_degistir()
        elif e.key() == Qt.Key_F11:
            self.tam_ekran_degistir()
        else:
            super().keyPressEvent(e)

    def goster(self):
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, e):
        if self._cikis:
            e.accept()
            return
        e.ignore()
        self.hide()
        if not self.ayar.get("tepsi_bilgisi_gosterildi"):
            self.tepsi.showMessage(KISA_AD, t("Uygulama arka planda çalışmaya devam ediyor. Vakit bildirimleri "
                                              "gelmeye devam edecek. Tamamen kapatmak için tepsi simgesine sağ "
                                              "tıkla → Çıkış."), QIcon(ikon_ciz()), 6000)
            self.ayar["tepsi_bilgisi_gosterildi"] = True
            ayar_kaydet(self.ayar)

    def cikis(self):
        self._cikis = True
        ayar_kaydet(self.ayar)
        self.ses.durdur()
        self.kiraat.durdur()
        self.kuran.oynatici.durdur()
        self.tepsi.hide()
        self.widget.close()
        self.close()
        QApplication.quit()

    def yeniden_baslat(self):
        program, argumanlar = _calistirma_komutu()
        QProcess.startDetached(program, argumanlar + ["--yeniden"])
        self.cikis()

    def _hava_kontrol(self):
        if self._hava_yukleniyor or not self.ayar.get("ilce_id"):
            return
        if time.time() - self._hava_zaman < 1800:
            return
        self._hava_yukleniyor = True
        arkaplanda(hava_tam, dict(self.ayar), bitti=self._hava_geldi, hata=self._hava_hata)

    def _hava_geldi(self, sonuc):
        self._hava_yukleniyor = False
        self._hava_zaman = time.time()
        h = sonuc["hava"]
        self.hava_metni = f"{h['simge']} {h['sicaklik']}°  {h['aciklama']}"
        if self.ayar.get("hava_koord") != sonuc["koord"]:
            self.ayar["hava_koord"] = sonuc["koord"]
            ayar_kaydet(self.ayar)

    def _hava_hata(self, _=None):
        self._hava_yukleniyor = False
        self._hava_zaman = time.time() - 1200  # 10 dk sonra yeniden dene

    def gorunurluk_kontrol(self):
        """Widget'lar yalnızca ayar açıksa ve masaüstü ön plandaysa görünür."""
        masa = masaustu_on_planda()
        for pencere, anahtar in ((self.widget, "widget_acik"), (self.zikir, "zikir_widget_acik")):
            olmali = bool(self.ayar.get(anahtar, anahtar == "widget_acik")) and masa
            if pencere.isVisible() != olmali:
                pencere.setVisible(olmali)

    def zikir_degistir(self):
        acik = not self.ayar.get("zikir_widget_acik", False)
        self.ayar["zikir_widget_acik"] = acik
        ayar_kaydet(self.ayar)
        self.gorunurluk_kontrol()

    def widget_degistir(self):
        acik = not self.ayar.get("widget_acik", True)
        self.ayar["widget_acik"] = acik
        ayar_kaydet(self.ayar)
        self.gorunurluk_kontrol()
        if acik:
            self.tik()

    def sesi_durdur(self):
        self.ses.durdur()
        self.btn_sesi_durdur.hide()

    def bilgi_ac(self, sekme=0):
        BilgiPenceresi(self if self.isVisible() else None, sekme if isinstance(sekme, int) else 0).exec()

    # ---------- ayarlar ----------
    def ayarlari_ac(self):
        if self._ayarlar_acik:
            return
        self._ayarlar_acik = True
        eski = (self.ayar.get("ilce_id"), self.ayar.get("gorunen_ad"))
        eski_dil = self.ayar.get("dil")
        d = AyarlarPenceresi(self, self if self.isVisible() else None)
        sonuc = d.exec()
        self._ayarlar_acik = False
        if sonuc == QDialog.Accepted:
            if self.ayar.get("dil") != eski_dil:
                dil_ayarla(self.ayar["dil"])
                cevap = QMessageBox.question(self, KISA_AD, t("Dil değişikliği için uygulama yeniden başlatılsın mı?"))
                if cevap == QMessageBox.Yes:
                    self.yeniden_baslat()
                    return
            self.widget.ayarlari_uygula()
            self.gorunurluk_kontrol()
            if self.ayar.get("ilce_id") != eski[0]:
                self.vakitler = onbellekten_vakitler(self.ayar["ilce_id"])
                self.bildirilenler.clear()
                self.veri_kontrol(zorla=True)
            if (self.ayar.get("ilce_id"), self.ayar.get("gorunen_ad")) != eski:
                self.koordinat_guncelle(zorla=True)
            self.son_gun = None
            self.konum_yazisini_guncelle()
            self.tik()
            self.zamanlamayi_yenile()

    def _ilk_konum(self, k):
        self.ayar.update(k)
        ayar_kaydet(self.ayar)
        self.konum_yazisini_guncelle()
        self.veri_kontrol(zorla=True)
        self.koordinat_guncelle(zorla=True)
        self.tepsi.showMessage(KISA_AD, t("Konumun {yer} olarak ayarlandı. Değiştirmek için ⚙ Ayarlar'a gir.")
                               .format(yer=self.konum_metni()), QIcon(ikon_ciz()), 6000)

    def konum_metni(self):
        return konum_metni(self.ayar)

    def konum_yazisini_guncelle(self):
        self.baslik.lbl_konum.setText("📍 " + self.konum_metni())

    def koordinat_guncelle(self, zorla=False):
        if not self.ayar.get("ilce_id"):
            return
        ad = self.ayar.get("gorunen_ad") or tr_baslik(self.ayar["ilce_adi"])
        sehir, ulke = tr_baslik(self.ayar["sehir_adi"]), tr_baslik(self.ayar["ulke_adi"])
        sorgu = f"{sehir}, {ulke}" if sadelestir(ad) == sadelestir(sehir) else f"{ad}, {sehir}, {ulke}"
        k = self.ayar.get("koordinat")
        if not zorla and k and k.get("sorgu") == sorgu:
            return

        def geldi(sonuc):
            self.ayar["koordinat"] = sonuc
            ayar_kaydet(self.ayar)
            self.kible.guncelle()

        arkaplanda(koordinat_bul, sorgu, bitti=geldi)

    # ---------- veri ----------
    def veri_kontrol(self, zorla=False):
        if not self.ayar.get("ilce_id") or self._veri_yukleniyor:
            return
        tarihler = [d for d in (tarih_coz(k.get("MiladiTarihKisa")) for k in self.vakitler) if d]
        kalan = (max(tarihler) - dt.date.today()).days if tarihler else -1
        if zorla or kalan < 7:
            self._veri_yukleniyor = True
            self.lbl_durum.setText(t("Diyanet'ten vakitler alınıyor…"))
            arkaplanda(vakitleri_getir, self.ayar["ilce_id"],
                       bitti=self._vakitler_geldi, hata=self._vakit_hatasi)

    def zamanlamayi_yenile(self):
        if self.vakitler and (IS_WIN or IS_MAC):
            arkaplanda(bildirimleri_zamanla, json.loads(json.dumps(self.ayar)), list(self.vakitler))

    def _vakitler_geldi(self, veri):
        self._veri_yukleniyor = False
        self.vakitler = veri
        self.zamanlamayi_yenile()
        self.son_gun = None
        self.lbl_durum.setText(t("Kaynak: Diyanet İşleri Başkanlığı") + "  •  " +
                               t("Güncellendi: {zaman}").format(zaman=dt.datetime.now().strftime('%d.%m.%Y %H:%M'))
                               + f"  •  v{SURUM}")
        self.tik()

    def _vakit_hatasi(self, mesaj):
        self._veri_yukleniyor = False
        if self.vakitler:
            self.lbl_durum.setText(t("İnternet yok — kayıtlı vakitler gösteriliyor. 30 dk sonra tekrar denenecek."))
        else:
            self.lbl_durum.setText(t("⚠ Vakitler alınamadı ({hata}). İnternet bağlantını kontrol et.")
                                   .format(hata=mesaj[:50]))

    # ---------- ayet ----------
    def ayet_yukle(self, numara, gunluk=True):
        self.btn_ayet.setEnabled(False)

        def geldi(a):
            self.btn_ayet.setEnabled(True)
            if gunluk:
                a["tarih"] = dt.date.today().isoformat()
                self.ayar["gunun_ayeti"] = a
                ayar_kaydet(self.ayar)
            self.ayet_goster(a)

        def hata(_):
            self.btn_ayet.setEnabled(True)
            if not self.ayet:
                self.lbl_meal.setText(t("Ayet yüklenemedi. İnternet bağlantını kontrol et."))

        arkaplanda(ayet_getir, numara, MEAL_EDISYON[DIL], bitti=geldi, hata=hata)

    def ayet_goster(self, a):
        self.ayet = a
        self.kiraat.durdur()
        self.lbl_arapca.setText(a["arapca"])
        self.lbl_meal.setText(a.get("meal", ""))
        self.lbl_meal.setVisible(bool(a.get("meal")))
        sure = sure_adi(a["sure_no"], a.get("sure_bilgi"))
        meal_adi = t("Diyanet İşleri Meali") if DIL == "tr" else a.get("meal_adi", "")
        self.lbl_ayet_kaynak.setText(t("{sure} Suresi, {ayet}. Ayet").format(sure=sure, ayet=a["ayet_no"]) +
                                     (f"  —  {meal_adi}" if meal_adi else ""))

    def gunun_ayeti(self):
        kayit = self.ayar.get("gunun_ayeti")
        uygun = bool(kayit) and kayit.get("edisyon", "tr.diyanet") == (MEAL_EDISYON[DIL] or "")
        if uygun:
            self.ayet_goster(kayit)
        if not uygun or kayit.get("tarih") != dt.date.today().isoformat():
            numara = random.Random(dt.date.today().toordinal()).randint(1, TOPLAM_AYET)
            self.ayet_yukle(numara, gunluk=True)

    def kiraat_degistir(self):
        if self.kiraat.caliyor():
            self.kiraat.durdur()
        elif self.ayet:
            self.ses.durdur()
            self.kuran.durdur()
            self.kiraat.url_cal(KIRAAT_URL.format(self.ayet["numara"]))

    def _kiraat_durumu(self, durum):
        caliyor = durum == QMediaPlayer.PlaybackState.PlayingState
        self.btn_dinle.setText(t("■ Durdur") if caliyor else t("🔊 Dinle"))

    # ---------- dini günler / ramazan ----------
    def ramazan_metni(self, gun):
        h = hicri_coz(gun_kaydi(self.vakitler, gun))
        if h and h[1] == 9:
            return t("🌙 Ramazan-ı Şerif'in {n}. günü — Hayırlı Ramazanlar").format(n=h[0])
        for tarih, ad in DINI_GUNLER:
            if ad == "Ramazan Başlangıcı":
                bas = dt.date.fromisoformat(tarih)
                kalan = (bas - gun).days
                if 0 < kalan <= 90:
                    return t("🌙 Ramazan-ı Şerif'e {n} gün kaldı ({tarih})").format(n=kalan, tarih=miladi_yaz(bas))
        return ""

    def ramazanda_mi(self, gun):
        h = hicri_coz(gun_kaydi(self.vakitler, gun))
        if h:
            return h[1] == 9
        for tarih, ad in DINI_GUNLER:
            if ad == "Ramazan Başlangıcı":
                bas = dt.date.fromisoformat(tarih)
                if bas <= gun < bas + dt.timedelta(days=29):
                    return True
        return False

    def afis_metni(self, gun):
        parcalar = []
        for ad in dini_gunler(gun, self.vakitler):
            if "Kandil" in ad or "Gecesi" in ad:
                parcalar.append(t("🌙 Bu gece {ad} — Kandiliniz mübarek olsun").format(ad=dini_ad(ad)))
            elif "Bayramı" in ad and "Arefe" not in ad:
                parcalar.append(t("🎉 {ad} — Bayramınız mübarek olsun").format(ad=dini_ad(ad)))
            else:
                parcalar.append(f"✦ {dini_ad(ad)}")
        if self.ramazanda_mi(gun):
            r = self.ramazan_metni(gun)
            if r:
                parcalar.append(r)
        if gun.weekday() == 4:
            parcalar.append(t("🕌 Hayırlı Cumalar"))
        return "   •   ".join(parcalar)

    def _dini_bildirim(self, simdi):
        bugun = simdi.date()
        if not self.ayar.get("dini_bildirim", True) or simdi.hour < 9:
            return
        if self.ayar.get("dini_bildirim_son") == bugun.isoformat():
            return
        self.ayar["dini_bildirim_son"] = bugun.isoformat()
        ayar_kaydet(self.ayar)
        satirlar = [t("Bugün: {ad}").format(ad=dini_ad(ad)) for ad in dini_gunler(bugun, self.vakitler)]
        satirlar += [t("Yarın: {ad}").format(ad=dini_ad(ad))
                     for ad in dini_gunler(bugun + dt.timedelta(days=1), self.vakitler)]
        if satirlar:
            self.tepsi.showMessage(t("🌙 Mübarek Günler"), "\n".join(satirlar), QIcon(ikon_ciz()), 15000)

    # ---------- güncelleme ----------
    def guncelleme_denetle(self, sessiz=True):
        if not sessiz:
            GuncellemePenceresi(self).exec()
            return
        arkaplanda(son_surumu_getir, bitti=lambda s: self._surum_geldi(s, True))

    def _surum_geldi(self, s, sessiz):
        yeni = s and surum_tuple(s["surum"]) > surum_tuple(SURUM)
        if sessiz and (not yeni or self.ayar.get("atlanan_surum") == s["surum"]):
            return
        GuncellemePenceresi(self, s).exec()

    def _guncellemeyi_kur(self, yeni):
        mevcut = sys.executable
        bat = os.path.join(tempfile.gettempdir(), "ezan_vakti_guncelle.bat")
        with open(bat, "w", encoding="utf-8") as f:
            f.write("@echo off\r\nchcp 65001 >nul\r\ntimeout /t 2 /nobreak >nul\r\n"
                    f":tekrar\r\nmove /y \"{yeni}\" \"{mevcut}\" >nul 2>&1 || "
                    "(timeout /t 1 /nobreak >nul & goto tekrar)\r\n"
                    f"start \"\" \"{mevcut}\" --yeniden\r\ndel \"%~f0\"\r\n")
        subprocess.Popen(["cmd", "/c", bat], creationflags=0x08000000)
        self.cikis()

    # ---------- her saniye ----------
    def tik(self):
        simdi = dt.datetime.now()
        bugun = simdi.date()
        self.lbl_saat.setText(simdi.strftime("%H:%M:%S"))
        self._hava_kontrol()

        kayit = gun_kaydi(self.vakitler, bugun)
        hicri = hicri_metin(kayit)
        if bugun != self.son_gun:
            self.son_gun = bugun
            self.lbl_tarih.setText(miladi_yaz(bugun))
            self.lbl_hicri.setText(f"☪ {hicri}" if hicri else "")
            self.bildirilenler = {b for b in self.bildirilenler if b[0] == bugun}
            self.afis = self.afis_metni(bugun)
            self.lbl_afis.setText(self.afis)
            self.lbl_afis.setVisible(bool(self.afis))
            i = gunun_esmasi_no(bugun)
            anlam = esma_anlam(i)
            self.lbl_esma.setText(t("✦ Günün Esması:") + f" <b style='color:{ALTIN}'>{ESMAUL_HUSNA[i][0]}</b> "
                                  f"({ESMAUL_HUSNA[i][1]})" + (f" — {anlam}" if anlam else ""))
            self.gunun_ayeti()
            self.veri_kontrol()
            self.zamanlamayi_yenile()
            sayfa = self.sayfalar.currentWidget()
            if hasattr(sayfa, "guncelle") and sayfa is not self.kuran:
                sayfa.guncelle()

        saatler = gun_saatleri(kayit, bugun)
        onceki, sonraki = vakit_durumu(self.vakitler, simdi)
        simdiki_anahtar = onceki[0] if onceki else None

        for anahtar, kart in self.kartlar.items():
            s = saatler.get(anahtar)
            kart.lbl_saat.setText(s.strftime("%H:%M") if s else "--:--")
            if anahtar == simdiki_anahtar:
                kart.durum_ayarla("simdiki")
            elif sonraki and anahtar == sonraki[0]:
                kart.durum_ayarla("sonraki")
            else:
                kart.durum_ayarla("normal")

        bas, hedef = onceki, sonraki
        if self.ramazanda_mi(bugun) or self.ramazanda_mi(bugun + dt.timedelta(days=1)):
            r_once, r_sonra = vakit_durumu(self.vakitler, simdi, ("Imsak", "Aksam"))
            if r_sonra and (r_sonra[0] == "Imsak" and self.ramazanda_mi(r_sonra[1].date())
                            or r_sonra[0] == "Aksam" and self.ramazanda_mi(bugun)):
                bas, hedef = r_once, r_sonra

        if hedef:
            if hedef is not sonraki:
                metin = t("🍽 İftara kalan süre") if hedef[0] == "Aksam" else t("🌙 Sahura (imsak vaktine) kalan süre")
                kisa = t("İftara kalan") if hedef[0] == "Aksam" else t("Sahura kalan")
            elif hedef[0] == "Gunes":
                metin = t("Güneşin doğmasına kalan süre")
                kisa = t("Güneşin doğmasına kalan")
            else:
                metin = t("{vakit} vaktine kalan süre").format(vakit=vakit_ad(hedef[0]))
                kisa = t("{vakit} vaktine kalan").format(vakit=vakit_ad(hedef[0]))
            self.lbl_sonraki.setText(f"{metin}  ({hedef[1].strftime('%H:%M')})")
            self.lbl_sayac.setText(sure_yaz(hedef[1] - simdi))
            if bas:
                toplam = (hedef[1] - bas[1]).total_seconds()
                gecen = (simdi - bas[1]).total_seconds()
                self.ilerleme.setValue(int(1000 * gecen / toplam) if toplam > 0 else 0)
            self.tepsi.setToolTip(f"{KISA_AD} — {self.konum_metni()}\n{kisa}: "
                                  f"{sure_yaz(hedef[1] - simdi)} ({hedef[1].strftime('%H:%M')})")
        else:
            self.lbl_sonraki.setText(t("Vakit bilgisi bekleniyor…"))
            self.lbl_sayac.setText("--:--:--")
            kisa = ""

        if self.widget.isVisible():
            self.widget.guncelle(simdi, self.konum_metni(), kisa, hedef[1] if hedef else None,
                                 saatler, simdiki_anahtar, hicri, self.afis)

        self._bildirim_kontrol(simdi, saatler)
        self._dini_bildirim(simdi)
        self.btn_sesi_durdur.setVisible(self.ses.caliyor())

    def _bildirim_kontrol(self, simdi, saatler):
        bugun = simdi.date()
        for anahtar, zaman in saatler.items():
            if not self.ayar["bildirim"].get(anahtar, True):
                continue
            fark = (simdi - zaman).total_seconds()
            if 0 <= fark < 60 and (bugun, anahtar, "vakit") not in self.bildirilenler:
                self.bildirilenler.add((bugun, anahtar, "vakit"))
                metin = bildirim_metni(anahtar)
                if anahtar == "Aksam" and self.ramazanda_mi(bugun):
                    metin = t("İftar vakti! Allah oruçlarınızı kabul etsin.")
                if anahtar == "Imsak" and self.ramazanda_mi(bugun):
                    metin = t("İmsak vakti girdi, sahur sona erdi. Hayırlı oruçlar.")
                if anahtar == "Aksam":
                    kandiller = [a for a in dini_gunler(bugun, self.vakitler) if "Kandil" in a or "Gecesi" in a]
                    if kandiller:
                        metin += "\n" + t("🌙 Bu gece {ad} — Kandiliniz mübarek olsun").format(ad=dini_ad(kandiller[0]))
                self.tepsi.showMessage(t("🕌 {vakit} Vakti — {saat}").format(vakit=vakit_ad(anahtar),
                                                                             saat=zaman.strftime('%H:%M')),
                                       f"{metin}\n{self.konum_metni()}", QIcon(ikon_ciz()), 15000)
                self.kiraat.durdur()
                self.kuran.durdur()
                self.ses.cal(self.ayar["sesler"].get(anahtar, ""))
            if self.ayar.get("on_uyari_aktif"):
                dk = int(self.ayar.get("on_uyari_dk", 15))
                fark2 = (simdi - (zaman - dt.timedelta(minutes=dk))).total_seconds()
                if 0 <= fark2 < 60 and (bugun, anahtar, "on") not in self.bildirilenler:
                    self.bildirilenler.add((bugun, anahtar, "on"))
                    self.tepsi.showMessage(t("⏳ {vakit} vaktine {dk} dakika kaldı").format(vakit=vakit_ad(anahtar), dk=dk),
                                           f"{vakit_ad(anahtar)}: {zaman.strftime('%H:%M')} — {self.konum_metni()}",
                                           QIcon(ikon_ciz()), 10000)
                    windows_bildirim_sesi()
            if anahtar == "Ogle" and bugun.weekday() == 4 and self.ayar.get("cuma_aktif", True):
                dk = int(self.ayar.get("cuma_dk", 45))
                fark3 = (simdi - (zaman - dt.timedelta(minutes=dk))).total_seconds()
                if 0 <= fark3 < 60 and (bugun, anahtar, "cuma") not in self.bildirilenler:
                    self.bildirilenler.add((bugun, anahtar, "cuma"))
                    self.tepsi.showMessage(t("🕌 Cuma namazına {dk} dakika kaldı").format(dk=dk),
                                           t("Cuma vakti: {saat} — Hayırlı Cumalar").format(saat=zaman.strftime('%H:%M')),
                                           QIcon(ikon_ciz()), 15000)
                    windows_bildirim_sesi()


# ──────────────────────────────────────────────────────────────
#  Başlat
# ──────────────────────────────────────────────────────────────
TEKIL_AD = "ArifEser.EzanVakti.Tekil"


def bildirim_modu():
    """İşletim sisteminin zamanlayıcısı vakit girince bunu çalıştırır (ana uygulama kapalıyken bildirim)."""
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(STIL)
    soket = QLocalSocket()
    soket.connectToServer(TEKIL_AD)
    if soket.waitForConnected(300):
        return                      # ana uygulama açık; bildirimi o gösterir
    ayar = ayar_yukle()
    dil_ayarla(ayar.get("dil", "tr"))
    liste = onbellekten_vakitler(ayar.get("ilce_id", ""))
    simdi = dt.datetime.now()
    kayit = gun_kaydi(liste, simdi.date())
    bulunan = None
    for anahtar, zaman in gun_saatleri(kayit, simdi.date()).items():
        if ayar["bildirim"].get(anahtar, True) and -60 <= (simdi - zaman).total_seconds() <= 300:
            bulunan = (anahtar, zaman)
    if not bulunan:
        return
    anahtar, zaman = bulunan
    metin = bildirim_metni(anahtar)
    h = hicri_coz(kayit)
    if h and h[1] == 9 and anahtar == "Aksam":
        metin = t("İftar vakti! Allah oruçlarınızı kabul etsin.")
    elif h and h[1] == 9 and anahtar == "Imsak":
        metin = t("İmsak vakti girdi, sahur sona erdi. Hayırlı oruçlar.")

    def uygulamayi_ac():
        program, argumanlar = _calistirma_komutu()
        QProcess.startDetached(program, argumanlar)
        app.quit()

    ses = SesCalar()
    tepsi = QSystemTrayIcon(QIcon(ikon_ciz()))
    menu = QMenu()
    menu.addAction(t("Ezanı durdur"), lambda: (ses.durdur(), app.quit()))
    menu.addAction(t("Ana pencereyi aç"), uygulamayi_ac)
    tepsi.setContextMenu(menu)
    tepsi.messageClicked.connect(uygulamayi_ac)
    tepsi.show()
    tepsi.showMessage(t("🕌 {vakit} Vakti — {saat}").format(vakit=vakit_ad(anahtar), saat=zaman.strftime("%H:%M")),
                      f"{metin}\n{konum_metni(ayar)}", QIcon(ikon_ciz()), 15000)
    yol = ayar["sesler"].get(anahtar, "")
    ses.cal(yol)
    if yol and os.path.isfile(yol):
        ses.oynatici.mediaStatusChanged.connect(
            lambda d: QTimer.singleShot(2000, app.quit) if d == QMediaPlayer.MediaStatus.EndOfMedia else None)
        QTimer.singleShot(6 * 60 * 1000, app.quit)
    else:
        QTimer.singleShot(20000, app.quit)
    app.exec()
    tepsi.hide()


def main():
    if "--ikon" in sys.argv:          # EXE için ikon.ico üretir
        app = QApplication(sys.argv)
        ikon_ciz(512).save("ikon.png", "PNG")
        if not ikon_ciz(256).save("ikon.ico", "ICO"):
            ikon_ciz(256).save("ikon.png", "PNG")
            print("ICO yazilamadi, ikon.png olusturuldu")
            sys.exit(1)
        print("ikon.ico olusturuldu")
        return

    if "--bildirim" in sys.argv:
        bildirim_modu()
        return

    if "--yeniden" in sys.argv:       # yeniden başlatmada eski kopyanın kapanmasını bekle
        time.sleep(1.5)

    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ArifEser.EzanVakti")
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName(APP_ADI)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(STIL)

    ayar = ayar_yukle()
    dil_ayarla(ayar.get("dil", "tr"))
    if DIL == "ar":
        app.setLayoutDirection(Qt.RightToLeft)

    soket = QLocalSocket()
    soket.connectToServer(TEKIL_AD)
    if soket.waitForConnected(300):
        soket.write(b"goster")
        soket.flush()
        soket.waitForBytesWritten(300)
        return
    QLocalServer.removeServer(TEKIL_AD)
    sunucu = QLocalServer()
    sunucu.listen(TEKIL_AD)

    pencere = AnaPencere(ayar)
    sunucu.newConnection.connect(lambda: (sunucu.nextPendingConnection(), pencere.goster()))
    if "--gizli" not in sys.argv:
        pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
