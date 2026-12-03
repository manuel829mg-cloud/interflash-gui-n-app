#!/usr/bin/env python3
"""v1.03: dense depth wall, focused movie details and preferred category order."""
from pathlib import Path

features = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features")

def replace(s, old, new):
    assert s.count(old) == 1, (old, s.count(old))
    return s.replace(old, new, 1)

p = features / "shell/components/CinemaCategoryRows.kt"
s = p.read_text()
s = replace(s, "import kotlinx.coroutines.flow.Flow", "import kotlinx.coroutines.flow.Flow\nimport kotlinx.coroutines.flow.collect")
s = replace(s, "    fillSparseMovieRows: Boolean = false,",
    "    fillSparseMovieRows: Boolean = false,\n    fallbackInfo: ((T) -> VodTitleInfo)? = null,")
s = replace(s, "            fun requester(index: Int) = rowRequester(row, index)\n            Column {",
    """            fun requester(index: Int) = rowRequester(row, index)
            val leadItem = if (selectedIndex < rowCount) titles.peek(startIndex + selectedIndex)
                else moreMovies.getOrNull(selectedIndex - rowCount)
            val leadId = leadItem?.let(itemId)
            val leadInfo = if (fallbackInfo != null && leadItem != null) {
                if (infoId == leadId && info != null) info else fallbackInfo(leadItem)
            } else if (infoId == activeId) info else null
            val focusCallback by rememberUpdatedState(onFocus)
            LaunchedEffect(leadId, activeRow) {
                if (fallbackInfo != null && activeRow == row && leadItem != null) {
                    activeId = itemId(leadItem)
                    activeTitle = title(leadItem)
                    focusCallback(leadItem)
                }
            }
            Box(Modifier.fillMaxWidth().heightIn(min = if (cleanMovieCards) 980.mpx else 0.mpx)) {
                if (cleanMovieCards && displayCount > 1) {
                    // The background owns independent row positions; only one row animates at a time.
                    // collect (not collectLatest) finishes the current cascade before accepting a newer target.
                    val wallIndices = remember(displayCount) { List(5) { mutableIntStateOf(selectedIndex) } }
                    val wallMotion = remember(displayCount) { List(5) { androidx.compose.animation.core.Animatable(0f) } }
                    LaunchedEffect(displayCount) {
                        snapshotFlow { selectedIndex }.collect { target ->
                            for (band in 0 until 5) {
                                val oldIndex = wallIndices[band].intValue
                                if (oldIndex == target) continue
                                val forward = (target - oldIndex + displayCount) % displayCount
                                val direction = if (forward <= displayCount / 2) -1f else 1f
                                wallMotion[band].snapTo(0f)
                                wallMotion[band].animateTo(direction, androidx.compose.animation.core.tween(240))
                                wallIndices[band].intValue = target
                                wallMotion[band].snapTo(0f)
                            }
                        }
                    }
                    BoxWithConstraints(Modifier.matchParentSize().clipToBounds()) {
                        val tileWidth = maxWidth / 14
                        val tileHeight = maxHeight / 5
                        val slots = minOf(70, displayCount - 1)
                        for (depth in slots downTo 1) {
                            val band = (depth - 1) / 14
                            val lane = (depth - 1) % 14
                            val next = (wallIndices[band].intValue + depth) % displayCount
                            val entry = if (next < rowCount) titles[startIndex + next] else moreMovies.getOrNull(next - rowCount)
                            val art = entry?.let(poster)
                            if (art != null) {
                                val distance = (4 - band) / 4f
                                val request = ImageRequest.Builder(context).data(art).size(160, 240).build()
                                AsyncImage(model = request, contentDescription = null, contentScale = ContentScale.Crop,
                                    modifier = Modifier.size(tileWidth * 0.98f, tileHeight * 0.98f)
                                        .graphicsLayer {
                                            val offset = wallMotion[band].value
                                            val travel = kotlin.math.abs(offset)
                                            translationX = tileWidth.toPx() * (lane + offset)
                                            translationY = tileHeight.toPx() * (band - travel * 0.07f)
                                            scaleX = (0.92f - distance * 0.24f) * (1f - travel * 0.08f)
                                            scaleY = scaleX
                                            cameraDistance = 24f * density
                                            rotationY = (lane - 6.5f) * 3.2f + offset * 12f
                                            alpha = (0.15f - distance * 0.07f)
                                        }.clip(RoundedCornerShape(5.mpx)))
                            }
                        }
                    }
                }
                Column {""")
