#!/usr/bin/env python3
"""Make DPAD row navigation deterministic and verify the untouched movie focus frame."""
from pathlib import Path

path = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
source = path.read_text(encoding="utf-8")

def replace_once(before, after, label):
    global source
    matches = source.count(before)
    if matches != 1:
        raise RuntimeError(f"{label}: expected one original expression, found {matches}")
    source = source.replace(before, after, 1)

# Moving focus down must mount the next LazyColumn item immediately.
# A long running animation can otherwise be cancelled by focus-driven recomposition.
replace_once("columnState.animateScrollToItem(nextRow)",
             "columnState.scrollToItem(nextRow)",
             "vertical DPAD row attachment")
# Do not send competing scroll animations when focus is changed.
replace_once("scope.launch { columnState.animateScrollToItem(row) }",
             "scope.launch { columnState.scrollToItem(row) }",
             "selected row visibility")
# Never ask an offscreen FocusRequester for focus.
replace_once(
    "if (runCatching { rowRequester(nextRow, 0).requestFocus() }.getOrDefault(false)) break",
    """if (columnState.layoutInfo.visibleItemsInfo.any { it.index == nextRow } &&
                                                                        runCatching { rowRequester(nextRow, 0).requestFocus() }.getOrDefault(false)) break""",
    "focus request after row is attached",
)
# Additional scrollable space below the final row; leave card geometry unchanged.
replace_once("contentPadding = PaddingValues(top = 0.mpx, bottom = 36.mpx)",
             "contentPadding = PaddingValues(top = 0.mpx, bottom = 56.mpx)",
             "last row safe padding")

required = {
    "focus frame inset": "drawRoundRect(",
    "movie clipping": "Modifier.clipToBounds()",
    "movie frame size": ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)",
    "row continuation": "nextRow in rows.indices",
    "focus retry": "for (attempt in 0 until 60)",
}
for label, needle in required.items():
    if needle not in source:
        raise RuntimeError(f"Missing expected {label}: refusing to build unverified APK")

path.write_text(source, encoding="utf-8")
print("v0.90 verified: direct DPAD row attachment, visible-row focus, bottom safe padding, and unchanged movie focus frame")
