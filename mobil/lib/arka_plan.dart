// Arka plan görevi: uygulama kapalıyken de birkaç saatte bir çalışır.
//  • Yeni sürüm çıktıysa "güncelleme var" bildirimi gösterir.
//  • Vakit listesi bitmek üzereyse Diyanet'ten yeniler, bildirimleri ve widget'ı tazeler.
import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:workmanager/workmanager.dart';

import 'bildirim.dart';
import 'ceviri.dart';
import 'model.dart';

const _gorevAdi = 'ezan_arka_plan';

@pragma('vm:entry-point')
void arkaPlanGirisi() {
  Workmanager().executeTask((gorev, girdi) async {
    try {
      WidgetsFlutterBinding.ensureInitialized();
      await ceviriYukle();
      await durum.baslat();
      await bildirimBaslat();
      durum.vakitlerDegisti = () => herSeyiYenile();
      await durum.vakitleriGetir();
      await widgetGuncelle();
      await guncellemeBildir();
    } catch (_) {}
    return true;
  });
}

/// Arka plan görevini telefona kaydeder (aynı görev zaten varsa dokunmaz).
Future<void> arkaPlanKur() async {
  try {
    await Workmanager().initialize(arkaPlanGirisi);
    await Workmanager().registerPeriodicTask(
      _gorevAdi,
      _gorevAdi,
      frequency: const Duration(hours: 6),
      constraints: Constraints(networkType: NetworkType.connected),
      existingWorkPolicy: ExistingPeriodicWorkPolicy.keep,
    );
  } catch (_) {}
}

/// Yeni sürüm varsa (ve daha önce bildirilmediyse) bildirim gösterir.
Future<void> guncellemeBildir() async {
  if (durum.ayar['guncelleme_bildirim'] == false) return;
  final s = await sonSurum();
  if (s == null) return;
  final yeni = '${s['surum']}';
  if (surumSayisi(yeni) <= surumSayisi(surum) || durum.ayar['atlanan_surum'] == yeni) return;
  final p = await SharedPreferences.getInstance();
  if (p.getString('bildirilen_surum') == yeni) return;
  await guncellemeBildirimiGoster(yeni);
  await p.setString('bildirilen_surum', yeni);
}
