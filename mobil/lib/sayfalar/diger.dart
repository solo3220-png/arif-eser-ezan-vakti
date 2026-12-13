import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../ceviri.dart';
import '../model.dart';
import '../tema.dart';
import 'ayarlar.dart';
import 'guncelleme.dart';

class DigerSayfasi extends StatelessWidget {
  const DigerSayfasi({super.key});

  void _git(BuildContext c, Widget sayfa) => Navigator.push(c, MaterialPageRoute(builder: (_) => sayfa));

  @override
  Widget build(BuildContext context) {
    Widget satir(IconData ikon, String baslik, Widget sayfa) => ListTile(
          leading: Icon(ikon, color: altin),
          title: Text(baslik, style: const TextStyle(color: krem, fontSize: 16)),
          trailing: const Icon(Icons.chevron_right, color: altinAcik),
          onTap: () => _git(context, sayfa),
        );
    return ListView(
      padding: const EdgeInsets.symmetric(vertical: 8),
      children: [
        const Padding(
          padding: EdgeInsets.all(16),
          child: Row(children: [HilalIkon(boyut: 40), SizedBox(width: 12), Baslik(uygulamaAdi, boyut: 20)]),
        ),
        satir(Icons.calendar_month, t('İmsakiye'), const ImsakiyeSayfasi()),
        satir(Icons.nights_stay, t('🌙 Dini Günler').replaceAll('🌙 ', ''), const DiniGunlerSayfasi()),
        satir(Icons.auto_awesome, t('✦ Esmaül Hüsna').replaceAll('✦ ', ''), const EsmaSayfasi()),
        const Divider(),
        satir(Icons.settings, t('Ayarlar'), const AyarlarSayfasi()),
        satir(Icons.system_update, t('Güncellemeler'), const GuncellemeSayfasi()),
        satir(Icons.info_outline, t('Hakkımızda'), const HakkimizdaSayfasi()),
        const SizedBox(height: 12),
        Center(child: Text(f(t('Sürüm {surum}'), {'surum': surum}), style: const TextStyle(color: altinAcik, fontSize: 12))),
      ],
    );
  }
}

Scaffold _iskelet(String baslik, Widget govde) => Scaffold(
      appBar: AppBar(backgroundColor: yesil, title: Text(baslik)),
      body: ArkaPlan(child: govde),
    );

// ─────────────────────────── İmsakiye ───────────────────────────
class ImsakiyeSayfasi extends StatelessWidget {
  const ImsakiyeSayfasi({super.key});
  @override
  Widget build(BuildContext context) {
    final bugun = gunBas(DateTime.now());
    final satirlar = [
      for (final k in durum.vakitler)
        if ((tarihCoz(k['MiladiTarihKisa']?.toString()) ?? DateTime(2000)).compareTo(bugun) >= 0) k as Map
    ]..sort((a, b) => tarihCoz('${a['MiladiTarihKisa']}')!.compareTo(tarihCoz('${b['MiladiTarihKisa']}')!));
    return _iskelet(
      '${t('İmsakiye')} — ${durum.konumMetni()}',
      ListView(children: [
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: DataTable(
            headingTextStyle: const TextStyle(color: altin, fontWeight: FontWeight.bold),
            columnSpacing: 16,
            columns: [
              DataColumn(label: Text(t('Tarih'))),
              for (final a in vakitAnahtar) DataColumn(label: Text(vakitAd(a))),
            ],
            rows: [
              for (final k in satirlar)
                DataRow(
                  color: WidgetStateProperty.all(tarihCoz('${k['MiladiTarihKisa']}') == bugun
                      ? altinZemin
                      : (tarihCoz('${k['MiladiTarihKisa']}')!.weekday == DateTime.friday ? const Color(0x221B6B50) : null)),
                  cells: [
                    DataCell(Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text('${k['MiladiTarihKisa']}', style: const TextStyle(fontWeight: FontWeight.bold)),
                      Text('${gunAdi(tarihCoz('${k['MiladiTarihKisa']}')!)} • ${hicriMetin(k)}',
                          style: const TextStyle(fontSize: 10, color: altinAcik)),
                    ])),
                    for (final a in vakitAnahtar) DataCell(Text('${k[a] ?? ''}')),
                  ],
                ),
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(12),
          child: Text(t('Kaynak: Diyanet İşleri Başkanlığı. Altın renkli satır bugündür.'),
              style: const TextStyle(color: altinAcik, fontSize: 12)),
        ),
      ]),
    );
  }
}

