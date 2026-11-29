#!/usr/bin/env python3
"""Fix catalogue vertical focus navigation and stop hiding partially visible rows."""
from pathlib import Path
p=Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
s=p.read_text(encoding="utf-8")
import re
# The old custom draw filter hides all partially visible rows, including rows
# at the bottom of the TV viewport. This made the catalogue look frozen.
pattern=r"Column\(Modifier\.drawWithContent \{\s*val layout = columnState\.layoutInfo\s*val entry = layout\.visibleItemsInfo\.firstOrNull \{ it\.index == row \}\s*// Show whole rows as focus advances through the catalogue\.\s*if \(row == activeRow \|\| \(entry != null && entry\.offset >= layout\.viewportStartOffset &&\s*entry\.offset \+ entry\.size <= layout\.viewportEndOffset\)\) \{\s*drawContent\(\)\s*\}\s*\}\) \{"
s,n=re.subn(pattern,"Column {",s)
assert n in (0,1),("row visibility filter",n)\nif n==0:\n    print("Visibility filter already absent from final source.")
# On moving between rows, scroll before requesting focus. The selected card
# should remain attached, and subsequent rows should not disappear.
old="columnState.scrollToItem(nextRow)"
assert s.count(old) in (0,1),("row navigation",s.count(old))
s=s.replace(old,"columnState.animateScrollToItem(nextRow)")
# Keep selected item fully visible when it gets focus, without moving rows.
old2="scope.launch { columnState.scrollToItem(row) }"
assert s.count(old2) in (0,1),("focus scroll",s.count(old2))
s=s.replace(old2,"scope.launch { columnState.animateScrollToItem(row) }")
# Preserve some scrollable bottom area so the final catalogue row can be
# brought fully into view rather than sitting against the screen edge.
old3="contentPadding = PaddingValues(top = 2.mpx, bottom = 10.mpx)"
assert s.count(old3) in (0,1),("column bottom padding",s.count(old3))
s=s.replace(old3,"contentPadding = PaddingValues(top = 2.mpx, bottom = 36.mpx)")
p.write_text(s,encoding="utf-8")
print("Catalogue navigation: all rows drawn, animated row scrolling, last row bottom padding.")
