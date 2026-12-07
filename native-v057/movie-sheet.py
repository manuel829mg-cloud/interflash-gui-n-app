from pathlib import Path

main = Path("native-source/InterFlashTV-OwnTV/app/src/main")
features = main / "java/tv/own/owntv/features"
movies = features / "movies/MoviesScreen.kt"
s = movies.read_text()
old = "    val startMovie: (MovieEntity) -> Unit = { m ->"
assert s.count(old) == 1
s = s.replace(old, """    var sheetMovie by remember { mutableStateOf<MovieEntity?>(null) }
    val startMovie: (MovieEntity) -> Unit = { movie ->
        previewStopped = true
        vm.onMovieFocused(movie)
        sheetMovie = movie
    }
    val playMovie: (MovieEntity) -> Unit = { m ->""")
start = s.find("                            onAutoOpen = { item ->")
if start >= 0:
    end = s.index("                            onCategories =", start)
    s = s[:start] + "                            onAutoOpen = null,\n" + s[end:]
marker = "    // Windowed TMDB details popup"
assert s.count(marker) == 1
s = s.replace(marker, """    sheetMovie?.let { movie ->
        val cache = selectedMovieMeta?.takeIf { it.movieId == movie.id }?.cache
        tv.own.owntv.features.shell.components.MovieSelectionSheet(
            details = buildMovieDetails(movie, cache, metadataMode.tmdbWins),
            favorite = movie.id in favoriteIds,
            onFavorite = { vm.toggleFavorite(movie) },
            onPlay = { sheetMovie = null; playMovie(movie) },
            onExit = {
                sheetMovie = null
                scope.launch {
                    withFrameNanos { }
                    focusCurrentTitle()
                }
            },
        )
    }

""" + marker)
movies.write_text(s)
details = features / "shell/components/MediaDetailsScreen.kt"
details_source = details.read_text()
details_source = details_source.replace("private fun CastGrid(cast: List<tv.own.owntv.core.metadata.CastMember>) {",
    "private fun CastGrid(cast: List<tv.own.owntv.core.metadata.CastMember>, allowExternalPhotos: Boolean = false) {")
details_source = details_source.replace("val photo = tv.own.owntv.core.metadata.MetadataImages.profile(member.profilePath)",
    """val photo = if (allowExternalPhotos && member.profilePath?.startsWith("https://") == true) member.profilePath
                    else tv.own.owntv.core.metadata.MetadataImages.profile(member.profilePath)""")
details.write_text(details_source + (Path(__file__).with_name("MovieSelectionSheet.kt.inc")).read_text())
for locale in ("values", "values-es"):
    (main / "res" / locale / "strings_movie_sheet.xml").write_text(
        '<resources><string name="interflash_watch_now">Reproducir</string><string name="interflash_favorite">Favorito</string><string name="interflash_series_play">Reproducir %1$s</string><string name="interflash_series_resume">Continuar %1$s</string><string name="interflash_cast_photo_credit">TVmaze · tvmaze.com</string></resources>\n'
    )

core = Path("native-source/OwnTV_Core-main/core/src/main/java/tv/own/owntv/core")
client = core / "parser/XtreamClient.kt"
s = client.read_text()
marker = "    suspend fun getSeriesInfo("
assert marker in s
s = s.replace(marker, '''    suspend fun vodInfo(source: SourceEntity, id: String): org.json.JSONObject? {
        val extra = "&vod_id=" + URLEncoder.encode(id, "UTF-8")
        return http.get(api(source, "get_vod_info", extra), source.userAgent, maxAttempts = 2) { input ->
            org.json.JSONObject(input.bufferedReader(Charsets.UTF_8).readText()).optJSONObject("info")
        }
    }

''' + marker)
client.write_text(s)
viewmodel = features / "movies/MovieViewModel.kt"
s = viewmodel.read_text().replace("class MovieViewModel(", """class MovieViewModel(
    private val xtreamClient: tv.own.owntv.core.parser.XtreamClient,
    private val portraitHttp: tv.own.owntv.core.network.HttpClient,""")
