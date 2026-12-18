package com.zelo.app.ai

/**
 * Divide un flujo continuo de tokens en oraciones completas para enviarlas
 * de inmediato al TTS y minimizar el tiempo hasta el primer audio.
 */
class SentenceChunker {
    private val buffer = StringBuilder()

    fun append(token: String): List<String> {
        if (token.isEmpty()) return emptyList()
        buffer.append(token)

        val ready = mutableListOf<String>()
        var cutIndex = findSentenceBoundary(buffer)
        while (cutIndex >= 0) {
            val sentence = buffer.substring(0, cutIndex + 1).trim()
            buffer.delete(0, cutIndex + 1)
            if (sentence.isNotEmpty()) {
                ready.add(sentence)
            }
            cutIndex = findSentenceBoundary(buffer)
        }
        return ready
    }

    fun flush(): String? {
        val rem = buffer.toString().trim()
        buffer.clear()
        return rem.ifEmpty { null }
    }

    fun reset() {
        buffer.clear()
    }

    private fun findSentenceBoundary(sb: CharSequence): Int {
        for (i in 0 until sb.length) {
            val c = sb[i]
            if (c == '.' || c == '!' || c == '?' || c == '\n') {
                // Evitar cortar decimales como "3.14"
                if (c == '.' && i > 0 && i + 1 < sb.length &&
                    sb[i - 1].isDigit() && sb[i + 1].isDigit()
                ) {
                    continue
                }
                if (i >= 4 || c == '\n') {
                    return i
                }
            }
        }
        return -1
    }
}
