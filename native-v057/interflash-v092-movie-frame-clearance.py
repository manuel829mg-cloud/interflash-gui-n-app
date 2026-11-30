#!/usr/bin/env python3
"""Keep the selected movie's entire white outline below the catalogue header.

v0.86 moved Movies 54 mpx closer to the StageRail than Series. On a TV,
that places the selected movie's upper outline behind the top toolbar.
Restore just the content clearance; do not touch poster sizes or DPAD logic.
"""
from pathlib import Path

root = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell")
shell = root / "OwnTVShell.kt"
source = shell.read_text(encoding="utf-8")

old = ("top = if (clientMode && selectedSection == MainSection.MOVIES) 12.mpx "
       "else if (clientMode && selectedSection == MainSection.SERIES) 66.mpx")
new = ("top = if (clientMode && selectedSection == MainSection.MOVIES) 66.mpx "
       "else if (clientMode && selectedSection == MainSection.SERIES) 66.mpx")
assert source.count(old) == 1, (
    "Expected the exact v0.86 Movies/Series top offsets, found",
    source.count(old),
)

rows = (root / "components/CinemaCategoryRows.kt").read_text(encoding="utf-8")
for label, token in {
    "selected white frame drawn inside the card": "val inset = thickness / 2f + 7f",
    "poster dimensions preserved": ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)",
    "DPAD navigation preserved": "while (candidateRow in rows.indices)",
    "frame drawing preserved": "drawRoundRect(",
}.items():
    assert token in rows, f"Missing existing {label}; refusing to modify UI"

modified = source.replace(old, new, 1)
assert source != modified
shell.write_text(modified, encoding="utf-8")
assert new in shell.read_text(encoding="utf-8")
print("v0.92: movie header clearance restored (12 -> 66 mpx); selected border no longer under StageRail.")
print("Movie poster dimensions, focus drawing, series placement, and DPAD navigation untouched.")