marker = "    fun setCategoryQuery("
s = s.replace(marker, '''    suspend fun movieProviderInfo(movie: MovieEntity): org.json.JSONObject? {
        val source = sourceDao.getById(movie.sourceId) ?: return null
        val stream = android.net.Uri.parse(movie.streamUrl)
        val parts = stream.pathSegments
        val moviePath = parts.size >= 4 && parts[parts.size - 4] == "movie" &&
            stream.scheme in listOf("http", "https") && !stream.host.isNullOrBlank() && stream.userInfo == null
        val nativeSource = source.type == tv.own.owntv.core.model.SourceType.XTREAM
        if (!nativeSource && !moviePath) return null
        val streamId = if (moviePath) parts.last().substringBefore('.').takeIf { it.isNotEmpty() && it.all(Char::isDigit) } else null
        val id = if (nativeSource) movie.remoteId?.takeIf { it.isNotBlank() } ?: streamId else streamId
        if (id == null) return null
        val endpoint = if (nativeSource) source else {
            val server = stream.buildUpon().clearQuery().fragment(null).path(null)
            parts.dropLast(4).forEach { server.appendPath(it) }
            source.copy(url = server.build().toString(), username = parts[parts.size - 3], password = parts[parts.size - 2])
        }
        return try {
            xtreamClient.vodInfo(endpoint, id)
        } catch (cancel: kotlinx.coroutines.CancellationException) {
            throw cancel
        } catch (_: Exception) {
            null
        }
    }

    private val portraitCache = mutableMapOf<String, String?>()
    private val portraitMutex = kotlinx.coroutines.sync.Mutex()

    suspend fun movieCastPhotos(cast: List<tv.own.owntv.core.metadata.CastMember>, publish: (List<tv.own.owntv.core.metadata.CastMember>) -> Unit) {
        val resolved = cast.toMutableList()
        for ((index, member) in cast.withIndex()) {
            if (!member.profilePath.isNullOrBlank() || index >= 15) continue
            val name = member.name.trim()
            portraitMutex.lock()
            val url = try {
                if (!portraitCache.containsKey(name)) {
                    kotlinx.coroutines.delay(550)
                    val query = java.net.URLEncoder.encode(name, "UTF-8")
                    val response = portraitHttp.getText("https://api.tvmaze.com/search/people?q=" + query, "InterFlashTV/1.12")
                    val matches = org.json.JSONArray(response)
                    val people = (0 until matches.length()).mapNotNull { matches.optJSONObject(it)?.optJSONObject("person") }
                        .filter { it.optString("name").equals(name, ignoreCase = true) }
                    val photo = people.singleOrNull()?.optJSONObject("image")?.optString("medium")
                        ?.takeIf { it.startsWith("https://") }
                    if (portraitCache.size >= 500) portraitCache.clear()
                    portraitCache[name] = photo
                }
                portraitCache[name]
            } catch (cancel: kotlinx.coroutines.CancellationException) {
                throw cancel
            } catch (_: Exception) {
                null
            } finally {
                portraitMutex.unlock()
            }
            if (url != null) {
                resolved[index] = member.copy(profilePath = url)
                publish(resolved.toList())
            }
        }
    }

    suspend fun movieSheetMetadata(movie: MovieEntity, tmdbId: Int?): tv.own.owntv.core.database.entity.MetadataCacheEntity? {
        return try {
            if (tmdbId != null && tmdbId > 0) metadata.resolveKnownMovie(movie, tmdbId)
            else metadata.resolveMovie(movie)
        } catch (cancel: kotlinx.coroutines.CancellationException) {
            throw cancel
        } catch (_: Exception) {
            null
        }
    }

''' + marker)
viewmodel.write_text(s)
s = movies.read_text()
marker = "        tv.own.owntv.features.shell.components.MovieSelectionSheet("
s = s.replace(marker, '''        val provider by produceState<org.json.JSONObject?>(null, movie.id, movie.sourceId) {
            value = null
            value = vm.movieProviderInfo(movie)
        }
        fun field(vararg names: String): String? = names.firstNotNullOfOrNull { key ->
            (provider?.opt(key) as? String)?.trim()?.takeIf { it.isNotEmpty() && !it.equals("null", true) }
        }
        val seconds = provider?.optInt("duration_secs", 0)?.takeIf { it > 0 }
        val enriched = movie.copy(
            backdropUrl = provider?.optJSONArray("backdrop_path")?.optString(0)?.takeIf { it.isNotBlank() }
                ?: field("backdrop_path") ?: movie.backdropUrl,
            posterUrl = field("cover_big", "movie_image") ?: movie.posterUrl,
            rating = provider?.optDouble("rating")?.takeIf { it.isFinite() && it > 0 } ?: movie.rating,
            plot = field("plot", "description", "overview") ?: movie.plot,
            year = field("releasedate", "release_date", "year")?.take(4)?.toIntOrNull() ?: movie.year ?: movie.parsedYear,
            durationSecs = seconds ?: movie.durationSecs,
        )
        val providerTmdbId = provider?.optInt("tmdb_id", 0)?.takeIf { it > 0 }
        val sheetMeta by produceState(cache, movie.id, providerTmdbId) {
            value = vm.movieSheetMetadata(enriched, providerTmdbId) ?: cache
        }
        val base = buildMovieDetails(enriched, sheetMeta ?: cache, metadataMode.tmdbWins)
        val categories = field("genre", "genres")?.split(",", "/")?.map { it.trim() }?.filter { it.isNotEmpty() }.orEmpty()
        val providerCast = field("cast", "actors")?.split(",")?.map { it.trim() }?.filter { it.isNotEmpty() }
            ?.map { tv.own.owntv.core.metadata.CastMember(it) }.orEmpty()
        val originalCast = base.cast.ifEmpty { providerCast }
        val photographedCast by produceState(originalCast, movie.id, originalCast) {
            value = originalCast
            vm.movieCastPhotos(originalCast) { value = it }
        }
        val sheetDetails = base.copy(
            plot = base.plot?.takeIf { it.isNotBlank() } ?: enriched.plot,
            genres = if (metadataMode.tmdbWins) base.genres.ifEmpty { categories } else categories.ifEmpty { base.genres },
            cast = photographedCast,
        )
''' + marker, 1)
s = s.replace("details = buildMovieDetails(movie, cache, metadataMode.tmdbWins),", "details = sheetDetails,", 1)
movies.write_text(s)

