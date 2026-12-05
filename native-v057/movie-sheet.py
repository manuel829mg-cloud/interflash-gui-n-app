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
