"""Parallel-render stress test: does Blob.toPdf() fail when several renders run at the same time?

Each render is its own Apex REST transaction (POST /services/apexrest/toPdfCanary/v1/render) with the same
trivial page, so a failure cannot come from the markup. The same page rendered one at a time is the control.

Measured 2026-12-08 on a Developer Edition org (Winter '27 patch 14.2), see docs/PARALLEL-RENDERS.md:
  Flying Saucer       0 failures in 1,640 renders at 1, 3, 10, 20 and 25 at a time, bursts included
  accessible engine   0 of 300 one at a time; at 20 at a time in bursts 15 s apart, 25 of 200 renders failed
                      ("UNKNOWN_EXCEPTION: PDF generation failed.  Check the page markup is valid.") and 9 of
                      10 bursts had a failure; some renders also take 30-300 s instead of under 1 s

Writes <out>/parallel.json and <out>/parallel.md. Exit 2 with --fail-on-error when any parallel render failed.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from topdfcanary import perf

PAGE = ("<html><head><meta http-equiv=\"Content-Type\" content=\"text/html; charset=UTF-8\"/></head><body>"
        "<p>PARALLEL render {i}</p><div style=\"width:1in;height:1in;border:1px solid #c00\"></div></body></html>")


SLOW_S = 30  # a trivial page renders in under a second; anything past this is counted as a hang


def _one(session, i: int, t0: float) -> dict:
    start = time.time()
    try:
        r = session.render({"html": PAGE.format(i=i)}, timeout=60)
        err, pdf = r["error"], r.get("pdf")
    except Exception as e:  # network trouble: kept apart from render errors
        err, pdf = f"RUNNER: {type(e).__name__}: {e}", None
    end = time.time()
    return {"i": i, "startS": round(start - t0, 3), "endS": round(end - t0, 3), "ok": err is None,
            "error": err, "engine": perf.engine_of(pdf) if pdf else None}


def overlaps(rows: list[dict], row: dict) -> int:
    """How many other renders were in flight at some point while this one ran."""
    return sum(1 for o in rows if o is not row and o["startS"] < row["endS"] and o["endS"] > row["startS"])


def run_level(session, workers: int, renders: int, idle: float = 0) -> dict:
    """`renders` renders, `workers` at a time. With idle > 0 they go in bursts of `workers` that start together,
    with `idle` seconds of quiet after each burst (the failures cluster at the start of a burst)."""
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        if idle <= 0:
            rows = list(pool.map(lambda i: _one(session, i, t0), range(renders)))
        else:
            rows = []
            for b in range(0, renders, workers):
                if b:
                    time.sleep(idle)
                rows += list(pool.map(lambda i: _one(session, i, t0), range(b, min(b + workers, renders))))
    for r in rows:
        r["overlap"] = overlaps(rows, r)
    errors = collections.Counter(r["error"] for r in rows if not r["ok"])
    engines = collections.Counter(r["engine"] for r in rows if r["engine"])
    bursts = [rows[b:b + workers] for b in range(0, renders, workers)] if idle > 0 else []
    return {"workers": workers, "renders": renders, "idleS": idle, "wallS": round(time.time() - t0, 2),
            "slow": sum(r["endS"] - r["startS"] > SLOW_S for r in rows),
            "burstsFailed": sum(any(not r["ok"] for r in bu) for bu in bursts), "bursts": len(bursts),
            "failed": sum(not r["ok"] for r in rows), "errors": dict(errors), "engines": dict(engines),
            "failedOverlap": [r["overlap"] for r in rows if not r["ok"]], "rows": rows}


def engine_name(levels: list[dict]) -> str:
    c = collections.Counter()
    for lv in levels:
        c.update(lv["engines"])
    return c.most_common(1)[0][0] if c else "unknown"


def write(levels: list[dict], run_info: str, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    data = {"when": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "org": run_info,
            "engine": engine_name(levels), "levels": levels}
    (out / "parallel.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    lines = [f"# Parallel renders: {data['engine']}", "", f"{run_info}, {data['when']}.", "",
             "Each render is a separate Apex REST call rendering the same one-paragraph page with Blob.toPdf().", "",
             f"| At a time | Renders | Failed | Rate | Bursts with a failure | Over {SLOW_S} s | Wall (s) | Errors |",
             "|---:|---:|---:|---:|---:|---:|---:|---|"]
    for lv in levels:
        rate = 100.0 * lv["failed"] / lv["renders"] if lv["renders"] else 0.0
        errs = "; ".join(f"{n}x {e[:90]}" for e, n in lv["errors"].items()) or "none"
        bursts = f"{lv['burstsFailed']} of {lv['bursts']} ({lv['idleS']} s apart)" if lv["bursts"] else "-"
        lines.append(f"| {lv['workers']} | {lv['renders']} | {lv['failed']} | {rate:.1f}% | {bursts} | {lv['slow']} "
                     f"| {lv['wallS']} | {errs} |")
    (out / "parallel.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