// ─────────────────────────── Dini günler ───────────────────────────
class DiniGunlerSayfasi extends StatelessWidget {
  const DiniGunlerSayfasi({super.key});
  @override
  Widget build(BuildContext context) {
    final bugun = gunBas(DateTime.now());
    final gelecek = [
      for (final d in (veri['dini_gunler'] as List))
        if (!DateTime.parse(d[0]).isBefore(bugun)) d as List
    ];
    final ramazan = durum.ramazanMetni(bugun);
    return _iskelet(
      t('🌙  Mübarek Gün ve Geceler').replaceAll('🌙  ', ''),
      ListView(padding: const EdgeInsets.all(12), children: [
        if (ramazan.isNotEmpty)
          Kart(vurgu: altin, child: Text(ramazan, textAlign: TextAlign.center, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold))),
        const SizedBox(height: 8),
        for (final d in gelecek)
          Builder(builder: (_) {
            final g = DateTime.parse(d[0]);
            final kalan = g.difference(bugun).inDays;
            return Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Kart(
                vurgu: kalan <= 1 ? altin : null,
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                child: Row(children: [
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(diniAd(d[1]), style: const TextStyle(color: krem, fontSize: 16, fontWeight: FontWeight.w600)),
                      Text('${miladiYaz(g, gunAdiIle: false)}, ${gunAdi(g)}', style: const TextStyle(color: altinAcik, fontSize: 12)),
                    ]),
                  ),
                  Text(kalan == 0 ? t('Bugün') : (kalan == 1 ? t('Yarın') : f(t('{n} gün'), {'n': kalan})),
                      style: const TextStyle(color: altin, fontWeight: FontWeight.bold)),
                ]),
              ),
            );
          }),
        Padding(
          padding: const EdgeInsets.all(8),
          child: Text(t('Kaynak: Diyanet İşleri Başkanlığı dini günler takvimi. Kandil tarihleri, kandil gecesinin başladığı akşamı gösterir.'),
              style: const TextStyle(color: altinAcik, fontSize: 12)),
        ),
      ]),
    );
  }
}

// ─────────────────────────── Esmaül Hüsna ───────────────────────────
class EsmaSayfasi extends StatefulWidget {
  const EsmaSayfasi({super.key});
  @override
  State<EsmaSayfasi> createState() => _EsmaSayfasiState();
}

class _EsmaSayfasiState extends State<EsmaSayfasi> {
  String _ara = '';
  @override
  Widget build(BuildContext context) {
    final esma = veri['esma'] as List;
    final en = veri['esma_en'] as List;
    String anlam(int i) => dil == 'tr' ? '${esma[i][2]}' : (dil == 'ar' ? '' : '${en[i]}');
    final gunun = gununEsmasi();
    final m = sadelestir(_ara);
    return _iskelet(
      t('✦ Esmaül Hüsna').replaceAll('✦ ', ''),
      ListView(padding: const EdgeInsets.all(12), children: [
        Kart(
          vurgu: altin,
          child: Text.rich(TextSpan(children: [
            TextSpan(text: '${f(t('Günün ismi ({n}):'), {'n': gunun + 1})} '),
            TextSpan(text: '${esma[gunun][0]} (${esma[gunun][1]})', style: const TextStyle(color: altin, fontWeight: FontWeight.bold)),
            if (anlam(gunun).isNotEmpty) TextSpan(text: ' — ${anlam(gunun)}'),
          ])),
        ),
        const SizedBox(height: 8),
        TextField(
          decoration: InputDecoration(hintText: t('🔍 Ara…'), isDense: true,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(12))),
          onChanged: (v) => setState(() => _ara = v),
        ),
        const SizedBox(height: 8),
        for (var i = 0; i < esma.length; i++)
          if (m.isEmpty || sadelestir('${esma[i][0]} ${anlam(i)}').contains(m) || '${esma[i][1]}'.contains(_ara.trim()))
            ListTile(
              dense: true,
              tileColor: i == gunun ? altinZemin : null,
              leading: CircleAvatar(radius: 16, backgroundColor: altinZemin,
                  child: Text('${i + 1}', style: const TextStyle(color: altin, fontSize: 12))),
              title: Text('${esma[i][0]}', style: const TextStyle(color: altin, fontWeight: FontWeight.bold, fontSize: 16)),
              subtitle: anlam(i).isEmpty ? null : Text(anlam(i), style: const TextStyle(color: krem)),
              trailing: Text('${esma[i][1]}', textDirection: TextDirection.rtl, style: const TextStyle(color: altinAcik, fontSize: 20)),
            ),
      ]),
    );
  }
}

