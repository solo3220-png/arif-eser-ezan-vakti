// Veri, ayarlar ve hesaplamalar (masaüstü sürümüyle aynı mantık).
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;
import 'dart:ui' show PlatformDispatcher;

import 'package:flutter/foundation.dart';
import 'package:geolocator/geolocator.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'ceviri.dart';

const surum = '1.3.1';
const uygulamaAdi = 'Arif ESER Ezan Vakti';
const kisaAd = 'Ezan Vakti'; // uygulama içinde görünen ad
const githubRepo = 'solo3220-png/arif-eser-ezan-vakti';
const diyanet = 'https://ezanvakti.emushaf.net';
const kuranApi = 'https://api.alquran.cloud/v1';
const kiraatUrl = 'https://cdn.islamic.network/quran/audio/128/ar.alafasy/';
const toplamAyet = 6236;
const kabeLat = 21.4225, kabeLon = 39.8262;
const besmele = 'بِسْمِ اللّٰهِ الرَّحْمٰنِ الرَّحِيمِ';
const besmeleUthmani = 'بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ ';

const vakitAnahtar = ['Imsak', 'Gunes', 'Ogle', 'Ikindi', 'Aksam', 'Yatsi'];
const _vakitTr = {'Imsak': 'İmsak', 'Gunes': 'Güneş', 'Ogle': 'Öğle', 'Ikindi': 'İkindi', 'Aksam': 'Akşam', 'Yatsi': 'Yatsı'};
String vakitAd(String a) => t(_vakitTr[a]!);
const mealEdisyon = {'tr': 'tr.diyanet', 'en': 'en.sahih', 'de': 'de.aburida', 'ru': 'ru.kuliev', 'ar': null};

String bildirimMetni(String a) => t(const {
      'Imsak': 'İmsak vakti girdi. Sahur sona erdi, sabah namazı vakti başladı.',
      'Gunes': 'Güneş doğdu. Sabah namazı vakti sona erdi.',
      'Ogle': 'Öğle namazı vakti girdi.',
      'Ikindi': 'İkindi namazı vakti girdi.',
      'Aksam': 'Akşam namazı vakti girdi.',
      'Yatsi': 'Yatsı namazı vakti girdi.',
    }[a]!);

// ─────────────────────────── İnternet ───────────────────────────
final _istemci = http.Client();
const _basliklar = {'User-Agent': 'ArifEserEzanVakti/$surum (Android; github.com/$githubRepo)'};

Future<dynamic> apiJson(String url) async {
  final r = await _istemci.get(Uri.parse(url), headers: _basliklar).timeout(const Duration(seconds: 20));
  if (r.statusCode != 200) throw Exception('HTTP ${r.statusCode}');
  return jsonDecode(utf8.decode(r.bodyBytes));
}

Future<File> _dosya(String ad) async => File('${(await getApplicationSupportDirectory()).path}/$ad');

/// Diskte varsa oradan, yoksa internetten (ve diske kaydederek) getir.
Future<dynamic> onbellekli(String ad, Future<dynamic> Function() getir) async {
  final d = await _dosya(ad);
  if (await d.exists()) {
    try {
      return jsonDecode(await d.readAsString());
    } catch (_) {}
  }
  final v = await getir();
  await d.writeAsString(jsonEncode(v));
  return v;
}

// ─────────────────────────── Yardımcılar ───────────────────────────
String sadelestir(String? s) {
  const a = 'çğıöşüÇĞİÖŞÜâîûÂÎÛ', b = 'cgiosuCGIOSUaiuAIU';
  var x = s ?? '';
  for (var i = 0; i < a.length; i++) {
    x = x.replaceAll(a[i], b[i]);
  }
  return x.toUpperCase().replaceAll(' ', '').replaceAll('-', '').trim();
}

