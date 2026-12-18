package com.zelo.app.ai

import android.content.Context
import android.util.Log
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL

/**
 * Descarga automaticamente el modelo LFM2.5-1.2B-Instruct_int4_gpu.litertlm
 * al iniciar la app si no existe localmente en el telefono.
 */
object ModelDownloader {

    private const val TAG = "ZeloDownloader"
    private const val DEFAULT_MODEL_NAME = "LFM2.5-1.2B-Instruct-int4.litertlm"
    private const val DEFAULT_MODEL_URL =
        "https://huggingface.co/litert-community/LFM2.5-1.2B-Instruct/resolve/main/LFM2.5-1.2B-Instruct_int4_gpu.litertlm"

    suspend fun ensureModelDownloaded(
        context: Context,
        onProgress: (percent: Int, downloadedMb: Int, totalMb: Int) -> Unit
    ): File? = withContext(Dispatchers.IO) {
        LiteRTLMManager.findModelFile(context)?.let { return@withContext it }

        val modelsDir = File(context.filesDir, "models").apply { mkdirs() }
        val targetFile = File(modelsDir, DEFAULT_MODEL_NAME)
        val tmpFile = File(modelsDir, "$DEFAULT_MODEL_NAME.tmp")

        var conn: HttpURLConnection? = null
        try {
            var currentUrl = DEFAULT_MODEL_URL
            // Seguir redirecciones manualmente por compatibilidad con CDN de HuggingFace
            for (hop in 0 until 5) {
                conn = (URL(currentUrl).openConnection() as HttpURLConnection).apply {
                    instanceFollowRedirects = false
                    connectTimeout = 15_000
                    readTimeout = 30_000
                    setRequestProperty("User-Agent", "ProyectoZelo/0.1")
                }
                val code = conn.responseCode
                if (code in 300..399) {
                    val loc = conn.getHeaderField("Location") ?: break
                    conn.disconnect()
                    currentUrl = loc
                } else {
                    break
                }
            }

            val activeConn = conn ?: return@withContext null
            if (activeConn.responseCode !in 200..299) {
                Log.e(TAG, "Error HTTP descargando modelo: ${activeConn.responseCode}")
                return@withContext null
            }

            val totalBytes = activeConn.contentLengthLong.coerceAtLeast(1L)
            val totalMb = (totalBytes / (1024L * 1024L)).toInt()
            var downloaded = 0L
            var lastReportedPct = -1

            activeConn.inputStream.use { input ->
                FileOutputStream(tmpFile).use { output ->
                    val buf = ByteArray(64 * 1024)
                    while (true) {
                        val read = input.read(buf)
                        if (read <= 0) break
                        output.write(buf, 0, read)
                        downloaded += read
                        val pct = ((downloaded * 100L) / totalBytes).toInt().coerceIn(0, 100)
                        if (pct != lastReportedPct) {
                            lastReportedPct = pct
                            val dlMb = (downloaded / (1024L * 1024L)).toInt()
                            onProgress(pct, dlMb, totalMb)
                        }
                    }
                }
            }

            if (tmpFile.exists() && tmpFile.length() > 1024L * 1024L) {
                if (targetFile.exists()) targetFile.delete()
                if (tmpFile.renameTo(targetFile)) {
                    Log.i(TAG, "Modelo descargado exitosamente: ${targetFile.absolutePath}")
                    return@withContext targetFile
                }
            }
            null
        } catch (t: Throwable) {
            Log.e(TAG, "Fallo descarga automatica del modelo", t)
            tmpFile.delete()
            null
        } finally {
            conn?.disconnect()
        }
    }
}
