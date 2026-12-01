#!/usr/bin/env python3
"""v0.97: Keep the hero/focus slot stationary while changing vertical categories.

Shared Movies + Series component only. Preserve the v0.96 appearance,
film covers, title and metadata, horizontal wrap, and original player.
"""
from pathlib import Path

path = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
s = path.read_text(encoding="utf-8")

def once(old: str, new: str, description: str):
    global s
    count = s.count(old)
    if count != 1:
        raise RuntimeError(f"{description}: expected one source match, found {count}")
    s = s.replace(old, new, 1)

once(
    "    val scope = rememberCoroutineScope()\n",
    "    val scope = rememberCoroutineScope()\n    var verticalSwitchBusy by remember { mutableStateOf(false) }\n",
    "debounce overlapping remote navigation"
)

# Only compose the selected category at index zero. The old LazyColumn displayed
# every row and scrollToItem(candidateRow) physically moved the selected poster.
# Its single visible child now occupies exactly the same screen coordinates.
once(
    "        itemsIndexed(rows, key = { row, category -> category.item.key.toString() + row }) { row, category ->",
    """        itemsIndexed(
            listOfNotNull(rows.getOrNull(activeRow)?.let { activeRow to it }),
            key = { _, entry -> entry.first.toString() + entry.second.item.key.toString() }
        ) { _, entry ->
            val row = entry.first
            val category = entry.second""",
    "one active category at a fixed list position"
)
once(
    "        modifier = modifier,\n        contentPadding = PaddingValues(top = 0.mpx, bottom = 56.mpx),",
    "        modifier = modifier,\n        userScrollEnabled = false,\n        contentPadding = PaddingValues(top = 0.mpx, bottom = 56.mpx),",
    "disable incidental list movement"
)
once(
    "                                                scope.launch { columnState.scrollToItem(row) }\n",
    "",
    "do not move list on focus"
)
# The first-focus requester must remain available even after moving away
# from category zero, now that only the selected category is composed.
once(
    ".then(if (row == 0 && index == 0) Modifier.focusRequester(firstFocus) else Modifier)",
    ".then(if (index == 0) Modifier.focusRequester(firstFocus) else Modifier)",
    "keep entry focus attached to the fixed hero slot"
)

old_vertical = """val step = if (event.key == Key.DirectionUp) -1 else 1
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
new_vertical = """val step = if (event.key == Key.DirectionUp) -1 else 1
                                                    if (!verticalSwitchBusy) {
                                                        verticalSwitchBusy = true
                                                        scope.launch {
                                                            val originRow = row
                                                            var accepted = false
                                                            try {
                                                                val totalRows = rows.size
                                                                if (totalRows > 1) {
                                                                    var candidateRow = (originRow + step + totalRows) % totalRows
                                                                    var visited = 0
                                                                    while (visited < totalRows - 1) {
                                                                        // Replace the contents of the fixed hero slot.
                                                                        // NEVER scroll to a different item index.
                                                                        activeRow = candidateRow
                                                                        columnState.scrollToItem(0)
                                                                        var focusedTarget = false
                                                                        for (attempt in 0 until 24) {
                                                                            withFrameNanos { }
                                                                            if (runCatching {
                                                                                    rowRequester(candidateRow, 0).requestFocus()
                                                                                }.getOrDefault(false)) {
                                                                                focusedTarget = true
                                                                                break
                                                                            }
                                                                            delay(25)
                                                                        }
                                                                        if (focusedTarget) {
                                                                            accepted = true
                                                                            break
                                                                        }
                                                                        visited++
                                                                        candidateRow = (candidateRow + step + totalRows) % totalRows
                                                                    }
                                                                }
                                                            } finally {
                                                                if (!accepted) {
                                                                    // All candidate categories may be empty while
                                                                    // their pages load; restore the previous card.
                                                                    activeRow = originRow
                                                                    columnState.scrollToItem(0)
                                                                    withFrameNanos { }
                                                                    runCatching { rowRequester(originRow, 0).requestFocus() }
                                                                }
                                                                verticalSwitchBusy = false
                                                            }
                                                        }
                                                    }"""
once(old_vertical,new_vertical,"stationary circular up/down navigation")
checks={
    "single active category": "listOfNotNull(rows.getOrNull(activeRow)" in s,
    "no scrolling to category index": "columnState.scrollToItem(candidateRow)" not in s,
    "vertical list locked": "userScrollEnabled = false" in s,
    "only scroll to fixed index 0": "columnState.scrollToItem(0)" in s,
    "first focus always mounted": ".then(if (index == 0) Modifier.focusRequester(firstFocus) else Modifier)" in s,
    "horizontal circular loop intact": "+ displayCount) % displayCount" in s,
    "category circular loop intact": "(originRow + step + totalRows) % totalRows" in s,
    "same hero and poster sizes": ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)" in s,
    "single cyan frame intact": "color = Color(0xFF9BEAFF)" in s,
    "original names and metadata": "Text(visibleLabel" in s and "VodMeta(" in s and "info.plot?.let" in s,
    "no preview auto-play": "VodFragmentPreview(" not in s,
}
for label,ok in checks.items():
    print(label, "PASS" if ok else "FAIL")
if not all(checks.values()): raise RuntimeError("v0.97 patch verification failure")
path.write_text(s,encoding="utf-8")
print("v0.97: Movies/Series catalogue changes without vertical hero movement. Player untouched.")
