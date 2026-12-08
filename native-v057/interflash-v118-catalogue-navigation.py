"""Keep the Movies and Series carousel on available titles when wrapping left."""
from pathlib import Path

components = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components")
path = components / "CinemaCategoryRows.kt"
source = path.read_text(encoding="utf-8")


def replace_once(old: str, new: str) -> None:
    global source
    if source.count(old) != 1:
        raise RuntimeError(f"Expected one carousel match: {old}")
    source = source.replace(old, new, 1)


replace_once(
    """            LaunchedEffect(boundedTarget, targetItem) {
                if (targetItem != null) selectedIndex = boundedTarget
            }""",
    """            var displayedTitle by remember(category.item.key) { mutableStateOf<T?>(null) }
            LaunchedEffect(boundedTarget, targetItem) {
                if (targetItem != null) {
                    displayedTitle = targetItem
                    selectedIndex = boundedTarget
                }
            }""",
)
replace_once(
    "                                                    targetIndex = (boundedTarget + (if (event.key == Key.DirectionRight) 1 else -1) + displayCount) % displayCount",
    """                                                    if (event.key == Key.DirectionLeft && cleanMovieCards) {
                                                        val snapshot = titles.itemSnapshotList
                                                        val lastLoaded = minOf(
                                                            rowCount - 1,
                                                            snapshot.placeholdersBefore + snapshot.items.lastIndex - startIndex,
                                                        )
                                                        val lastAvailable = if (moreMovies.isNotEmpty()) displayCount - 1 else lastLoaded
                                                        // The total includes unloaded placeholders. At the left edge,
                                                        // wrap to a real title in the loaded window, not the far end.
                                                        targetIndex = when {
                                                            boundedTarget > 0 && targetItem != null -> boundedTarget - 1
                                                            boundedTarget == 0 && lastAvailable > 0 -> lastAvailable
                                                            else -> selectedIndex
                                                        }
                                                    } else {
                                                        targetIndex = (boundedTarget + (if (event.key == Key.DirectionRight) 1 else -1) + displayCount) % displayCount
                                                    }""",
)
replace_once(
    """                            val entry = if (next < rowCount) titles[startIndex + next] else moreMovies.getOrNull(next - rowCount)
                            val art = entry?.let(poster)""",
    """                            val entry = if (next < rowCount) titles.peek(startIndex + next) else moreMovies.getOrNull(next - rowCount)
                            val loadedArt = entry?.let(poster)
                            var savedArt by remember(category.item.key, next) { mutableStateOf<String?>(null) }
                            if (loadedArt != null && loadedArt != savedArt) SideEffect { savedArt = loadedArt }
                            val art = loadedArt ?: savedArt""",
)
replace_once(
    "                            val item = (if (sourceIndex < rowCount) titles[startIndex + sourceIndex]",
    """                            val item = (if (sourceIndex < rowCount) {
                                if (cleanMovieCards) titles.peek(startIndex + sourceIndex) else titles[startIndex + sourceIndex]
                            }""",
)
replace_once(
    "else moreMovies.getOrNull(sourceIndex - rowCount)) ?: continue",
    """else moreMovies.getOrNull(sourceIndex - rowCount))
                                ?: displayedTitle?.takeIf { cleanMovieCards && index == 0 }
                                ?: continue""",
)
path.write_text(source, encoding="utf-8")
