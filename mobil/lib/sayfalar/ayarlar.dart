import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';

import '../bildirim.dart';
import '../ceviri.dart';
import '../model.dart';
import '../tema.dart';

class AyarlarSayfasi extends StatefulWidget {
  const AyarlarSayfasi({super.key});
  @override
  State<AyarlarSayfasi> createState() => _AyarlarSayfasiState();
}

class _AyarlarSayfasiState extends State<AyarlarSayfasi> {
  bool _araniyor = false;
  bool _kesin = true;
  late final TextEditingController _gorunen = TextEditingController(text: '${durum.ayar['gorunen_ad'] ?? ''}');

  @override
  void initState() {
    super.initState();
    kesinAlarmVar().then((v) {
      if (mounted) setState(() => _kesin = v);
    });
  }

  Map get a => durum.ayar;

  Future<void> _degisti({bool bildirimler = true}) async {
    await durum.kaydet();
    if (bildirimler) await herSeyiYenile();
    if (mounted) setState(() {});
  }

  Future<void> _konumBul() async {
    setState(() => _araniyor = true);
    try {
      final k = await konumBul();
      await durum.konumAyarla(k);
      _gorunen.text = '${durum.ayar['gorunen_ad'] ?? ''}';
      _goster(f(t('✓ Bulundu: {yer}'), {'yer': durum.konumMetni()}));
    } catch (_) {
      _goster(t('⚠ Konum bulunamadı, listeden seçebilirsin.'));
    }
    if (mounted) setState(() => _araniyor = false);
  }

