"""Run the real pure Kotlin watchdog without Android's unavailable unit-test variant."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

source = Path("native-source/OwnTV_Core-main/player-core/src/main/java/tv/own/owntv/player")
player = (source / "OwnTVPlayer.kt").read_text()
with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    constants = "\n".join(
        re.search(r"const val " + name + r" = [0-9_]+L", player).group(0)
        for name in ("FROZEN_START_MS", "FROZEN_START_PROOF_MS")
    )
    stub = folder / "OwnTVPlayer.kt"
    stub.write_text("package tv.own.owntv.player\nobject OwnTVPlayer {\n" + constants + "\n}\n")
    harness = folder / "Verify.kt"
    harness.write_text("""package tv.own.owntv.player

suspend fun main() {
    val slow = FilmWatchdog.Tick(
        now = 100_000L, elapsedMs = 11_000L, heightPx = 0, positionMs = 0,
        playing = true, buffering = true, fileLoaded = false, decoderHadTime = false,
        noVideoTrack = false, sessionRefused = false, archive = false,
        triedFrozenReset = false, triedOpenReset = false, movieStartup = true,
    )
    suspend fun step(tick: FilmWatchdog.Tick) = FilmWatchdog().step(tick) { true }
    check(step(slow) == FilmWatchdog.Step.WAIT)
    check(step(slow.copy(elapsedMs = 12_001L)) == FilmWatchdog.Step.OPEN_RESET)
    check(step(slow.copy(elapsedMs = 12_001L, triedOpenReset = true)) == FilmWatchdog.Step.OPEN_AGAIN)
    check(step(slow.copy(elapsedMs = 40_001L, heightPx = 720)) == FilmWatchdog.Step.FROZEN_RESET)
    check(step(slow.copy(elapsedMs = 40_001L, heightPx = 720, triedFrozenReset = true)) == FilmWatchdog.Step.FROZEN_AGAIN)
    check(step(slow.copy(elapsedMs = 10_001L, movieStartup = false)) == FilmWatchdog.Step.OPEN_RESET)
    check(step(slow.copy(elapsedMs = 40_001L, sessionRefused = true)) == FilmWatchdog.Step.SESSION_REFUSED)
    println("Movie startup and existing startup budgets: PASS")
}
""")
    files = [str(source / "FilmWatchdog.kt"), str(stub), str(harness)]
    kotlin = shutil.which("kotlinc")
    if kotlin:
        output = folder / "verify.jar"
        subprocess.run([kotlin, *files, "-include-runtime", "-d", str(output)], check=True)
        subprocess.run(["java", "-jar", str(output)], check=True)
    else:
        gradle = Path(os.environ.get("GRADLE_USER_HOME", str(Path.home() / ".gradle")))
        compiler = next(gradle.glob("wrapper/dists/**/lib/kotlin-compiler-embeddable-*.jar"))
        lib = compiler.parent
        stdlib = next(lib.glob("kotlin-stdlib-*.jar"))
        subprocess.run(["java", "-cp", str(lib / "*"), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler",
                        "-no-stdlib", "-no-reflect", "-classpath", str(stdlib), "-d", str(folder), *files], check=True)
        subprocess.run(["java", "-cp", str(folder) + os.pathsep + str(stdlib), "tv.own.owntv.player.VerifyKt"], check=True)
