#!/usr/bin/env python3
"""Shift only the Movies catalogue upward; preserve all poster dimensions."""
from pathlib import Path
import re

shell = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/OwnTVShell.kt")
source = shell.read_text(encoding="utf-8")
pattern = r"(top\s*=\s*if\s*\(clientMode\s*&&\s*selectedSection\s*==\s*MainSection\.MOVIES\)\s*)(\d+)(\.mpx)"
matches = list(re.finditer(pattern, source))
assert len(matches) == 1, f"Expected exactly one Movies top offset, found {len(matches)}"
previous = int(matches[0].group(2))
assert 0 <= previous <= 150, f"Unexpected Movies offset: {previous}"
updated = re.sub(pattern, lambda m: m.group(1) + "12" + m.group(3), source, count=1)
shell.write_text(updated, encoding="utf-8")
print(f"Movies-only top offset: {previous} -> 12 mpx. Poster dimensions untouched.")
