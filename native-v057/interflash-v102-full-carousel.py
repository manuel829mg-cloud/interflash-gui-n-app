#!/usr/bin/env python3
"""Apply the full-catalogue carousel and category-specific VOD artwork to v1.01."""
from pathlib import Path

root = Path('native-source/InterFlashTV-OwnTV/app/src/main')
features = root / 'java/tv/own/owntv/features'

def replace_once(s, old, new):
    assert s.count(old) == 1, (old, s.count(old))
    return s.replace(old, new, 1)

# The main page uses the actual All pager. Explicit folders continue to filter normally.
for section, screen in [('movies', 'MoviesScreen.kt'), ('series', 'SeriesScreen.kt')]:
    p = features / section / screen
    s = p.read_text()
    s = replace_once(s, '(entry.item.key is LiveKey.Folder || entry.item.key is LiveKey.Custom) && entry.count != 0', 'entry.item.key == LiveKey.All')
    p.write_text(s)

p = features / 'shell/components/CinemaCategoryRows.kt'
s = p.read_text()
# The single visible row uses the entire paged dataset without creating one row per page.
import re
s, n = re.subn(r'List\(\(\(singleTitles\.itemCount \+ \d+\) / \d+\)\.coerceAtLeast\(1\)\) \{ categories\.single\(\) \}', 'if (cleanMovieCards) categories else List(((singleTitles.itemCount + 11) / 12).coerceAtLeast(1)) { categories.single() }', s)
assert n == 1, n
assert 'val startIndex = if (singleTitles != null)' in s
# Preserve the stationary lead card and the focus/action row. The ring is only artwork,
# bounded to a small moving window of the same paged catalogue, never the full image set.
start = s.index('Row(Modifier.align(Alignment.BottomCenter).fillMaxWidth().height(250.mpx)')
start = s.rfind('\n', 0, start) + 1
end = s.index('Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.Top', start)
end = s.rfind('\n', 0, end) + 1
s = s[:start] + '''                                    BoxWithConstraints(Modifier.align(Alignment.BottomCenter).fillMaxWidth().height(250.mpx).clipToBounds()) {
                                        val ringWidth = maxWidth
                                        val ringSlots = minOf(15, displayCount - 1)
                                        // Render distant covers first, and nearer ones last for correct overlap.
                                        val depthOrder = (1..ringSlots).sortedByDescending {
                                            kotlin.math.sin(it.toFloat() / ringSlots.coerceAtLeast(1) * 6.283185f - 1.5707963f)
                                        }
                                        for (depth in depthOrder) {
                                            val next = (selectedIndex + depth) % displayCount
                                            val entry = if (next < rowCount) titles[startIndex + next] else moreMovies.getOrNull(next - rowCount)
                                            val art = entry?.let(poster)
                                            if (art != null) {
                                                val fraction = depth.toFloat() / ringSlots.coerceAtLeast(1)
                                                val angle = fraction * 6.283185f - 1.5707963f
                                                val distance = (1f + kotlin.math.sin(angle)) / 2f
                                                val coverScale = 0.95f - distance * 0.53f
                                                AsyncImage(model = art, contentDescription = null, contentScale = ContentScale.Crop,
                                                    modifier = Modifier.align(Alignment.Center).size(170.mpx, 240.mpx).graphicsLayer {
                                                        val progress = depthMotion.value
                                                        translationX = kotlin.math.cos(angle + progress * 0.40f) * ringWidth.toPx() * 0.42f
                                                        translationY = (0.5f - distance) * 72.mpx.toPx()
                                                        scaleX = coverScale
                                                        scaleY = coverScale
                                                        rotationY = kotlin.math.cos(angle) * 48f
                                                        alpha = 0.73f - distance * 0.55f
                                                    }.clip(RoundedCornerShape(8.mpx)))
                                            }
                                        }
                                    }
                                }
''' + s[end:]
assert 'val rowCount' in s and 'coerceAtLeast(0)' in s
assert 'lowerCatalogueFocus.requestFocus()' in s
p.write_text(s)

# Only VOD entries opt in; Live TV keeps its existing playlist marks.
p = features / 'shell/components/VodStage.kt'
s = p.read_text()
s = replace_once(s, 'mark = item.sourceId?.let(marks::get),', 'mark = item.sourceId?.let(marks::get),\n            vodArtwork = if (series) OwnTVIcon.SERIES else OwnTVIcon.MOVIES,')
p.write_text(s)

p = features / 'live/LiveStage.kt'
s = p.read_text()
s = replace_once(s, '    val mark: PlaylistMark?,\n)', '    val mark: PlaylistMark?,\n    val vodArtwork: OwnTVIcon? = null,\n)')
s = replace_once(s, 'trailing = entry.mark?.let { m -> { _ -> StagePlaylistMark(m) } },', '''trailing = if (entry.vodArtwork != null) {
                                { _ -> VodCategoryArtwork(entry.item.title ?: entry.label, entry.icon ?: entry.vodArtwork) }
                            } else entry.mark?.let { m -> { _ -> StagePlaylistMark(m) } },''')
s += '''

/** The original service logo replaces the generic playlist abbreviation in VOD only. */
@Composable
private fun VodCategoryArtwork(label: String, fallback: OwnTVIcon) {
    val name = label.lowercase()
    val logo = when {
        name.contains("netflix") -> R.drawable.if_brand_netflix
        name.contains("disney") -> R.drawable.if_brand_disney
        name.contains("amazon") || name.contains("prime") -> R.drawable.if_brand_prime
        name.contains("hbo") || name.contains("max streaming") -> R.drawable.if_brand_hbo
        else -> null
    }
    Box(Modifier.size(74.mpx, 36.mpx).background(Color(0xFFF0F3F8), RoundedCornerShape(7.mpx)).padding(5.mpx),
        contentAlignment = Alignment.Center) {
        if (logo != null) {
            androidx.compose.foundation.Image(painter = androidx.compose.ui.res.painterResource(logo),
                contentDescription = null, contentScale = androidx.compose.ui.layout.ContentScale.Fit,
                modifier = Modifier.fillMaxSize())
        } else if (name.contains("4k") || name.contains("uhd")) {
            Text(stringResource(R.string.if_category_4k), style = stageText(19, 800), color = Color(0xFF102E51))
        } else {
            val glyph = when {
                name.contains("accion") || name.contains("acción") || name.contains("action") -> OwnTVIcon.PLAY_CIRCLE
                name.contains("terror") || name.contains("horror") -> OwnTVIcon.BEDTIME
                name.contains("fantas") || name.contains("ficci") -> OwnTVIcon.SPARKLE
                name.contains("comedia") || name.contains("comedy") -> OwnTVIcon.STAR
                name.contains("document") -> OwnTVIcon.VIDEO
                name.contains("anim") || name.contains("infantil") -> OwnTVIcon.IMAGE
                name.contains("romance") -> OwnTVIcon.FAVORITE
                else -> fallback
            }
            OwnTVIcon(glyph, Color(0xFF102E51), Modifier.size(27.mpx))
        }
    }
}
'''
p.write_text(s)
for locale in ('values', 'values-es'):
    f = root / 'res' / locale / 'strings_interflash_movie_design.xml'
    f.write_text(replace_once(f.read_text(), '</resources>', '    <string name="if_category_4k">4K</string>\n</resources>'))

print('v1.02: entire All pager, original service artwork in VOD sheets, bounded depth carousel')
