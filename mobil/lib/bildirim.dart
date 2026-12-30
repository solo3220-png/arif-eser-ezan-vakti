// Vakit bildirimleri: telefona önceden kurulur, uygulama kapalıyken de gelir.
// Ana ekran widget'ının verisi de buradan güncellenir.
import 'dart:convert';

import 'package:flutter/material.dart' show Color;
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:home_widget/home_widget.dart';
import 'package:http/http.dart' as http;
import 'package:timezone/data/latest.dart' as tzveri;
import 'package:timezone/timezone.dart' as tz;

import 'ceviri.dart';
import 'model.dart';

final bildirimler = FlutterLocalNotificationsPlugin();

/// Güncelleme bildirimine dokunulunca çağrılır (uygulama açıkken).
void Function()? guncellemeBildirimiDokunuldu;

AndroidFlutterLocalNotificationsPlugin? get _android =>
    bildirimler.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();

Future<void> bildirimBaslat() async {
  tzveri.initializeTimeZones();
  await bildirimler.initialize(
    const InitializationSettings(android: AndroidInitializationSettings('ic_bildirim')),
    onDidReceiveNotificationResponse: (r) {
      if (r.payload == 'guncelleme') guncellemeBildirimiDokunuldu?.call();
    },
  );
  await kanallariKur();
}

Future<void> kanallariKur() async {
  final a = _android;
  if (a == null) return;
  await a.createNotificationChannel(AndroidNotificationChannel('vakit', t('Namaz vakitleri'),
      description: t('Vakit girince gelen bildirim'), importance: Importance.max));
  await a.createNotificationChannel(AndroidNotificationChannel('vakit_alarm', t('Namaz vakitleri (alarm sesi)'),
      description: t('Vakit girince telefonun alarm sesiyle bildirim'),
      importance: Importance.max,
      sound: const UriAndroidNotificationSound('content://settings/system/alarm_alert'),
      audioAttributesUsage: AudioAttributesUsage.alarm));
  await a.createNotificationChannel(AndroidNotificationChannel('hatirlatma', t('Hatırlatmalar'),
      description: t('Vakitten önce, Cuma ve mübarek gün hatırlatmaları'), importance: Importance.high));
  await a.createNotificationChannel(AndroidNotificationChannel('guncelleme', t('Güncelleme bildirimleri'),
      description: t('Yeni sürüm çıkınca haber verir'), importance: Importance.defaultImportance));
}

/// Uygulama güncelleme bildirimiyle mi açıldı?
Future<bool> guncellemeBildirimiyleAcildi() async {
  try {
    final d = await bildirimler.getNotificationAppLaunchDetails();
    return d?.didNotificationLaunchApp == true && d?.notificationResponse?.payload == 'guncelleme';
  } catch (_) {
    return false;
  }
}

Future<void> guncellemeBildirimiGoster(String yeniSurum) async {
  final metin = t('Güncellemek için dokun.');
  await bildirimler.show(
    4242,
    f(t('🔄 Yeni sürüm var: {surum}'), {'surum': yeniSurum}),
    metin,
    NotificationDetails(
      android: AndroidNotificationDetails('guncelleme', t('Güncelleme bildirimleri'),
          importance: Importance.defaultImportance,
          color: const Color(0xFFD4AF37),
          icon: 'ic_bildirim',
          autoCancel: true,
          styleInformation: BigTextStyleInformation(metin)),
    ),
    payload: 'guncelleme',
  );
}

/// Bildirim ve kesin zamanlı alarm izinlerini ister.
Future<void> izinleriIste() async {
  final a = _android;
  if (a == null) return;
  try {
    await a.requestNotificationsPermission();
  } catch (_) {}
  try {
    if (!(await kesinAlarmVar())) await a.requestExactAlarmsPermission();
  } catch (_) {}
}

Future<bool> kesinAlarmVar() async {
  try {
    return await _android?.canScheduleExactNotifications() ?? true;
  } catch (_) {
    return true;
  }
}

NotificationDetails _ayrinti(String kanal, String metin) => NotificationDetails(
      android: AndroidNotificationDetails(
        kanal,
        kanal == 'hatirlatma'
            ? t('Hatırlatmalar')
            : (kanal == 'vakit_alarm' ? t('Namaz vakitleri (alarm sesi)') : t('Namaz vakitleri')),
        importance: kanal == 'hatirlatma' ? Importance.high : Importance.max,
        priority: Priority.high,
        color: const Color(0xFFD4AF37),
        icon: 'ic_bildirim',
        category: AndroidNotificationCategory.reminder,
        styleInformation: BigTextStyleInformation(metin),
      ),
    );

