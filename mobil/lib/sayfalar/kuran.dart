import 'package:flutter/material.dart';
import 'package:scrollable_positioned_list/scrollable_positioned_list.dart';

import '../ceviri.dart';
import '../model.dart';
import '../ses.dart';
import '../tema.dart';

class KuranSayfasi extends StatefulWidget {
  const KuranSayfasi({super.key});
  @override
  State<KuranSayfasi> createState() => _KuranSayfasiState();
}

class _KuranSayfasiState extends State<KuranSayfasi> {
  Map<int, Map> _bilgi = {};
  String _ara = '';

  @override
  void initState() {
    super.initState();
    sureListesi().then((l) {
      if (mounted) setState(() => _bilgi = {for (final s in l) (s['number'] as int): s as Map});
    }).catchError((_) {});
  }

  void _ac(int no, [int? ayet]) =>
      Navigator.push(context, MaterialPageRoute(builder: (_) => SureSayfasi(no: no, bilgi: _bilgi[no], kaydirAyet: ayet)));

  @override
  Widget build(BuildContext context) {
    final sureler = veri['sureler'] as List;
    final sayilar = veri['ayet_sayilari'] as List;
    final m = sadelestir(_ara);
    final son = durum.ayar['kuran_son'] as Map;
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 4),
        child: Row(children: [
          Expanded(child: Baslik(t("📖 Kur'an-ı Kerim"), boyut: 20)),
          TextButton.icon(
            onPressed: () => _ac((son['sure'] as num).toInt(), (son['ayet'] as num).toInt() - 1),
            icon: const Icon(Icons.bookmark, color: altin),
            label: Text(t('🔖 Kaldığım yerden devam').replaceAll('🔖 ', ''), style: const TextStyle(color: altinAcik)),
          ),
        ]),
      ),
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        child: TextField(
          decoration: InputDecoration(
            hintText: t('🔍 Sure ara…'),
            isDense: true,
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
          ),
          onChanged: (v) => setState(() => _ara = v),
        ),
      ),
      const SizedBox(height: 6),
      Expanded(
        child: ListView.builder(
          itemCount: 114,
          itemBuilder: (c, i) {
            final no = i + 1;
            final ad = sureAdi(no, _bilgi[no]);
            final alt = (_bilgi[no] != null && ['en', 'de', 'ru'].contains(dil)) ? '${_bilgi[no]!['englishNameTranslation']}' : '';
            if (m.isNotEmpty && !sadelestir('$no $ad $alt ${sureler[i]}').contains(m)) return const SizedBox.shrink();
            return ListTile(
              leading: CircleAvatar(backgroundColor: altinZemin, child: Text('$no', style: const TextStyle(color: altin, fontSize: 13))),
              title: Text(ad, style: const TextStyle(color: krem)),
              subtitle: Text([if (alt.isNotEmpty) alt, f(t('{n} ayet'), {'n': sayilar[i]})].join(' • '),
                  style: const TextStyle(color: altinAcik, fontSize: 12)),
              trailing: Text('${_bilgi[no]?['name'] ?? ''}', textDirection: TextDirection.rtl,
                  style: const TextStyle(color: altin, fontSize: 18)),
              onTap: () => _ac(no),
            );
          },
        ),
      ),
    ]);
  }
}

class SureSayfasi extends StatefulWidget {
  const SureSayfasi({super.key, required this.no, this.bilgi, this.kaydirAyet});
  final int no;
  final Map? bilgi;
  final int? kaydirAyet;
  @override
  State<SureSayfasi> createState() => _SureSayfasiState();
}

class _SureSayfasiState extends State<SureSayfasi> {
  Map<String, dynamic>? _sure;
  String _hata = '';
  int _calan = -1;
  List<String>? _okunus;
  bool _okunusHata = false;
  final _kaydirma = ItemScrollController();

  @override
  void initState() {
    super.initState();
    kiraat.ayetDegisti = (i) {
      if (!mounted) return;
      setState(() => _calan = i);
      if (i >= 0) {
        final a = (_sure!['ayetler'] as List)[i];
        durum.ayar['kuran_son'] = {'sure': widget.no, 'ayet': a['no']};
        durum.kaydet(bildir: false);
        if (_kaydirma.isAttached) {
          _kaydirma.scrollTo(index: i + 1, duration: const Duration(milliseconds: 400), alignment: 0.1);
        }
      }
    };
    _yukle();
  }

  @override
  void dispose() {
    kiraat.ayetDegisti = null;
    if (_calan >= 0) kiraat.durdur();
    super.dispose();
  }

