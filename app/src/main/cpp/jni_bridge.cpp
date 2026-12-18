#include "lua/LuaStateController.h"
#include "renderer/GlRenderer.h"

#include <android/asset_manager.h>
#include <android/asset_manager_jni.h>
#include <jni.h>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

namespace {

std::mutex gMutex;
std::unique_ptr<zelo::LuaStateController> gLua;
std::unique_ptr<zelo::GlRenderer> gRenderer;

bool readAssetBytes(AAssetManager* mgr, const char* path, std::vector<uint8_t>& out) {
    if (!mgr) return false;
    AAsset* asset = AAssetManager_open(mgr, path, AASSET_MODE_BUFFER);
    if (!asset) return false;
    const off_t len = AAsset_getLength(asset);
    out.resize(static_cast<size_t>(len));
    const int readBytes = AAsset_read(asset, out.data(), static_cast<size_t>(len));
    AAsset_close(asset);
    return readBytes == len;
}

} // namespace

extern "C" {

JNIEXPORT jboolean JNICALL
Java_com_zelo_app_render_ZeloNativeBridge_nativeInit(
    JNIEnv* env,
    jobject /*thiz*/,
    jobject assetManager,
    jint hour,
    jint minute
) {
    std::lock_guard<std::mutex> lock(gMutex);
    AAssetManager* mgr = AAssetManager_fromJava(env, assetManager);

    std::vector<uint8_t> luaBytes;
    std::vector<uint8_t> glbBytes;
    if (!readAssetBytes(mgr, "scripts/zelo_fsm.lua", luaBytes)) return JNI_FALSE;
    if (!readAssetBytes(mgr, "models/airi_study_room_mobile.glb", glbBytes)) return JNI_FALSE;

    gLua = std::make_unique<zelo::LuaStateController>();
    std::string script(reinterpret_cast<const char*>(luaBytes.data()), luaBytes.size());
    if (!gLua->loadScriptFromMemory(script)) return JNI_FALSE;

    gLua->setTime(static_cast<int>(hour), static_cast<int>(minute));
    gLua->setState("IDLE");
    gLua->update(0.016f);

    gRenderer = std::make_unique<zelo::GlRenderer>();
    if (!gRenderer->init(glbBytes)) return JNI_FALSE;

    return JNI_TRUE;
}

JNIEXPORT void JNICALL
Java_com_zelo_app_render_ZeloNativeBridge_nativeResize(
    JNIEnv* /*env*/,
    jobject /*thiz*/,
    jint width,
    jint height
) {
    std::lock_guard<std::mutex> lock(gMutex);
    if (gRenderer) {
        gRenderer->resize(static_cast<int>(width), static_cast<int>(height));
    }
}

JNIEXPORT jint JNICALL
Java_com_zelo_app_render_ZeloNativeBridge_nativeRenderFrame(
    JNIEnv* /*env*/,
    jobject /*thiz*/,
    jfloat dtSeconds
) {
    std::lock_guard<std::mutex> lock(gMutex);
    if (!gLua || !gRenderer) return 30;
    gLua->update(static_cast<float>(dtSeconds));
    gRenderer->render(*gLua, static_cast<float>(dtSeconds));
    return static_cast<jint>(gLua->getTargetFps());
}

JNIEXPORT void JNICALL
Java_com_zelo_app_render_ZeloNativeBridge_nativeSetState(
    JNIEnv* env,
    jobject /*thiz*/,
    jstring stateName
) {
    const char* str = env->GetStringUTFChars(stateName, nullptr);
    if (!str) return;
    std::string state(str);
    env->ReleaseStringUTFChars(stateName, str);

    std::lock_guard<std::mutex> lock(gMutex);
    if (gLua) {
        gLua->setState(state);
    }
}

JNIEXPORT void JNICALL
Java_com_zelo_app_render_ZeloNativeBridge_nativeSetTime(
    JNIEnv* /*env*/,
    jobject /*thiz*/,
    jint hour,
    jint minute
) {
    std::lock_guard<std::mutex> lock(gMutex);
    if (gLua) {
        gLua->setTime(static_cast<int>(hour), static_cast<int>(minute));
    }
}

JNIEXPORT void JNICALL
Java_com_zelo_app_render_ZeloNativeBridge_nativeSetSpeechEnergy(
    JNIEnv* /*env*/,
    jobject /*thiz*/,
    jfloat energy
) {
    std::lock_guard<std::mutex> lock(gMutex);
    if (gLua) {
        gLua->setSpeechEnergy(static_cast<float>(energy));
    }
}

JNIEXPORT void JNICALL
Java_com_zelo_app_render_ZeloNativeBridge_nativeRelease(
    JNIEnv* /*env*/,
    jobject /*thiz*/
) {
    std::lock_guard<std::mutex> lock(gMutex);
    gRenderer.reset();
    gLua.reset();
}

} // extern "C"
