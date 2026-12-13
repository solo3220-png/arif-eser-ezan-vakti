import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_compass/flutter_compass.dart';

import '../ceviri.dart';
import '../model.dart';
import '../tema.dart';

class KibleSayfasi extends StatefulWidget {
  const KibleSayfasi({super.key});
  @override
  State<KibleSayfasi> createState() => _KibleSayfasiState();
}

class _KibleSayfasiState extends State<KibleSayfasi> {
  bool _araniyor = false;
  bool _donukti = false;

  Future<void> _konumAl() async {
    setState(() => _araniyor = true);
    try {
      final k = await konumBul();
      durum.ayar['lat'] = k['lat'];
      durum.ayar['lon'] = k['lon'];
      await durum.kaydet();
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(t('⚠ Konum bulunamadı, listeden seçebilirsin.'))));
      }
    }
    if (mounted) setState(() => _araniyor = false);
  }

  @override
  Widget build(BuildContext context) {
    final lat = (durum.ayar['lat'] as num?)?.toDouble();
    final lon = (durum.ayar['lon'] as num?)?.toDouble();
    final kayit = gunKaydi(durum.vakitler, DateTime.now());
    if (lat == null || lon == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Baslik(t('🕋  Kıble Yönü'), boyut: 22),
            const SizedBox(height: 12),
            Text(t('Kıble yönü için konumun gerekiyor.'), textAlign: TextAlign.center),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: _araniyor ? null : _konumAl,
              icon: const Icon(Icons.my_location),
              label: Text(t('📍 Konumumu Bul').replaceAll('📍 ', '')),
            ),
          ]),
        ),
      );
    }
    final aci = kibleAcisi(lat, lon);
    final mesafe = kabeMesafesi(lat, lon).round().toString().replaceAllMapped(RegExp(r'(\d)(?=(\d{3})+$)'), (m) => '${m[1]}.');
    return StreamBuilder<CompassEvent>(
      stream: FlutterCompass.events,
      builder: (context, snap) {
        final yon = snap.data?.heading;
        final sensorYok = snap.hasError || (snap.connectionState == ConnectionState.active && yon == null) || FlutterCompass.events == null;
        double? fark;
        if (yon != null) {
          fark = ((aci - yon + 540) % 360) - 180;
          final donuk = fark.abs() < 4;
          if (donuk && !_donukti) HapticFeedback.mediumImpact();
          _donukti = donuk;
        }
        final donuk = fark != null && fark.abs() < 4;
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Baslik(t('🕋  Kıble Yönü'), boyut: 22),
            Text('📍 ${durum.konumMetni()}', style: const TextStyle(color: altinAcik)),
            const SizedBox(height: 8),
            AspectRatio(
              aspectRatio: 1,
              child: CustomPaint(painter: _PusulaBoyaci(kible: aci, yon: yon ?? 0, donuk: donuk)),
            ),
            const SizedBox(height: 10),
            if (yon != null)
              Text(
                donuk ? t('✓ Kıbleye dönüksün') : (fark! > 0 ? t('Sağa dön ↻') : t('Sola dön ↺')),
                textAlign: TextAlign.center,
                style: TextStyle(color: donuk ? Colors.greenAccent : altin, fontSize: 22, fontWeight: FontWeight.bold),
              ),
            Text('${aci.toStringAsFixed(0)}°', textAlign: TextAlign.center,
                style: const TextStyle(color: altin, fontSize: 40, fontWeight: FontWeight.bold)),
            Text(f(t('Kuzeyden saat yönünde • {yon}'), {'yon': yonAdi(aci)}), textAlign: TextAlign.center),
            Text(f(t("Kâbe'ye uzaklık: {km} km"), {'km': mesafe}), textAlign: TextAlign.center,
                style: const TextStyle(color: altinAcik)),
            if (kayit?['KibleSaati'] != null)
              Text(f(t('☀ Bugünün kıble saati: {saat}'), {'saat': kayit!['KibleSaati']}), textAlign: TextAlign.center),
            const SizedBox(height: 12),
            Kart(
              child: Text(
                sensorYok
                    ? t('Bu cihazda pusula sensörü bulunamadı. Kuzeyi bulup saat yönünde yukarıdaki açı kadar dön.')
                    : t('Telefonu yere paralel tut. Pusula sapıyorsa telefonu havada 8 çizerek kalibre et. Metal eşyalardan ve mıknatıslı kılıflardan uzak dur.'),
                style: const TextStyle(fontSize: 13),
              ),
            ),
            TextButton.icon(
              onPressed: _araniyor ? null : _konumAl,
              icon: const Icon(Icons.refresh, color: altin),
              label: Text(t('↻ Konumu yeniden hesapla').replaceAll('↻ ', ''), style: const TextStyle(color: altinAcik)),
            ),
          ],
        );
      },
    );
  }
}

