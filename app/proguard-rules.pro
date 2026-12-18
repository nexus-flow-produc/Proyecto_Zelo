# Mantener metodos nativos JNI llamados desde C++
-keep class com.zelo.app.render.ZeloNativeBridge {
    native <methods>;
}
-keepclasseswithmembers class * {
    native <methods>;
}

# Mantener clases JNI y modelos de LiteRT-LM
-keep class com.google.ai.edge.litertlm.** { *; }
-dontwarn com.google.ai.edge.litertlm.**
-dontwarn kotlinx.coroutines.**
