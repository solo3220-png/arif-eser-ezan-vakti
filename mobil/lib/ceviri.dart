// Dil desteği: Türkçe metin anahtardır; çeviriler assets/ceviri.json içindedir
// (masaüstü uygulamasının diller.py dosyasından üretilir).
import 'dart:convert';

import 'package:flutter/services.dart';

String dil = 'tr';
const desteklenenDiller = {
  'tr': 'Türkçe',
  'en': 'English',
  'de': 'Deutsch',
  'ru': 'Русский',
  'ar': 'العربية',
};

Map<String, Map<String, String>> _ceviri = {};
Map<String, dynamic> veri = {};

Future<void> ceviriYukle() async {
  final c = jsonDecode(await rootBundle.loadString('assets/ceviri.json')) as Map<String, dynamic>;
  _ceviri = c.map((k, v) => MapEntry(k, Map<String, String>.from(v as Map)));
  veri = jsonDecode(await rootBundle.loadString('assets/veri.json')) as Map<String, dynamic>;
}

/// Seçili dile çevir.
String t(String metin) => dil == 'tr' ? metin : (_ceviri[dil]?[metin] ?? metin);

/// '{n} gün' gibi şablonları doldur.
String f(String sablon, Map<String, Object?> degerler) {
  var s = sablon;
  degerler.forEach((k, v) => s = s.replaceAll('{$k}', '$v'));
  return s;
}

const _arapRakam = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];
String arapRakam(String s) => s.split('').map((c) {
      final i = int.tryParse(c);
      return i == null ? c : _arapRakam[i];
    }).join();