start = s.index("                      if (cleanMovieCards && displayCount > 1) {", s.index("height(380.mpx)"))
end = s.index("                      Row(Modifier.fillMaxWidth()", start)
s = s[:start] + s[end:]
s = replace(s, "                        Text(if (infoId == activeId && info != null) info.title else activeTitle,",
    "                        Text(leadInfo?.title ?: activeTitle,")
s = replace(s, """                        if (infoId == activeId && info != null) {
                            VodMeta(listOfNotNull(info.year?.toString(), info.genres.takeIf { it.isNotEmpty() }?.joinToString(), info.runtimeSecs?.let { vodRuntime(it) }), info.rating, info.tags, 20)
                            info.plot?.let""",
    """                        if (leadInfo != null) {
                            VodMeta(listOfNotNull(leadInfo.year?.toString(), leadInfo.genres.takeIf { it.isNotEmpty() }?.joinToString(), leadInfo.runtimeSecs?.let { vodRuntime(it) }), leadInfo.rating, leadInfo.tags, 20)
                            leadInfo.plot?.let""")
# Keep the detail panel transparent (no blue strip behind the title or description).
assert "Column(Modifier.weight(1f).padding(horizontal = 20.mpx, vertical = 12.mpx)) {" in s
s = replace(s, "style = stageText(30, 700), color = StageColors.Text,", "style = stageText(30, 700), color = Color.White,")
s = replace(s, """            }
        }
    }
    }
}


/** Movie-only""", """                }
            }
        }
    }
    }
}


/** Movie-only""")
s = replace(s, "onError = { useOriginal = true }, modifier = Modifier.fillMaxSize())",
    """onError = { useOriginal = true }, modifier = Modifier.fillMaxSize().then(
                                                if (selected && cleanMovieCards) {
                                                    val arrival = remember(itemId(item)) { androidx.compose.animation.core.Animatable(0.72f) }
                                                    LaunchedEffect(itemId(item)) { arrival.animateTo(1f, androidx.compose.animation.core.tween(420)) }
                                                    Modifier.graphicsLayer {
                                                        scaleX = arrival.value
                                                        scaleY = arrival.value
                                                        translationX = (1f - arrival.value) * 110.mpx.toPx()
                                                        alpha = arrival.value
                                                    }
                                                } else Modifier
                                            ))""")
assert s.count("fun requester(index: Int) = rowRequester(row, index)") == 1
s = s.replace(".focusRequester(requester(index))", ".focusRequester(rowRequester(row, index))")
assert ".focusRequester(rowRequester(row, index))" in s
assert "Color(0xD9071D36)" not in s
assert "wallIndices[band].intValue = target" in s and "wallMotion[band].animateTo(direction" in s
p.write_text(s)

p = features / "movies/MoviesScreen.kt"
s = p.read_text()
s = replace(s, "                            info = titleInfo, infoId = selectedMovie?.id,",
    """                            info = titleInfo, infoId = selectedMovie?.id,
                            fallbackInfo = { movie -> movieTitleInfo(movie, null, metadataMode.tmdbWins) },""")
s = s.replace("meta?.overview ?: providerPlot", "meta?.overview?.takeIf { it.isNotBlank() } ?: providerPlot")
s = s.replace("providerPlot ?: meta?.overview,", "providerPlot ?: meta?.overview?.takeIf { it.isNotBlank() },")
p.write_text(s)

# Preserve original indices used by selectedIndex, focus, and onSelect; reorder only
# the visible VOD category sheet, not Live TV or the provider's stored folders.
p = features / "live/LiveStage.kt"
s = p.read_text()
s = replace(s, "        if (q.isEmpty()) entries.indices.toList() else entries.indices.filter { entries[it].label.contains(q, ignoreCase = true) }",
    """        val matching = if (q.isEmpty()) entries.indices.toList() else entries.indices.filter { entries[it].label.contains(q, ignoreCase = true) }
        if (entries.any { it.vodArtwork != null }) matching.sortedBy { index ->
            val name = (entries[index].item.title ?: entries[index].label).lowercase()
            when {
                name.contains("netflix") -> 0
                name.contains("hbo") || name.contains("max streaming") -> 1
                name.contains("disney") -> 2
                name.contains("amazon") || name.contains("prime") -> 3
                else -> 4
            }
        } else matching""")
p.write_text(s)
print("v1.03: full-width cover wall, animated lead, movie detail fallback, preferred VOD category order")
