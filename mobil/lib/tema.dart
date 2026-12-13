import 'dart:math' as math;

import 'package:flutter/material.dart';

const yesilKoyu = Color(0xFF06281E);
const yesil = Color(0xFF0E4D3A);
const yesilAcik = Color(0xFF1B6B50);
const altin = Color(0xFFD4AF37);
const altinAcik = Color(0xFFE9D58A);
const krem = Color(0xFFF5EFD9);
const firuze = Color(0xFF2BB3A3);
const kartRengi = Color(0xC706281E);
const altinCizgi = Color(0x59D4AF37);
const altinZemin = Color(0x2ED4AF37);

ThemeData tema() {
  final renkler = ColorScheme.fromSeed(seedColor: yesil, brightness: Brightness.dark).copyWith(
    primary: altin,
    onPrimary: yesilKoyu,
    secondary: firuze,
    surface: yesilKoyu,
    onSurface: krem,
  );
  return ThemeData(
    useMaterial3: true,
    colorScheme: renkler,
    scaffoldBackgroundColor: yesilKoyu,
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.transparent,
      foregroundColor: altin,
      elevation: 0,
      centerTitle: false,
      titleTextStyle: TextStyle(color: altin, fontSize: 20, fontWeight: FontWeight.bold),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: yesilKoyu,
      indicatorColor: altinZemin,
      labelTextStyle: WidgetStateProperty.all(const TextStyle(fontSize: 11, color: altinAcik)),
      iconTheme: WidgetStateProperty.resolveWith(
          (s) => IconThemeData(color: s.contains(WidgetState.selected) ? altin : altinAcik)),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(backgroundColor: yesilAcik, foregroundColor: krem,
          side: const BorderSide(color: altin)),
    ),
    switchTheme: SwitchThemeData(
      thumbColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? altin : null),
    ),
    dividerColor: altinCizgi,
  );
}

/// İslami geometrik desenli yeşil arka plan.
class ArkaPlan extends StatelessWidget {
  const ArkaPlan({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: const BoxDecoration(
        gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [yesil, yesilKoyu]),
      ),
      child: CustomPaint(painter: DesenBoyaci(), child: child),
    );
  }
}

class DesenBoyaci extends CustomPainter {
  DesenBoyaci({this.alfa = 26, this.aralik = 64});
  final int alfa;
  final double aralik;

  static Path yildiz(Offset m, double dis, double ic, int uc, double basDerece) {
    final p = Path();
    for (var i = 0; i < uc * 2; i++) {
      final r = i.isEven ? dis : ic;
      final a = (basDerece + i * 180 / uc) * math.pi / 180;
      final n = Offset(m.dx + r * math.cos(a), m.dy + r * math.sin(a));
      i == 0 ? p.moveTo(n.dx, n.dy) : p.lineTo(n.dx, n.dy);
    }
    return p..close();
  }

  @override
  void paint(Canvas canvas, Size size) {
    final kalem = Paint()
      ..color = Color.fromARGB(alfa, 212, 175, 55)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.1;
    var satir = 0;
    for (var y = -aralik; y < size.height + aralik; y += aralik * 0.75) {
      for (var x = -aralik + (satir.isOdd ? aralik / 2 : 0); x < size.width + aralik; x += aralik) {
        final m = Offset(x, y);
        canvas.drawPath(yildiz(m, aralik * 0.36, aralik * 0.26, 8, -67.5), kalem);
        canvas.drawCircle(m, aralik * 0.08, kalem);
      }
      satir++;
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Altın çerçeveli koyu kart.
class Kart extends StatelessWidget {
  const Kart({super.key, required this.child, this.padding = const EdgeInsets.all(14), this.vurgu, this.onTap});
  final Widget child;
  final EdgeInsets padding;
  final Color? vurgu;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final kutu = Container(
      padding: padding,
      decoration: BoxDecoration(
        color: vurgu == altin ? altinZemin : kartRengi,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: vurgu ?? altinCizgi, width: vurgu == null ? 1 : 2),
      ),
      child: child,
    );
    return onTap == null ? kutu : InkWell(borderRadius: BorderRadius.circular(16), onTap: onTap, child: kutu);
  }
}

class Baslik extends StatelessWidget {
  const Baslik(this.metin, {super.key, this.boyut = 18});
  final String metin;
  final double boyut;
  @override
  Widget build(BuildContext context) =>
      Text(metin, style: TextStyle(color: altin, fontSize: boyut, fontWeight: FontWeight.bold));
}

/// Hilal ve yıldız ikonu.
class HilalIkon extends StatelessWidget {
  const HilalIkon({super.key, this.boyut = 28});
  final double boyut;
  @override
  Widget build(BuildContext context) => CustomPaint(size: Size.square(boyut), painter: _HilalBoyaci());
}

class _HilalBoyaci extends CustomPainter {
  @override
  void paint(Canvas canvas, Size s) {
    final r = s.width;
    canvas.drawCircle(Offset(r / 2, r / 2), r * 0.45,
        Paint()..shader = const LinearGradient(colors: [yesilAcik, yesilKoyu], begin: Alignment.topCenter,
            end: Alignment.bottomCenter).createShader(Offset.zero & s));
    canvas.drawCircle(Offset(r / 2, r / 2), r * 0.45, Paint()..color = altin..style = PaintingStyle.stroke..strokeWidth = r * 0.045);
    final hilal = Path.combine(PathOperation.difference,
        Path()..addOval(Rect.fromLTWH(r * 0.2, r * 0.2, r * 0.56, r * 0.56)),
        Path()..addOval(Rect.fromLTWH(r * 0.33, r * 0.15, r * 0.5, r * 0.5)));
    final dolgu = Paint()..color = altin;
    canvas.drawPath(hilal, dolgu);
    canvas.drawPath(DesenBoyaci.yildiz(Offset(r * 0.66, r * 0.47), r * 0.12, r * 0.05, 5, -72), dolgu);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
