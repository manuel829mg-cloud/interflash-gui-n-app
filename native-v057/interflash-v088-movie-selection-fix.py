#!/usr/bin/env python3
"""Constrain movie selection visuals to their real on-screen card and row bounds."""
from pathlib import Path
p = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
s = p.read_text(encoding="utf-8")
old = "BoxWithConstraints(Modifier.fillMaxWidth().padding(horizontal = edge)) {"
new = "BoxWithConstraints(Modifier.fillMaxWidth().padding(horizontal = edge).then(if (cleanMovieCards) Modifier.clipToBounds() else Modifier)) {"
assert s.count(old) == 1, ("movie row viewport", s.count(old))
s = s.replace(old, new)
old2 = ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)"
new2 = ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)\n                                        .then(if (cleanMovieCards) Modifier.clipToBounds() else Modifier)"
assert s.count(old2) == 1, ("selected movie card", s.count(old2))
s = s.replace(old2,new2)
if "import androidx.compose.ui.draw.clipToBounds" not in s:
    anchor = "import androidx.compose.ui.draw.clip"
    assert anchor in s
    s = s.replace(anchor, anchor + "\nimport androidx.compose.ui.draw.clipToBounds", 1)
p.write_text(s, encoding="utf-8")
print("Movie focus artwork and selection now clipped to card and row bounds; geometry unchanged.")
