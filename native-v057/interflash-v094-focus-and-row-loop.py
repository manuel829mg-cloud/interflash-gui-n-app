#!/usr/bin/env python3
"""v0.94: circular DOWN navigation and elegant fixed selection frame, Movies + Series.

Runs AFTER v0.93. Changes only shared CinemaCategoryRows drawing and DPAD handling.
Movie and Series poster dimensions, catalogue contents, and horizontal wrap stay intact.
"""
from pathlib import Path

p = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
s = p.read_text(encoding="utf-8")

def replace_once(before: str, after: str, name: str):
    global s
    n = s.count(before)
    if n != 1:
        raise RuntimeError(f"{name}: expected one match, found {n}")
    s = s.replace(before, after, 1)

old_vertical = """val step = if (event.key == Key.DirectionUp) -1 else 1
                                                    scope.launch {
                                                        var candidateRow = row + step
                                                        while (candidateRow in rows.indices) {
                                                            columnState.scrollToItem(candidateRow)
                                                            var focusedTarget = false
                                                            // A category can be empty or its items may not be mounted yet.
                                                            // Give each row a chance to load, then try the next row.
                                                            for (attempt in 0 until 60) {
                                                                withFrameNanos { }
                                                                if (columnState.layoutInfo.visibleItemsInfo.any { it.index == candidateRow } &&
                                                                    runCatching { rowRequester(candidateRow, 0).requestFocus() }.getOrDefault(false)) {
                                                                    focusedTarget = true
                                                                    break
                                                                }
                                                                delay(25)
                                                            }
                                                            if (focusedTarget) break
                                                            candidateRow += step
                                                        }
                                                    }"""
new_vertical = """val step = if (event.key == Key.DirectionUp) -1 else 1
                                                    scope.launch {
                                                        val totalRows = rows.size
                                                        if (totalRows > 1) {
                                                            var candidateRow = (row + step + totalRows) % totalRows
                                                            var visited = 0
                                                            // Look through each other row at most once, including
                                                            // the wrap from last -> first when pressing DOWN.
                                                            while (visited < totalRows - 1) {
                                                                columnState.scrollToItem(candidateRow)
                                                                var focusedTarget = false
                                                                // Paging can leave some rows temporarily empty;
                                                                // skip those without trapping focus at the end.
                                                                for (attempt in 0 until 60) {
                                                                    withFrameNanos { }
                                                                    if (columnState.layoutInfo.visibleItemsInfo.any { it.index == candidateRow } &&
                                                                        runCatching { rowRequester(candidateRow, 0).requestFocus() }.getOrDefault(false)) {
                                                                        focusedTarget = true
                                                                        break
                                                                    }
                                                                    delay(25)
                                                                }
                                                                if (focusedTarget) break
                                                                visited++
                                                                candidateRow = (candidateRow + step + totalRows) % totalRows
                                                            }
                                                        }
                                                    }"""
replace_once(old_vertical, new_vertical, "vertical wrap with bounded row scan")

# Existing focus uses a foreground draw over the same fixed lead card.
# Add a restrained inner glow and a compact play affordance (Movies AND Series
# use cleanMovieCards=true). Do not alter any .size(), focus requesters, or
# title/paging selection logic. The drawing stays clipped to the card bounds.
old_inset = """val inset = thickness / 2f + 7f
                                                drawRoundRect("""
new_inset = """val inset = thickness / 2f + 7f
                                                if (cleanMovieCards) {
                                                    val glowInset = inset - 2f
                                                    drawRoundRect(
                                                        color = Color.White.copy(alpha = 0.16f),
                                                        topLeft = androidx.compose.ui.geometry.Offset(glowInset, glowInset),
                                                        size = androidx.compose.ui.geometry.Size(
                                                            (size.width - glowInset * 2).coerceAtLeast(0f),
                                                            (size.height - glowInset * 2).coerceAtLeast(0f)
                                                        ),
                                                        cornerRadius = androidx.compose.ui.geometry.CornerRadius(12.mpx.toPx()),
                                                        style = androidx.compose.ui.graphics.drawscope.Stroke(width = thickness + 5f)
                                                    )
                                                }
                                                drawRoundRect("""
replace_once(old_inset, new_inset, "soft inner frame glow")

old_outline_end = """                                                    style = androidx.compose.ui.graphics.drawscope.Stroke(width = thickness)
                                                )
                                            }"""
new_outline_end = """                                                    style = androidx.compose.ui.graphics.drawscope.Stroke(width = thickness)
                                                )
                                                if (cleanMovieCards) {
                                                    // Small play cue inside the selected card, always stationary
                                                    // with the selection frame while artwork advances beneath.
                                                    val r = 17.mpx.toPx()
                                                    val cx = size.width - 37.mpx.toPx()
                                                    val cy = size.height - 37.mpx.toPx()
                                                    val center = androidx.compose.ui.geometry.Offset(cx, cy)
                                                    drawCircle(Color.Black.copy(alpha = 0.62f), radius = r, center = center)
                                                    drawCircle(
                                                        Color.White.copy(alpha = 0.94f),
                                                        radius = r,
                                                        center = center,
                                                        style = androidx.compose.ui.graphics.drawscope.Stroke(width = 2.mpx.toPx())
                                                    )
                                                    val tri = androidx.compose.ui.graphics.Path().apply {
                                                        moveTo(cx - r * 0.26f, cy - r * 0.47f)
                                                        lineTo(cx + r * 0.52f, cy)
                                                        lineTo(cx - r * 0.26f, cy + r * 0.47f)
                                                        close()
                                                    }
                                                    drawPath(tri, Color.White)
                                                }
                                            }"""
replace_once(old_outline_end, new_outline_end, "play cue on fixed selection frame")

required = {
    "unchanged large and small cover geometry": ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)",
    "Movie-only sparse row fill retained": "val displayCount = rowCount + moreMovies.size",
    "unchanged horizontal circular navigation": "+ displayCount) % displayCount",
    "last-to-first downward wrap": "var candidateRow = (row + step + totalRows) % totalRows",
    "bounded loop": "while (visited < totalRows - 1)",
    "skip unavailable categories": "if (focusedTarget) break",
    "top menu on UP from first": "if (event.key == Key.DirectionUp && row == 0)",
    "frame stays on selected slot": "if (selected)",
    "clip retained": "Modifier.clipToBounds()",
    "small static play indicator": "drawPath(tri, Color.White)",
}
for name, needle in required.items():
    if needle not in s:
        raise RuntimeError(f"Missing {name}: {needle}")

p.write_text(s, encoding="utf-8")
print("v0.94: Movies & Series rows wrap DOWN last-to-first; UP from first still opens menu.")
print("Fixed frame now has a soft inner glow and small play cue; poster geometry unchanged.")
