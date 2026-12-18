package com.zelo.app.render

import android.content.res.AssetManager

object ZeloNativeBridge {
    init {
        System.loadLibrary("zelo_native")
    }

    external fun nativeInit(assetManager: AssetManager, hour: Int, minute: Int): Boolean
    external fun nativeResize(width: Int, height: Int)
    external fun nativeRenderFrame(dtSeconds: Float): Int
    external fun nativeSetState(stateName: String)
    external fun nativeSetTime(hour: Int, minute: Int)
    external fun nativeSetSpeechEnergy(energy: Float)
    external fun nativeRelease()
}
