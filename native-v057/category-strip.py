"""Keep the category shortcut visible in the Movies and Series carousel."""
from pathlib import Path

path = Path(
    "native-source/InterFlashTV-OwnTV/app/src/main/java/"
    "tv/own/owntv/features/shell/components/CinemaCategoryRows.kt"
)
source = path.read_text(encoding="utf-8")

start = source.index("                          tv.own.owntv.ui.stage.StageTool(\n")
end = source.index("\n                      }", start)
source = source[:start] + """                          var categoryFocused by remember { mutableStateOf(false) }
                          val stripWidth by androidx.compose.animation.core.animateDpAsState(
                              if (categoryFocused) 200.mpx else 104.mpx,
                              label = "Category strip width",
                          )
                          tv.own.owntv.ui.stage.StageTool(
                              text = if (categoryFocused) "Ver categoría" else "Ver",
                              icon = OwnTVIcon.LIST,
                              boxed = true,
                              modifier = Modifier.width(stripWidth).clipToBounds()
                                  .focusRequester(lowerCatalogueFocus)
                                  .onFocusChanged { categoryFocused = it.isFocused }
                                  .onPreviewKeyEvent { event ->
                                      if (event.type != KeyEventType.KeyDown) false
                                      else when (event.key) {
                                          Key.DirectionUp -> runCatching { firstFocus.requestFocus() }.getOrDefault(false)
                                          Key.DirectionDown -> true
                                          Key.DirectionRight, Key.Menu -> { onCategories(); true }
                                          else -> false
                                      }
                                  },
                              onClick = {
                                  if (titles.peek(startIndex) != null) {
                                      targetIndex = 0
                                      selectedIndex = 0
                                      runCatching { firstFocus.requestFocus() }
                                  }
                              },
                          )""" + source[end:]
# The artwork outline follows actual focus in the two single-row carousels.
source = source.replace(
    "                                            if (selected) {\n                                                val stroke",
    "                                            if (selected && (!cleanMovieCards || cardFocused)) {\n                                                val stroke",
    1,
)
source = source.replace("color = Color(0xFF9BEAFF),", "color = if (cleanMovieCards) Color.White else Color(0xFF9BEAFF),", 1)
if "selected && (!cleanMovieCards || cardFocused)" not in source:
    raise RuntimeError("The carousel focus outline could not be updated")
path.write_text(source, encoding="utf-8")
