"""Show the full category strip in the Movies and Series carousel."""
from pathlib import Path

path = Path(
    "native-source/InterFlashTV-OwnTV/app/src/main/java/"
    "tv/own/owntv/features/shell/components/CinemaCategoryRows.kt"
)
source = path.read_text(encoding="utf-8")

features = path.parents[2]
for section, screen in (("movies", "MoviesScreen"), ("series", "SeriesScreen")):
    screen_path = features / section / f"{screen}.kt"
    code = screen_path.read_text(encoding="utf-8")
    start = code.index("CinemaCategoryRows(")
    start = code.index("categories =", start)
    code = code[:start] + """stripEntries = categoryEntries,
                            onStripSelect = { key ->
                                vm.select(key)
                                restoreCatalogueFocus = true
                            },
                            categories =""" + code[start + len("categories ="):]
    screen_path.write_text(code, encoding="utf-8")

source = source.replace(
    "    onCategories: () -> Unit,",
    """    onCategories: () -> Unit,
    stripEntries: List<LiveCategoryEntry> = emptyList(),
    onStripSelect: (LiveKey) -> Unit = {},""",
    1,
)
start = source.index("                          tv.own.owntv.ui.stage.StageTool(\n")
end = source.index("\n                      }", start)
source = source[:start] + """                          if (stripEntries.isNotEmpty()) {
                              CategoryThumbnailStrip(
                                  entries = stripEntries,
                                  artwork = if (placeholder == OwnTVIcon.SERIES)
                                      tv.own.owntv.R.drawable.if_menu_icon_series
                                  else tv.own.owntv.R.drawable.if_menu_icon_movies,
                                  stripFocus = lowerCatalogueFocus,
                                  titleFocus = firstFocus,
                                  onSelect = onStripSelect,
                              )
                          }""" + source[end:]

source += """
@Composable
private fun CategoryThumbnailStrip(
    entries: List<LiveCategoryEntry>,
    artwork: Int,
    stripFocus: FocusRequester,
    titleFocus: FocusRequester,
    onSelect: (LiveKey) -> Unit,
) {
    var focusedKey by remember { mutableStateOf<LiveKey?>(null) }
    val active = entries.firstOrNull { it.item.key == focusedKey }
    val colors = remember {
        listOf(Color(0xFF6A3287), Color(0xFF174F84), Color(0xFF94395C), Color(0xFF11665C))
    }
    Column(Modifier.fillMaxWidth()) {
        Row(
            Modifier.fillMaxWidth().height(42.mpx),
            verticalAlignment = Alignment.Bottom,
        ) {
            entries.forEachIndexed { index, entry ->
                key(entry.item.key) {
                    val focused = focusedKey == entry.item.key
                    val height by androidx.compose.animation.core.animateDpAsState(
                        if (focused) 42.mpx else 19.mpx,
                        label = "Category thumbnail",
                    )
                    val shape = RoundedCornerShape(5.mpx)
                    Box(
                        Modifier.weight(if (focused) 3f else 1f)
                            .height(height)
                            .padding(horizontal = 1.mpx)
                            .clip(shape)
                            .background(colors[index % colors.size])
                            .then(if (focused) Modifier.border(2.mpx, Color.White, shape) else Modifier)
                            .then(if (index == 0) Modifier.focusRequester(stripFocus) else Modifier)
                            .onFocusChanged { state ->
                                if (state.isFocused) focusedKey = entry.item.key
                                else if (focusedKey == entry.item.key) focusedKey = null
                            }
                            .onPreviewKeyEvent { event ->
                                event.type == KeyEventType.KeyDown && when (event.key) {
                                    Key.DirectionUp -> runCatching { titleFocus.requestFocus() }.getOrDefault(false)
                                    Key.DirectionDown -> true
                                    Key.DirectionLeft -> index == 0
                                    Key.DirectionRight -> index == entries.lastIndex
                                    else -> false
                                }
                            }
                            .clickable(onClickLabel = entry.label) { onSelect(entry.item.key) },
                    ) {
                        androidx.compose.foundation.Image(
                            painter = androidx.compose.ui.res.painterResource(artwork),
                            contentDescription = entry.label,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.fillMaxSize(),
                            alpha = if (focused) 1f else 0.72f,
                        )
                    }
                }
            }
        }
        Box(Modifier.fillMaxWidth().height(30.mpx), contentAlignment = Alignment.CenterStart) {
            if (active != null) {
                val count = active.count
                Text(
                    if (count == null) active.label else "${active.label}  ·  $count",
                    style = stageText(22, 700),
                    color = Color.White,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}
"""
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
