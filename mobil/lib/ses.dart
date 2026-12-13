// Kur'an kıraati (Mişari Raşid el-Afasi) — ayet ayet çalar.
import 'package:just_audio/just_audio.dart';

import 'model.dart';

class Kiraat {
  final AudioPlayer _oynatici = AudioPlayer();
  int? calanNumara;
  List<int> _sira = [];
  int _konum = 0;
  void Function()? durumDegisti;          // ana sayfa için
  void Function(int index)? ayetDegisti;  // sure sayfası için (-1: durdu)

  Kiraat() {
    _oynatici.playerStateStream.listen((d) {
      if (d.processingState == ProcessingState.completed) _sonraki();
    }, onError: (_) => durdur());
  }

  Future<void> ayetCal(int numara) => siraCal([numara], 0);

  Future<void> siraCal(List<int> numaralar, int baslangic) async {
    _sira = numaralar;
    _konum = baslangic;
    await _cal();
  }

  Future<void> _cal() async {
    if (_konum >= _sira.length) {
      await durdur();
      return;
    }
    calanNumara = _sira[_konum];
    durumDegisti?.call();
    ayetDegisti?.call(_konum);
    try {
      await _oynatici.setUrl('$kiraatUrl$calanNumara.mp3');
      _oynatici.play();
    } catch (_) {
      await durdur();
    }
  }

  void _sonraki() {
    if (calanNumara == null) return;
    _konum++;
    _cal();
  }

  Future<void> durdur() async {
    calanNumara = null;
    _sira = [];
    await _oynatici.stop();
    durumDegisti?.call();
    ayetDegisti?.call(-1);
  }
}

final kiraat = Kiraat();
