# 🕌 Arif ESER Ezan Vakti

**Windows için ücretsiz ve açık kaynaklı namaz vakti uygulaması.**
Vakitler **Diyanet İşleri Başkanlığı** verisinden alınır. Uygulamada Kur'an-ı Kerim (Diyanet meali ve sesli dinleme), kıble, imsakiye, dini günler, zikirmatik, Esmaül Hüsna ve masaüstü widget'ı da var.

[⬇️ **En son sürümü indir (EXE)**](https://github.com/solo3220-png/arif-eser-ezan-vakti/releases/latest)

![Vakitler](ekran_goruntuleri/vakitler.png)

## ✨ Özellikler

| | |
|---|---|
| 🕌 **Namaz vakitleri** | Diyanet verisiyle bütün ülke, il ve ilçeler. Konum ilk açılışta otomatik bulunur. Geri sayım, miladi ve hicri tarih gösterilir, internetsiz de çalışır. |
| 🔔 **Bildirim ve ezan** | Vakit girince Windows bildirimi gelir. Her vakte ayrı ezan sesi seçilebilir. Vakitten önce ve Cuma namazından önce hatırlatma yapılır. |
| 🌙 **Ramazan modu** | Ramazan'da sayaç iftara ve sahura kalan süreyi gösterir. Ramazan'a kalan gün sayısı da görünür. |
| 📖 **Kur'an-ı Kerim** | 114 sure, Arapça metin ve Diyanet meali. Sure baştan ya da istenen ayetten dinlenebilir. Kaldığın yerden devam edebilirsin. |
| 📅 **İmsakiye** | 30 günlük tablo. PDF olarak kaydedilebilir ya da yazdırılabilir. |
| 🕋 **Kıble** | Pusula, kıble açısı, Kâbe'ye uzaklık ve günün kıble saati. |
| 🌙 **Dini günler** | Diyanet takvimine göre kandiller ve bayramlar. Bir gün önce ve o gün bildirim gelir. |
| 📿 **Zikirmatik** | 8 zikir, hedef seçimi, klavyeyle sayma. |
| ✦ **Esmaül Hüsna** | 99 isim, Arapça yazılışları ve anlamları. Her gün bir isim öne çıkar. |
| ▣ **Masaüstü widget'ı** | Sürüklenebilir. Küçük mod, saydamlık ve her zaman üstte seçenekleri var. |
| 🌐 **5 dil** | Türkçe, English, Deutsch, Русский, العربية |
| 🔄 **Otomatik güncelleme** | Yeni sürüm çıkınca uygulama haber verir ve kendini günceller. |

<p>
<img src="ekran_goruntuleri/kuran.png" width="49%"> <img src="ekran_goruntuleri/kible.png" width="49%">
<img src="ekran_goruntuleri/dini_gunler.png" width="49%"> <img src="ekran_goruntuleri/zikirmatik.png" width="49%">
</p>

## 🚀 Kurulum

**Kolay yol:** [Releases](https://github.com/solo3220-png/arif-eser-ezan-vakti/releases/latest) sayfasından `ArifESER_EzanVakti.exe` dosyasını indirip çalıştır. Kurulum gerekmez.
> Windows SmartScreen uyarı verirse: **Ek bilgi → Yine de çalıştır**.

**Kaynaktan çalıştırma (Python 3.10+):**
```bat
pip install -r requirements.txt
python ezan_vakti.py
```
EXE yapmak için `exe_yap.bat` dosyasına çift tıkla.

## 📚 Veri kaynakları

- **Namaz vakitleri:** Diyanet İşleri Başkanlığı (ezanvakti.emushaf.net üzerinden)
- **Kur'an-ı Kerim ve meal:** alquran.cloud (Türkçe: Diyanet İşleri Başkanlığı meali)
- **Kıraat:** Mişari Raşid el-Afasi (islamic.network)
- **Dini günler:** Diyanet İşleri Başkanlığı dini günler takvimi
- **Kıble ve konum:** OpenStreetMap, ip-api.com

> Bu uygulama Diyanet İşleri Başkanlığı'nın resmi uygulaması değildir. Diyanet'in kamuya açık verilerini kullanır.

## 👤 Hakkımızda

**Arif ESER** tarafından, yapay zekâ asistanı **Claude** (Anthropic) ile birlikte geliştirildi.
Öneri ve hata bildirimleri için [Issues](https://github.com/solo3220-png/arif-eser-ezan-vakti/issues) sayfasını kullanabilirsin.

---

## 🇬🇧 English

**Free, open-source prayer times app for Windows.** Prayer times come from Türkiye's Presidency of Religious Affairs (Diyanet). The app also includes:

- Windows notifications with a custom adhan sound for each prayer, and a Ramadan mode with iftar/suhoor countdowns
- The Holy Quran with translations and audio recitation
- Qibla compass, a 30-day prayer timetable (PDF/print) and religious days
- Dhikr counter, the 99 Names, and a desktop widget
- 5 languages and automatic updates

[Download the latest version](https://github.com/solo3220-png/arif-eser-ezan-vakti/releases/latest) and run `ArifESER_EzanVakti.exe`. No installation is needed.

Made by **Arif ESER** with the AI assistant **Claude** (Anthropic). Licensed under the MIT License.
