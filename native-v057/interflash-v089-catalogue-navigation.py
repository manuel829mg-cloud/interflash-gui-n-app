#!/usr/bin/env python3
"""Fix catalogue vertical focus navigation and stop hiding partially visible rows."""
from pathlib import Path
p=Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
s=p.read_text(encoding="utf-8")
# catalogue-v061.py already removed the obsolete visibility filter.
# Verify that it remains absent instead of trying to remove it twice.
assert "Column(Modifier.drawWithContent" not in s, "obsolete row visibility filter remains"
assert "            Column {" in s, "expected catalogue row container missing"
# On moving between rows, scroll before requesting focus. The selected card
# should remain attached, and subsequent rows should not disappear.
old="columnState.scrollToItem(nextRow)"
assert s.count(old) == 1,("row navigation",s.count(old))
s=s.replace(old,"columnState.animateScrollToItem(nextRow)")
# Keep selected item fully visible when it gets focus, without moving rows.
old2="scope.launch { columnState.scrollToItem(row) }"
assert s.count(old2) == 1,("focus scroll",s.count(old2))
s=s.replace(old2,"scope.launch { columnState.animateScrollToItem(row) }")
# Preserve some scrollable bottom area so the final catalogue row can be
# brought fully into view rather than sitting against the screen edge.
old3="contentPadding = PaddingValues(top = 0.mpx, bottom = 0.mpx)"
assert s.count(old3) == 1,("column bottom padding",s.count(old3))
s=s.replace(old3,"contentPadding = PaddingValues(top = 0.mpx, bottom = 36.mpx)")
p.write_text(s,encoding="utf-8")
print("Catalogue navigation: all rows drawn, animated row scrolling, last row bottom padding.")