String trBaslik(String? s) => (s ?? '')
    .replaceAll('I', 'ı')
    .replaceAll('İ', 'i')
    .toLowerCase()
    .split(' ')
    .where((w) => w.isNotEmpty)
    .map((w) {
      final ilk = w[0];
      final b = ilk == 'i' ? 'İ' : (ilk == 'ı' ? 'I' : ilk.toUpperCase());
      return b + w.substring(1);
    })
    .join(' ');

String iki(int n) => n.toString().padLeft(2, '0');
String saatDk(DateTime z) => '${iki(z.hour)}:${iki(z.minute)}';
String sureYaz(Duration d) {
  final s = math.max(d.inSeconds, 0);
  return '${iki(s ~/ 3600)}:${iki(s % 3600 ~/ 60)}:${iki(s % 60)}';
}

DateTime gunBas(DateTime d) => DateTime(d.year, d.month, d.day);

String miladiYaz(DateTime g, {bool gunAdiIle = true}) {
  final aylar = List<String>.from(veri['aylar'][dil] ?? veri['aylar']['tr']);
  final gunler = List<String>.from(veri['gunler'][dil] ?? veri['gunler']['tr']);
  var m = '${g.day} ${aylar[g.month - 1]} ${g.year}';
  if (gunAdiIle) m += ', ${gunler[g.weekday - 1]}';
  return dil == 'ar' ? arapRakam(m) : m;
}

String gunAdi(DateTime g) => List<String>.from(veri['gunler'][dil] ?? veri['gunler']['tr'])[g.weekday - 1];

DateTime? tarihCoz(String? s) {
  if (s == null || s.length < 10) return null;
  final p = s.substring(0, 10).split('.');
  if (p.length == 3) {
    final g = int.tryParse(p[0]), a = int.tryParse(p[1]), y = int.tryParse(p[2]);
    if (g != null && a != null && y != null) return DateTime(y, a, g);
  }
  return DateTime.tryParse(s.substring(0, 10));
}

Map<String, dynamic>? gunKaydi(List liste, DateTime gun) {
  final g = gunBas(gun);
  for (final k in liste) {
    if (tarihCoz(k['MiladiTarihKisa']?.toString()) == g) return Map<String, dynamic>.from(k as Map);
  }
  return null;
}

Map<String, DateTime> gunSaatleri(Map? kayit, DateTime gun) {
  final s = <String, DateTime>{};
  if (kayit == null) return s;
  for (final a in vakitAnahtar) {
    final p = (kayit[a] ?? '').toString().split(':');
    if (p.length == 2) {
      final h = int.tryParse(p[0]), m = int.tryParse(p[1]);
      if (h != null && m != null) s[a] = DateTime(gun.year, gun.month, gun.day, h, m);
    }
  }
  return s;
}

typedef Olay = MapEntry<String, DateTime>;

/// (önceki, sonraki) vakit
(Olay?, Olay?) vakitDurumu(List liste, DateTime simdi, [List<String>? anahtarlar]) {
  final olaylar = <Olay>[];
  for (final fark in [-1, 0, 1, 2]) {
    final gun = gunBas(simdi).add(Duration(days: fark));
    gunSaatleri(gunKaydi(liste, gun), gun).forEach((a, z) {
      if (anahtarlar == null || anahtarlar.contains(a)) olaylar.add(Olay(a, z));
    });
  }
  olaylar.sort((x, y) => x.value.compareTo(y.value));
  Olay? onceki, sonraki;
  for (final o in olaylar) {
    if (!o.value.isAfter(simdi)) {
      onceki = o;
    } else {
      sonraki = o;
      break;
    }
  }
  return (onceki, sonraki);
}

/// Diyanet kaydından [gün, ay, yıl]
List<int>? hicriCoz(Map? kayit) {
  if (kayit == null) return null;
  final p = (kayit['HicriTarihKisa'] ?? '').toString().split('.');
  if (p.length == 3) {
    final v = p.map(int.tryParse).toList();
    if (!v.contains(null) && v[1]! >= 1 && v[1]! <= 12) return v.cast<int>();
  }
  final u = (kayit['HicriTarihUzun'] ?? '').toString().split(' ');
  if (u.length >= 3) {
    final aylar = List<String>.from(veri['hicri_aylar']['tr']).map(sadelestir).toList();
    final i = aylar.indexOf(sadelestir(u[1]));
    final g = int.tryParse(u[0]), y = int.tryParse(u[2]);
    if (i >= 0 && g != null && y != null) return [g, i + 1, y];
  }
  return null;
}

