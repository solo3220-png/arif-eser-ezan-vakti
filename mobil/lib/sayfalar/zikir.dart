import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../ceviri.dart';
import '../model.dart';
import '../tema.dart';

class ZikirSayfasi extends StatefulWidget {
  const ZikirSayfasi({super.key});
  @override
  State<ZikirSayfasi> createState() => _ZikirSayfasiState();
}

class _ZikirSayfasiState extends State<ZikirSayfasi> {
  Timer? _kayit;
  String _mesaj = '';

  List get _zikirler => veri['zikirler'] as List;
  int get _secili => ((durum.ayar['zikir_secili'] as num?) ?? 0).toInt().clamp(0, _zikirler.length - 1);
  int get _hedef => ((durum.ayar['zikir_hedef'] as num?) ?? 33).toInt();
  String get _ad => _zikirler[_secili][0] as String;
  int get _sayi => ((durum.ayar['zikir'] as Map)[_ad] as num? ?? 0).toInt();

  void _kaydetGecikmeli() {
    _kayit?.cancel();
    _kayit = Timer(const Duration(milliseconds: 800), () => durum.kaydet(bildir: false));
  }

  void _degistir(int fark) {
    final yeni = (_sayi + fark) < 0 ? 0 : _sayi + fark;
    durum.ayar['zikir'] = {...(durum.ayar['zikir'] as Map), _ad: yeni};
    _mesaj = '';
    if (fark > 0 && _hedef > 0 && yeni % _hedef == 0) {
      HapticFeedback.heavyImpact();
      _mesaj = f(t('✓ {n} tamamlandı — Allah kabul etsin'), {'n': _hedef});
    } else if (fark > 0) {
      HapticFeedback.selectionClick();
    }
    _kaydetGecikmeli();
    setState(() {});
  }

  @override
  void dispose() {
    _kayit?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final z = _zikirler[_secili] as List;
    final sayi = _sayi, hedef = _hedef;
    final kalan = hedef > 0 ? sayi % hedef : sayi;
    final tur = hedef > 0 ? sayi ~/ hedef : 0;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Baslik(t('📿  Zikirmatik'), boyut: 22),
        const SizedBox(height: 8),
        Row(children: [
          Expanded(
            child: DropdownButton<int>(
              isExpanded: true,
              value: _secili,
              dropdownColor: yesilKoyu,
              items: [for (var i = 0; i < _zikirler.length; i++) DropdownMenuItem(value: i, child: Text('${_zikirler[i][0]}'))],
              onChanged: (v) => setState(() {
                durum.ayar['zikir_secili'] = v;
                _mesaj = '';
                _kaydetGecikmeli();
              }),
            ),
          ),
          const SizedBox(width: 12),
          DropdownButton<int>(
            value: hedef,
            dropdownColor: yesilKoyu,
            items: [for (final h in [33, 99, 100, 500, 1000, 0]) DropdownMenuItem(value: h, child: Text(h == 0 ? t('Sınırsız') : '$h'))],
            onChanged: (v) => setState(() {
              durum.ayar['zikir_hedef'] = v;
              _kaydetGecikmeli();
            }),
          ),
        ]),
        const SizedBox(height: 16),
        Text('${z[1]}', textAlign: TextAlign.center, textDirection: TextDirection.rtl,
            style: const TextStyle(color: altin, fontSize: 30)),
        if (z.length > 3 && dil != 'ar') ...[
          const SizedBox(height: 4),
          Text('${z[3]}', textAlign: TextAlign.center,
              style: const TextStyle(color: krem, fontSize: 18, fontStyle: FontStyle.italic, fontWeight: FontWeight.w600)),
        ],
        const SizedBox(height: 2),
        Text(t('${z[2]}'), textAlign: TextAlign.center, style: const TextStyle(color: altinAcik, fontSize: 15)),
        const SizedBox(height: 20),
        Center(
          child: GestureDetector(
            onTap: () => _degistir(1),
            child: Container(
              width: 230,
              height: 230,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: altin, width: 4),
                gradient: const RadialGradient(colors: [Color(0xFF2A8A66), yesilKoyu], center: Alignment(0, -0.3)),
                boxShadow: const [BoxShadow(color: Color(0x66000000), blurRadius: 18, offset: Offset(0, 6))],
              ),
              child: FittedBox(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Text('$sayi', style: const TextStyle(color: altin, fontSize: 72, fontWeight: FontWeight.bold)),
                ),
              ),
            ),
          ),
        ),
        const SizedBox(height: 16),
        if (hedef > 0)
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
                value: (sayi > 0 && kalan == 0) ? 1.0 : kalan / hedef, minHeight: 8, color: altin,
                backgroundColor: const Color(0x14FFFFFF)),
          ),
        const SizedBox(height: 8),
        Text(
          _mesaj.isNotEmpty
              ? _mesaj
              : (hedef > 0
                  ? '$kalan / $hedef${tur > 0 ? '   •   ${f(t('{n} tur tamamlandı'), {'n': tur})}' : ''}'
                  : f(t('Toplam: {n}'), {'n': sayi})),
          textAlign: TextAlign.center,
          style: const TextStyle(color: krem, fontSize: 16),
        ),
        const SizedBox(height: 12),
        Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          OutlinedButton(onPressed: () => _degistir(-1), child: Text(t('− Geri al'))),
          const SizedBox(width: 12),
          OutlinedButton(
            onPressed: () => showDialog(
              context: context,
              builder: (c) => AlertDialog(
                backgroundColor: yesilKoyu,
                title: Text(t('↺ Sıfırla')),
                content: Text(f(t('Toplam: {n}'), {'n': sayi})),
                actions: [
                  TextButton(onPressed: () => Navigator.pop(c), child: Text(t('Vazgeç'))),
                  TextButton(
                    onPressed: () {
                      Navigator.pop(c);
                      _degistir(-sayi);
                    },
                    child: Text(t('↺ Sıfırla')),
                  ),
                ],
              ),
            ),
            child: Text(t('↺ Sıfırla')),
          ),
        ]),
      ],
    );
  }
}
