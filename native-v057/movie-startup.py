"""Let slow movies open and complete a bounded MPV to ExoPlayer recovery."""
from pathlib import Path

root = Path("native-source/OwnTV_Core-main/player-core/src")
player = root / "main/java/tv/own/owntv/player"


def edit(path, old, new, count=1):
    source = path.read_text()
    assert source.count(old) == count, (path, old, source.count(old))
    path.write_text(source.replace(old, new))


own = player / "OwnTVPlayer.kt"
# hardReset increments loadGeneration. Capturing it before that increment always
# cancels the deferred Exo start, leaving the buffering UI with no active engine.
edit(own, """        if (mpvStuck) {
            hardReset()
""", """        if (mpvStuck) {
            hardReset()
            val resetGen = loadGeneration
""")
edit(own, """                delay(CORE_RESET_SETTLE_MS)
                if (gen != loadGeneration) return@launch // superseded (user zapped/backed out meanwhile)
""", """                delay(CORE_RESET_SETTLE_MS)
                if (resetGen != loadGeneration) return@launch // superseded (user zapped/backed out meanwhile)
""")
edit(own, """                    delay(SURFACE_HANDOFF_MS) // let mpv's MediaCodec release — a busy decoder would fail Exo instantly
                    val s = attachedSurface ?: return@launch""",
    """                    delay(SURFACE_HANDOFF_MS) // let mpv's MediaCodec release — a busy decoder would fail Exo instantly
                    if (gen != loadGeneration) return@launch
                    val s = attachedSurface ?: return@launch""")
edit(own, """                        triedOpenReset = item.triedOpenReset,
""", """                        triedOpenReset = item.triedOpenReset,
                        movieStartup = !item.archiveThisItem && currentEpisodeNumber == null && !startPaused,
""")
edit(own, """                            hardReset()
                            if (url != null) {
                                delay(CORE_RESET_SETTLE_MS) // let the fresh mpv core + recreated surface settle
""", """                            hardReset()
                            val resetGen = loadGeneration
                            if (url != null) {
                                delay(CORE_RESET_SETTLE_MS) // let the fresh mpv core + recreated surface settle
                                if (resetGen != loadGeneration) return@launch
""", count=2)
edit(own, "                            item.triedOpenReset = true\n",
    """                            if (tick.movieStartup && fallbackToExoVod(PlaybackFailure.MpvOpenDecode, mpvStuck = true))
                                return@launch
                            item.triedOpenReset = true
""")
edit(own, """                                android.util.Log.w(TAG, "watchdog — archive froze twice on mpv, handing to ExoPlayer")
                            }
                            return@launch
""", """                                android.util.Log.w(TAG, "watchdog — archive froze twice on mpv, handing to ExoPlayer")
                            } else if (!item.archiveThisItem && currentEpisodeNumber == null) {
                                triggerHardReset()
                            }
                            return@launch
""")
edit(own, """                            _error.value = vodErrorMessage(PlaybackFailure.NotStreaming)
""", """                            if (!item.archiveThisItem && currentEpisodeNumber == null &&
                                fallbackToExoVod(PlaybackFailure.NotStreaming, mpvStuck = true)) return@launch
                            _error.value = vodErrorMessage(PlaybackFailure.NotStreaming)
""")
edit(own, "        engine.hwDecodingEnabled = hwDecoding\n",
    "        engine.hwDecodingEnabled = hwDecoding\n        engine.movieStartup = !item.archiveThisItem && currentEpisodeNumber == null\n")

watch = player / "FilmWatchdog.kt"
edit(watch, "        val triedOpenReset: Boolean,\n", "        val triedOpenReset: Boolean,\n        val movieStartup: Boolean = false,\n")
edit(watch, "            if (!t.playing || t.buffering) { stillSince = 0L; return Step.WAIT }",
    """            if (t.movieStartup && t.buffering && t.elapsedMs > 40_000L)
                return if (!t.triedFrozenReset) Step.FROZEN_RESET else Step.FROZEN_AGAIN
            if (!t.playing || t.buffering) { stillSince = 0L; return Step.WAIT }""")
