#!/usr/bin/env python3
"""Change Movies offset after the Series layout patch, leaving Series untouched."""
from pathlib import Path

shell = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/OwnTVShell.kt")
source = shell.read_text(encoding="utf-8")
old = "top = if (clientMode && selectedSection in listOf(MainSection.MOVIES, MainSection.SERIES)) 66.mpx"
new = "top = if (clientMode && selectedSection == MainSection.MOVIES) 12.mpx else if (clientMode && selectedSection == MainSection.SERIES) 66.mpx"
assert source.count(old) == 1, f"Expected combined Movies/Series offset exactly once; found {source.count(old)}"
shell.write_text(source.replace(old, new), encoding="utf-8")
print("Movies offset 12 mpx; Series offset 66 mpx; poster sizes unchanged.")
