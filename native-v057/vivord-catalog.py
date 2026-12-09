"""Install the live playlist as its own source after normal panel authorization."""
from pathlib import Path
import shutil

main = Path("native-source/InterFlashTV-OwnTV/app/src/main")
package = main / "java/tv/own/owntv"
assets = main / "assets"
assets.mkdir(exist_ok=True)
shutil.copyfile(Path(__file__).with_name("VivoRD.m3u8"), assets / "VivoRD.m3u8")

def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, (path, old)
    path.write_text(text.replace(old, new))

gate = package / "interflash/InterFlashGate.kt"
marker = "    LaunchedEffect(admitted, lifecycle, guideSync) {"
replace(gate, marker, """    LaunchedEffect(admitted, lifecycle, controller) {
        if (admitted) lifecycle.repeatOnLifecycle(Lifecycle.State.STARTED) {
            settings.activeProfileId.collect { profile ->
                if (profile >= 0) {
                    while (isActive) {
                        try {
                            withContext(Dispatchers.IO) { controller.syncVivoRD(profile) }
                            break
                        } catch (cancelled: CancellationException) {
                            throw cancelled
                        } catch (_: Exception) {
                            delay(60_000)
                        }
                    }
                }
            }
        }
    }
""" + marker)
replace(gate, "import java.net.URL\n", "import java.net.URL\nimport kotlinx.coroutines.flow.collect\n")
replace(gate, "    private val appName = context.getString", """    private val appContext = context.applicationContext
    private val appName = context.getString""")
replace(gate, "    private suspend fun importCatalog", """    suspend fun syncVivoRD(profile: Long) {
        val file = java.io.File(appContext.filesDir, "VivoRD.m3u8")
        val source = sources.observeSources(profile).first().firstOrNull { it.url == file.absolutePath }
        val revisionKey = "vivord_catalog_revision_" + profile
        if (source?.lastSyncAt != null && file.isFile && prefs.getInt(revisionKey, 0) == 1) return
        val atomic = android.util.AtomicFile(file)
        val output = atomic.startWrite()
        try {
            appContext.assets.open("VivoRD.m3u8").use { it.copyTo(output) }
            atomic.finishWrite(output)
        } catch (error: Throwable) {
            atomic.failWrite(output)
            throw error
        }
        val playlist = source ?: sources.addM3uSource(profile, "VivoRD", file.absolutePath)
        importCatalog(playlist)
        if (prefs.getInt(revisionKey, 0) == 0) settings.setDefaultSource(-1L)
        check(prefs.edit().putInt(revisionKey, 1).commit())
    }

    private suspend fun importCatalog""")
vm = package / "features/live/LiveViewModel.kt"
replace(vm, "val dominicanIds = categoryDao.observe(numericSources, MediaType.LIVE).first()", """val liveCategories = categoryDao.observe(numericSources, MediaType.LIVE).first()
                val vivoIds = liveCategories.filter { it.name == "VivoRD" }.map { it.id }.toSet()
                val dominicanIds = liveCategories""")
replace(vm, ".filter { isDominicanFolder(it.name) }\n                    .map { it.id }", ".filter { isDominicanFolder(it.name) || it.id in vivoIds }\n                    .map { it.id }")
replace(vm, "tv.own.owntv.interflash.DominicanChannelNumbers.known(it.name) == number", """if (it.categoryId in vivoIds) it.number == number
                    else tv.own.owntv.interflash.DominicanChannelNumbers.known(it.name) == number""")
replace(vm, "tv.own.owntv.interflash.DominicanChannelNumbers.known(it.name) == null &&", "it.categoryId !in vivoIds && tv.own.owntv.interflash.DominicanChannelNumbers.known(it.name) == null &&")

# The playlist fixes the category's stored name. Use a string resource for the
# source label and register the persisted category, file and preference keys.
replace(gate, 'sources.addM3uSource(profile, "VivoRD", file.absolutePath)',
        'sources.addM3uSource(profile, appContext.getString(R.string.vivord_source), file.absolutePath)')
strings = main / "res/values/vivord_strings.xml"
strings.write_text('<resources><string name="vivord_source" translatable="false">VivoRD</string></resources>\n')

import subprocess
app = main.parents[2]
for path, literal, category in [
    (vm, "VivoRD", "protocol"),
    (gate, "VivoRD.m3u8", "file-path"),
    (gate, "vivord_catalog_revision_", "preference-key"),
]:
    subprocess.run(["python3", "tools/i18n/check_hardcoded_strings.py", "classify-safe",
                    "--path", str(path.relative_to(app)), "--text", literal, "--category", category],
                   cwd=app, check=True)