// ─────────────────────────── Hakkımızda / Özellikler ───────────────────────────
class HakkimizdaSayfasi extends StatelessWidget {
  const HakkimizdaSayfasi({super.key});

  @override
  Widget build(BuildContext context) {
    final degerler = {
      'ad': uygulamaAdi,
      'surum': surum,
      'github': 'https://github.com/$githubRepo',
      'iletisim': "<a href='https://github.com/$githubRepo/issues'>GitHub Issues</a>",
      'altin': '#D4AF37',
    };
    String html(String anahtar) => f('${(veri[anahtar] as Map)[dil] ?? (veri[anahtar] as Map)['tr']}', degerler);
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          backgroundColor: yesil,
          title: Text(t('Hakkımızda')),
          bottom: TabBar(
            labelColor: altin,
            unselectedLabelColor: altinAcik,
            indicatorColor: altin,
            tabs: [Tab(text: t('Hakkımızda')), Tab(text: t('Özellikler'))],
          ),
        ),
        body: ArkaPlan(
          child: TabBarView(children: [
            HtmlMetin(html('hakkimizda')),
            HtmlMetin(html('ozellikler')),
          ]),
        ),
      ),
    );
  }
}

/// Masaüstündeki Hakkımızda/Özellikler HTML'ini basitçe gösterir (h2, h3, p, ul/li, b, i, a, br).
class HtmlMetin extends StatelessWidget {
  const HtmlMetin(this.html, {super.key});
  final String html;

  @override
  Widget build(BuildContext context) {
    final bloklar = <Widget>[];
    final temiz = html.replaceAll(RegExp(r'</?div[^>]*>'), '').replaceAll('\n', ' ');
    final desen = RegExp(r'<(h2|h3|p|li)[^>]*>(.*?)</\1>', dotAll: true);
    for (final m in desen.allMatches(temiz)) {
      final etiket = m.group(1)!;
      final stil = switch (etiket) {
        'h2' => const TextStyle(color: altin, fontSize: 22, fontWeight: FontWeight.bold),
        'h3' => const TextStyle(color: altin, fontSize: 17, fontWeight: FontWeight.bold),
        _ => const TextStyle(color: krem, fontSize: 15, height: 1.4),
      };
      bloklar.add(Padding(
        padding: EdgeInsets.only(top: etiket.startsWith('h') ? 14 : 4, bottom: 4, left: etiket == 'li' ? 8 : 0),
        child: Text.rich(TextSpan(style: stil, children: [
          if (etiket == 'li') const TextSpan(text: '•  ', style: TextStyle(color: altin)),
          ..._satirIci(m.group(2)!, stil),
        ])),
      ));
    }
    return ListView(padding: const EdgeInsets.all(16), children: bloklar);
  }

  List<InlineSpan> _satirIci(String s, TextStyle taban) {
    final parca = <InlineSpan>[];
    final desen = RegExp(r"<(b|i|a)([^>]*)>(.*?)</\1>|<br\s*/?>|([^<]+)", dotAll: true);
    for (final m in desen.allMatches(s)) {
      if (m.group(0)!.startsWith('<br')) {
        parca.add(const TextSpan(text: '\n'));
      } else if (m.group(4) != null) {
        parca.add(TextSpan(text: m.group(4)!.replaceAll(RegExp(r'\s+'), ' ').replaceAll('&amp;', '&')));
      } else {
        final icerik = m.group(3)!.replaceAll(RegExp(r'<[^>]+>'), '');
        switch (m.group(1)) {
          case 'b':
            parca.add(TextSpan(text: icerik, style: const TextStyle(fontWeight: FontWeight.bold)));
          case 'i':
            parca.add(TextSpan(text: icerik, style: const TextStyle(fontStyle: FontStyle.italic)));
          default:
            final adres = RegExp(r"href='([^']+)'").firstMatch(m.group(2)!)?.group(1) ?? icerik;
            parca.add(TextSpan(
              text: icerik,
              style: const TextStyle(color: altin, decoration: TextDecoration.underline),
              recognizer: TapGestureRecognizer()..onTap = () => launchUrl(Uri.parse(adres), mode: LaunchMode.externalApplication),
            ));
        }
      }
    }
    return parca;
  }
}
