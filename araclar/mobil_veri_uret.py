# -*- coding: utf-8 -*-
"""
Masaüstü uygulamasındaki verileri (çeviriler, sureler, Esmaül Hüsna, dini günler…)
mobil uygulama için mobil/assets/ altına JSON olarak yazar. Tek kaynak: ezan_vakti.py + diller.py
Çalıştırma (depo kökünde):  python araclar/mobil_veri_uret.py
"""
import ast
import json
import os
import re
import sys

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, KOK)
import diller  # noqa: E402


def sabit(ad):
    """ezan_vakti.py içindeki bir sabiti PySide6 yüklemeden okur."""
    agac = ast.parse(open(os.path.join(KOK, "ezan_vakti.py"), encoding="utf-8").read())
    for d in agac.body:
        if isinstance(d, ast.Assign) and any(getattr(h, "id", None) == ad for h in d.targets):
            return ast.literal_eval(d.value)
    raise KeyError(ad)


AYLAR = {
    "tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
           "November", "Dezember"],
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября",
           "ноября", "декабря"],
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر",
           "ديسمبر"],
}
GUNLER = {
    "tr": ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "de": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
    "ru": ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"],
    "ar": ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"],
}


def html_donustur(d):
    # {altin}/{ad}/... yer tutucuları korunur, mobil taraf doldurur
    return {k: re.sub(r"\s+", " ", v).strip() for k, v in d.items()}


def main():
    assets = os.path.join(KOK, "mobil", "assets")
    os.makedirs(assets, exist_ok=True)
    veri = {
        "sureler": sabit("SURELER"),
        "ayet_sayilari": sabit("AYET_SAYILARI"),
        "esma": [list(x) for x in sabit("ESMAUL_HUSNA")],
        "esma_en": diller.ESMA_EN,
        "zikirler": [list(x) + [sabit("ZIKIR_OKUNUS").get(x[0], x[0])] for x in sabit("ZIKIRLER")],
        "dini_gunler": [list(x) for x in sabit("DINI_GUNLER")],
        "hicri_aylar": {"tr": sabit("HICRI_AYLAR_TR"), **diller.HICRI_AYLAR},
        "aylar": AYLAR,
        "gunler": GUNLER,
        "hakkimizda": html_donustur(diller.HAKKIMIZDA),
        "ozellikler": html_donustur(diller.OZELLIKLER),
    }
    with open(os.path.join(assets, "veri.json"), "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(assets, "ceviri.json"), "w", encoding="utf-8") as f:
        json.dump(diller.CEVIRI, f, ensure_ascii=False, separators=(",", ":"))
    print("mobil/assets/veri.json ve ceviri.json yazıldı")


if __name__ == "__main__":
    main()
