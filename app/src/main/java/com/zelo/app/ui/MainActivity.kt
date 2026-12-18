package com.zelo.app.ui

import android.Manifest
import android.annotation.SuppressLint
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Bundle
import android.view.HapticFeedbackConstants
import android.view.MotionEvent
import android.view.inputmethod.EditorInfo
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.zelo.app.R
import com.zelo.app.ai.LiteRTLMManager
import com.zelo.app.ai.ModelDownloader
import com.zelo.app.databinding.ActivityMainBinding
import com.zelo.app.voice.VoiceController
import kotlinx.coroutines.launch
import java.util.Calendar

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private lateinit var voiceController: VoiceController
    private var isNightMode = false
    private var activeBackendLabel = "Cargando..."

    private val micPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (!granted) {
            binding.tvUserPrompt.text = "Permiso de microfono requerido para hablar por voz."
        }
    }

    private val timeTickReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            syncDayNightWithClock()
        }
    }

    @SuppressLint("ClickableViewAccessibility")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        voiceController = VoiceController(
            context = this,
            onSpeechResult = { recognizedText ->
                runOnUiThread { handleUserQuery(recognizedText) }
            },
            onSpeechError = { err ->
                runOnUiThread {
                    binding.tvUserPrompt.text = err
                    binding.glSurface.setCharacterState("IDLE")
                }
            },
            onTtsStateChanged = { isSpeaking ->
                runOnUiThread {
                    binding.glSurface.setCharacterState(if (isSpeaking) "SPEAKING" else "IDLE")
                }
            }
        )

        setupPushToTalk()
        setupTextInput()
        syncDayNightWithClock()

        lifecycleScope.launch {
            if (LiteRTLMManager.findModelFile(applicationContext) == null) {
                binding.tvStatusBadge.text = "Descargando modelo IA..."
                val downloaded = ModelDownloader.ensureModelDownloaded(applicationContext) { pct, dlMb, totalMb ->
                    runOnUiThread {
                        val modeLabel = if (isNightMode) "Modo Noche" else "Modo Dia"
                        binding.tvStatusBadge.text = "$modeLabel | Descargando $pct% ($dlMb/$totalMb MB)"
                    }
                }
                if (downloaded == null) {
                    activeBackendLabel = "Sin conexion/modelo"
                    updateStatusBadge(null)
                    return@launch
                }
            }
            val backend = LiteRTLMManager.initialize(applicationContext)
            activeBackendLabel = backend.label
            updateStatusBadge(null)
        }
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun setupPushToTalk() {
        binding.btnPushToTalk.setOnTouchListener { view, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO)
                        != PackageManager.PERMISSION_GRANTED
                    ) {
                        micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                        return@setOnTouchListener true
                    }
                    view.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
                    binding.btnPushToTalk.text = "Escuchando..."
                    binding.glSurface.setCharacterState("LISTENING")
                    voiceController.startListening(preferOffline = false)
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    binding.btnPushToTalk.text = "Mantener para hablar"
                    voiceController.stopListening()
                    binding.glSurface.setCharacterState("THINKING")
                    true
                }
                else -> false
            }
        }
    }

    private fun setupTextInput() {
        binding.btnSend.setOnClickListener { sendTypedMessage() }
        binding.etMessage.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_SEND) {
                sendTypedMessage()
                true
            } else {
                false
            }
        }
    }

    private fun sendTypedMessage() {
        val text = binding.etMessage.text?.toString()?.trim().orEmpty()
        if (text.isEmpty()) return
        binding.etMessage.text?.clear()
        voiceController.stopSpeaking()
        handleUserQuery(text)
    }

    private fun handleUserQuery(query: String) {
        binding.tvUserPrompt.text = "Tu: $query"
        binding.tvAssistantReply.text = ""
        binding.glSurface.setCharacterState("THINKING")

        val streamUi = StringBuilder()
        LiteRTLMManager.generateReply(
            userText = query,
            isNight = isNightMode,
            onToken = { token ->
                streamUi.append(token)
                runOnUiThread {
                    binding.tvAssistantReply.text = streamUi.toString()
                }
            },
            onSentenceReady = { sentence ->
                voiceController.speakSentence(sentence)
            },
            onComplete = { _, tokPerSec ->
                runOnUiThread {
                    updateStatusBadge(tokPerSec)
                }
            },
            onError = { err ->
                runOnUiThread {
                    binding.tvAssistantReply.text = err
                    binding.glSurface.setCharacterState("IDLE")
                }
            }
        )
    }

    private fun syncDayNightWithClock() {
        val cal = Calendar.getInstance()
        val hour = cal.get(Calendar.HOUR_OF_DAY)
        val minute = cal.get(Calendar.MINUTE)
        isNightMode = hour >= 19 || hour < 6

        binding.glSurface.updateLocalTime(hour, minute)
        applyUiDayNightTheme(isNightMode)
        updateStatusBadge(null)
    }

    private fun applyUiDayNightTheme(night: Boolean) {
        if (night) {
            binding.chatContainer.setBackgroundResource(R.drawable.bg_chat_card)
            binding.tvUserPrompt.setTextColor(Color.parseColor("#94A3B8"))
            binding.tvAssistantReply.setTextColor(Color.parseColor("#F8FAFC"))
            binding.etMessage.setBackgroundResource(R.drawable.bg_input_pill)
            binding.etMessage.setTextColor(Color.parseColor("#F8FAFC"))
        } else {
            binding.chatContainer.setBackgroundResource(R.drawable.bg_chat_card_day)
            binding.tvUserPrompt.setTextColor(Color.parseColor("#475569"))
            binding.tvAssistantReply.setTextColor(Color.parseColor("#0F172A"))
            binding.etMessage.setBackgroundResource(R.drawable.bg_input_pill_day)
            binding.etMessage.setTextColor(Color.parseColor("#0F172A"))
        }
    }

    private fun updateStatusBadge(tokPerSec: Float?) {
        val modeLabel = if (isNightMode) "Modo Noche" else "Modo Dia"
        val speedLabel = tokPerSec?.let { String.format(" | %.1f tok/s", it) } ?: ""
        binding.tvStatusBadge.text = "$modeLabel | $activeBackendLabel$speedLabel"
    }

    override fun onResume() {
        super.onResume()
        binding.glSurface.onResume()
        registerReceiver(timeTickReceiver, IntentFilter(Intent.ACTION_TIME_TICK))
        syncDayNightWithClock()
    }

    override fun onPause() {
        super.onPause()
        unregisterReceiver(timeTickReceiver)
        binding.glSurface.onPause()
    }

    override fun onDestroy() {
        super.onDestroy()
        voiceController.release()
        binding.glSurface.releaseNative()
    }
}
