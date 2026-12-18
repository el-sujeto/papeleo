"""Call the same bundled planner as iOS and the browser. No document bytes here."""
import json
import sys
from pathlib import Path

import quickjs

ROOT = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
CORE = ROOT / "core" / "PaperworkCore.js"
_SOURCE = CORE.read_text(encoding="utf-8")


def _runtime():
    # A QuickJS context is thread-affine. Never cache or share it between requests.
    runtime = quickjs.Context()
    runtime.set_memory_limit(64 * 1024 * 1024)
    runtime.eval(_SOURCE)
    return runtime


RULES = json.loads(_runtime().eval("JSON.stringify(PaperworkCore.tools)"))
TOOLS = frozenset(RULES)


def plan(request):
    runtime = _runtime()
    invoke = runtime.eval("PaperworkCore.planJSON")
    reply = json.loads(invoke(json.dumps(request, allow_nan=False)))
    if "error" in reply:
        raise ValueError(reply["error"])
    job = reply["result"]
    if job["version"] != 1:
        raise RuntimeError("Unsupported document workflow version.")
    return job