  void _goster(String m) {
    if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));
  }

  Widget _bolum(String baslik) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 18, 16, 6),
        child: Baslik(baslik, boyut: 16),
      );

  @override
  Widget build(BuildContext context) {
    final bildirim = a['bildirim'] as Map;
    return Scaffold(
      appBar: AppBar(backgroundColor: yesil, title: Text(t('Ayarlar'))),
      body: ArkaPlan(
        child: ListView(children: [
          // ---- Konum ----
          _bolum(t('📍 Konum')),
          ListTile(
            title: Text(durum.konumMetni(), style: const TextStyle(color: krem, fontSize: 16)),
            subtitle: Text('${trBaslik(a['ulke_adi'])} • ${trBaslik(a['sehir_adi'])} • ${trBaslik(a['ilce_adi'])}',
                style: const TextStyle(color: altinAcik, fontSize: 12)),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Wrap(spacing: 8, runSpacing: 8, children: [
              FilledButton.icon(
                onPressed: _araniyor ? null : _konumBul,
                icon: _araniyor
                    ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.my_location),
                label: Text(t('📍 Konumumu Bul').replaceAll('📍 ', '')),
              ),
              OutlinedButton.icon(
                onPressed: () async {
                  await Navigator.push(context, MaterialPageRoute(builder: (_) => const KonumSecSayfasi()));
                  _gorunen.text = '${durum.ayar['gorunen_ad'] ?? ''}';
                  if (mounted) setState(() {});
                },
                icon: const Icon(Icons.list, color: altin),
                label: Text(t('Listeden seç')),
              ),
            ]),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
            child: TextField(
              controller: _gorunen,
              decoration: InputDecoration(
                labelText: t('Görünen ad'),
                hintText: t('İsteğe bağlı — örn. Sincan'),
                isDense: true,
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
              ),
              onSubmitted: (v) {
                a['gorunen_ad'] = v.trim();
                _degisti();
              },
              onTapOutside: (_) {
                if (a['gorunen_ad'] != _gorunen.text.trim()) {
                  a['gorunen_ad'] = _gorunen.text.trim();
                  _degisti();
                }
                FocusManager.instance.primaryFocus?.unfocus();
              },
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
            child: Text(
              t('ℹ Diyanet büyükşehirlerin merkez ilçelerine (Sincan, Etimesgut, Keçiören, Çankaya…) ayrı vakit yayımlamaz; bu ilçeler il merkezinin vaktini kullanır. Listede ilçen yoksa il merkezini seç, ekranda görünmesi için ilçe adını "Görünen ad" kısmına yaz. Görünen ad kıble hesabında da kullanılır.'),
              style: const TextStyle(color: altinAcik, fontSize: 12),
            ),
          ),

          // ---- Dil ----
          _bolum(t('Dil / Language:')),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: DropdownButton<String>(
              isExpanded: true,
              value: dil,
              dropdownColor: yesilKoyu,
              items: [for (final e in desteklenenDiller.entries) DropdownMenuItem(value: e.key, child: Text(e.value))],
              onChanged: (v) async {
                if (v == null) return;
                a['dil'] = v;
                dil = v;
                a['gunun_ayeti'] = null;
                durum.ayet = null;
                await kanallariKur();
                await _degisti();
              },
            ),
          ),

          // ---- Bildirimler ----
          _bolum(t('🔔 Bildirim ve Sesler')),
          for (final k in vakitAnahtar)
            SwitchListTile(
              dense: true,
              title: Text(vakitAd(k), style: const TextStyle(color: krem, fontSize: 15)),
              value: bildirim[k] != false,
              onChanged: (v) {
                bildirim[k] = v;
                _degisti();
              },
            ),
          SwitchListTile(
            title: Text(t('Her vakitten önce hatırlat:'), style: const TextStyle(color: krem)),
            value: a['on_uyari'] == true,
            onChanged: (v) {
              a['on_uyari'] = v;
              _degisti();
            },
          ),
          _dakikaSecici('on_uyari_dk', [5, 10, 15, 20, 30, 45, 60]),
          SwitchListTile(
            title: Text(t('Cuma namazından önce hatırlat:'), style: const TextStyle(color: krem)),
            value: a['cuma'] == true,
            onChanged: (v) {
              a['cuma'] = v;
              _degisti();
            },
          ),
          _dakikaSecici('cuma_dk', [15, 30, 45, 60, 90]),
          SwitchListTile(
            title: Text(t('Kandil, bayram ve mübarek günleri bildir (bir gün önceden ve o gün)'),
                style: const TextStyle(color: krem)),
            value: a['dini'] == true,
            onChanged: (v) {
              a['dini'] = v;
              _degisti();
            },
          ),
          SwitchListTile(
            title: Text(t('Yeni sürüm çıkınca bildir (uygulama kapalıyken de)'), style: const TextStyle(color: krem)),
            value: a['guncelleme_bildirim'] != false,
            onChanged: (v) {
              a['guncelleme_bildirim'] = v;
              _degisti(bildirimler: false);
            },
          ),
          ListTile(
            title: Text(t('Bildirim sesi'), style: const TextStyle(color: krem)),
            trailing: DropdownButton<String>(
              value: a['ses_turu'] == 'alarm' ? 'alarm' : 'varsayilan',
              dropdownColor: yesilKoyu,
              items: [
                DropdownMenuItem(value: 'varsayilan', child: Text(t('Bildirim sesi (kısa)'))),
                DropdownMenuItem(value: 'alarm', child: Text(t('Alarm sesi (uzun)'))),
              ],
              onChanged: (v) {
                a['ses_turu'] = v;
                _degisti();
              },
            ),
          ),
          ListTile(
            title: Text(t('Ana ekran hava tahmini'), style: const TextStyle(color: krem)),
            trailing: DropdownButton<String>(
              value: a['hava_mod'] == 'gunluk' ? 'gunluk' : 'saatlik',
              dropdownColor: yesilKoyu,
              items: [
                DropdownMenuItem(value: 'saatlik', child: Text(t('Saatlik'))),
                DropdownMenuItem(value: 'gunluk', child: Text(t('Günlük (5 gün)'))),
              ],
              onChanged: (v) {
                a['hava_mod'] = v;
                _degisti();
              },
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Wrap(spacing: 8, runSpacing: 8, children: [
              OutlinedButton.icon(
                onPressed: testBildirimi,
                icon: const Icon(Icons.notifications_active, color: altin),
                label: Text(t('Deneme bildirimi gönder')),
              ),
              if (!_kesin)
                FilledButton.icon(
                  onPressed: () async {
                    await izinleriIste();
                    _kesin = await kesinAlarmVar();
                    await _degisti();
                  },
                  icon: const Icon(Icons.alarm),
                  label: Text(t('Tam zamanında bildirim izni ver')),
                ),
            ]),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Kart(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(t('Bildirimler gecikiyorsa'), style: const TextStyle(color: altin, fontWeight: FontWeight.bold)),
                const SizedBox(height: 4),
                Text(t('Samsung ve bazı telefonlar pil tasarrufu için bildirimleri geciktirebilir. Uygulama ayarlarında Pil → "Kısıtlanmamış" seçeneğini işaretle.'),
                    style: const TextStyle(fontSize: 13)),
                TextButton(onPressed: Geolocator.openAppSettings, child: Text(t('Uygulama ayarlarını aç'))),
              ]),
            ),
          ),
          const SizedBox(height: 24),
        ]),
      ),
    );
  }

  Widget _dakikaSecici(String anahtar, List<int> secenekler) {
    final deger = (a[anahtar] as num).toInt();
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Wrap(spacing: 6, children: [
        for (final d in {...secenekler, deger}.toList()..sort())
          ChoiceChip(
            label: Text('$d ${t('dakika')}'),
            selected: d == deger,
            selectedColor: altinZemin,
            onSelected: (_) {
              a[anahtar] = d;
              _degisti();
            },
          ),
      ]),
    );
  }
}

