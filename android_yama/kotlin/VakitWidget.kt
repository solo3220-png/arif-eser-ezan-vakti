package com.arifeser.ezan_vakti

import android.app.AlarmManager
import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.SystemClock
import android.provider.AlarmClock
import android.view.View
import android.widget.RemoteViews
import org.json.JSONArray
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Ana ekran widget'ı (düzen: sol saat kutusu, orta geri sayım, üstte konum, altta hava).
 *  - Saat kutusuna dokunmak cihazın alarm ekranını açar.
 *  - Sol üstteki ⚙ butonu doğrudan uygulamanın ayarlarını açar (ezanvakti://ayarlar).
 *  - Widget'ın geri kalanına dokunmak uygulamayı açar.
 * Boyut küçükse hava ve vakit satırları gizlenir.
 * Veriyi Flutter tarafı (home_widget) "HomeWidgetPreferences" içine yazar.
 */
class VakitWidget : AppWidgetProvider() {

    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) {
        guncelle(context, manager, ids)
    }

    override fun onAppWidgetOptionsChanged(context: Context, manager: AppWidgetManager, id: Int, opts: android.os.Bundle) {
        guncelle(context, manager, intArrayOf(id))
    }

    override fun onReceive(context: Context, intent: Intent) {
        super.onReceive(context, intent)
        if (intent.action == YENILE) {
            val m = AppWidgetManager.getInstance(context)
            guncelle(context, m, m.getAppWidgetIds(ComponentName(context, VakitWidget::class.java)))
        }
    }

    companion object {
        const val YENILE = "com.arifeser.ezan_vakti.WIDGET_YENILE"
        private val vakitIdleri = intArrayOf(R.id.v0, R.id.v1, R.id.v2, R.id.v3, R.id.v4, R.id.v5)
        private val tahminIdleri = intArrayOf(R.id.tahmin0, R.id.tahmin1, R.id.tahmin2, R.id.tahmin3, R.id.tahmin4)

        fun guncelle(context: Context, manager: AppWidgetManager, ids: IntArray) {
            val prefs = context.getSharedPreferences("HomeWidgetPreferences", Context.MODE_PRIVATE)
            val simdi = System.currentTimeMillis()
            var sonrakiAd = ""
            var sonrakiAnahtar = ""
            var sonrakiZaman = 0L
            var oncekiAnahtar = ""
            try {
                val olaylar = JSONArray(prefs.getString("olaylar", "[]") ?: "[]")
                for (i in 0 until olaylar.length()) {
                    val o = olaylar.getJSONObject(i)
                    val z = o.getLong("t")
                    if (z > simdi) {
                        sonrakiAd = o.getString("a")
                        sonrakiAnahtar = o.getString("k")
                        sonrakiZaman = z
                        break
                    }
                    oncekiAnahtar = o.getString("k")
                }
            } catch (e: Exception) {
            }
            val bugun = jsonDizi(prefs.getString("bugun", "[]"))
            val tahmin = jsonDizi(prefs.getString("hava_tahmin", "[]"))
            val anahtarlar = arrayOf("Imsak", "Gunes", "Ogle", "Ikindi", "Aksam", "Yatsi")
            val saatBicimi = SimpleDateFormat("HH:mm", Locale.getDefault())

            for (id in ids) {
                val v = RemoteViews(context.packageName, R.layout.vakit_widget)

                v.setTextViewText(R.id.konum, prefs.getString("konum", "") ?: "")
                v.setTextViewText(R.id.tarih, prefs.getString("tarih", "") ?: "")
                v.setTextViewText(R.id.havaAnlik, prefs.getString("hava_anlik", "") ?: "")
                v.setTextViewText(R.id.havaOzet, prefs.getString("hava_ozet", "") ?: "")
                v.setTextViewText(R.id.hicri, prefs.getString("hicri", "") ?: "")

                // Boyuta göre içerik: küçükte hava ve vakitler gizlenir, en büyükte her şey görünür.
                val opts = manager.getAppWidgetOptions(id)
                val yukseklik = opts.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, 0)
                val havaGoster = yukseklik == 0 || yukseklik >= 150
                val tamGoster = yukseklik == 0 || yukseklik >= 230
                v.setViewVisibility(R.id.havaAlan, if (havaGoster) View.VISIBLE else View.GONE)
                v.setViewVisibility(R.id.vakitSatir, if (tamGoster) View.VISIBLE else View.GONE)
                v.setViewVisibility(R.id.hicri, if (tamGoster) View.VISIBLE else View.GONE)
                v.setViewVisibility(R.id.imza, if (tamGoster) View.VISIBLE else View.GONE)

                if (sonrakiZaman > 0) {
                    v.setTextViewText(R.id.sonraki, sonrakiAd + "  " + saatBicimi.format(Date(sonrakiZaman)))
                    val taban = SystemClock.elapsedRealtime() + (sonrakiZaman - simdi)
                    v.setChronometer(R.id.sayac, taban, null, true)
                    if (Build.VERSION.SDK_INT >= 24) v.setChronometerCountDown(R.id.sayac, true)
                } else {
                    v.setTextViewText(R.id.sonraki, "—")
                }

                // Saatlik ya da günlük tahmin (Flutter tarafı hangisinin seçili olduğunu hazırlar)
                for (k in 0 until 5) {
                    val metin = if (k < tahmin.length()) {
                        val a = tahmin.getJSONArray(k)
                        a.getString(0) + "\n" + a.getString(1) + "\n" + a.getString(2)
                    } else ""
                    v.setTextViewText(tahminIdleri[k], metin)
                }

                for (k in 0 until 6) {
                    val metin = if (k < bugun.length()) {
                        val a = bugun.getJSONArray(k)
                        a.getString(0) + "\n" + a.getString(1)
                    } else ""
                    v.setTextViewText(vakitIdleri[k], metin)
                    val simdiki = anahtarlar[k] == oncekiAnahtar
                    val sirada = anahtarlar[k] == sonrakiAnahtar
                    v.setTextColor(vakitIdleri[k], Color.parseColor(if (simdiki) "#06281E" else if (sirada) "#2BB3A3" else "#F5EFD9"))
                    v.setInt(vakitIdleri[k], "setBackgroundResource", if (simdiki) R.drawable.widget_simdiki else 0)
                }

                // Tıklamalar: saat kutusu → alarmlar, ⚙ → ayarlar, geri kalan → uygulama
                v.setOnClickPendingIntent(R.id.saatKutu, alarmNiyeti(context))
                v.setOnClickPendingIntent(R.id.ayar, ayarNiyeti(context))
                val ac = context.packageManager.getLaunchIntentForPackage(context.packageName)
                if (ac != null) {
                    v.setOnClickPendingIntent(R.id.kok, PendingIntent.getActivity(context, 0, ac,
                        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT))
                }
                manager.updateAppWidget(id, v)
            }
            if (sonrakiZaman > 0) planla(context, sonrakiZaman + 1500)
        }

        private fun jsonDizi(metin: String?): JSONArray {
            return try {
                JSONArray(metin ?: "[]")
            } catch (e: Exception) {
                JSONArray()
            }
        }

        /** Saat kutusuna dokunulunca cihazın alarm ekranı açılır; bulunamazsa uygulama açılır. */
        private fun alarmNiyeti(context: Context): PendingIntent {
            val pm = context.packageManager
            var niyet = Intent(AlarmClock.ACTION_SHOW_ALARMS)
            if (niyet.resolveActivity(pm) == null) {
                niyet = pm.getLaunchIntentForPackage(context.packageName) ?: Intent()
            }
            niyet.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            return PendingIntent.getActivity(context, 1, niyet,
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        }

        /** ⚙ butonu: uygulamayı ayarlar sayfasıyla açar (Flutter, ezanvakti://ayarlar linkini okur). */
        private fun ayarNiyeti(context: Context): PendingIntent {
            val niyet = context.packageManager.getLaunchIntentForPackage(context.packageName) ?: Intent()
            niyet.action = Intent.ACTION_VIEW
            niyet.data = Uri.parse("ezanvakti://ayarlar")
            niyet.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            return PendingIntent.getActivity(context, 2, niyet,
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        }

        private fun planla(context: Context, zaman: Long) {
            val am = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
            val niyet = Intent(context, VakitWidget::class.java).setAction(YENILE)
            val pi = PendingIntent.getBroadcast(context, 7, niyet,
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
            try {
                if (Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms()) {
                    am.setAndAllowWhileIdle(AlarmManager.RTC, zaman, pi)
                } else if (Build.VERSION.SDK_INT >= 23) {
                    am.setExactAndAllowWhileIdle(AlarmManager.RTC, zaman, pi)
                } else {
                    am.setExact(AlarmManager.RTC, zaman, pi)
                }
            } catch (e: Exception) {
                am.set(AlarmManager.RTC, zaman, pi)
            }
        }
    }
}
