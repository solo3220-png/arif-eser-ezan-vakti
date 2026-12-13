package com.arifeser.ezan_vakti

import android.app.AlarmManager
import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.os.Build
import android.os.SystemClock
import android.widget.RemoteViews
import org.json.JSONArray
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Ana ekran widget'ı: konum, hicri tarih, sıradaki vakit ve geri sayım, günün 6 vakti.
 * Veriyi Flutter tarafı (home_widget) "HomeWidgetPreferences" içine yazar.
 * Sıradaki vakit girince kendini yeniden çizmek için alarm kurar.
 */
class VakitWidget : AppWidgetProvider() {

    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) {
        guncelle(context, manager, ids)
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
            val bugun = try {
                JSONArray(prefs.getString("bugun", "[]") ?: "[]")
            } catch (e: Exception) {
                JSONArray()
            }
            val anahtarlar = arrayOf("Imsak", "Gunes", "Ogle", "Ikindi", "Aksam", "Yatsi")
            val saatBicimi = SimpleDateFormat("HH:mm", Locale.getDefault())

            for (id in ids) {
                val v = RemoteViews(context.packageName, R.layout.vakit_widget)
                v.setTextViewText(R.id.konum, prefs.getString("konum", "") ?: "")
                v.setTextViewText(R.id.hicri, prefs.getString("hicri", "") ?: "")
                if (sonrakiZaman > 0) {
                    v.setTextViewText(R.id.sonraki, sonrakiAd + "  " + saatBicimi.format(Date(sonrakiZaman)))
                    val taban = SystemClock.elapsedRealtime() + (sonrakiZaman - simdi)
                    v.setChronometer(R.id.sayac, taban, null, true)
                    if (Build.VERSION.SDK_INT >= 24) v.setChronometerCountDown(R.id.sayac, true)
                } else {
                    v.setTextViewText(R.id.sonraki, "—")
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
                val ac = context.packageManager.getLaunchIntentForPackage(context.packageName)
                if (ac != null) {
                    v.setOnClickPendingIntent(R.id.kok, PendingIntent.getActivity(context, 0, ac,
                        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT))
                }
                manager.updateAppWidget(id, v)
            }
            if (sonrakiZaman > 0) planla(context, sonrakiZaman + 1500)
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
