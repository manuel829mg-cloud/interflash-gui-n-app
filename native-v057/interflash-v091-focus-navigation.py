#!/usr/bin/env python3
"""Resolve DPAD down/up traps across sparse catalogue rows without changing layout."""
from pathlib import Path

path = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
s = path.read_text(encoding="utf-8")

# v0.90 swallowed DPAD movement even when the immediate row had no focusable
# card. The UI then appeared to stop despite later rows existing.
anchor = "val nextRow = row + if (event.key == Key.DirectionUp) -1 else 1"
assert s.count(anchor) == 1, "Expected the v0.90 catalogue DPAD handler exactly once"
start = s.index(anchor)
end_anchor = "\n                                                    }\n                                                    true"
end = s.find(end_anchor, start)
assert end != -1, "Could not delimit the vertical DPAD handler"
old = s[start:end]
for required in (
    "columnState.scrollToItem(nextRow)",
    "rowRequester(nextRow, 0).requestFocus()",
    "for (attempt in 0 until 60)",
):
    assert required in old, f"Unexpected DPAD handler: missing {required}"
replacement = """val step = if (event.key == Key.DirectionUp) -1 else 1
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
s = s[:start] + replacement + s[end:]

# The movie border stays fully inside the clipped card, without moving or
# resizing its artwork or touching the Series layout.
frame_before = "val inset = thickness / 2f + 2f"
frame_after = "val inset = thickness / 2f + 7f"
assert s.count(frame_before) == 1, "Expected one 0.87 movie focus frame"
s = s.replace(frame_before, frame_after, 1)
for required in (
    "while (candidateRow in rows.indices)",
    "if (focusedTarget) break",
    "rowRequester(candidateRow, 0).requestFocus()",
    "Modifier.clipToBounds()",
    ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)",
):
    assert required in s, f"Missing navigation/layout guard: {required}"
assert anchor not in s
path.write_text(s, encoding="utf-8")
print("v0.91: skip unavailable rows after focus retries; keep original card dimensions and inset movie border")
