
@Composable
internal fun MovieSelectionSheet(
    details: MediaDetailsUi,
    favorite: Boolean,
    onFavorite: () -> Unit,
    onPlay: () -> Unit,
    onExit: () -> Unit,
) {
    val watchFocus = remember { FocusRequester() }
    val scroll = rememberScrollState()
    val scope = rememberCoroutineScope()
    tv.own.owntv.ui.components.OwnTVPopup(onDismissRequest = onExit, stageLayout = true, stageScaled = false) {
        LaunchedEffect(Unit) { watchFocus.requestFocus() }
        Box(Modifier.fillMaxSize().background(Color(0xFF081526)).trapAllFocusExit().onKeyEvent { event ->
            when (event.key) {
                Key.Back -> { if (event.type == KeyEventType.KeyUp) onExit(); true }
                Key.DirectionDown, Key.DirectionUp -> {
                    if (event.type == KeyEventType.KeyDown) {
                        val distance = if (event.key == Key.DirectionDown) 220f else -220f
                        scope.launch { scroll.animateScrollBy(distance) }
                    }
                    true
                }
                else -> false
            }
        }) {
            details.backdropUrl?.let {
                AsyncImage(model = it, contentDescription = null, contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize())
            }
            Box(Modifier.fillMaxSize().background(Color(0xCD081526)))
            Row(Modifier.fillMaxSize().padding(68.mpx), horizontalArrangement = Arrangement.spacedBy(48.mpx)) {
                AsyncImage(model = details.posterUrl, contentDescription = null, contentScale = ContentScale.Fit,
                    modifier = Modifier.width(300.mpx).aspectRatio(2f / 3f))
                Column(Modifier.weight(1f)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(18.mpx)) {
                        tv.own.owntv.ui.stage.StageTool(text = stringResource(R.string.interflash_watch_now),
                            onClick = onPlay, modifier = Modifier.focusRequester(watchFocus), boxed = true)
                        tv.own.owntv.ui.stage.StageTool(
                            text = stringResource(if (favorite) R.string.content_remove_favourite else R.string.content_add_favourite),
                            icon = tv.own.owntv.ui.components.OwnTVIcon.FAVORITE, onClick = onFavorite, boxed = true)
                    }
                    Column(Modifier.verticalScroll(scroll).padding(top = 24.mpx), verticalArrangement = Arrangement.spacedBy(16.mpx)) {
                        Text(details.title, style = stageText(52, 800), color = StageColors.Text)
                        if (details.metaLine.isNotBlank()) Text(details.metaLine, style = stageText(24, 600), color = StageColors.ItemText)
                        if (details.genres.isNotEmpty()) Text(details.genres.joinToString(), style = stageText(22, 500), color = StageColors.ItemText)
                        details.plot?.let { Text(it, style = stageText(24, 400), color = StageColors.Text) }
                        if (details.cast.isNotEmpty()) {
                            DetailsLabel(stringResource(R.string.content_media_cast))
                            CastGrid(details.cast, allowExternalPhotos = true)
                            if (details.cast.any { it.profilePath?.startsWith("https://") == true }) {
                                Text(stringResource(R.string.interflash_cast_photo_credit), style = stageText(14, 400), color = StageColors.Muted)
                            }
                        }
                    }
                }
            }
        }
    }
}