/// Ülke → il → ilçe seçimi (Diyanet listesi).
class KonumSecSayfasi extends StatefulWidget {
  const KonumSecSayfasi({super.key});
  @override
  State<KonumSecSayfasi> createState() => _KonumSecSayfasiState();
}

class _KonumSecSayfasiState extends State<KonumSecSayfasi> {
  int _adim = 0; // 0 ülke, 1 il, 2 ilçe
  List _liste = [];
  bool _yukleniyor = true;
  String _hata = '';
  String _ara = '';
  final Map<String, dynamic> _secim = {};

  @override
  void initState() {
    super.initState();
    _yukle();
  }

  Future<void> _yukle() async {
    setState(() {
      _yukleniyor = true;
      _hata = '';
      _ara = '';
    });
    try {
      final l = _adim == 0
          ? await ulkeleriGetir()
          : (_adim == 1 ? await sehirleriGetir('${_secim['ulke_id']}') : await ilceleriGetir('${_secim['sehir_id']}'));
      final alan = ['UlkeAdi', 'SehirAdi', 'IlceAdi'][_adim];
      l.sort((x, y) {
        if (_adim == 0) {
          if ('${x['UlkeID']}' == '2') return -1;
          if ('${y['UlkeID']}' == '2') return 1;
        }
        return sadelestir(x[alan]).compareTo(sadelestir(y[alan]));
      });
      _liste = l;
    } catch (e) {
      _hata = f(t('⚠ Bağlantı hatası: {hata}'), {'hata': '$e'});
    }
    if (mounted) setState(() => _yukleniyor = false);
  }

  Future<void> _sec(Map x) async {
    if (_adim == 0) {
      _secim.addAll({'ulke_id': '${x['UlkeID']}', 'ulke_adi': x['UlkeAdi']});
    } else if (_adim == 1) {
      _secim.addAll({'sehir_id': '${x['SehirID']}', 'sehir_adi': x['SehirAdi']});
    } else {
      _secim.addAll({'ilce_id': '${x['IlceID']}', 'ilce_adi': x['IlceAdi'], 'lat': null, 'lon': null});
      if (sadelestir(x['IlceAdi']) == sadelestir(_secim['sehir_adi'])) {
        // il merkezi: görünen adı koru
      } else {
        _secim['gorunen_ad'] = '';
      }
      await durum.konumAyarla(_secim);
      try {
        // Kıble için koordinat (internetten)
        final r = await apiJson('https://nominatim.openstreetmap.org/search?format=json&limit=1&q='
            '${Uri.encodeComponent('${trBaslik(x['IlceAdi'])}, ${trBaslik(_secim['sehir_adi'])}, ${trBaslik(_secim['ulke_adi'])}')}');
        if (r is List && r.isNotEmpty) {
          durum.ayar['lat'] = double.tryParse('${r[0]['lat']}');
          durum.ayar['lon'] = double.tryParse('${r[0]['lon']}');
          await durum.kaydet();
        }
      } catch (_) {}
      if (mounted) Navigator.pop(context);
      return;
    }
    _adim++;
    _yukle();
  }

  @override
  Widget build(BuildContext context) {
    final alan = ['UlkeAdi', 'SehirAdi', 'IlceAdi'][_adim];
    final m = sadelestir(_ara);
    final gorunen = _liste.where((x) => m.isEmpty || sadelestir(x[alan]).contains(m)).toList();
    return Scaffold(
      appBar: AppBar(backgroundColor: yesil, title: Text([t('Ülke'), t('İl'), t('İlçe')][_adim])),
      body: ArkaPlan(
        child: Column(children: [
          Padding(
            padding: const EdgeInsets.all(12),
            child: TextField(
              decoration: InputDecoration(hintText: t('🔍 Ara…'), isDense: true,
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(12))),
              onChanged: (v) => setState(() => _ara = v),
            ),
          ),
          Expanded(
            child: _yukleniyor
                ? const Center(child: CircularProgressIndicator())
                : (_hata.isNotEmpty
                    ? Center(child: Text(_hata))
                    : ListView.builder(
                        itemCount: gorunen.length,
                        itemBuilder: (c, i) => ListTile(
                          title: Text(trBaslik(gorunen[i][alan]), style: const TextStyle(color: krem)),
                          trailing: const Icon(Icons.chevron_right, color: altinAcik),
                          onTap: () => _sec(gorunen[i] as Map),
                        ),
                      )),
          ),
        ]),
      ),
    );
  }
}
