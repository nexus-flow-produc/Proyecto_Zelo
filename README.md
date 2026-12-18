<p align="center">
  <img src="assets/banner.jpeg" alt="Proyecto Zelo Banner" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/License-GPLv3-blue.svg?style=for-the-badge" alt="License: GPL v3" />
  <img src="https://img.shields.io/badge/Android-8.0%2B%20(arm64--v8a)-3DDC84?style=for-the-badge&logo=android&logoColor=white" alt="Android 8.0+" />
  <img src="https://img.shields.io/badge/AI-LiteRT--LM%20%7C%20LFM2.5-FF6F00?style=for-the-badge" alt="LiteRT-LM" />
  <img src="https://img.shields.io/badge/Graphics-OpenGL%20ES%203.0%20%2B%20C%2B%2B20-5586A4?style=for-the-badge" alt="OpenGL ES 3.0" />
  <img src="https://img.shields.io/badge/Scripting-Lua%205.4-2C2D72?style=for-the-badge&logo=lua&logoColor=white" alt="Lua 5.4" />
</p>

---

**Proyecto Zelo** es una aplicación móvil Android ultraligera de inteligencia artificial 100% local (diseñada para correr desde **4 GB de RAM**), donde **Airi** —un personaje 3D estilo *Low Poly* sentado estudiando en su cuarto— conversa contigo por voz (*Push-to-Talk*) o texto.

## Arquitectura Principal

- **IA Local (`LiteRT-LM`):** Ejecuta **Liquid AI `LFM2.5-1.2B-Instruct`** (`int4`, `.litertlm`) con cascada automática de hardware **Snapdragon Hexagon NPU → Adreno GPU (OpenCL) → CPU XNNPACK**, reutilización de *KV-cache* entre turnos y auto-descarga automática al iniciar si el modelo no existe localmente.
- **Motor 3D Nativo (`C++20` + `OpenGL ES 3.0`):** Renderizador sin motores pesados (`cgltf.h` + `stb_image.h`), con soporte para *skinning* esquelético (`JOINTS_0`/`WEIGHTS_0`), atlas PNG `1024x1024`, *Vertex Colors* (`COLOR_0`) y animaciones glTF a 60 FPS.
- **Máquina de Estados y Día/Noche (`Lua 5.4`):** [zelo_fsm.lua](app/src/main/assets/scripts/zelo_fsm.lua) controla los estados de Airi (`IDLE`, `LISTENING`, `THINKING`, `SPEAKING`), el *frame-pacing* adaptativo (`30`/`60 FPS`) y la transición automática **Día / Atardecer / Noche** basada en la hora local del teléfono.
- **Voz Nativa Android:** `SpeechRecognizer` (*Push-to-Talk* con fallback automático de idioma) y `TextToSpeech` alimentado por streaming oración por oración ([SentenceChunker.kt](app/src/main/java/com/zelo/app/ai/SentenceChunker.kt)).

## Estructura del Repositorio

```text
Proyecto_Zelo/
├── app/
│   ├── src/main/
│   │   ├── assets/
│   │   │   ├── models/          # Escenas .glb (Airi + cuarto de estudio)
│   │   │   └── scripts/         # zelo_fsm.lua (estados y ciclo Dia/Noche)
│   │   ├── cpp/
│   │   │   ├── lua/             # LuaStateController (C++ <-> Lua 5.4)
│   │   │   ├── renderer/        # GlRenderer (OpenGL ES 3.0 + Skinning + Atlas)
│   │   │   └── third_party/     # Lua 5.4.7, cgltf.h, stb_image.h
│   │   └── java/com/zelo/app/
│   │       ├── ai/              # LiteRTLMManager, ModelDownloader, SentenceChunker
│   │       ├── render/          # ZeloNativeBridge, ZeloSurfaceView
│   │       ├── ui/              # MainActivity (UI Dia/Noche + Push-to-Talk)
│   │       └── voice/           # VoiceController (STT + TTS nativos)
├── assets_src/                  # Scripts Blender (.py) y Forma-Pipe (.forma)
├── tests/                       # Pruebas unitarias C++ de LuaStateController
└── .github/workflows/           # CI de sanidad y Release automatico por tags
```

## Compilación y Pruebas

### Requisitos
- JDK 17 (`org.gradle.java.home` en `gradle.properties` o `JAVA_HOME`)
- Android SDK (`compileSdk 35`, `minSdk 26`), NDK `26.1.10909125` y CMake `3.22.1`

### Comandos

```bash
# Pruebas unitarias C++ / Lua 5.4
gcc -O2 -DLUA_USE_POSIX -c app/src/main/cpp/third_party/lua/*.c
g++ -std=c++20 -O2 -Iapp/src/main/cpp/third_party/lua tests/test_lua_fsm.cpp app/src/main/cpp/lua/LuaStateController.cpp *.o -lm -ldl -o /tmp/test_lua_fsm
/tmp/test_lua_fsm

# Pruebas unitarias Kotlin y compilacion APK Debug
./gradlew testDebugUnitTest assembleDebug

# Instalar en dispositivo Snapdragon conectado por ADB
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

## CI/CD (GitHub Actions)

- **CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):** Verifica sanidad de archivos (encabezados `.glb`, sintaxis Lua y C++ FSM, pruebas JUnit y compilación `assembleDebug`) en cada `push` o `pull_request`.
- **Release ([`.github/workflows/release.yml`](.github/workflows/release.yml)):** Compila el APK y publica un **GitHub Release** automáticamente cada vez que se lanza una etiqueta `v*` (por ejemplo `git tag v0.1.0 && git push origin v0.1.0`).

## Licencia

Distribuido bajo la licencia **GNU General Public License v3.0 (GPL-3.0)**. Consulta [LICENSE](LICENSE) para más detalles.
