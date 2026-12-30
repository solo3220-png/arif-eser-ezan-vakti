package com.arifeser.ezan_vakti

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.widget.RemoteViews

/**
 * Zikirmatik widget'ı: karta dokununca sayar, "↺" ile sıfırlanır.
 * Sayı kendi SharedPreferences dosyasında tutulur.
 */
class ZikirWidget : AppWidgetProvider() {

    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) {
        guncelle(context, manager, ids)
    }

    override fun onReceive(context: Context, intent: Intent) {
        super.onReceive(context, intent)
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        when (intent.action) {
            SAY -> prefs.edit().putInt(KEY, prefs.getInt(KEY, 0) + 1).apply()
            RESET -> prefs.edit().putInt(KEY, 0).apply()
            else -> return
        }
        val m = AppWidgetManager.getInstance(context)
        guncelle(context, m, m.getAppWidgetIds(ComponentName(context, ZikirWidget::class.java)))
    }

    companion object {
        const val SAY = "com.arifeser.ezan_vakti.ZIKIR_SAY"
        const val RESET = "com.arifeser.ezan_vakti.ZIKIR_SIFIR"
        const val PREFS = "zikir_widget"
        const val KEY = "sayi"

        fun guncelle(context: Context, manager: AppWidgetManager, ids: IntArray) {
            val n = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getInt(KEY, 0)
            for (id in ids) {
                val v = RemoteViews(context.packageName, R.layout.zikir_widget)
                v.setTextViewText(R.id.zSayi, n.toString())
                v.setOnClickPendingIntent(R.id.zKok, yayin(context, SAY, 1))
                v.setOnClickPendingIntent(R.id.zSifir, yayin(context, RESET, 2))
                manager.updateAppWidget(id, v)
            }
        }

        private fun yayin(context: Context, eylem: String, kod: Int): PendingIntent =
            PendingIntent.getBroadcast(context, kod,
                Intent(context, ZikirWidget::class.java).setAction(eylem),
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
    }
}
