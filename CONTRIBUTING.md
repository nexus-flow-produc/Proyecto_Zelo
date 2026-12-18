# Guía de Contribución — Proyecto Zelo

¡Gracias por contribuir a **Proyecto Zelo**! Este proyecto busca ofrecer un compañero de estudio 3D local y ligero para teléfonos Android de bajos recursos (>= 4 GB RAM).

## Cómo Contribuir

1. Haz un *fork* del repositorio y crea una rama descriptiva desde `main`:
   ```bash
   git checkout -b feat/mi-mejora
   ```
2. Mantén los cambios enfocados y bien probados.
3. Verifica que todas las pruebas pasen antes de abrir un *Pull Request*.

## Estándares por Área

- **Kotlin / Android (`app/src/main/java/`):**
  - Evita dependencias pesadas; prioriza bajo consumo de RAM y compatibilidad con `minSdk 26`.
  - No bloquees el hilo principal al inicializar `LiteRT-LM` ni al descargar modelos.
- **C++20 / OpenGL ES 3.0 (`app/src/main/cpp/`):**
  - Usa `CMakeLists.txt` compatible con NDK `26.1.10909125` y `arm64-v8a`.
  - Libera explícitamente VAOs, VBOs, EBOs, texturas y programas GL en destructores.
- **Lua 5.4 (`app/src/main/assets/scripts/zelo_fsm.lua`):**
  - Mantén transiciones suaves (`lerp`) y el ciclo Día/Noche sincronizado con `on_time_update(hour, minute)`.
- **Modelos 3D (`assets_src/`):**
  - Cualquier `.glb` incluido en `app/src/main/assets/models/` debe ser ligero (< 7,500 triángulos y < 10 MB) y pasar la verificación de encabezado binario glTF del CI.

## Pruebas Locales

```bash
# Pruebas C++ / Lua 5.4
gcc -O2 -DLUA_USE_POSIX -c app/src/main/cpp/third_party/lua/*.c
g++ -std=c++20 -O2 -Iapp/src/main/cpp/third_party/lua tests/test_lua_fsm.cpp app/src/main/cpp/lua/LuaStateController.cpp *.o -lm -ldl -o /tmp/test_lua_fsm
rm -f *.o && /tmp/test_lua_fsm

# Pruebas Kotlin y compilación APK
./gradlew testDebugUnitTest assembleDebug
```

## Licencia

Al enviar una contribución, aceptas que tu código se distribuya bajo la licencia **GNU General Public License v3.0 (GPL-3.0)** definida en [LICENSE](LICENSE).
