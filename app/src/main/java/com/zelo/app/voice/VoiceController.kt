package com.zelo.app.voice

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.util.Log
import java.util.Locale
import java.util.UUID

/**
 * Controlador de voz 100% nativo de Android (SpeechRecognizer + TextToSpeech)
 * con fallback automatico si falta el paquete offline de espanol.
 */
class VoiceController(
    private val context: Context,
    private val onSpeechResult: (String) -> Unit,
    private val onSpeechError: (String) -> Unit,
    private val onTtsStateChanged: (isSpeaking: Boolean) -> Unit
) : TextToSpeech.OnInitListener {

    companion object {
        private const val TAG = "ZeloVoice"
    }

    private var speechRecognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsReady = false
    private var activeUtterances = 0

    private var isListening = false
    private var isReadyForSpeech = false
    private var triedOnlineFallback = false
    private var listenStartMs = 0L

    init {
        tts = TextToSpeech(context.applicationContext, this)
        initRecognizer()
    }

    private fun initRecognizer() {
        if (!SpeechRecognizer.isRecognitionAvailable(context)) return
        speechRecognizer?.destroy()
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(context.applicationContext).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {
                    isReadyForSpeech = true
                }

                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {
                    isListening = false
                }

                override fun onError(error: Int) {
                    isListening = false
                    isReadyForSpeech = false
                    // Error 12/13 = idioma offline no descargado; reintentar en modo estandar
                    if ((error == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED ||
                            error == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE) && !triedOnlineFallback
                    ) {
                        triedOnlineFallback = true
                        Log.w(TAG, "Idioma offline no disponible ($error), reintentando en modo estandar")
                        startListeningInternal(preferOffline = false, languageTag = Locale.getDefault().toLanguageTag())
                        return
                    }
                    // Error 5 (CLIENT) / 7 (NO_MATCH) / 6 (SPEECH_TIMEOUT) por toque muy corto
                    val heldMs = System.currentTimeMillis() - listenStartMs
                    val msg = when (error) {
                        SpeechRecognizer.ERROR_CLIENT -> if (heldMs < 350L) {
                            "Manten presionado un segundo mientras hablas"
                        } else {
                            "Voz cancelada, intenta de nuevo"
                        }
                        SpeechRecognizer.ERROR_NO_MATCH,
                        SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> "No te escuche claro, manten presionado y habla"
                        SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "Falta permiso de microfono"
                        SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED,
                        SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE -> "Idioma de voz no disponible en el dispositivo"
                        else -> "Error STT ($error)"
                    }
                    onSpeechError(msg)
                }

                override fun onResults(results: Bundle?) {
                    isListening = false
                    isReadyForSpeech = false
                    val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    val text = matches?.firstOrNull()?.trim().orEmpty()
                    if (text.isNotEmpty()) {
                        onSpeechResult(text)
                    } else {
                        onSpeechError("No se detecto voz clara")
                    }
                }

                override fun onPartialResults(partialResults: Bundle?) {}
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
        }
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) {
            val esMx = Locale("es", "MX")
            val res = tts?.setLanguage(esMx)
            if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
                tts?.setLanguage(Locale("es", "ES"))
            }
            tts?.setSpeechRate(1.03f)
            tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(utteranceId: String?) {
                    activeUtterances++
                    onTtsStateChanged(true)
                }

                override fun onDone(utteranceId: String?) {
                    activeUtterances = (activeUtterances - 1).coerceAtLeast(0)
                    if (activeUtterances == 0) {
                        onTtsStateChanged(false)
                    }
                }

                @Deprecated("Deprecated in Java")
                override fun onError(utteranceId: String?) {
                    activeUtterances = (activeUtterances - 1).coerceAtLeast(0)
                    if (activeUtterances == 0) {
                        onTtsStateChanged(false)
                    }
                }
            })
            ttsReady = true
        } else {
            Log.e(TAG, "No se pudo inicializar Android TTS: $status")
        }
    }

    fun startListening(preferOffline: Boolean = false) {
        triedOnlineFallback = !preferOffline
        listenStartMs = System.currentTimeMillis()
        stopSpeaking()
        startListeningInternal(preferOffline = preferOffline, languageTag = "es-MX")
    }

    private fun startListeningInternal(preferOffline: Boolean, languageTag: String) {
        val sr = speechRecognizer ?: run {
            onSpeechError("Reconocimiento de voz no disponible")
            return
        }
        if (isListening) {
            sr.cancel()
        }
        isListening = true
        isReadyForSpeech = false
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, languageTag)
            putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            if (preferOffline) {
                putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
            }
        }
        sr.startListening(intent)
    }

    fun stopListening() {
        if (!isListening) return
        if (!isReadyForSpeech) {
            // Evita ERROR_CLIENT (5) si se suelta antes de que abra el microfono
            speechRecognizer?.cancel()
            isListening = false
            onSpeechError("Manten presionado mientras hablas")
            return
        }
        speechRecognizer?.stopListening()
    }

    fun speakSentence(sentence: String) {
        if (!ttsReady || sentence.isBlank()) return
        val id = UUID.randomUUID().toString()
        tts?.speak(sentence, TextToSpeech.QUEUE_ADD, null, id)
    }

    fun stopSpeaking() {
        activeUtterances = 0
        tts?.stop()
        onTtsStateChanged(false)
    }

    fun release() {
        speechRecognizer?.destroy()
        speechRecognizer = null
        tts?.stop()
        tts?.shutdown()
        tts = null
    }
}
