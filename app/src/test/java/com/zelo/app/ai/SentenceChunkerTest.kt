package com.zelo.app.ai

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class SentenceChunkerTest {
    @Test
    fun splitsStreamingTokensIntoSentences() {
        val chunker = SentenceChunker()
        assertEquals(emptyList<String>(), chunker.append("Hola, "))
        assertEquals(emptyList<String>(), chunker.append("como estas"))
        assertEquals(listOf("Hola, como estas?"), chunker.append("? Yo estoy"))
        assertEquals(listOf("Yo estoy estudiando."), chunker.append(" estudiando. "))
        assertEquals(emptyList<String>(), chunker.append("Genial"))
        assertEquals("Genial", chunker.flush())
        assertNull(chunker.flush())
    }

    @Test
    fun doesNotSplitDecimals() {
        val chunker = SentenceChunker()
        assertEquals(emptyList<String>(), chunker.append("Pi es 3.14"))
        assertEquals(listOf("Pi es 3.14 aproximadamente."), chunker.append(" aproximadamente."))
    }
}
