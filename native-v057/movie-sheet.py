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
            onExit = { sheetMovie = null },
        )
    }

""" + marker)
movies.write_text(s)
details = features / "shell/components/MediaDetailsScreen.kt"
details.write_text(details.read_text() + (Path(__file__).with_name("MovieSelectionSheet.kt.inc")).read_text())
for locale, title in [("values", "Watch now"), ("values-es", "Ver ahora")]:
    (main / "res" / locale / "strings_movie_sheet.xml").write_text(
        f'<resources><string name="interflash_watch_now">{title}</string></resources>\n'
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
    private val xtreamClient: tv.own.owntv.core.parser.XtreamClient,""")
marker = "    fun setCategoryQuery("
s = s.replace(marker, '''    suspend fun movieProviderInfo(movie: MovieEntity): org.json.JSONObject? {
        val id = movie.remoteId?.takeIf { it.isNotBlank() } ?: return null
        val source = sourceDao.getById(movie.sourceId) ?: return null
        if (source.type != tv.own.owntv.core.model.SourceType.XTREAM) return null
        return try {
            xtreamClient.vodInfo(source, id)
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
            plot = field("plot", "description", "overview") ?: movie.plot,
            year = field("releasedate", "release_date", "year")?.take(4)?.toIntOrNull() ?: movie.year ?: movie.parsedYear,
            durationSecs = seconds ?: movie.durationSecs,
        )
        val base = buildMovieDetails(enriched, cache, metadataMode.tmdbWins)
        val categories = field("genre", "genres")?.split(",", "/")?.map { it.trim() }?.filter { it.isNotEmpty() }.orEmpty()
        val providerCast = field("cast", "actors")?.split(",")?.map { it.trim() }?.filter { it.isNotEmpty() }
            ?.map { tv.own.owntv.core.metadata.CastMember(it) }.orEmpty()
        val sheetDetails = base.copy(
            plot = base.plot?.takeIf { it.isNotBlank() } ?: enriched.plot,
            genres = if (metadataMode.tmdbWins) base.genres.ifEmpty { categories } else categories.ifEmpty { base.genres },
            cast = base.cast.ifEmpty { providerCast },
        )
''' + marker, 1)
s = s.replace("details = buildMovieDetails(movie, cache, metadataMode.tmdbWins),", "details = sheetDetails,", 1)
movies.write_text(s)

# Register new provider field names and delimiters with the app's localization checker.
import subprocess
app = main.parents[2]
for token in ["null", "duration_secs", "plot", "description", "overview", "releasedate",
              "release_date", "year", "genre", "genres", "cast", "actors", ",", "/"]:
    subprocess.run(["python3", "tools/i18n/check_hardcoded_strings.py", "classify-safe",
                    "--path", str(movies.relative_to(app)), "--text", token,
                    "--category", "json"], cwd=app, check=True)

core_root = Path("native-source/OwnTV_Core-main")
for token in ["&vod_id=", "UTF-8", "get_vod_info", "info"]:
    subprocess.run(["python3", "tools/i18n/check_hardcoded_strings.py", "classify-safe",
                    "--path", str(client.relative_to(core_root)), "--text", token,
                    "--category", "protocol"], cwd=core_root, check=True)
