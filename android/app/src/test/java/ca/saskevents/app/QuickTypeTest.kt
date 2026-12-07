package ca.saskevents.app

import ca.saskevents.app.domain.Category
import ca.saskevents.app.domain.FilterState
import ca.saskevents.app.domain.QuickType
import ca.saskevents.app.domain.quickType
import ca.saskevents.app.domain.toggleQuickType
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class QuickTypeTest {
    @Test
    fun pickingAQuickTypeSetsExactlyItsCategories() {
        val f = FilterState(keyword = "cat").toggleQuickType(QuickType.BAR_NIGHTS)
        assertEquals(setOf("community"), f.categories)
        assertEquals("cat", f.keyword) // other filters untouched
        assertEquals(QuickType.BAR_NIGHTS, f.quickType)
    }

    @Test
    fun pickingTheSameQuickTypeAgainClearsIt() {
        val f = FilterState().toggleQuickType(QuickType.COMEDY).toggleQuickType(QuickType.COMEDY)
        assertTrue(f.categories.isEmpty())
        assertNull(f.quickType)
    }

    @Test
    fun switchingQuickTypesReplacesTheSelection() {
        val f = FilterState().toggleQuickType(QuickType.MUSIC).toggleQuickType(QuickType.MARKETS)
        assertEquals(setOf("market"), f.categories)
    }

    @Test
    fun customCategorySelectionHasNoQuickType() {
        assertNull(FilterState(categories = setOf("comedy", "community")).quickType)
    }

    @Test
    fun quickTypesUseRealCategoryKeys() {
        val keys = Category.entries.map { it.key }.toSet()
        QuickType.entries.forEach { q -> assertTrue(q.name, keys.containsAll(q.categories)) }
    }
}