String hicriMetin(Map? kayit) {
  if (kayit == null) return '';
  if (dil == 'tr') return (kayit['HicriTarihUzun'] ?? '').toString();
  final h = hicriCoz(kayit);
  if (h == null) return (kayit['HicriTarihUzun'] ?? '').toString();
  final m = '${h[0]} ${veri['hicri_aylar'][dil][h[1] - 1]} ${h[2]}';
  return dil == 'ar' ? arapRakam(m) : m;
}

/// O günün dini gün adları (Türkçe). Önce Diyanet takvimi, yoksa Diyanet'in hicri tarihinden.
List<String> diniGunler(DateTime gun, List liste) {
  final iso = '${gun.year}-${iki(gun.month)}-${iki(gun.day)}';
  final adlar = <String>[
    for (final d in (veri['dini_gunler'] as List))
      if (d[0] == iso) d[1] as String
  ];
  if (adlar.isNotEmpty || liste.isEmpty) return adlar;
  final h = hicriCoz(gunKaydi(liste, gun));
  if (h == null) return adlar;
  final g = h[0], a = h[1];
  const kural = {
    '7-1': 'Üç Ayların Başlangıcı', '7-26': 'Miraç Kandili', '8-14': 'Berat Kandili',
    '9-1': 'Ramazan Başlangıcı', '9-26': 'Kadir Gecesi', '12-9': 'Kurban Bayramı Arefesi',
    '1-10': 'Aşure Günü', '3-11': 'Mevlid Kandili',
  };
  final k = kural['$a-$g'];
  if (k != null) adlar.add(k);
  if (a == 1 && g == 1) adlar.add('Hicri Yılbaşı (${h[2]})');
  if (a == 7 && g <= 6 && gun.weekday == DateTime.thursday) adlar.add('Regaip Kandili');
  if (a == 10 && g <= 3) adlar.add('Ramazan Bayramı $g. Gün');
  if (a == 12 && g >= 10 && g <= 13) adlar.add('Kurban Bayramı ${g - 9}. Gün');
  if (a == 9) {
    final yarin = hicriCoz(gunKaydi(liste, gun.add(const Duration(days: 1))));
    if (yarin != null && yarin[1] == 10) adlar.add('Ramazan Bayramı Arefesi');
  }
  return adlar;
}

String diniAd(String ad) {
  final m = RegExp(r'^(.*) (\d)\. Gün$').firstMatch(ad);
  if (m != null) return f(t('${m.group(1)} {n}. Gün'), {'n': m.group(2)});
  final y = RegExp(r'^Hicri Yılbaşı \((\d+)\)$').firstMatch(ad);
  if (y != null) return f(t('Hicri Yılbaşı ({yil})'), {'yil': y.group(1)});
  return t(ad);
}

bool kandilMi(String ad) => ad.contains('Kandil') || ad.contains('Gecesi');

double _rad(double d) => d * math.pi / 180;
double kibleAcisi(double lat, double lon) {
  final f1 = _rad(lat), f2 = _rad(kabeLat), dl = _rad(kabeLon - lon);
  final a = math.atan2(math.sin(dl), math.cos(f1) * math.tan(f2) - math.sin(f1) * math.cos(dl)) * 180 / math.pi;
  return (a + 360) % 360;
}

double kabeMesafesi(double lat, double lon) {
  final f1 = _rad(lat), f2 = _rad(kabeLat), df = f2 - f1, dl = _rad(kabeLon - lon);
  final a = math.pow(math.sin(df / 2), 2) + math.cos(f1) * math.cos(f2) * math.pow(math.sin(dl / 2), 2);
  return 6371 * 2 * math.asin(math.sqrt(a));
}