Future<void> _planla(int id, String baslik, String metin, DateTime zaman, String kanal, AndroidScheduleMode mod) async {
  try {
    await bildirimler.zonedSchedule(
      id,
      baslik,
      metin,
      tz.TZDateTime.from(zaman, tz.UTC),
      _ayrinti(kanal, metin),
      androidScheduleMode: mod,
      uiLocalNotificationDateInterpretation: UILocalNotificationDateInterpretation.absoluteTime,
    );
  } catch (_) {}
}

bool _planlaniyor = false;

/// Önümüzdeki günlerin bütün bildirimlerini telefona kurar.
Future<void> bildirimleriPlanla() async {
  if (_planlaniyor) return;
  _planlaniyor = true;
  try {
    await bildirimler.cancelAll();
    final ayar = durum.ayar;
    final liste = durum.vakitler;
    if (liste.isEmpty) return;
    final mod = await kesinAlarmVar() ? AndroidScheduleMode.exactAllowWhileIdle : AndroidScheduleMode.inexactAllowWhileIdle;
    final kanal = ayar['ses_turu'] == 'alarm' ? 'vakit_alarm' : 'vakit';
    final konum = durum.konumMetni();
    final simdi = DateTime.now();
    DateTime? sonGun;
    for (var g = 0; g < 31; g++) {
      final gun = gunBas(simdi).add(Duration(days: g));
      final kayit = gunKaydi(liste, gun);
      if (kayit == null) continue;
      sonGun = gun;
      final h = hicriCoz(kayit);
      final ramazan = h != null && h[1] == 9;
      final kandiller = diniGunler(gun, liste).where(kandilMi).toList();
      var i = 0;
      for (final e in gunSaatleri(kayit, gun).entries) {
        i++;
        if ((ayar['bildirim'] as Map)[e.key] == false) continue;
        if (e.value.isAfter(simdi)) {
          var metin = bildirimMetni(e.key);
          if (ramazan && e.key == 'Aksam') metin = t('İftar vakti! Allah oruçlarınızı kabul etsin.');
          if (ramazan && e.key == 'Imsak') metin = t('İmsak vakti girdi, sahur sona erdi. Hayırlı oruçlar.');
          if (e.key == 'Aksam' && kandiller.isNotEmpty) {
            metin += '\n${f(t('🌙 Bu gece {ad} — Kandiliniz mübarek olsun'), {'ad': diniAd(kandiller.first)})}';
          }
          await _planla(g * 10 + i, f(t('🕌 {vakit} Vakti — {saat}'), {'vakit': vakitAd(e.key), 'saat': saatDk(e.value)}),
              '$metin\n$konum', e.value, kanal, mod);
        }
        if (g < 10 && ayar['on_uyari'] == true) {
          final dk = (ayar['on_uyari_dk'] as num).toInt();
          final z = e.value.subtract(Duration(minutes: dk));
          if (z.isAfter(simdi)) {
            await _planla(1000 + g * 10 + i, f(t('⏳ {vakit} vaktine {dk} dakika kaldı'), {'vakit': vakitAd(e.key), 'dk': dk}),
                '${vakitAd(e.key)}: ${saatDk(e.value)} — $konum', z, 'hatirlatma', mod);
          }
        }
        if (e.key == 'Ogle' && gun.weekday == DateTime.friday && ayar['cuma'] == true) {
          final dk = (ayar['cuma_dk'] as num).toInt();
          final z = e.value.subtract(Duration(minutes: dk));
          if (z.isAfter(simdi)) {
            await _planla(2000 + g, f(t('🕌 Cuma namazına {dk} dakika kaldı'), {'dk': dk}),
                f(t('Cuma vakti: {saat} — Hayırlı Cumalar'), {'saat': saatDk(e.value)}), z, 'hatirlatma', mod);
          }
        }
      }
      if (ayar['dini'] == true) {
        final adlar = diniGunler(gun, liste);
        final z = DateTime(gun.year, gun.month, gun.day, 9);
        if (adlar.isNotEmpty && z.isAfter(simdi)) {
          await _planla(3000 + g, t('🌙 Mübarek Günler'),
              adlar.map((a) => f(t('Bugün: {ad}'), {'ad': diniAd(a)})).join('\n'), z, 'hatirlatma', mod);
        }
      }
    }
    if (sonGun != null) {
      final z = DateTime(sonGun.year, sonGun.month, sonGun.day, 10).subtract(const Duration(days: 3));
      if (z.isAfter(simdi)) {
        await _planla(9999, t('Vakitleri yenile'),
            t('Vakit bildirimlerinin devam etmesi için uygulamayı bir kez aç.'), z, 'hatirlatma', mod);
      }
    }
  } finally {
    _planlaniyor = false;
  }
}

