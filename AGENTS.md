# AGENTS.md — Guía para Agentes en Proyecto Zelo

Este archivo define el contexto técnico, comandos de verificación y restricciones para cualquier agente de IA que trabaje en este repositorio.

## Stack y Arquitectura

- **Android / Kotlin:** `app/src/main/java/com/zelo/app/` (`minSdk 26`, `compileSdk 35`, `arm64-v8a`).
  - `ai/LiteRTLMManager.kt`: Orquestador `LiteRT-LM` (`LFM2.5-1.2B-Instruct-int4.litertlm`) con cascada `Hexagon NPU -> Adreno GPU -> CPU XNNPACK`, reutilización de *KV-cache* en `Conversation` y medición de *decode tok/s*.
  - `ai/ModelDownloader.kt`: Auto-descarga del modelo `.litertlm` al iniciar si no existe en `filesDir/models/`.
  - `voice/VoiceController.kt`: `SpeechRecognizer` (*Push-to-Talk* con fallback automático de idioma) y `TextToSpeech` alimentado por `SentenceChunker.kt`.
  - `ui/MainActivity.kt`: UI adaptativa Día/Noche (`ACTION_TIME_TICK`) y superficie `ZeloSurfaceView`.
- **Núcleo Nativo C++20 / OpenGL ES 3.0 / Lua 5.4:** `app/src/main/cpp/`
  - `renderer/GlRenderer.cpp`: Carga `.glb` (`cgltf.h` + `stb_image.h`), decodifica atlas PNG `1024x1024`, soporta `COLOR_0` y *skinning* (`JOINTS_0`/`WEIGHTS_0`, hasta 32 huesos) y reproduce clips de animación glTF.
  - `lua/LuaStateController.cpp` + `app/src/main/assets/scripts/zelo_fsm.lua`: Máquina de estados (`IDLE`, `LISTENING`, `THINKING`, `SPEAKING`), FPS adaptativo (`30`/`60`) y ciclo Día/Atardecer/Noche.
- **Activos 3D:** `assets_src/`
  - `build_airi_study_room.py` (Blender 4.2+): Genera `app/src/main/assets/models/airi_study_room_mobile.glb` (< 7,500 triángulos, atlas `1024x1024`, 24 huesos y 5 animaciones a 60 FPS).

## Comandos de Verificación

```bash
# 1. Pruebas unitarias C++ / Lua 5.4
gcc -O2 -DLUA_USE_POSIX -c app/src/main/cpp/third_party/lua/*.c
g++ -std=c++20 -O2 -Iapp/src/main/cpp/third_party/lua tests/test_lua_fsm.cpp app/src/main/cpp/lua/LuaStateController.cpp *.o -lm -ldl -o /tmp/test_lua_fsm
rm -f *.o && /tmp/test_lua_fsm

# 2. Pruebas unitarias Kotlin y compilación APK
./gradlew testDebugUnitTest assembleDebug
```

## Reglas Obligatorias

1. **Presupuesto móvil:** No superar `7,500` triángulos ni subir archivos `> 50 MB` al repositorio (sin modelos sin decimar).
2. **Privacidad y secretos:** Nunca hacer commit de `local.properties`, `*.keystore`, `*.jks`, `.github/keystore.yml` ni claves privadas.
3. **Contrato Lua:** Mantener las funciones globales `on_time_update(hour, minute)`, `on_state_change(state)`, `on_speech_energy(energy)`, `on_update(dt)` y `get_target_fps()` en `zelo_fsm.lua`.
4. **Verificación previa:** Ejecutar los tests C++/Lua y `./gradlew testDebugUnitTest assembleDebug` después de editar código antes de reportar éxito.