String yonAdi(double aci) {
  const y = ['Kuzey', 'Kuzeydoğu', 'Doğu', 'Güneydoğu', 'Güney', 'Güneybatı', 'Batı', 'Kuzeybatı'];
  return t(y[((aci + 22.5) ~/ 45) % 8]);
}

int surumSayisi(String s) {
  final p = RegExp(r'\d+').allMatches(s).map((m) => int.parse(m.group(0)!)).toList();
  while (p.length < 3) {
    p.add(0);
  }
  return p[0] * 1000000 + p[1] * 1000 + p[2];
}

int gununEsmasi([DateTime? g]) {
  final y = g ?? DateTime.now();
  final d = DateTime.utc(y.year, y.month, y.day);
  return (d.difference(DateTime.utc(1, 1, 1)).inDays + 1) % 99;   // masaüstü ile aynı gün aynı isim
}

int gununAyetNo([DateTime? g]) {
  final y = g ?? DateTime.now();
  final d = DateTime.utc(y.year, y.month, y.day);
  return math.Random(d.difference(DateTime.utc(1970)).inDays).nextInt(toplamAyet) + 1;
}

// ─────────────────────────── Uygulama durumu ───────────────────────────
class Durum extends ChangeNotifier {
  late SharedPreferences _p;
  Map<String, dynamic> ayar = {};
  List vakitler = [];
  bool yukleniyor = false;
  String hata = '';
  Map<String, dynamic>? ayet;
  void Function()? vakitlerDegisti;

  static Map<String, dynamic> varsayilan() => {
        'dil': '',
        'ulke_id': '2', 'ulke_adi': 'TÜRKİYE',
        'sehir_id': '', 'sehir_adi': '',
        'ilce_id': '', 'ilce_adi': '',
        'gorunen_ad': '',
        'lat': null, 'lon': null,
        'bildirim': {for (final a in vakitAnahtar) a: true},
        'on_uyari': true, 'on_uyari_dk': 15,
        'cuma': true, 'cuma_dk': 45,
        'dini': true,
        'ses_turu': 'varsayilan',
        'hava_mod': 'saatlik',
        'zikir': <String, dynamic>{}, 'zikir_secili': 0, 'zikir_hedef': 33,
        'kuran_son': {'sure': 1, 'ayet': 1}, 'kuran_yazi': 28, 'kuran_meal': true, 'kuran_okunus': true,
        'guncelleme_bildirim': true,
        'atlanan_surum': '',
        'gunun_ayeti': null,
      };

  Future<void> baslat() async {
    _p = await SharedPreferences.getInstance();
    ayar = varsayilan();
    final s = _p.getString('ayarlar');
    if (s != null) {
      try {
        final kayit = jsonDecode(s) as Map<String, dynamic>;
        kayit.forEach((k, v) {
          if (v is Map && ayar[k] is Map) {
            ayar[k] = {...(ayar[k] as Map), ...v};
          } else {
            ayar[k] = v;
          }
        });
      } catch (_) {}
    }
    if ((ayar['dil'] ?? '') == '') {
      final sistem = PlatformDispatcher.instance.locale.languageCode;
      ayar['dil'] = desteklenenDiller.containsKey(sistem) ? sistem : 'tr';
    }
    dil = ayar['dil'];
    final v = _p.getString('vakitler_${ayar['ilce_id']}');
    if (v != null) vakitler = jsonDecode(v) as List;
  }

  Future<void> kaydet({bool bildir = true}) async {
    await _p.setString('ayarlar', jsonEncode(ayar));
    if (bildir) notifyListeners();
  }

  bool get konumVar => (ayar['ilce_id'] ?? '') != '';