edit(watch, """        if (!t.fileLoaded && t.elapsedMs > 10_000) return if (!t.triedOpenReset) Step.OPEN_RESET else Step.OPEN_AGAIN
        if (t.fileLoaded && t.elapsedMs > 6_000 && t.decoderHadTime && !bitrateKnown()) return Step.LOADED_NO_METADATA
        if (t.fileLoaded && t.elapsedMs > 7_000 && t.decoderHadTime) return Step.NO_FRAME""",
    """        val openBudget = if (t.movieStartup) 12_000L else 10_000L
        val metadataBudget = if (t.movieStartup) 30_000L else 6_000L
        val decodeBudget = if (t.movieStartup) 35_000L else 7_000L
        if (!t.fileLoaded && t.elapsedMs > openBudget) return if (!t.triedOpenReset) Step.OPEN_RESET else Step.OPEN_AGAIN
        if (t.fileLoaded && t.elapsedMs > metadataBudget && t.decoderHadTime && !bitrateKnown()) return Step.LOADED_NO_METADATA
        if (t.fileLoaded && t.elapsedMs > decodeBudget && t.decoderHadTime) return Step.NO_FRAME""")

exo = player / "ExoSubtitleEngine.kt"
edit(exo, """    private fun noVideoTimeoutMs(): Long =
        if (softwarePreferred) NO_VIDEO_TIMEOUT_SOFTWARE_MS else NO_VIDEO_TIMEOUT_MS""",
    """    var movieStartup: Boolean = false

    private fun noVideoTimeoutMs(): Long =
        if (movieStartup) {
            if (softwarePreferred) 45_000L else 35_000L
        } else if (softwarePreferred) NO_VIDEO_TIMEOUT_SOFTWARE_MS else NO_VIDEO_TIMEOUT_MS""")

test = root / "test/java/tv/own/owntv/player/FilmWatchdogTest.kt"
edit(test, "    @Test\n    fun `nothing fires early`()",
    """    @Test
    fun `movies have time to open but still recover when stuck`() = runBlocking {
        val slow = tick(elapsedMs = 11_000).copy(movieStartup = true)
        assertEquals(Step.WAIT, FilmWatchdog().step(slow, noBitrate))
        assertEquals(Step.OPEN_RESET, FilmWatchdog().step(slow.copy(elapsedMs = 12_001), noBitrate))
        assertEquals(Step.OPEN_AGAIN, FilmWatchdog().step(slow.copy(elapsedMs = 12_001, triedOpenReset = true), noBitrate))
        val stuck = tick(elapsedMs = 40_001, heightPx = 720, buffering = true).copy(movieStartup = true)
        assertEquals(Step.FROZEN_RESET, FilmWatchdog().step(stuck, bitrate))
        assertEquals(Step.FROZEN_AGAIN, FilmWatchdog().step(stuck.copy(triedFrozenReset = true), bitrate))
    }

    @Test
    fun `nothing fires early`()""")

edit(own, "    private fun MPVLib.applyProbeProfile(url: String) {",
    """    private fun movieBufferSeconds(setting: Int): Int {
        if (setting > 0 || isLiveContent || item.archiveThisItem || currentEpisodeNumber != null) return setting
        return maxOf(45, playerBudget?.cacheSecs?.toIntOrNull() ?: 0)
    }

    private fun MPVLib.applyProbeProfile(url: String) {""")
edit(own, "filmBufferSecs = film?.vodBufferSecs ?: 0,", "filmBufferSecs = movieBufferSeconds(film?.vodBufferSecs ?: 0),")
edit(own, "            engine.filmBufferSecs = it.vodBufferSecs\n", "")
edit(own, "        engine.qualityCap = qualityCap()",
    """        engine.filmBufferSecs = movieBufferSeconds(playbackSettings.value?.vodBufferSecs ?: 0)
        engine.qualityCap = qualityCap()""")
edit(own, "        val userSecs = playbackSettings.value?.vodBufferSecs ?: 0",
    "        val userSecs = movieBufferSeconds(playbackSettings.value?.vodBufferSecs ?: 0)")

edit(exo, "NetworkBuild(filmBufferSecs, filmTimeoutSecs, filmTargetBytes())",
    "NetworkBuild(filmBufferSecs, filmTimeoutSecs, filmTargetBytes(), movieStartup)")
edit(exo, "val targetBytes: Int)", "val targetBytes: Int, val movie: Boolean = false)")
edit(exo, "        val minBufferMs = (maxBufferMs / 2).coerceIn(15_000, maxBufferMs)",
    """        val minBufferMs = (maxBufferMs / 2).coerceIn(minOf(15_000, maxBufferMs), maxBufferMs)
        val startupMs = if (movieStartup) 1_250 else 2_500""")
edit(exo, ".setBufferDurationsMs(minBufferMs, maxBufferMs, 2_500, 5_000)",
    ".setBufferDurationsMs(minBufferMs, maxBufferMs, startupMs, 5_000)")
