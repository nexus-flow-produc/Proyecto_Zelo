package com.zelo.app.render

import android.content.Context
import android.opengl.GLSurfaceView
import android.util.AttributeSet
import java.util.Calendar
import javax.microedition.khronos.egl.EGLConfig
import javax.microedition.khronos.opengles.GL10

class ZeloSurfaceView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null
) : GLSurfaceView(context, attrs) {

    private val renderer = ZeloGlRenderer(context.applicationContext)

    init {
        setEGLContextClientVersion(3)
        setRenderer(renderer)
        renderMode = RENDERMODE_CONTINUOUSLY
    }

    fun setCharacterState(state: String) {
        queueEvent { ZeloNativeBridge.nativeSetState(state) }
    }

    fun updateLocalTime(hour: Int, minute: Int) {
        queueEvent { ZeloNativeBridge.nativeSetTime(hour, minute) }
    }

    fun setSpeechEnergy(energy: Float) {
        queueEvent { ZeloNativeBridge.nativeSetSpeechEnergy(energy) }
    }

    fun releaseNative() {
        queueEvent { ZeloNativeBridge.nativeRelease() }
    }

    private class ZeloGlRenderer(private val appContext: Context) : Renderer {
        private var lastFrameNs = System.nanoTime()

        override fun onSurfaceCreated(gl: GL10?, config: EGLConfig?) {
            val cal = Calendar.getInstance()
            val hour = cal.get(Calendar.HOUR_OF_DAY)
            val minute = cal.get(Calendar.MINUTE)
            ZeloNativeBridge.nativeInit(appContext.assets, hour, minute)
            lastFrameNs = System.nanoTime()
        }

        override fun onSurfaceChanged(gl: GL10?, width: Int, height: Int) {
            ZeloNativeBridge.nativeResize(width, height)
        }

        override fun onDrawFrame(gl: GL10?) {
            val now = System.nanoTime()
            val dt = ((now - lastFrameNs) / 1_000_000_000.0f).coerceIn(0.001f, 0.1f)
            lastFrameNs = now

            val targetFps = ZeloNativeBridge.nativeRenderFrame(dt)
            val frameBudgetMs = if (targetFps <= 30) 33L else 16L
            val elapsedMs = (System.nanoTime() - now) / 1_000_000L
            val sleepMs = frameBudgetMs - elapsedMs
            if (sleepMs > 1L) {
                try {
                    Thread.sleep(sleepMs)
                } catch (_: InterruptedException) {
                    Thread.currentThread().interrupt()
                }
            }
        }
    }
}
