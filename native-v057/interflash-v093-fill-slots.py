#!/usr/bin/env python3
"""Fill sparse Movies rows with real All-catalogue titles, preserving v0.92 focus."""
from pathlib import Path

root = Path("native-source/InterFlashTV-OwnTV")
p = root / "app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt"
s = p.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected one match, found {n}")
    s = s.replace(old, new, 1)

frame = s[s.index("val inset = thickness / 2f + 7f"):s.index("style = androidx.compose.ui.graphics.drawscope.Stroke(width = thickness)")]
dpads = s[s.index("Key.DirectionUp, Key.DirectionDown ->"):s.index("Key.DirectionRight, Key.DirectionLeft ->")]

once("import androidx.compose.ui.platform.LocalContext", "import androidx.compose.ui.platform.LocalContext\nimport androidx.compose.ui.res.stringResource", "resource helper")
once("    cleanMovieCards: Boolean = false,\n)", "    cleanMovieCards: Boolean = false,\n    fillSparseMovieRows: Boolean = false,\n)", "movie-only opt-in")
once("    val rows = if (singleTitles != null) {", """    // Load the shared All catalogue once. Only Movies in the multi-category
    // browser use it; Series and a deliberately selected single folder stay pure.
    val allMovieTitles = if (fillSparseMovieRows && categories.size > 1) {
        val allFlow = remember(categories.map { it.item.key }) { categoryFlow(LiveKey.All) }
        allFlow.collectAsLazyPagingItems()
    } else null
    val rows = if (singleTitles != null) {""", "global paged fallback")
once("            var selectedIndex by remember(category.item.key) { mutableIntStateOf(0) }", """            // Only borrow from the all-movies catalogue when this category has
            // fewer posters than a normal TV row. Never fabricate or repeat a
            // poster within the row, and never mislabel these as category titles.
            val moreMovies: List<T> = if (allMovieTitles != null && rowCount in 1..7 && allMovieTitles.itemCount > 0) {
                val ownIds = (0 until rowCount).mapNotNull { titles.peek(startIndex + it)?.let(itemId) }.toSet()
                val total = allMovieTitles.itemCount
                val offset = (row * 11) % total
                (0 until minOf(total, 48))
                    .mapNotNull { i -> allMovieTitles[(offset + i) % total] }
                    .filter { itemId(it) !in ownIds }
                    .distinctBy(itemId)
                    .take(10)
            } else emptyList()
            val displayCount = rowCount + moreMovies.size
            var selectedIndex by remember(category.item.key) { mutableIntStateOf(0) }""", "real fallback titles")
once("            val boundedTarget = targetIndex.coerceIn(0, (rowCount - 1).coerceAtLeast(0))\n            val targetItem = if (rowCount > 0) titles[startIndex + boundedTarget] else null", """            val boundedTarget = targetIndex.coerceIn(0, (displayCount - 1).coerceAtLeast(0))
            val targetItem = if (boundedTarget < rowCount) titles[startIndex + boundedTarget]
                else moreMovies.getOrNull(boundedTarget - rowCount)""", "focus targets include real suggestions")
once("""                Text(if (cleanMovieCards && '|' in category.label) category.label.substringBefore('|').trim().lowercase().replaceFirstChar { it.titlecase() } else category.label, style = stageText(if (cleanMovieCards) 29 else 25, 700), color = StageColors.Text,""", """                val originalLabel = if (cleanMovieCards && '|' in category.label) category.label.substringBefore('|').trim().lowercase().replaceFirstChar { it.titlecase() } else category.label
                val visibleLabel = if (moreMovies.isNotEmpty()) originalLabel + stringResource(tv.own.owntv.R.string.if_movies_more_separator) + stringResource(tv.own.owntv.R.string.if_movies_more) else originalLabel
                Text(visibleLabel, style = stageText(if (cleanMovieCards) 29 else 25, 700), color = StageColors.Text,""", "honest mixed-category label")
once("                    val shown = minOf(rowCount, capacity)", "                    val shown = minOf(displayCount, capacity)", "fill visible poster slots")
once("                            val sourceIndex = (selectedIndex + index) % rowCount\n                            val item = titles[startIndex + sourceIndex] ?: continue", """                            val sourceIndex = (selectedIndex + index) % displayCount
                            val item = (if (sourceIndex < rowCount) titles[startIndex + sourceIndex]
                                else moreMovies.getOrNull(sourceIndex - rowCount)) ?: continue""", "real poster drawing")
once("targetIndex = (boundedTarget + (if (event.key == Key.DirectionRight) 1 else -1) + rowCount) % rowCount", "targetIndex = (boundedTarget + (if (event.key == Key.DirectionRight) 1 else -1) + displayCount) % displayCount", "navigate suggested posters")

assert frame in s, "original white border changed"
assert dpads in s, "v0.91 DPAD navigation changed"
assert ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)" in s
assert s.count("fillSparseMovieRows: Boolean = false") == 1
assert s.count("val displayCount = rowCount + moreMovies.size") == 1
p.write_text(s, encoding="utf-8")

movies = root / "app/src/main/java/tv/own/owntv/features/movies/MoviesScreen.kt"
ms = movies.read_text(encoding="utf-8")
needle = "                            cleanMovieCards = true,\n                            firstFocus = firstItemFocus,"
assert ms.count(needle) == 1, "expected one Movies call"
movies.write_text(ms.replace(needle, "                            cleanMovieCards = true,\n                            fillSparseMovieRows = true,\n                            firstFocus = firstItemFocus,", 1), encoding="utf-8")

series = root / "app/src/main/java/tv/own/owntv/features/series/SeriesScreen.kt"
assert "fillSparseMovieRows = true" not in series.read_text(encoding="utf-8"), "Series must remain unchanged"

for locale in ("values", "values-es"):
    res = root / "app/src/main/res" / locale / "strings_interflash_movie_design.xml"
    xml = res.read_text(encoding="utf-8")
    assert xml.count("</resources>") == 1
    assert 'name="if_movies_more"' not in xml
    res.write_text(xml.replace("</resources>", '    <string name="if_movies_more">Más películas</string>\n    <string name="if_movies_more_separator"> · </string>\n</resources>'), encoding="utf-8")

print("v0.93: sparse Movies rows gain clickable, focusable real All-catalogue posters.")
print("Movie white outline, existing DPAD navigation, Series and selected-folder filtering preserved.")