# Focus a title after the remote menu (or the top navigation) changes sections.
# The title requesters are attached only once the destination catalogue has loaded.
shell = features / "shell/OwnTVShell.kt"
s = shell.read_text()
def replace_exact(old, new):
    global s
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new, 1)

replace_exact("    var vodEntry by remember { mutableStateOf<(() -> Boolean)?>(null) }",
    """    var vodEntry by remember { mutableStateOf<(() -> Boolean)?>(null) }
    var pendingVodFocus by remember { mutableStateOf<MainSection?>(null) }
    var vodFocusRequest by remember { mutableStateOf(0) }
    LaunchedEffect(selectedSection, pendingVodFocus, vodFocusRequest, playerMode) {
        val target = pendingVodFocus ?: return@LaunchedEffect
        if (selectedSection != target || playerMode == PlayerMode.FULLSCREEN) return@LaunchedEffect
        repeat(100) {
            kotlinx.coroutines.delay(100)
            if (vodEntry?.invoke() == true) {
                pendingVodFocus = null
                return@LaunchedEffect
            }
        }
        pendingVodFocus = null
    }""")
replace_exact("""        onSelectSection(section)
        // A shortcut may be fired""",
    """        onSelectSection(section)
        if (clientMode && section in listOf(MainSection.MOVIES, MainSection.SERIES)) {
            pendingVodFocus = section
            vodFocusRequest++
            return@openSection
        }
        pendingVodFocus = null
        // A shortcut may be fired""")
replace_exact("    val openShortcutSection: (MainSection) -> Unit = openSection@{ section ->",
    """    val openShortcutSection: (MainSection) -> Unit = openSection@{ section ->
        pendingVodFocus = null""")
replace_exact("""          val selectFromNav: (MainSection) -> Unit = select@{ section ->
              if (clientMode""",
    """          val selectFromNav: (MainSection) -> Unit = select@{ section ->
              pendingVodFocus = null
              if (clientMode""")
