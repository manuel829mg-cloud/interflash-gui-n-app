"""Place the compact category rail below the artwork in Movies and Series."""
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
source = source[:start] + source[end:]

# The artwork outline follows actual focus in the two single-row carousels.
source = source.replace(
    "                                            if (selected) {\n                                                val stroke",
    "                                            if (selected && (!cleanMovieCards || cardFocused)) {\n                                                val stroke",
    1,
)
source = source.replace("color = Color(0xFF9BEAFF),", "color = if (cleanMovieCards) Color.White else Color(0xFF9BEAFF),", 1)
if "selected && (!cleanMovieCards || cardFocused)" not in source:
    raise RuntimeError("The carousel focus outline could not be updated")

lazy_start = source.index("    CompositionLocalProvider(LocalBringIntoViewSpec provides fixedSlotScroll) {\n")
lazy_end = source.index("\n}\n", lazy_start)
layout = source[lazy_start:lazy_end]
if layout.count("modifier = modifier,") != 1:
    raise RuntimeError("Expected the carousel to own its layout modifier")
layout = layout.replace(
    "modifier = modifier,",
    "modifier = Modifier.fillMaxSize().padding(start = if (stripEntries.isEmpty()) 0.mpx else 42.mpx),",
    1,
)
source = source[:lazy_start] + """    Box(modifier) {
""" + "\n".join("    " + line if line else line for line in layout.splitlines()) + """
        if (stripEntries.isNotEmpty()) {
            CinemaCategoryRail(
                entries = stripEntries,
                railFocus = lowerCatalogueFocus,
                titleFocus = firstFocus,
                onSelect = onStripSelect,
                modifier = Modifier.align(Alignment.TopStart).fillMaxHeight().padding(top = 416.mpx).width(280.mpx),
            )
        }
    }""" + source[lazy_end:]

source += """
@Composable
private fun CinemaCategoryRail(
    entries: List<LiveCategoryEntry>,
    railFocus: FocusRequester,
    titleFocus: FocusRequester,
    onSelect: (LiveKey) -> Unit,
    modifier: Modifier = Modifier,
) {
    LazyColumn(
        modifier = modifier.focusRequester(railFocus).focusGroup(),
        contentPadding = PaddingValues(vertical = 8.mpx),
        verticalArrangement = Arrangement.spacedBy(4.mpx),
    ) {
        itemsIndexed(entries, key = { _, entry -> entry.item.key.toString() }) { index, entry ->
            var focused by remember { mutableStateOf(false) }
            val width by androidx.compose.animation.core.animateDpAsState(
                if (focused) 280.mpx else 40.mpx,
                label = "Ancho de la categoría",
            )
            Row(
                Modifier.width(width).height(40.mpx)
                    .clip(RoundedCornerShape(topEnd = 8.mpx, bottomEnd = 8.mpx))
                    .background(if (focused) Color(0xFF174F84) else Color(0xDD10243A))
                    .onFocusChanged { focused = it.isFocused }
                    .onPreviewKeyEvent { event ->
                        event.type == KeyEventType.KeyDown && when (event.key) {
                            Key.DirectionRight -> runCatching { titleFocus.requestFocus() }.getOrDefault(false)
                            Key.DirectionLeft -> true
                            Key.DirectionUp -> index == 0
                            Key.DirectionDown -> index == entries.lastIndex
                            else -> false
                        }
                    }
                    .clickable(onClickLabel = entry.label) { onSelect(entry.item.key) },
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Box(Modifier.width(40.mpx).fillMaxHeight(), contentAlignment = Alignment.Center) {
                    val name = (entry.item.title ?: entry.label).lowercase()
                    val logo = when {
                        name.contains("netflix") -> tv.own.owntv.R.drawable.if_brand_netflix
                        name.contains("disney channel") -> null
                        name.contains("disney") -> tv.own.owntv.R.drawable.if_brand_disney
                        name.contains("amazon") || name.contains("prime") -> tv.own.owntv.R.drawable.if_brand_prime
                        name.contains("hbo") || name.contains("max streaming") -> tv.own.owntv.R.drawable.if_brand_hbo
                        else -> null
                    }
                    if (logo != null) {
                        androidx.compose.foundation.Image(
                            painter = androidx.compose.ui.res.painterResource(logo),
                            contentDescription = null,
                            contentScale = androidx.compose.ui.layout.ContentScale.Fit,
                            modifier = Modifier.fillMaxSize().padding(1.mpx),
                        )
                    } else {
                        OwnTVIcon(entry.icon ?: OwnTVIcon.FOLDER, Color.White, Modifier.size(20.mpx))
                    }
                }
                if (focused) {
                    Text(
                        text = entry.label,
                        style = stageText(18, 700),
                        color = Color.White,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f),
                    )
                    entry.count?.let { count ->
                        Text(
                            text = tv.own.owntv.ui.components.formatCount(count),
                            style = stageText(16, 700),
                            color = Color.White,
                            maxLines = 1,
                            modifier = Modifier.padding(horizontal = 8.mpx),
                        )
                    }
                }
            }
        }
    }
}
"""
source = source.replace(
    "import androidx.compose.foundation.clickable",
    "import androidx.compose.foundation.clickable\nimport androidx.compose.foundation.focusGroup",
    1,
)
path.write_text(source, encoding="utf-8")
