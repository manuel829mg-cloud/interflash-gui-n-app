#!/usr/bin/env python3
"""Move the existing Movies catalogue upward without resizing any covers."""
from pathlib import Path

root = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features")
shell = root / "shell/OwnTVShell.kt"
source = shell.read_text(encoding="utf-8")
old = "top = if (clientMode && selectedSection == MainSection.MOVIES) 66.mpx else if (clientMode && selectedSection == MainSection.SERIES) 80.mpx else if (classicVod) 94.mpx else if (clientMode) 112.mpx else 0.dp,"
new = "top = if (clientMode && selectedSection == MainSection.MOVIES) 12.mpx else if (clientMode && selectedSection == MainSection.SERIES) 80.mpx else if (classicVod) 94.mpx else if (clientMode) 112.mpx else 0.dp,"
assert source.count(old) == 1, "Expected Movies top offset not found; refusing an unsafe patch"
shell.write_text(source.replace(old, new), encoding="utf-8")
print("Movies-only content offset changed 66 -> 12 mpx; poster sizes unchanged.")