  String konumMetni() {
    if (!konumVar) return t('Konum seçilmedi');
    final ilce = trBaslik(ayar['ilce_adi']), sehir = trBaslik(ayar['sehir_adi']);
    final ad = (ayar['gorunen_ad'] ?? '') != '' ? ayar['gorunen_ad'] as String : ilce;
    return sadelestir(ad) == sadelestir(sehir) ? sehir : '$ad / $sehir';
  }

  int kalanGun() {
    final tarihler = vakitler.map((k) => tarihCoz(k['MiladiTarihKisa']?.toString())).whereType<DateTime>().toList();
    if (tarihler.isEmpty) return -1;
    tarihler.sort();
    return tarihler.last.difference(gunBas(DateTime.now())).inDays;
  }

  Future<void> vakitleriGetir({bool zorla = false}) async {
    if (!konumVar || yukleniyor) return;
    if (!zorla && kalanGun() >= 7) return;
    yukleniyor = true;
    hata = '';
    notifyListeners();
    try {
      final veri = await apiJson('$diyanet/vakitler/${ayar['ilce_id']}');
      if (veri is! List || veri.isEmpty) throw Exception('Diyanet boş veri döndürdü');
      vakitler = veri;
      await _p.setString('vakitler_${ayar['ilce_id']}', jsonEncode(veri));
      vakitlerDegisti?.call();
    } catch (e) {
      hata = '$e';
    } finally {
      yukleniyor = false;
      notifyListeners();
    }
  }

  Future<void> konumAyarla(Map<String, dynamic> k) async {
    final eskiIlce = ayar['ilce_id'];
    ayar.addAll(k);
    await kaydet();
    if (ayar['ilce_id'] != eskiIlce) {
      final v = _p.getString('vakitler_${ayar['ilce_id']}');
      vakitler = v != null ? jsonDecode(v) as List : [];
      await vakitleriGetir(zorla: true);
    }
    vakitlerDegisti?.call();
  }

  bool ramazandaMi(DateTime gun) {
    final h = hicriCoz(gunKaydi(vakitler, gun));
    if (h != null) return h[1] == 9;
    for (final d in (veri['dini_gunler'] as List)) {
      if (d[1] == 'Ramazan Başlangıcı') {
        final bas = DateTime.parse(d[0]);
        if (!gun.isBefore(bas) && gun.isBefore(bas.add(const Duration(days: 29)))) return true;
      }
    }
    return false;
  }

  String ramazanMetni(DateTime gun) {
    final h = hicriCoz(gunKaydi(vakitler, gun));
    if (h != null && h[1] == 9) return f(t("🌙 Ramazan-ı Şerif'in {n}. günü — Hayırlı Ramazanlar"), {'n': h[0]});
    for (final d in (veri['dini_gunler'] as List)) {
      if (d[1] == 'Ramazan Başlangıcı') {
        final bas = DateTime.parse(d[0]);
        final kalan = bas.difference(gunBas(gun)).inDays;
        if (kalan > 0 && kalan <= 90) {
          return f(t("🌙 Ramazan-ı Şerif'e {n} gün kaldı ({tarih})"), {'n': kalan, 'tarih': miladiYaz(bas)});
        }
      }
    }
    return '';
  }

  String afisMetni(DateTime gun) {
    final p = <String>[];
    for (final ad in diniGunler(gun, vakitler)) {
      if (kandilMi(ad)) {
        p.add(f(t('🌙 Bu gece {ad} — Kandiliniz mübarek olsun'), {'ad': diniAd(ad)}));
      } else if (ad.contains('Bayramı') && !ad.contains('Arefe')) {
        p.add(f(t('🎉 {ad} — Bayramınız mübarek olsun'), {'ad': diniAd(ad)}));
      } else {
        p.add('✦ ${diniAd(ad)}');
      }
    }
    if (ramazandaMi(gun)) {
      final r = ramazanMetni(gun);
      if (r.isNotEmpty) p.add(r);
    }
    if (gun.weekday == DateTime.friday) p.add(t('🕌 Hayırlı Cumalar'));
    return p.join('\n');
  }
}

