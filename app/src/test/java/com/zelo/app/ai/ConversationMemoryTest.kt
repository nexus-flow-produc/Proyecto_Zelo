package com.zelo.app.ai

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ConversationMemoryTest {
    @Test
    fun respectsSlidingWindowAndDayNightContext() {
        val mem = ConversationMemory(maxTurns = 2, maxTotalChars = 500)
        mem.addUserMessage("Hola 1")
        mem.addAssistantMessage("Respuesta 1")
        mem.addUserMessage("Hola 2")
        mem.addAssistantMessage("Respuesta 2")
        mem.addUserMessage("Hola 3")

        val nightPrompt = mem.buildChatPrompt(isNight = true)
        assertFalse(nightPrompt.contains("Hola 1"))
        assertTrue(nightPrompt.contains("Hola 3"))
        assertTrue(nightPrompt.contains("noche"))
    }
}
