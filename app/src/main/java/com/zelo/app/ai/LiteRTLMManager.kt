package com.zelo.app.ai

import android.content.Context
import android.util.Log
import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Conversation
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig
import com.google.ai.edge.litertlm.LogSeverity
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

/**
 * Orquestador Singleton de LiteRT-LM para ejecutar LFM2.5-1.2B-Instruct
 * reutilizando el KV-cache de Conversation entre turnos.
 */
object LiteRTLMManager {

    private const val TAG = "ZeloLiteRTLM"

    private val CANDIDATE_MODELS = listOf(
        "LFM2.5-1.2B-Instruct-int4.litertlm",
        "LFM2-1.2B-Instruct-int4.litertlm",
        "gemma-3-1b-it-int4.litertlm"
    )

    enum class ActiveBackend(val label: String) {
        NPU("Hexagon NPU"),
        GPU("Adreno GPU"),
        CPU("CPU XNNPACK"),
        NONE("Sin modelo")
    }

    private var engine: Engine? = null
    private var conversation: Conversation? = null
    private var activeBackend: ActiveBackend = ActiveBackend.NONE
    private var loadedModelPath: String? = null
    private var loadedCacheDir: String? = null
    private var isFirstTurn: Boolean = true
    private val memory = ConversationMemory(maxTurns = 5, maxTotalChars = 1800)
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var generationJob: Job? = null

    fun currentBackend(): ActiveBackend = activeBackend

    fun findModelFile(context: Context): File? {
        val appModelsDir = File(context.filesDir, "models")
        val tmpDir = File("/data/local/tmp/zelo")
        for (dir in listOf(appModelsDir, tmpDir)) {
            if (!dir.exists()) continue
            for (name in CANDIDATE_MODELS) {
                val f = File(dir, name)
                if (f.exists() && f.isFile && f.length() > 1024L * 1024L) {
                    return f
                }
            }
            dir.listFiles()?.firstOrNull { it.extension == "litertlm" && it.length() > 1024L * 1024L }
                ?.let { return it }
        }
        return null
    }

    suspend fun initialize(context: Context): ActiveBackend = withContext(Dispatchers.IO) {
        if (engine != null) return@withContext activeBackend

        val modelFile = findModelFile(context)
        if (modelFile == null) {
            Log.w(TAG, "No se encontro archivo .litertlm en filesDir/models ni /data/local/tmp/zelo")
            activeBackend = ActiveBackend.NONE
            return@withContext activeBackend
        }

        Engine.setNativeMinLogSeverity(LogSeverity.ERROR)
        val nativeLibDir = context.applicationInfo.nativeLibraryDir
        val hasQnnDispatch = File(nativeLibDir, "libLiteRtDispatch_Qualcomm.so").exists()
        val cacheDir = File(context.cacheDir, "litertlm_cache").apply { mkdirs() }.absolutePath

        val backendsToTry = buildList<Pair<ActiveBackend, Backend>> {
            if (hasQnnDispatch) add(ActiveBackend.NPU to Backend.NPU(nativeLibDir))
            add(ActiveBackend.GPU to Backend.GPU())
            add(ActiveBackend.CPU to Backend.CPU())
        }

        for ((label, backend) in backendsToTry) {
            try {
                val config = EngineConfig(
                    modelPath = modelFile.absolutePath,
                    backend = backend,
                    cacheDir = cacheDir
                )
                val newEngine = Engine(config)
                newEngine.initialize()
                engine = newEngine
                conversation = newEngine.createConversation(ConversationConfig())
                isFirstTurn = true
                loadedModelPath = modelFile.absolutePath
                loadedCacheDir = cacheDir
                activeBackend = label
                Log.i(TAG, "LiteRT-LM inicializado (${modelFile.name}) en ${label.label}")
                return@withContext activeBackend
            } catch (t: Throwable) {
                Log.w(TAG, "Fallo backend ${label.label}, probando siguiente: ${t.message}")
            }
        }

        activeBackend = ActiveBackend.NONE
        activeBackend
    }