final durum = Durum();

// ─────────────────────────── Konum ───────────────────────────
Future<List> ulkeleriGetir() async => await apiJson('$diyanet/ulkeler') as List;
Future<List> sehirleriGetir(String ulke) async => await apiJson('$diyanet/sehirler/$ulke') as List;
Future<List> ilceleriGetir(String sehir) async => await apiJson('$diyanet/ilceler/$sehir') as List;

String _ekTemizle(String? s) => (s ?? '')
    .replaceAll(RegExp(r'\s+(İli|ili|Province|Merkez)$'), '')
    .trim();

/// GPS ile konum bulur (olmazsa internet bağlantısından), Diyanet listesiyle eşleştirir.
Future<Map<String, dynamic>> konumBul() async {
  double? lat, lon;
  String ulkeKod = '', ulke = '', il = '', ilce = '';
  try {
    if (!await Geolocator.isLocationServiceEnabled()) throw Exception('konum kapalı');
    var izin = await Geolocator.checkPermission();
    if (izin == LocationPermission.denied) izin = await Geolocator.requestPermission();
    if (izin == LocationPermission.denied || izin == LocationPermission.deniedForever) throw Exception('izin yok');
    final pos = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.low, timeLimit: Duration(seconds: 25)));
    lat = pos.latitude;
    lon = pos.longitude;
    final r = await apiJson('https://nominatim.openstreetmap.org/reverse?format=json&zoom=10&accept-language=tr'
        '&lat=$lat&lon=$lon');
    final a = Map<String, dynamic>.from(r['address'] as Map);
    ulkeKod = (a['country_code'] ?? '').toString();
    ulke = (a['country'] ?? '').toString();
    il = _ekTemizle((a['province'] ?? a['state'] ?? a['city'])?.toString());
    ilce = _ekTemizle((a['town'] ?? a['county'] ?? a['city_district'] ?? a['municipality'] ?? a['city'])?.toString());
  } catch (_) {
    final ip = await apiJson('https://ipwho.is/');
    lat ??= (ip['latitude'] as num?)?.toDouble();
    lon ??= (ip['longitude'] as num?)?.toDouble();
    ulkeKod = (ip['country_code'] ?? '').toString().toLowerCase();
    ulke = (ip['country'] ?? '').toString();
    il = (ip['region'] ?? '').toString();
    ilce = (ip['city'] ?? '').toString();
  }

  final ulkeler = await ulkeleriGetir();
  Map? u;
  if (ulkeKod == 'tr') {
    u = ulkeler.firstWhere((x) => '${x['UlkeID']}' == '2', orElse: () => null);
  } else {
    u = ulkeler.firstWhere(
        (x) => [sadelestir(x['UlkeAdiEn']), sadelestir(x['UlkeAdi'])].contains(sadelestir(ulke)),
        orElse: () => null);
  }
  if (u == null) throw Exception('Ülke eşleşmedi: $ulke');

  final sehirler = await sehirleriGetir('${u['UlkeID']}');
  Map? s;
  for (final aday in [il, ilce]) {
    s ??= sehirler.cast<Map?>().firstWhere(
        (x) => aday.isNotEmpty && [sadelestir(x!['SehirAdiEn']), sadelestir(x['SehirAdi'])].contains(sadelestir(aday)),
        orElse: () => null);
  }
  s ??= sehirler.first as Map;

  final ilceler = await ilceleriGetir('${s['SehirID']}');
  Map? i;
  for (final aday in [ilce, '${s['SehirAdi']}', '${s['SehirAdiEn']}']) {
    i ??= ilceler.cast<Map?>().firstWhere(
        (x) => aday.isNotEmpty && [sadelestir(x!['IlceAdiEn']), sadelestir(x['IlceAdi'])].contains(sadelestir(aday)),
        orElse: () => null);
  }
  i ??= ilceler.first as Map;

  final sonuc = <String, dynamic>{
    'ulke_id': '${u['UlkeID']}', 'ulke_adi': u['UlkeAdi'],
    'sehir_id': '${s['SehirID']}', 'sehir_adi': s['SehirAdi'],
    'ilce_id': '${i['IlceID']}', 'ilce_adi': i['IlceAdi'],
    'lat': lat, 'lon': lon,
  };
  if (ilce.isNotEmpty && ![sadelestir(i['IlceAdi']), sadelestir(i['IlceAdiEn'])].contains(sadelestir(ilce))) {
    sonuc['gorunen_ad'] = ilce;
  } else {
    sonuc['gorunen_ad'] = '';
  }
  return sonuc;
}

