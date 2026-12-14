import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'package:url_launcher/url_launcher.dart';

import '../ceviri.dart';
import '../model.dart';
import '../tema.dart';

/// Açılışta sessizce yeni sürüm var mı diye bakar; varsa sorar.
Future<void> sessizGuncellemeDenetle(BuildContext context) async {
  try {
    final s = await sonSurum();
    if (s == null || surumSayisi(s['surum']) <= surumSayisi(surum)) return;
    if (durum.ayar['atlanan_surum'] == s['surum']) return;
    if (!context.mounted) return;
    Navigator.push(context, MaterialPageRoute(builder: (_) => GuncellemeSayfasi(sonuc: s)));
  } catch (_) {}
}

class GuncellemeSayfasi extends StatefulWidget {
  const GuncellemeSayfasi({super.key, this.sonuc});
  final Map<String, dynamic>? sonuc;
  @override
  State<GuncellemeSayfasi> createState() => _GuncellemeSayfasiState();
}

class _GuncellemeSayfasiState extends State<GuncellemeSayfasi> {
  Map<String, dynamic>? _s;
  bool _denetleniyor = false;
  bool _yok = false;
  double? _ilerleme;
  String _durum = '';
  String _mb = '';
  bool _hata = false;

  bool get _yeni => _s != null && surumSayisi(_s!['surum']) > surumSayisi(surum);

  @override
  void initState() {
    super.initState();
    if (widget.sonuc != null) {
      _s = widget.sonuc;
    } else {
      _denetle();
    }
  }

  Future<void> _denetle() async {
    setState(() {
      _denetleniyor = true;
      _durum = t('Denetleniyor…');
    });
    try {
      _s = await sonSurum();
      _yok = _s == null;
      _durum = '';
    } catch (e) {
      _durum = '${t('Güncelleme denetlenemedi:')} $e';
    }
    if (mounted) setState(() => _denetleniyor = false);
  }

  Future<void> _indir() async {
    final url = _s?['dosya'];
    if (url == null) {
      await launchUrl(Uri.parse('${_s?['sayfa']}'), mode: LaunchMode.externalApplication);
      return;
    }
    setState(() {
      _ilerleme = 0;
      _hata = false;
      _mb = '';
      _durum = t('Güncelleme indiriliyor…');
    });
    var son = DateTime.fromMillisecondsSinceEpoch(0);
    try {
      final yol = await apkIndir('$url', (alinan, toplam) {
        final simdi = DateTime.now();
        if (!mounted || simdi.difference(son).inMilliseconds < 200) return;
        son = simdi;
        setState(() {
          _ilerleme = toplam > 0 ? alinan / toplam : 0;
          _mb = toplam > 0
              ? '${(alinan / 1048576).toStringAsFixed(1)} / ${(toplam / 1048576).toStringAsFixed(1)} MB'
              : '${(alinan / 1048576).toStringAsFixed(1)} MB';
        });
      }, boyut: (_s?['boyut'] as num?)?.toInt() ?? 0);
      _mb = '';
      setState(() => _durum = t('Kurulum ekranı açılıyor…'));
      final r = await OpenFilex.open(yol, type: 'application/vnd.android.package-archive');
      if (r.type != ResultType.done) {
        setState(() => _durum = t("Kurulum açılamadı. Ayarlar'dan bu uygulamaya 'bilinmeyen uygulamaları yükleme' izni ver ve tekrar dene."));
      }
    } catch (e) {
      setState(() {
        _hata = true;
        _durum = '${t('İndirme başarısız:')} ${'$e'.replaceFirst('Exception: ', '')}';
      });
    }
    if (mounted) setState(() => _ilerleme = null);
  }

  @override
  Widget build(BuildContext context) {
    final s = _s;
    return Scaffold(
      appBar: AppBar(backgroundColor: yesil, title: Text(t('🔄 Güncellemeler'))),
      body: ArkaPlan(
        child: ListView(padding: const EdgeInsets.all(16), children: [
          Text(f(t('Kurulu sürüm: v{surum}'), {'surum': surum}), style: const TextStyle(fontSize: 15)),
          const SizedBox(height: 6),
          if (_yok) Text(t('Henüz yayınlanmış sürüm yok.'), style: const TextStyle(color: altinAcik, fontSize: 16)),
          if (s != null)
            Text(
              _yeni
                  ? f(t('Yeni sürüm var: {yeni} (sende v{eski})'), {'yeni': s['surum'], 'eski': surum})
                  : f(t('Uygulama güncel (v{surum}).'), {'surum': surum}),
              style: TextStyle(color: _yeni ? altin : altinAcik, fontSize: 17, fontWeight: FontWeight.bold),
            ),
          const SizedBox(height: 12),
          if (s != null && '${s['notlar']}'.trim().isNotEmpty) ...[
            Baslik(t('Sürüm notları'), boyut: 15),
            const SizedBox(height: 6),
            Kart(child: Text(_markdownSade('${s['notlar']}'), style: const TextStyle(fontSize: 14, height: 1.4))),
          ],
          const SizedBox(height: 12),
          if (_ilerleme != null) ...[
            LinearProgressIndicator(value: _ilerleme == 0 ? null : _ilerleme, color: altin, minHeight: 8),
            const SizedBox(height: 6),
          ],
          if (_mb.isNotEmpty) Text(_mb, style: const TextStyle(color: krem, fontSize: 15)),
          if (_durum.isNotEmpty) Text(_durum, style: const TextStyle(color: altinAcik)),
          const SizedBox(height: 12),
          Wrap(spacing: 8, runSpacing: 8, children: [
            OutlinedButton.icon(
              onPressed: _denetleniyor || _ilerleme != null ? null : _denetle,
              icon: const Icon(Icons.refresh, color: altin),
              label: Text(t('↻ Denetle').replaceAll('↻ ', '')),
            ),
            if (_yeni)
              FilledButton.icon(
                onPressed: _ilerleme != null ? null : _indir,
                icon: const Icon(Icons.download),
                label: Text(t('⬇ İndir ve kur').replaceAll('⬇ ', '')),
              ),
            if (_yeni && (_hata || _ilerleme != null))
              OutlinedButton.icon(
                onPressed: () => launchUrl(Uri.parse('${s!['dosya'] ?? s!['sayfa']}'), mode: LaunchMode.externalApplication),
                icon: const Icon(Icons.open_in_browser, color: altin),
                label: Text(t('Tarayıcıyla indir')),
              ),
            if (_yeni)
              TextButton(
                onPressed: () {
                  durum.ayar['atlanan_surum'] = s!['surum'];
                  durum.kaydet(bildir: false);
                  Navigator.pop(context);
                },
                child: Text(t('Bu sürümü atla')),
              ),
            TextButton(
              onPressed: () => launchUrl(Uri.parse('https://github.com/$githubRepo/releases'), mode: LaunchMode.externalApplication),
              child: const Text('GitHub'),
            ),
          ]),
        ]),
      ),
    );
  }

  String _markdownSade(String md) => md
      .replaceAll(RegExp(r'^#+\s*', multiLine: true), '')
      .replaceAll(RegExp(r'^\s*[-*]\s+', multiLine: true), '•  ')
      .replaceAll('**', '')
      .replaceAll(RegExp(r'^>\s*', multiLine: true), '')
      .replaceAll(RegExp(r'^---+$', multiLine: true), '')
      .trim();
}