    fun generateReply(
        userText: String,
        isNight: Boolean,
        onToken: (String) -> Unit,
        onSentenceReady: (String) -> Unit,
        onComplete: (fullReply: String, decodeTokPerSec: Float) -> Unit,
        onError: (String) -> Unit
    ) {
        val currentConv = conversation
        if (currentConv == null) {
            onError("Modelo .litertlm no cargado.")
            return
        }

        generationJob?.cancel()
        generationJob = scope.launch {
            // Reutiliza KV-cache: solo envia el system prompt en el primer turno
            val turnPrompt = if (isFirstTurn) {
                isFirstTurn = false
                memory.buildFirstTurnPrompt(userText, isNight)
            } else {
                userText.trim()
            }

            try {
                val (reply, tokPerSec) = streamFromConversation(
                    currentConv, turnPrompt, onToken, onSentenceReady
                )
                onComplete(reply, tokPerSec)
            } catch (t: Throwable) {
                Log.e(TAG, "Error en inferencia LiteRT-LM (${activeBackend.label})", t)
                val path = loadedModelPath
                if (activeBackend == ActiveBackend.GPU && path != null) {
                    try {
                        Log.w(TAG, "Reintentando en CPU XNNPACK tras fallo GPU/OpenCL...")
                        conversation?.close()
                        engine?.close()
                        val cpuEngine = Engine(
                            EngineConfig(modelPath = path, backend = Backend.CPU(), cacheDir = loadedCacheDir)
                        )
                        cpuEngine.initialize()
                        engine = cpuEngine
                        val cpuConv = cpuEngine.createConversation(ConversationConfig())
                        conversation = cpuConv
                        activeBackend = ActiveBackend.CPU

                        val fullPrompt = memory.buildFirstTurnPrompt(userText, isNight)
                        isFirstTurn = false
                        val (reply, tokPerSec) = streamFromConversation(
                            cpuConv, fullPrompt, onToken, onSentenceReady
                        )
                        onComplete(reply, tokPerSec)
                        return@launch
                    } catch (cpuErr: Throwable) {
                        Log.e(TAG, "Fallo tambien fallback CPU", cpuErr)
                    }
                }
                onError(t.message ?: "Error desconocido de inferencia")
            }
        }
    }

    private suspend fun streamFromConversation(
        conv: Conversation,
        prompt: String,
        onToken: (String) -> Unit,
        onSentenceReady: (String) -> Unit
    ): Pair<String, Float> {
        val chunker = SentenceChunker()
        val fullResponse = StringBuilder()
        var firstTokenNs = 0L

        conv.sendMessageAsync(prompt).collect { message ->
            val chunk = message.toString()
            if (chunk.isNotEmpty()) {
                if (firstTokenNs == 0L) {
                    firstTokenNs = System.nanoTime()
                }
                fullResponse.append(chunk)
                onToken(chunk)
                chunker.append(chunk).forEach(onSentenceReady)
            }
        }
        chunker.flush()?.let(onSentenceReady)

        val finalReply = fullResponse.toString().trim()
        val endNs = System.nanoTime()
        val decodeSec = if (firstTokenNs > 0L) {
            ((endNs - firstTokenNs) / 1_000_000_000.0f).coerceAtLeast(0.05f)
        } else {
            0.05f
        }
        // Estimacion realista de tokens BPE en espanol (~3.6 chars/token)
        val estimatedTokens = (finalReply.length / 3.6f).coerceAtLeast(1.0f)
        return finalReply to (estimatedTokens / decodeSec)
    }

    fun clearHistory() {
        memory.clear()
        isFirstTurn = true
        conversation?.close()
        conversation = engine?.createConversation(ConversationConfig())
    }

    fun release() {
        generationJob?.cancel()
        conversation?.close()
        conversation = null
        engine?.close()
        engine = null
        isFirstTurn = true
        activeBackend = ActiveBackend.NONE
    }
}