// ─────────────────────────── Kur'an ───────────────────────────
Future<Map<String, dynamic>> ayetGetir(int no, String? edisyon) async {
  final e = 'quran-uthmani${edisyon != null ? ',$edisyon' : ''}';
  var d = (await apiJson('$kuranApi/ayah/$no/editions/$e'))['data'];
  if (d is Map) d = [d];
  final ar = d[0], ml = d.length > 1 ? d[1] : null;
  return {
    'numara': no,
    'arapca': ar['text'],
    'meal': ml?['text'] ?? '',
    'meal_adi': ml?['edition']?['name'] ?? '',
    'edisyon': edisyon ?? '',
    'sure_no': ar['surah']['number'],
    'sure_ar': ar['surah']['name'],
    'sure_en': ar['surah']['englishName'],
    'ayet_no': ar['numberInSurah'],
    'tarih': '',
  };
}

Future<List> sureListesi() async =>
    await onbellekli('sureler.json', () async => (await apiJson('$kuranApi/surah'))['data']) as List;

Future<Map<String, dynamic>> sureGetir(int no, String? edisyon) async {
  final v = await onbellekli('sure_${no}_${edisyon ?? 'ar'}.json', () async {
    final e = 'quran-uthmani${edisyon != null ? ',$edisyon' : ''}';
    var d = (await apiJson('$kuranApi/surah/$no/editions/$e'))['data'];
    if (d is Map) d = [d];
    final ar = d[0], ml = d.length > 1 ? d[1] : null;
    final ayetler = (ar['ayahs'] as List);
    return {
      'no': no,
      'ad_ar': ar['name'],
      'ad_en': ar['englishName'],
      'tur': ar['revelationType'],
      'meal_adi': ml?['edition']?['name'] ?? '',
      'ayetler': [
        for (var i = 0; i < ayetler.length; i++)
          {
            'numara': ayetler[i]['number'],
            'no': ayetler[i]['numberInSurah'],
            'arapca': ayetler[i]['text'],
            'meal': ml != null ? ml['ayahs'][i]['text'] : '',
          }
      ],
    };
  });
  return Map<String, dynamic>.from(v as Map);
}

/// Surenin ayet ayet okunuşu (Türkçe/Rusça çeviriyazı, diğer dillerde ve olmazsa İngilizce harf çevirisi).
/// İlk açılışta indirilir, sonra telefondan okunur.
Future<List<String>> okunusGetir(int no) async {
  final edisyonlar = [if (dil == 'tr' || dil == 'ru') '$dil.transliteration', 'en.transliteration'];
  Object? hata;
  for (final e in edisyonlar) {
    try {
      final v = await onbellekli('okunus_${no}_$e.json', () async {
        final d = (await apiJson('$kuranApi/surah/$no/$e'))['data'];
        return [for (final a in d['ayahs'] as List) '${a['text']}'.replaceAll(RegExp(r'<[^>]*>'), '').trim()];
      });
      final l = List<String>.from(v as List);
      if (l.isNotEmpty) return l;
    } catch (x) {
      hata = x;
    }
  }
  throw hata ?? Exception('Okunuş bulunamadı');
}