Future<void> testBildirimi() async {
  final kanal = durum.ayar['ses_turu'] == 'alarm' ? 'vakit_alarm' : 'vakit';
  final metin = '${bildirimMetni('Ogle')}\n${durum.konumMetni()}';
  await bildirimler.show(1, f(t('🕌 {vakit} Vakti — {saat}'), {'vakit': vakitAd('Ogle'), 'saat': saatDk(DateTime.now())}),
      metin, _ayrinti(kanal, metin));
}

/// Ana ekran widget'ının verisini günceller.
/// Open-Meteo kodu -> (açıklama, simge). Anahtar gerektirmez.
const _havaKodlari = <int, List<String>>{
  0: ['Açık', '☀️'], 1: ['Çoğunlukla açık', '🌤️'], 2: ['Parçalı bulutlu', '⛅'], 3: ['Kapalı', '☁️'],
  45: ['Sisli', '🌫️'], 48: ['Sisli', '🌫️'], 51: ['Çiseleyen', '🌦️'], 53: ['Çiseleyen', '🌦️'],
  55: ['Çiseleyen', '🌦️'], 61: ['Hafif yağmur', '🌦️'], 63: ['Yağmurlu', '🌧️'], 65: ['Şiddetli yağmur', '🌧️'],
  71: ['Hafif kar', '🌨️'], 73: ['Karlı', '🌨️'], 75: ['Yoğun kar', '❄️'], 80: ['Sağanak', '🌦️'],
  81: ['Sağanak', '🌧️'], 82: ['Şiddetli sağanak', '⛈️'], 85: ['Kar sağanağı', '🌨️'], 86: ['Kar sağanağı', '🌨️'],
  95: ['Gök gürültülü', '⛈️'], 96: ['Dolulu fırtına', '⛈️'], 99: ['Dolulu fırtına', '⛈️'],
};

String _havaMetni = '';
DateTime _havaZamani = DateTime.fromMillisecondsSinceEpoch(0);

/// Konumdaki anlık hava durumu. 30 dakikada bir yenilenir; hata olursa son değer kalır.
Future<String> havaMetni() async {
  final lat = (durum.ayar['lat'] as num?)?.toDouble();
  final lon = (durum.ayar['lon'] as num?)?.toDouble();
  if (lat == null || lon == null) return _havaMetni;
  if (_havaMetni.isNotEmpty && DateTime.now().difference(_havaZamani).inMinutes < 30) return _havaMetni;
  try {
    final uri = Uri.parse('https://api.open-meteo.com/v1/forecast?latitude=$lat&longitude=$lon'
        '&current=temperature_2m,weather_code&timezone=Europe%2FIstanbul');
    final r = await http.get(uri).timeout(const Duration(seconds: 8));
    if (r.statusCode != 200) return _havaMetni;
    final c = (jsonDecode(r.body) as Map)['current'] as Map;
    final kod = (c['weather_code'] as num).toInt();
    final sicaklik = (c['temperature_2m'] as num).round();
    final k = _havaKodlari[kod] ?? const ['', '🌡️'];
    _havaMetni = '${k[1]} $sicaklik°  ${t(k[0])}';
    _havaZamani = DateTime.now();
  } catch (_) {}
  return _havaMetni;
}

Future<void> widgetGuncelle() async {
  try {
    final liste = durum.vakitler;
    final simdi = DateTime.now();
    final olaylar = <Map<String, Object>>[];
    for (var g = 0; g < 3; g++) {
      final gun = gunBas(simdi).add(Duration(days: g));
      gunSaatleri(gunKaydi(liste, gun), gun)
          .forEach((k, v) => olaylar.add({'a': vakitAd(k), 'k': k, 't': v.millisecondsSinceEpoch}));
    }
    olaylar.sort((x, y) => (x['t'] as int).compareTo(y['t'] as int));
    final bugun = gunSaatleri(gunKaydi(liste, simdi), simdi).entries.map((e) => [vakitAd(e.key), saatDk(e.value)]).toList();
    await HomeWidget.saveWidgetData<String>('olaylar', jsonEncode(olaylar));
    await HomeWidget.saveWidgetData<String>('bugun', jsonEncode(bugun));
    await HomeWidget.saveWidgetData<String>('konum', durum.konumMetni());
    await HomeWidget.saveWidgetData<String>('hicri', hicriMetin(gunKaydi(liste, simdi)));
    final hava = await havaMetni();
    final konum = durum.konumMetni();
    await HomeWidget.saveWidgetData<String>('hava', hava.isEmpty ? konum : '$konum  ·  $hava');
    await HomeWidget.updateWidget(androidName: 'VakitWidget');
    await HomeWidget.updateWidget(androidName: 'ZikirWidget');
  } catch (_) {}
}

/// Vakitler ya da ayarlar değişince: bildirimleri ve widget'ı yenile.
Future<void> herSeyiYenile() async {
  await widgetGuncelle();
  await bildirimleriPlanla();
}
