#!/usr/bin/env python3
"""v0.96: premium blue catalogue and prefer Latin American Spanish tracks.

Never change cover sizes, rows, category names, navigation, source media or playback engine.
Language preference selects only tracks provided by the stream. Keep user track choices.
"""
from pathlib import Path
root = Path("native-source")
app = root / "InterFlashTV-OwnTV/app"
base = app / "src/main/java/tv/own/owntv/features"
core = root / "OwnTV_Core-main"
files = {}

def edit(p, before, after, label, n=1):
    src = files.get(p, p.read_text(encoding="utf-8"))
    got = src.count(before)
    if got != n: raise RuntimeError(f"{label}: wanted {n} matches; saw {got} in {p}")
    files[p] = src.replace(before, after)

rows = base / "shell/components/CinemaCategoryRows.kt"
series = base / "series/SeriesScreen.kt"
rail = base / "shell/components/StageRail.kt"
vector = app / "src/main/res/drawable/interflash_cinema_background.xml"
lang = core / "core/src/main/java/tv/own/owntv/core/player/TrackLanguages.kt"
mpv = core / "player-core/src/main/java/tv/own/owntv/player/OwnTVPlayer.kt"
exo = core / "player-core/src/main/java/tv/own/owntv/player/ExoSubtitleEngine.kt"
live = core / "player-core/src/main/java/tv/own/owntv/player/LivePreviewEngine.kt"

edit(rows, "listOf(Color(0xFF050B14), Color(0xFF0C1A2B), Color(0xFF060D17))",
     "listOf(Color(0xFF020B18), Color(0xFF0C2A4A), Color(0xFF030D1D))", "premium blue gradient")
edit(rows, "modifier = Modifier.fillMaxSize(), alpha = 0.22f)",
     "modifier = Modifier.fillMaxSize(), alpha = 0.17f)", "film reel opacity")
edit(rows, "Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.20f)))",
     "Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.06f)))", "lighter background wash")
edit(rows, "color = Color(0xFFF8FAFF),",
     "color = Color(0xFF9BEAFF),", "single premium cyan focus")
edit(rows, "Column(Modifier.padding(horizontal = edge).width(1100.mpx)) {",
     "Column(Modifier.padding(horizontal = edge).width(1100.mpx).background(Color(0xBB071D36), RoundedCornerShape(10.mpx)).padding(horizontal = 8.mpx, vertical = 2.mpx)) {",
     "information panel without hiding labels")
# Elegant Series already calls the same CatalogueMovieBackdrop() as Movies.
# Keep its existing caller intact so we do not draw the background twice.
assert "tv.own.owntv.features.shell.components.CatalogueMovieBackdrop()" in series.read_text(encoding="utf-8")
edit(rail, "Modifier.background(Color(0xFF080F1B)).padding(horizontal = 28.mpx)",
     "Modifier.background(Color(0xFF06182D)).padding(horizontal = 28.mpx)", "navy cinematic header")
edit(vector, 'android:fillColor="#172C45" android:fillAlpha="0.38"',
     'android:fillColor="#12446D" android:fillAlpha="0.25"', "subtle vector shape one")
edit(vector, 'android:fillColor="#183D58" android:fillAlpha="0.30"',
     'android:fillColor="#155080" android:fillAlpha="0.24"', "subtle vector shape two")
edit(vector, '</vector>', '''    <!-- Subtle cyan sweep behind the artwork; no layout changes. -->
    <path android:strokeColor="#187CBF" android:strokeAlpha="0.24"
        android:strokeWidth="7" android:fillColor="#00000000"
        android:pathData="M600,285 Q1240,178 1940,-10" />
</vector>''', "blue cinema sweep")

helper = '''
    /** Inter Flash TV chooses an audio track that already exists in the stream.
     * An explicit Original track preference can still disable this priority.
     */
    val LATINO_AUDIO: List<String> = listOf(
        "es-419", "es-MX", "es-US", "es-CO", "es-AR", "es-CL", "es-PE", "es-DO", "es", "spa"
    )

    fun preferredAudioLanguages(pref: String): Array<String> = when {
        pref == ORIGINAL -> emptyArray()
        pref.isBlank() || pref.equals("spa", ignoreCase = true) || pref.equals("es", ignoreCase = true) ->
            LATINO_AUDIO.toTypedArray()
        else -> arrayOf(forEngine(pref))
    }

    /** mpv audio language priority list, not a dub or stream substitution. */
    fun preferredMpvAudio(pref: String): String = preferredAudioLanguages(pref).joinToString(",")
'''
edit(lang, '    const val ORIGINAL = "original"\n',
     '    const val ORIGINAL = "original"\n' + helper,
     "shared default Latin American Spanish list")
