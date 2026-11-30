#!/usr/bin/env python3
"""v0.95: one stationary, precisely fitted selection outline in Movies and Series.

Run after v0.94. Only replace the focus-drawing modifier in the shared
CinemaCategoryRows.kt. Do not change poster sizes, title/metadata, category
labels, horizontal/vertical navigation, focus state or playback.
"""
from pathlib import Path

p = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
s = p.read_text(encoding="utf-8")

start_anchor = """                                        .drawWithContent {
                                            drawContent()
                                            if (selected) {
                                                val thickness = (if (cleanMovieCards) 4 else 3).mpx.toPx()"""
end_anchor = "\n                                        .clickable {"
assert s.count(start_anchor) == 1, ("expected v0.94 focused card drawing", s.count(start_anchor))
start = s.index(start_anchor)
end = s.index(end_anchor, start)
previous = s[start:end]

# v0.94 has two outlines: the main white frame plus an offset glow frame.
# They are both drawn on the same selected card, appearing misaligned on TVs.
assert previous.count("drawRoundRect(") == 2, "expected exactly two v0.94 outline strokes"
assert "Color.White.copy(alpha = 0.16f)" in previous, "glow must be present before removing it"
assert "drawPath(tri, Color.White)" in previous, "expected play indicator"

single_frame = """                                        .drawWithContent {
                                            // Selection lives on the unchanged first card.
                                            // There is NO animation, scaling or offset.
                                            drawContent()
                                            if (selected) {
                                                val stroke = 3.mpx.toPx()
                                                val inset = stroke / 2f + 1.mpx.toPx()
                                                // Rounded stroke follows the existing 12.mpx clipped
                                                // poster corners at a consistent inset on all four sides.
                                                val radius = (12.mpx.toPx() - inset).coerceAtLeast(0f)
                                                drawRoundRect(
                                                    color = Color(0xFFF8FAFF),
                                                    topLeft = androidx.compose.ui.geometry.Offset(inset, inset),
                                                    size = androidx.compose.ui.geometry.Size(
                                                        (size.width - inset * 2f).coerceAtLeast(0f),
                                                        (size.height - inset * 2f).coerceAtLeast(0f)
                                                    ),
                                                    cornerRadius = androidx.compose.ui.geometry.CornerRadius(radius),
                                                    style = androidx.compose.ui.graphics.drawscope.Stroke(width = stroke)
                                                )
                                                if (cleanMovieCards) {
                                                    // Quiet play hint, with no second white outline.
                                                    val r = 17.mpx.toPx()
                                                    val cx = size.width - 37.mpx.toPx()
                                                    val cy = size.height - 37.mpx.toPx()
                                                    val center = androidx.compose.ui.geometry.Offset(cx, cy)
                                                    drawCircle(
                                                        Color.Black.copy(alpha = 0.65f),
                                                        radius = r,
                                                        center = center
                                                    )
                                                    val tri = androidx.compose.ui.graphics.Path().apply {
                                                        moveTo(cx - r * 0.26f, cy - r * 0.47f)
                                                        lineTo(cx + r * 0.52f, cy)
                                                        lineTo(cx - r * 0.26f, cy + r * 0.47f)
                                                        close()
                                                    }
                                                    drawPath(tri, Color.White)
                                                }
                                            }
                                        }"""
after = s[:start] + single_frame + s[end:]
# Everything outside the drawing modifier must remain byte-for-byte intact.
assert after[:start] == s[:start]
assert after[start + len(single_frame):] == s[end:]
assert single_frame.count("drawRoundRect(") == 1
assert "Color.White.copy(alpha = 0.16f)" not in single_frame
assert "drawCircle(" in single_frame and "drawPath(tri, Color.White)" in single_frame
assert ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)" in after
assert "var candidateRow = (row + step + totalRows) % totalRows" in after
assert "+ displayCount) % displayCount" in after
assert "Modifier.clipToBounds()" in after

p.write_text(after, encoding="utf-8")
print("v0.95: replaced duplicate frame and glow with ONE equal-inset anti-clipped stroke.")
print("Movies/Series content, names, category labels, poster dimensions, and navigation unchanged.")