class _PusulaBoyaci extends CustomPainter {
  _PusulaBoyaci({required this.kible, required this.yon, required this.donuk});
  final double kible, yon;
  final bool donuk;

  @override
  void paint(Canvas canvas, Size s) {
    final m = Offset(s.width / 2, s.height / 2);
    final r = s.width / 2 - 6;
    canvas.drawCircle(m, r, Paint()
      ..shader = const LinearGradient(colors: [yesilAcik, yesilKoyu], begin: Alignment.topCenter, end: Alignment.bottomCenter)
          .createShader(Rect.fromCircle(center: m, radius: r)));
    canvas.drawCircle(m, r, Paint()..color = donuk ? Colors.greenAccent : altin..style = PaintingStyle.stroke..strokeWidth = 3);

    canvas.save();
    canvas.translate(m.dx, m.dy);
    canvas.rotate(-yon * math.pi / 180);     // kadran gerçek kuzeye döner
    for (var d = 0; d < 360; d += 5) {
      final uzun = d % 45 == 0;
      final a = (d - 90) * math.pi / 180;
      final ic = r * (uzun ? 0.86 : 0.92);
      canvas.drawLine(Offset(ic * math.cos(a), ic * math.sin(a)), Offset(r * 0.97 * math.cos(a), r * 0.97 * math.sin(a)),
          Paint()..color = uzun ? altin : altinAcik..strokeWidth = uzun ? 2.2 : 1);
    }
    final harfler = {0: t('K'), 90: t('D'), 180: t('G'), 270: t('B')};
    harfler.forEach((d, h) {
      final a = (d - 90) * math.pi / 180;
      final tp = TextPainter(
          text: TextSpan(text: h, style: TextStyle(color: d == 0 ? const Color(0xFFFF6B5E) : krem, fontSize: r * 0.11, fontWeight: FontWeight.bold)),
          textDirection: TextDirection.ltr)
        ..layout();
      final n = Offset(r * 0.74 * math.cos(a), r * 0.74 * math.sin(a));
      tp.paint(canvas, n - Offset(tp.width / 2, tp.height / 2));
    });
    // Kıble oku
    canvas.rotate(kible * math.pi / 180);
    final ok = Path()
      ..moveTo(0, -r * 0.58)
      ..lineTo(r * 0.07, -r * 0.30)
      ..lineTo(0, -r * 0.36)
      ..lineTo(-r * 0.07, -r * 0.30)
      ..close();
    final renk = donuk ? Colors.greenAccent : altin;
    canvas.drawPath(ok, Paint()..color = renk);
    canvas.drawLine(Offset(0, -r * 0.33), Offset(0, r * 0.25), Paint()..color = renk..strokeWidth = 4..strokeCap = StrokeCap.round);
    final k = r * 0.10;
    final kabe = Rect.fromLTWH(-k, -r * 0.62 - 2 * k, 2 * k, 2 * k);
    canvas.drawRect(kabe, Paint()..color = const Color(0xFF111111));
    canvas.drawRect(kabe, Paint()..color = altin..style = PaintingStyle.stroke..strokeWidth = 1.5);
    canvas.drawLine(Offset(-k, -r * 0.62 - 1.45 * k), Offset(k, -r * 0.62 - 1.45 * k), Paint()..color = altin..strokeWidth = 2.5);
    canvas.restore();
    canvas.drawCircle(m, r * 0.05, Paint()..color = altin);
  }

  @override
  bool shouldRepaint(covariant _PusulaBoyaci o) => o.kible != kible || o.yon != yon || o.donuk != donuk;
}