replace_exact("""              onSelectSection(section)
          }
          // Audio Mode""",
    """              onSelectSection(section)
              if (clientMode && section in listOf(MainSection.MOVIES, MainSection.SERIES)) {
                  pendingVodFocus = section
                  vodFocusRequest++
              }
          }
          // Audio Mode""")
shell.write_text(s)

# The Series page already places playback and favourite below its synopsis.
series = features / "series/SeriesScreen.kt"
s = series.read_text()
replace_exact("text = stringResource(if (targetProgress != null) R.string.content_resume_episode else R.string.content_play_episode, code),",
    "text = stringResource(if (targetProgress != null) R.string.interflash_series_resume else R.string.interflash_series_play, code),")
replace_exact("text = stringResource(if (favourite) R.string.content_favorited else R.string.content_favorite),",
    "text = stringResource(R.string.interflash_favorite),")
series.write_text(s)

# The movie sheet is a popup, not a separate player. Do not leave its opener latched
# until focus moves: a popup can close without emitting a focus-loss event.
rows = features / "shell/components/CinemaCategoryRows.kt"
s = rows.read_text()
old = "    fallbackInfo: ((T) -> VodTitleInfo)? = null,"
assert s.count(old) == 1
s = s.replace(old, old + "\n    opensMovieSheet: Boolean = false,")
old = "                                                openCurrent(item)"
assert s.count(old) == 1
s = s.replace(old, """                                                try {
                                                    openCurrent(item)
                                                } finally {
                                                    if (opensMovieSheet) opening = false
                                                }""")
rows.write_text(s)
s = movies.read_text()
old = "                            fallbackInfo = { movie -> movieTitleInfo(movie, null, metadataMode.tmdbWins) },"
assert s.count(old) == 1
movies.write_text(s.replace(old, old + "\n                            opensMovieSheet = true,"))

# Register new provider field names and delimiters with the app's localization checker.
import subprocess
app = main.parents[2]
for token in ["backdrop_path", "cover_big", "movie_image", "rating", "null", "duration_secs", "plot", "description", "overview", "releasedate", "tmdb_id",
              "release_date", "year", "genre", "genres", "cast", "actors", ",", "/"]:
    subprocess.run(["python3", "tools/i18n/check_hardcoded_strings.py", "classify-safe",
                    "--path", str(movies.relative_to(app)), "--text", token,
                    "--category", "json"], cwd=app, check=True)

core_root = Path("native-source/OwnTV_Core-main")
for token in ["&vod_id=", "UTF-8", "get_vod_info", "info"]:
    subprocess.run(["python3", "tools/i18n/check_hardcoded_strings.py", "classify-safe",
                    "--path", str(client.relative_to(core_root)), "--text", token,
                    "--category", "protocol"], cwd=core_root, check=True)

for token in ["movie", "http", "https"]:
    subprocess.run(["python3", "tools/i18n/check_hardcoded_strings.py", "classify-safe", "--path", str(viewmodel.relative_to(app)), "--text", token, "--category", "protocol"], cwd=app, check=True)

import runpy
checker = runpy.run_path(str(app / "tools/i18n/check_hardcoded_strings.py"))
inventory = checker["_inventory"]()
for path, tokens in [
    (viewmodel, ["UTF-8", "https://api.tvmaze.com/search/people?q=", "InterFlashTV/1.12", "person", "name", "image", "medium", "https://"]),
    (details, ["https://"]),
]:
    relative = str(path.relative_to(app))
    for token in tokens:
        if (relative, checker["_normalize"](token)) in inventory:
            subprocess.run(["python3", "tools/i18n/check_hardcoded_strings.py", "classify-safe",
                            "--path", relative, "--text", token, "--category", "technical"], cwd=app, check=True)

# The build runner already supplies the JDK. Avoid fetching a redundant toolchain resolver.
for settings in (app / "settings.gradle.kts", core_root / "settings.gradle.kts"):
    settings.write_text("".join(line for line in settings.read_text().splitlines(keepends=True)
                                if "org.gradle.toolchains.foojay-resolver-convention" not in line))
