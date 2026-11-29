#!/usr/bin/env python3
"""0.85: disable media transfer workers and bound known playback retry loops.

Applied to the restored 0.84 sources. Fail the build when expected source
structure is absent; do not silently apply a partial or mismatched patch.
"""
from pathlib import Path
import re

root = Path("native-source/OwnTV_Core-main")
edits = {}

def replace_once(source, pattern, replacement, label):
    out, count = re.subn(pattern, replacement, source, flags=re.M | re.S)
    if count != 1:
        raise RuntimeError(f"{label}: expected one match, found {count}")
    return out

for component, cls in (("download", "DownloadWorker"), ("recording", "RecordingWorker")):
    p = root / "core/src/main/java/tv/own/owntv/core" / component / (cls + ".kt")
    source = p.read_text(encoding="utf-8")
    if "engine.drainQueue" not in source or "WorkManager.getInstance(context)" not in source:
        raise RuntimeError(f"Unexpected worker source: {p}")
    # Keep the existing worker identity for pending WorkManager jobs from 0.84.
    # A pending job terminates without starting a network or disk transfer.
    source = replace_once(
        source,
        r"^    override suspend fun doWork\(\): Result = coroutineScope \{.*?^    \}\s*(?=    companion object)",
        "    override suspend fun doWork(): Result = Result.failure()\n\n",
        cls + " doWork",
    )
    # Retain signature and callers; cancel only the corresponding media queue.
    source = replace_once(
        source,
        r"(^        fun kick\([^\n]*\) \{)\n.*?^        \}",
        r"\1\n            WorkManager.getInstance(context).cancelUniqueWork(WORK_NAME)\n        }",
        cls + " kick",
    )
    if "engine.drainQueue" in source or "enqueueUniqueWork(" in source:
        raise RuntimeError(f"Transfer entry point remains: {p}")
    edits[p] = source

p = root / "player-core/src/main/java/tv/own/owntv/player/OwnTVPlayer.kt"
source = p.read_text(encoding="utf-8")
source = replace_once(source, r"(\bconst val MAX_LIVE_RECONNECTS = )\d+", r"\g<1>3", "live reconnect budget")
source = replace_once(source, r"(\bconst val LIVE_RECONNECT_DELAY_MS = )[\d_]+L", r"\g<1>5_000L", "live reconnect delay")
source = replace_once(source, r"(\bconst val HARD_REFUSAL_MAX_RETRIES = )\d+", r"\g<1>0", "hard refusal retry budget")
# Never change user agent in response to an authorization refusal.
source = replace_once(source, r"LadderRung\.UA_RETRY -> httpStatusOf\(mpvError\)\.let \{ it == 401 \|\| it == 403 \}", "LadderRung.UA_RETRY -> false", "authorization fallback")
edits[p] = source

for path, source in edits.items():
    path.write_text(source, encoding="utf-8")
    print("Patched:", path.relative_to(root))

print("0.85 worker guards and retry budgets applied; compilation and runtime tests still required.")
