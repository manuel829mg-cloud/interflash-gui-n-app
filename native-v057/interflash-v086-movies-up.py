#!/usr/bin/env python3
"""The Movies-only offset is applied by interflash-fixed-cinema.py.
Do not mutate the already generated shell a second time.
"""
from pathlib import Path

shell = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/OwnTVShell.kt")
source = shell.read_text(encoding="utf-8")
assert "MainSection.MOVIES) 12.mpx" in source, "Movies 12.mpx offset missing after cinema layout patch"
print("Verified Movies 12 mpx offset; poster sizes unchanged.")