String sureAdi(int no, [Map? bilgi]) {
  if (dil == 'tr' || bilgi == null) return (veri['sureler'] as List)[no - 1] as String;
  if (dil == 'ar') {
    final ad = (bilgi['name'] ?? bilgi['ad_ar'] ?? '').toString();
    final p = ad.split(' ');
    return p.length > 1 && (p[0] == 'سُورَةُ' || p[0] == 'سورة') ? p.sublist(1).join(' ') : ad;
  }
  return (bilgi['englishName'] ?? bilgi['ad_en'] ?? (veri['sureler'] as List)[no - 1]).toString();
}

// ─────────────────────────── Güncelleme ───────────────────────────
Future<Map<String, dynamic>?> sonSurum() async {
  final r = await _istemci
      .get(Uri.parse('https://api.github.com/repos/$githubRepo/releases/latest'), headers: _basliklar)
      .timeout(const Duration(seconds: 15));
  if (r.statusCode == 404) return null;
  if (r.statusCode != 200) throw Exception('HTTP ${r.statusCode}');
  final d = jsonDecode(utf8.decode(r.bodyBytes)) as Map<String, dynamic>;
  final apk = (d['assets'] as List? ?? []).cast<Map>().where((a) => '${a['name']}'.toLowerCase().endsWith('.apk')).toList()
    ..sort((a, b) => ('${a['name']}'.contains('32') ? 1 : 0) - ('${b['name']}'.contains('32') ? 1 : 0));
  return {
    'surum': d['tag_name'] ?? '',
    'notlar': d['body'] ?? '',
    'dosya': apk.isEmpty ? null : apk.first['browser_download_url'],
    'boyut': apk.isEmpty ? 0 : apk.first['size'],
    'sayfa': d['html_url'] ?? 'https://github.com/$githubRepo/releases',
  };
}

/// APK'yı indirir; ilerleme(alınan bayt, toplam bayt).
/// Bağlantı koparsa kaldığı yerden devam eder (en fazla 8 deneme).
Future<String> apkIndir(String url, void Function(int alinan, int toplam) ilerleme, {int boyut = 0}) async {
  final hedef = File('${(await getTemporaryDirectory()).path}/ArifESER_EzanVakti.apk');
  if (await hedef.exists()) await hedef.delete();
  var alinan = 0;
  var toplam = boyut;
  Object? sonHata;
  for (var deneme = 0; deneme < 8; deneme++) {
    if (deneme > 0) await Future.delayed(Duration(seconds: 2 * deneme));
    final istemci = http.Client();
    IOSink? yaz;
    try {
      final istek = http.Request('GET', Uri.parse(url))..headers.addAll(_basliklar);
      if (alinan > 0) istek.headers['Range'] = 'bytes=$alinan-';
      final res = await istemci.send(istek).timeout(const Duration(seconds: 30));
      if (res.statusCode == 200) {
        alinan = 0; // sunucu baştan gönderiyor
        if ((res.contentLength ?? 0) > 0) toplam = res.contentLength!;
        yaz = hedef.openWrite();
      } else if (res.statusCode == 206) {
        yaz = hedef.openWrite(mode: FileMode.append);
      } else if (res.statusCode == 416 && toplam > 0 && alinan >= toplam) {
        return hedef.path;
      } else {
        throw Exception('HTTP ${res.statusCode}');
      }
      ilerleme(alinan, toplam);
      await for (final parca in res.stream.timeout(const Duration(seconds: 30))) {
        yaz.add(parca);
        alinan += parca.length;
        ilerleme(alinan, toplam);
      }
      await yaz.close();
      yaz = null;
      if (toplam <= 0 || alinan >= toplam) return hedef.path;
      sonHata = Exception('Eksik indirildi');
    } catch (e) {
      sonHata = e;
    } finally {
      try {
        await yaz?.close();
      } catch (_) {}
      istemci.close();
    }
  }
  throw Exception(sonHata is http.ClientException || sonHata is TimeoutException || sonHata is SocketException
      ? 'Bağlantı koptu'
      : '$sonHata');
}

bool get hataAyikla => kDebugMode;
