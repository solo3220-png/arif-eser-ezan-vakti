import 'dart:async';

import 'package:flutter/material.dart';

import '../ceviri.dart';
import '../model.dart';
import '../ses.dart';
import '../tema.dart';

class VakitlerSayfasi extends StatefulWidget {
  const VakitlerSayfasi({super.key});
  @override
  State<VakitlerSayfasi> createState() => _VakitlerSayfasiState();
}

class _VakitlerSayfasiState extends State<VakitlerSayfasi> {
  Timer? _zamanlayici;
  DateTime? _sonGun;

  @override
  void initState() {
    super.initState();
    _zamanlayici = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() {});
    });
    kiraat.durumDegisti = () {
      if (mounted) setState(() {});
    };
  }

  @override
  void dispose() {
    _zamanlayici?.cancel();
    super.dispose();
  }

  Future<void> _ayetYukle({bool gunluk = true, int? no}) async {
    final ed = mealEdisyon[dil];
    final kayit = durum.ayar['gunun_ayeti'];
    final bugun = DateTime.now().toIso8601String().substring(0, 10);
    if (gunluk && kayit is Map && kayit['tarih'] == bugun && kayit['edisyon'] == (ed ?? '')) {
      durum.ayet = Map<String, dynamic>.from(kayit);
      return;
    }
    if (gunluk && kayit is Map && kayit['edisyon'] == (ed ?? '')) durum.ayet ??= Map<String, dynamic>.from(kayit);
    try {
      final a = await ayetGetir(no ?? gununAyetNo(), ed);
      if (gunluk) {
        a['tarih'] = bugun;
        durum.ayar['gunun_ayeti'] = a;
        await durum.kaydet();
      }
      durum.ayet = a;
      if (mounted) setState(() {});
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    final simdi = DateTime.now();
    final bugun = gunBas(simdi);
    if (_sonGun != bugun) {
      _sonGun = bugun;
      _ayetYukle();
    }
    final liste = durum.vakitler;
    final kayit = gunKaydi(liste, simdi);
    final saatler = gunSaatleri(kayit, simdi);
    final (onceki, sonraki) = vakitDurumu(liste, simdi);
    var bas = onceki, hedef = sonraki;
    if (durum.ramazandaMi(bugun) || durum.ramazandaMi(bugun.add(const Duration(days: 1)))) {
      final (ro, rs) = vakitDurumu(liste, simdi, ['Imsak', 'Aksam']);
      if (rs != null &&
          ((rs.key == 'Imsak' && durum.ramazandaMi(gunBas(rs.value))) || (rs.key == 'Aksam' && durum.ramazandaMi(bugun)))) {
        bas = ro;
        hedef = rs;
      }
    }
    String sayacMetni = t('Vakit bilgisi bekleniyor…');
    double ilerleme = 0;
    if (hedef != null) {
      if (!identical(hedef, sonraki)) {
        sayacMetni = hedef.key == 'Aksam' ? t('🍽 İftara kalan süre') : t('🌙 Sahura (imsak vaktine) kalan süre');
      } else if (hedef.key == 'Gunes') {
        sayacMetni = t('Güneşin doğmasına kalan süre');
      } else {
        sayacMetni = f(t('{vakit} vaktine kalan süre'), {'vakit': vakitAd(hedef.key)});
      }
      sayacMetni += '  (${saatDk(hedef.value)})';
      if (bas != null) {
        final toplam = hedef.value.difference(bas.value).inSeconds;
        if (toplam > 0) ilerleme = (simdi.difference(bas.value).inSeconds / toplam).clamp(0.0, 1.0).toDouble();
      }
    }
    final afis = durum.afisMetni(bugun);
    final esma = gununEsmasi();
    final esmaVeri = (veri['esma'] as List)[esma] as List;
    final esmaAnlam = dil == 'tr' ? esmaVeri[2] : (dil == 'ar' ? '' : (veri['esma_en'] as List)[esma]);

    return RefreshIndicator(
      onRefresh: () => durum.vakitleriGetir(zorla: true),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
        children: [
          Row(children: [
            const HilalIkon(boyut: 26),
            const SizedBox(width: 8),
            Expanded(
              child: Text('📍 ${durum.konumMetni()}',
                  style: const TextStyle(color: altinAcik, fontSize: 14), overflow: TextOverflow.ellipsis),
            ),
            if (durum.yukleniyor) const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
          ]),
          const SizedBox(height: 8),
          const Text(besmele, textAlign: TextAlign.center, textDirection: TextDirection.rtl,
              style: TextStyle(color: altin, fontSize: 22, fontWeight: FontWeight.w600)),
          FittedBox(
            child: Text('${iki(simdi.hour)}:${iki(simdi.minute)}:${iki(simdi.second)}',
                style: const TextStyle(fontSize: 64, fontWeight: FontWeight.w300, color: krem, letterSpacing: 2)),
          ),
          Text(miladiYaz(simdi), textAlign: TextAlign.center, style: const TextStyle(fontSize: 16, color: krem)),
          if (kayit != null)
            Text('☪ ${hicriMetin(kayit)}', textAlign: TextAlign.center, style: const TextStyle(fontSize: 15, color: altinAcik)),
          if (afis.isNotEmpty) ...[
            const SizedBox(height: 10),
            Kart(
              vurgu: altin,
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              child: Text(afis, textAlign: TextAlign.center, style: const TextStyle(color: altinAcik, fontSize: 14)),
            ),
          ],
          const SizedBox(height: 12),
          Kart(
            child: Column(children: [
              Text(sayacMetni, textAlign: TextAlign.center, style: const TextStyle(color: altinAcik, fontSize: 15)),
              FittedBox(
                child: Text(hedef == null ? '--:--:--' : sureYaz(hedef.value.difference(simdi)),
                    style: const TextStyle(color: altin, fontSize: 52, fontWeight: FontWeight.bold)),
              ),
              ClipRRect(
                borderRadius: BorderRadius.circular(4),
                child: LinearProgressIndicator(value: ilerleme, minHeight: 7, color: altin, backgroundColor: const Color(0x14FFFFFF)),
              ),
            ]),
          ),
          const SizedBox(height: 12),
          GridView.count(
            crossAxisCount: 3,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 8,
            crossAxisSpacing: 8,
            childAspectRatio: 1.15,
            children: [
              for (final a in vakitAnahtar)
                _VakitKarti(
                  ad: vakitAd(a),
                  saat: saatler[a] == null ? '--:--' : saatDk(saatler[a]!),
                  durumu: a == onceki?.key ? 1 : (a == sonraki?.key ? 2 : 0),
                ),
            ],
          ),
          if (durum.hata.isNotEmpty && liste.isEmpty) ...[
            const SizedBox(height: 10),
            Text(f(t('⚠ Vakitler alınamadı ({hata}). İnternet bağlantını kontrol et.'), {'hata': durum.hata}),
                style: const TextStyle(color: Colors.orangeAccent)),
          ],
          const SizedBox(height: 12),
          _ayetKarti(),
          const SizedBox(height: 12),
          Text.rich(
            TextSpan(children: [
              TextSpan(text: '${t('✦ Günün Esması:')} '),
              TextSpan(text: '${esmaVeri[0]} (${esmaVeri[1]})', style: const TextStyle(color: altin, fontWeight: FontWeight.bold)),
              if ('$esmaAnlam'.isNotEmpty) TextSpan(text: ' — $esmaAnlam'),
            ]),
            textAlign: TextAlign.center,
            style: const TextStyle(color: krem, fontSize: 14),
          ),
        ],
      ),
    );
  }

  Widget _ayetKarti() {
    final a = durum.ayet;
    final caliyor = a != null && kiraat.calanNumara == a['numara'];
    return Kart(
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [
          Expanded(child: Baslik(t('📖  Günün Ayeti'), boyut: 16)),
          IconButton(
            tooltip: t('Dinle'),
            icon: Icon(caliyor ? Icons.stop_circle : Icons.volume_up, color: altin),
            onPressed: a == null ? null : () => caliyor ? kiraat.durdur() : kiraat.ayetCal(a['numara'] as int),
          ),
          IconButton(
            tooltip: t('Başka bir ayet'),
            icon: const Icon(Icons.shuffle, color: altin),
            onPressed: () => _ayetYukle(gunluk: false, no: (DateTime.now().microsecond * 7919) % toplamAyet + 1),
          ),
        ]),
        if (a == null)
          Text(t('Ayet yükleniyor…'))
        else ...[
          Text(a['arapca'] ?? '', textAlign: TextAlign.right, textDirection: TextDirection.rtl,
              style: const TextStyle(fontSize: 24, color: altinAcik, height: 1.8)),
          if ((a['meal'] ?? '') != '') ...[
            const SizedBox(height: 6),
            Text(a['meal'], style: const TextStyle(fontSize: 15, color: krem)),
          ],
          const SizedBox(height: 6),
          Text(
            f(t('{sure} Suresi, {ayet}. Ayet'), {
                  'sure': sureAdi(a['sure_no'] as int, {'name': a['sure_ar'], 'englishName': a['sure_en']}),
                  'ayet': a['ayet_no'],
                }) +
                (dil == 'tr' ? '  —  ${t('Diyanet İşleri Meali')}' : ((a['meal_adi'] ?? '') != '' ? '  —  ${a['meal_adi']}' : '')),
            textAlign: TextAlign.end,
            style: const TextStyle(color: altin, fontSize: 12),
          ),
        ],
      ]),
    );
  }
}

class _VakitKarti extends StatelessWidget {
  const _VakitKarti({required this.ad, required this.saat, required this.durumu});
  final String ad, saat;
  final int durumu; // 1: şu an, 2: sıradaki

  @override
  Widget build(BuildContext context) {
    return Kart(
      vurgu: durumu == 1 ? altin : (durumu == 2 ? firuze : null),
      padding: const EdgeInsets.all(6),
      child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
        if (durumu > 0)
          Text(durumu == 1 ? t('ŞU AN') : t('SIRADAKİ'),
              style: const TextStyle(color: altin, fontSize: 10, fontWeight: FontWeight.bold)),
        Text(ad, style: const TextStyle(color: altinAcik, fontSize: 14)),
        FittedBox(child: Text(saat, style: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold, color: krem))),
      ]),
    );
  }
}
