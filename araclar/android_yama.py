# -*- coding: utf-8 -*-
"""
`flutter create` ile oluşan Android projesine Ezan Vakti ayarlarını uygular:
izinler, bildirim alıcıları, ana ekran widget'ı, ikonlar, imza ve Java desugaring.
GitHub Actions içinde mobil/ klasöründe çalıştırılır:  python3 ../araclar/android_yama.py
"""
import os
import re
import shutil
import sys

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
YAMA = os.path.join(KOK, "android_yama")
APP = os.path.join(os.getcwd(), "android", "app")
PAKET_YOLU = os.path.join(APP, "src", "main", "kotlin", "com", "arifeser", "ezan_vakti")


def oku(yol):
    with open(yol, encoding="utf-8") as f:
        return f.read()


def yaz(yol, icerik):
    with open(yol, "w", encoding="utf-8") as f:
        f.write(icerik)


def manifest():
    yol = os.path.join(APP, "src", "main", "AndroidManifest.xml")
    s = oku(yol)
    izinler = ["INTERNET", "POST_NOTIFICATIONS", "SCHEDULE_EXACT_ALARM", "RECEIVE_BOOT_COMPLETED", "VIBRATE",
               "WAKE_LOCK", "ACCESS_COARSE_LOCATION", "ACCESS_FINE_LOCATION", "REQUEST_INSTALL_PACKAGES"
               ]
    satirlar = "".join(f'    <uses-permission android:name="android.permission.{i}" />\n' for i in izinler
                       if f"android.permission.{i}\"" not in s)
    sorgu = ('    <queries>\n        <intent>\n            <action android:name="android.intent.action.SHOW_ALARMS" />\n'
             '        </intent>\n    </queries>\n') if "SHOW_ALARMS" not in s else ""
    s = s.replace("<application", satirlar + sorgu + "    <application", 1)
    s = re.sub(r'android:label="[^"]*"', 'android:label="Arif ESER Ezan Vakti"', s, count=1)
    alicilar = """
        <receiver android:exported="false" android:name="com.dexterous.flutterlocalnotifications.ScheduledNotificationReceiver" />
        <receiver android:exported="false" android:name="com.dexterous.flutterlocalnotifications.ScheduledNotificationBootReceiver">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
                <action android:name="android.intent.action.QUICKBOOT_POWERON" />
                <action android:name="com.htc.intent.action.QUICKBOOT_POWERON" />
            </intent-filter>
        </receiver>
        <receiver android:exported="false" android:name="com.dexterous.flutterlocalnotifications.ActionBroadcastReceiver" />
        <receiver android:name=".VakitWidget" android:exported="true" android:label="Arif ESER Ezan Vakti">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data android:name="android.appwidget.provider" android:resource="@xml/vakit_widget_info" />
        </receiver>
        <receiver android:name=".ZikirWidget" android:exported="true" android:label="Zikirmatik">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data android:name="android.appwidget.provider" android:resource="@xml/zikir_widget_info" />
        </receiver>
    </application>"""
    s = s.replace("</application>", alicilar, 1)
    yaz(yol, s)
    print("✓ AndroidManifest.xml")


def gradle():
    kts = os.path.join(APP, "build.gradle.kts")
    if not os.path.exists(kts):
        sys.exit("HATA: android/app/build.gradle.kts bulunamadı (Groovy gradle desteklenmiyor)")
    s = oku(kts)
    # Java 8+ API desugaring (flutter_local_notifications için gerekli)
    s = re.sub(r"compileOptions\s*\{", "compileOptions {\n        isCoreLibraryDesugaringEnabled = true", s, count=1)
    # İmza: GitHub sırlarından gelen anahtar varsa onu, yoksa debug anahtarını kullan
    imza = """
    signingConfigs {
        create("arif") {
            val ks = System.getenv("ANDROID_KEYSTORE_PATH")
            if (ks != null) {
                storeFile = file(ks)
                storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("ANDROID_KEY_ALIAS") ?: "arifeser"
                keyPassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
            }
        }
    }

    buildTypes {"""
    s = re.sub(r"\n\s*buildTypes\s*\{", imza, s, count=1)
    s = re.sub(r'signingConfig\s*=\s*signingConfigs\.getByName\("debug"\)',
               'signingConfig = if (System.getenv("ANDROID_KEYSTORE_PATH") != null) signingConfigs.getByName("arif") '
               'else signingConfigs.getByName("debug")\n            isMinifyEnabled = false\n            isShrinkResources = false',
               s, count=1)
    s += '\ndependencies {\n    coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")\n}\n'
    yaz(kts, s)
    print("✓ build.gradle.kts")
    print(s)


def dosyalar():
    os.makedirs(PAKET_YOLU, exist_ok=True)
    for dosya in ("VakitWidget.kt", "ZikirWidget.kt"):
        shutil.copy(os.path.join(YAMA, "kotlin", dosya), PAKET_YOLU)
    res_hedef = os.path.join(APP, "src", "main", "res")
    for kok, _, adlar in os.walk(os.path.join(YAMA, "res")):
        goreli = os.path.relpath(kok, os.path.join(YAMA, "res"))
        hedef = os.path.join(res_hedef, goreli)
        os.makedirs(hedef, exist_ok=True)
        for ad in adlar:
            shutil.copy(os.path.join(kok, ad), os.path.join(hedef, ad))
    print("✓ widget, ikonlar ve kaynaklar kopyalandı")


if __name__ == "__main__":
    manifest()
    gradle()
    dosyalar()
