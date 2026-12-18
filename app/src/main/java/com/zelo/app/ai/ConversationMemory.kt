package com.zelo.app.ai

/**
 * Mantiene una ventana deslizante compacta del historial para preservar
 * coherencia conversacional sin saturar la RAM en dispositivos de 4 GB.
 */
class ConversationMemory(
    private val maxTurns: Int = 5,
    private val maxTotalChars: Int = 1800
) {
    data class Turn(val role: String, val text: String)

    private val turns = ArrayDeque<Turn>()

    fun addUserMessage(text: String) {
        addTurn("user", text.trim())
    }

    fun addAssistantMessage(text: String) {
        addTurn("assistant", text.trim())
    }

    private fun addTurn(role: String, text: String) {
        if (text.isEmpty()) return
        turns.addLast(Turn(role, text))
        while (turns.size > maxTurns * 2) {
            turns.removeFirst()
        }
        while (totalChars() > maxTotalChars && turns.size > 2) {
            turns.removeFirst()
        }
    }

    fun buildFirstTurnPrompt(userText: String, isNight: Boolean): String {
        val timeContext = if (isNight) {
            "Es de noche y estudias bajo la luz calida de tu lampara."
        } else {
            "Es de dia y estudias en tu escritorio."
        }
        return "Eres Airi, una companera de estudio amable, clara y honesta. $timeContext " +
            "Responde en espanol de forma natural y concisa (1 a 3 oraciones). " +
            "Si no sabes algo con certeza, dilo sin inventar datos.\n\nUsuario: $userText"
    }

    fun buildChatPrompt(isNight: Boolean): String {
        val timeContext = if (isNight) {
            "Es de noche y estudias bajo la luz calida de tu lampara."
        } else {
            "Es de dia y estudias en tu escritorio."
        }
        val sb = StringBuilder()
        sb.append("<|im_start|>system\n")
        sb.append("Eres Zelo, un companero de estudio amable, claro y honesto. ")
        sb.append(timeContext).append(" ")
        sb.append("Responde en espanol de forma natural y concisa (1 a 3 oraciones). ")
        sb.append("Si no sabes algo con certeza, dilo sin inventar datos.<|im_end|>\n")

        for (t in turns) {
            sb.append("<|im_start|>").append(t.role).append("\n")
            sb.append(t.text).append("<|im_end|>\n")
        }
        sb.append("<|im_start|>assistant\n")
        return sb.toString()
    }

    fun clear() {
        turns.clear()
    }

    fun size(): Int = turns.size

    private fun totalChars(): Int = turns.sumOf { it.text.length }
}
