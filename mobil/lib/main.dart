// Arif ESER Ezan Vakti — Android
// Hazırlayan: Arif ESER — Claude (Anthropic) ile birlikte geliştirildi.
import 'dart:async';

import 'package:flutter/material.dart';

import 'bildirim.dart';
import 'ceviri.dart';
import 'model.dart';
import 'sayfalar/ayarlar.dart';
import 'sayfalar/diger.dart';
import 'sayfalar/guncelleme.dart';
import 'sayfalar/kible.dart';
import 'sayfalar/kuran.dart';
import 'sayfalar/vakitler.dart';
import 'sayfalar/zikir.dart';
import 'tema.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await ceviriYukle();
  await durum.baslat();
  await bildirimBaslat();
  durum.vakitlerDegisti = () => herSeyiYenile();
  runApp(const EzanUygulamasi());
}

class EzanUygulamasi extends StatelessWidget {
  const EzanUygulamasi({super.key});

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: durum,
      builder: (context, _) => MaterialApp(
        title: uygulamaAdi,
        debugShowCheckedModeBanner: false,
        theme: tema(),
        builder: (context, child) => Directionality(
          textDirection: dil == 'ar' ? TextDirection.rtl : TextDirection.ltr,
          child: ImzaliCerceve(child: child!),
        ),
        home: const AnaIskelet(),
      ),
    );
  }
}

class AnaIskelet extends StatefulWidget {
  const AnaIskelet({super.key});
  @override
  State<AnaIskelet> createState() => _AnaIskeletState();
}

class _AnaIskeletState extends State<AnaIskelet> with WidgetsBindingObserver {
  int _sekme = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    WidgetsBinding.instance.addPostFrameCallback((_) => _ilkAcilis());
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      durum.vakitleriGetir();
      widgetGuncelle();
    }
  }

  Future<void> _ilkAcilis() async {
    await izinleriIste();
    if (!durum.konumVar) {
      try {
        final k = await konumBul();
        await durum.konumAyarla(k);
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
              content: Text(f(t("Konumun {yer} olarak ayarlandı. Değiştirmek için ⚙ Ayarlar'a gir."),
                  {'yer': durum.konumMetni()}))));
        }
      } catch (_) {
        if (mounted) {
          await Navigator.push(context, MaterialPageRoute(builder: (_) => const KonumSecSayfasi()));
        }
      }
    } else {
      await durum.vakitleriGetir();
      await herSeyiYenile();
    }
    Timer(const Duration(seconds: 4), () {
      if (mounted) sessizGuncellemeDenetle(context);
    });
  }

  @override
  Widget build(BuildContext context) {
    final sayfalar = [
      const VakitlerSayfasi(),
      const KuranSayfasi(),
      const KibleSayfasi(),
      const ZikirSayfasi(),
      const DigerSayfasi(),
    ];
    return Scaffold(
      body: ArkaPlan(child: SafeArea(child: IndexedStack(index: _sekme, children: sayfalar))),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _sekme,
        onDestinationSelected: (i) => setState(() => _sekme = i),
        destinations: [
          NavigationDestination(icon: const Icon(Icons.access_time), label: t('Vakitler')),
          NavigationDestination(icon: const Icon(Icons.menu_book), label: t("Kur'an")),
          NavigationDestination(icon: const Icon(Icons.explore), label: t('Kıble')),
          NavigationDestination(icon: const Icon(Icons.touch_app), label: t('Zikir')),
          NavigationDestination(icon: const Icon(Icons.apps), label: t('Daha fazla')),
        ],
      ),
    );
  }
}


/// Her ekranın en altında küçük "Arif ESER Ezan Vakti" imza şeridi.
class ImzaliCerceve extends StatelessWidget {
  const ImzaliCerceve({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final mq = MediaQuery.of(context);
    if (mq.viewInsets.bottom > 0) return child; // klavye açıkken gizle
    return Material(
      color: yesilKoyu,
      child: Column(children: [
        Expanded(child: MediaQuery.removePadding(context: context, removeBottom: true, child: child)),
        Padding(
          padding: EdgeInsets.only(top: 3, bottom: 3 + mq.padding.bottom),
          child: const Text('☪  Arif ESER Ezan Vakti',
              style: TextStyle(color: altin, fontSize: 10.5, letterSpacing: 0.6,
                  fontWeight: FontWeight.w600, decoration: TextDecoration.none)),
        ),
      ]),
    );
  }
}