edit(mpv, 'mpvLanguageList(TrackLanguages.forEngine(lang))',
     'TrackLanguages.preferredMpvAudio(lang)', "mpv runtime audio preference")
edit(mpv, 'mpvLanguageList(TrackLanguages.forEngine(prefAudioLang))',
     'TrackLanguages.preferredMpvAudio(prefAudioLang)', "mpv load audio preference")
edit(exo, '.setPreferredAudioLanguage(prefAudioLang.takeIf { it.isNotBlank() })',
     '.setPreferredAudioLanguages(*tv.own.owntv.core.player.TrackLanguages.preferredAudioLanguages(prefAudioLang))',
     "VOD Exo multilingual audio order", n=2)
edit(live,
     '.setPreferredAudioLanguage(tv.own.owntv.core.player.TrackLanguages.forEngine(prefAudioLang).takeIf { it.isNotBlank() })',
     '.setPreferredAudioLanguages(*tv.own.owntv.core.player.TrackLanguages.preferredAudioLanguages(prefAudioLang))',
     "live Exo multilingual audio order")
# Software volume, not the Android system or television volume.
# Existing saved per-item changes and deliberate mute still take precedence.
edit(mpv,
     'playbackSettings.field { it.defaultVolume }.onEach { defaultVolume = it }.launchIn(scope)',
     'playbackSettings.field { it.defaultVolume }.onEach { defaultVolume = 100 }.launchIn(scope)',
     "100 percent default VOD volume")
edit(live,
     'playbackSettings.field { it.defaultVolume }.onEach { defaultVolume = it }.launchIn(settingsScope)',
     'playbackSettings.field { it.defaultVolume }.onEach { defaultVolume = 100 }.launchIn(settingsScope)',
     "100 percent default live TV volume")

s = files[rows]
assert "val inset = stroke / 2f + 1.mpx.toPx()" in s
assert "var candidateRow = (row + step + totalRows) % totalRows" in s
assert "+ displayCount) % displayCount" in s
assert ".size(if (selected) selectedWidth else fittedWidth, if (selected) 360.mpx else 276.mpx)" in s
assert "Text(visibleLabel" in s and "info.plot?.let" in s
assert "setVolume(defaultVolume)" in files[mpv]
assert "_volume.value = when {" in files[live]
assert "muted -> 0" in files[live]
assert "applyRememberedPrefs" in files[mpv] and "applyRememberedPrefs" in files[live]
assert files[exo].count("setPreferredAudioLanguages(*tv.own.owntv.core.player.TrackLanguages.preferredAudioLanguages") == 2
for p, content in files.items(): p.write_text(content, encoding="utf-8")

# The localization inventory scans string literals even in engine-only ISO
# audio language codes; mark the new source-code language tags as technical.
# None of these values is displayed to a customer.
import subprocess
core_module = root / "OwnTV_Core-main"
checker = "tools/i18n/check_hardcoded_strings.py"
for technical in ("es-419", "es-MX", "es-US", "es-CO", "es-AR", "es-CL",
                  "es-PE", "es-DO", "es", "spa", ","):
    subprocess.run([
        "python3", checker, "classify-safe", "--path",
        "core/src/main/java/tv/own/owntv/core/player/TrackLanguages.kt",
        "--text", technical, "--category", "technical"
    ], cwd=core_module, check=True)
subprocess.run(["python3", checker, "verify", "--bootstrap"], cwd=core_module, check=True)
print("v0.96: blue premium design applied to Movies and Series, geometry unchanged.")
print("v0.96: app audio starts at 100 percent, never alters the TV hardware volume.")
print("v0.96: prefer existing Latin Spanish tracks in VOD and live; preserve manual audio picks.")