  Future<void> _yukle() async {
    try {
      final s = await sureGetir(widget.no, mealEdisyon[dil]);
      if (!mounted) return;
      setState(() => _sure = s);
      if (durum.ayar['kuran_okunus'] != false) _okunusYukle();
      if (widget.kaydirAyet != null) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (_kaydirma.isAttached) _kaydirma.jumpTo(index: widget.kaydirAyet! + 1);
        });
      }
    } catch (e) {
      if (mounted) setState(() => _hata = t('⚠ Sure yüklenemedi. İnternet bağlantını kontrol et.'));
    }
  }

  Future<void> _okunusYukle() async {
    if (_okunus != null || dil == 'ar') return;
    try {
      final l = await okunusGetir(widget.no);
      if (mounted) setState(() => _okunus = l);
    } catch (_) {
      if (mounted) setState(() => _okunusHata = true);
    }
  }

  void _cal(int i) {
    final numaralar = [for (final a in (_sure!['ayetler'] as List)) a['numara'] as int];
    kiraat.siraCal(numaralar, i);
  }

  @override
  Widget build(BuildContext context) {
    final yazi = (durum.ayar['kuran_yazi'] as num).toDouble();
    final meal = durum.ayar['kuran_meal'] == true && dil != 'ar';
    final okunus = durum.ayar['kuran_okunus'] != false && dil != 'ar';
    final s = _sure;
    final baslik = s == null ? sureAdi(widget.no, widget.bilgi) : sureAdi(widget.no, {'name': s['ad_ar'], 'englishName': s['ad_en']});
    return Scaffold(
      appBar: AppBar(
        backgroundColor: yesil,
        title: Text('${widget.no}. $baslik'),
        actions: [
          IconButton(
            tooltip: t('▶ Sureyi dinle'),
            icon: Icon(_calan >= 0 ? Icons.stop_circle : Icons.play_circle, size: 30),
            onPressed: s == null ? null : () => _calan >= 0 ? kiraat.durdur() : _cal(0),
          ),
          PopupMenuButton<String>(
            onSelected: (v) {
              if (v == 'buyut') durum.ayar['kuran_yazi'] = (yazi + 2).clamp(18, 56);
              if (v == 'kucult') durum.ayar['kuran_yazi'] = (yazi - 2).clamp(18, 56);
              if (v == 'meal') durum.ayar['kuran_meal'] = !(durum.ayar['kuran_meal'] == true);
              if (v == 'okunus') {
                durum.ayar['kuran_okunus'] = !okunus;
                if (!okunus) {
                  _okunusHata = false;
                  _okunusYukle();
                }
              }
              durum.kaydet();
              setState(() {});
            },
            itemBuilder: (_) => [
              const PopupMenuItem(value: 'buyut', child: Text('A+')),
              const PopupMenuItem(value: 'kucult', child: Text('A−')),
              if (dil != 'ar') CheckedPopupMenuItem(value: 'okunus', checked: okunus, child: Text(t('Okunuş'))),
              if (dil != 'ar') CheckedPopupMenuItem(value: 'meal', checked: meal, child: Text(t('Meal'))),
            ],
          ),
        ],
      ),
      body: ArkaPlan(
        child: s == null
            ? Center(child: _hata.isEmpty ? const CircularProgressIndicator() : Text(_hata))
            : ScrollablePositionedList.builder(
                itemScrollController: _kaydirma,
                padding: const EdgeInsets.fromLTRB(10, 8, 10, 30),
                itemCount: (s['ayetler'] as List).length + 1,
                itemBuilder: (c, i) {
                  if (i == 0) {
                    final tur = {'Meccan': t('Mekkî'), 'Medinan': t('Medenî')}[s['tur']] ?? '';
                    return Column(children: [
                      Text(s['ad_ar'], textDirection: TextDirection.rtl, style: const TextStyle(color: altin, fontSize: 30)),
                      Text([f(t('{n} ayet'), {'n': (s['ayetler'] as List).length}), if (tur.isNotEmpty) tur,
                        if (meal) f(t('Meal: {ad}'), {'ad': dil == 'tr' ? t('Diyanet İşleri Başkanlığı') : s['meal_adi']})]
                          .join('  •  '), textAlign: TextAlign.center, style: const TextStyle(color: altinAcik, fontSize: 12)),
                      if (widget.no != 1 && widget.no != 9)
                        Padding(
                          padding: const EdgeInsets.symmetric(vertical: 10),
                          child: Text(besmele, textDirection: TextDirection.rtl, style: TextStyle(color: altin, fontSize: yazi)),
                        ),
                      if (okunus && _okunusHata)
                        Text(t('Okunuş yüklenemedi.'), style: const TextStyle(color: altinAcik, fontSize: 11)),
                      Text(t('Bir ayete dokunursan oradan itibaren dinlersin. Açtığın sureler telefona kaydedilir, sonra internetsiz de okunur.'),
                          textAlign: TextAlign.center, style: const TextStyle(color: altinAcik, fontSize: 11)),
                      const SizedBox(height: 8),
                    ]);
                  }
                  final a = (s['ayetler'] as List)[i - 1] as Map;
                  var arapca = '${a['arapca']}';
                  if (widget.no != 1 && widget.no != 9 && a['no'] == 1 && arapca.startsWith(besmeleUthmani)) {
                    arapca = arapca.substring(besmeleUthmani.length);
                  }
                  final calan = _calan == i - 1;
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: Kart(
                      vurgu: calan ? altin : null,
                      onTap: () => _cal(i - 1),
                      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                        Text('$arapca ﴿${arapRakam('${a['no']}')}﴾', textAlign: TextAlign.right, textDirection: TextDirection.rtl,
                            style: TextStyle(color: altinAcik, fontSize: yazi, height: 1.9)),
                        if (okunus && _okunus != null && i - 1 < _okunus!.length && _okunus![i - 1].isNotEmpty) ...[
                          const SizedBox(height: 6),
                          Text(_okunus![i - 1],
                              style: TextStyle(color: altin, fontStyle: FontStyle.italic,
                                  fontSize: (yazi * 0.55).clamp(14, 26).toDouble(), height: 1.4)),
                        ],
                        if (meal && '${a['meal']}'.isNotEmpty) ...[
                          const SizedBox(height: 6),
                          Text.rich(TextSpan(children: [
                            TextSpan(text: '${a['no']}. ', style: const TextStyle(color: altin, fontWeight: FontWeight.bold)),
                            TextSpan(text: '${a['meal']}'),
                          ]), style: TextStyle(color: krem, fontSize: (yazi * 0.55).clamp(14, 26).toDouble())),
                        ],
                      ]),
                    ),
                  );
                },
              ),
      ),
    );
  }
}
