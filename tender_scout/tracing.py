"""One JSON line per tool call: what ran, how long it took, how it ended.

Off unless TENDER_SCOUT_TRACE names a file. Arguments are logged because they
are public tender queries; results are summarised (size only), never logged.
`tender-scout traces FILE` prints call counts, error rates and latency per tool.
"""

from __future__ import annotations

import functools
import json
import os
import statistics
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


def _sink() -> Path | None:
    p = os.environ.get("TENDER_SCOUT_TRACE")
    return Path(p) if p else None


def _size(result: Any) -> int | None:
    for attr in ("count",):
        if hasattr(result, attr):
            return getattr(result, attr)
    if isinstance(result, dict) and "results" in result:
        return len(result["results"])
    return None


def traced(tool: str) -> Callable:
    def wrap(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def inner(*args, **kwargs):
            sink = _sink()
            if sink is None:
                return fn(*args, **kwargs)
            span = {"trace_id": uuid.uuid4().hex[:16], "tool": tool,
                    "start": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "args": kwargs}
            t0 = time.perf_counter()
            try:
                result = fn(*args, **kwargs)
                span.update(outcome="ok", result_size=_size(result))
                return result
            except Exception as exc:  # recorded, then re-raised unchanged
                span.update(outcome="error", error_type=type(exc).__name__, error=str(exc)[:300])
                raise
            finally:
                span["duration_ms"] = round((time.perf_counter() - t0) * 1000, 1)
                with sink.open("a") as f:
                    f.write(json.dumps(span, ensure_ascii=False, default=str) + "\n")
        return inner
    return wrap


def summarize(path: Path) -> dict[str, dict]:
    by_tool: dict[str, list[dict]] = defaultdict(list)
    for line in path.read_text().splitlines():
        if line.strip():
            s = json.loads(line)
            by_tool[s["tool"]].append(s)
    out = {}
    for tool, spans in sorted(by_tool.items()):
        d = sorted(s["duration_ms"] for s in spans)
        errors = [s for s in spans if s["outcome"] == "error"]
        out[tool] = {
            "calls": len(spans),
            "error_rate": round(len(errors) / len(spans), 3),
            "p50_ms": statistics.median(d),
            "p95_ms": d[min(len(d) - 1, int(0.95 * len(d)))],
            "last_error": errors[-1]["error"] if errors else None,
        }
    return out
