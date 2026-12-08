"""Performance tracking for Blob.toPdf(), run from a workstation (not from the GitHub Action).

`topdfcanary.py bench` renders each case many times and appends one JSON line per render to a raw
data folder outside the repository (default ~/topdfcanary-perf, or $TOPDFCANARY_PERF_DIR). Run it
at different times of day to build a large sample; the raw data stays local.

`topdfcanary.py perf-summary` reads all the raw data, groups it by renderer engine and Salesforce
patch, and writes perf/SUMMARY.md and perf/summary.json in the repository: per-case medians and
p95s, totals, a time-of-day breakdown, and a comparison with the summary committed before it.
Only the summary is committed. When it flags a change, collect more samples to confirm it.

Timings come from the Apex service (ToPdfCanaryService.renderRequest):
  renderCpuMs  Apex CPU time spent in the Blob.toPdf() call: counts against the 10 s / 60 s limit.
               The steadiest measure; regressions are judged on it.
  renderMs     wall-clock time of the Blob.toPdf() call inside Apex (includes fetching images).
  roundTripMs  the whole REST call as the runner sees it (network and platform overhead included).
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import platform
import statistics
import time
import uuid
from pathlib import Path

DEFAULT_DATA_DIR = Path(os.environ.get("TOPDFCANARY_PERF_DIR", Path.home() / "topdfcanary-perf"))

# A case is flagged when its median CPU grows by at least this ratio AND this many ms,
# so a 4 ms case going to 7 ms does not count.
CASE_RATIO = 1.5
CASE_MIN_DELTA_MS = 20
# The sum of per-case median CPU (one pass over every case) is flagged above this ratio.
TOTAL_RATIO = 1.25
# Cases with fewer successful samples than this are listed but never flagged.
MIN_SAMPLES = 3

DAYPARTS = (("night", 0, 6), ("morning", 6, 12), ("afternoon", 12, 18), ("evening", 18, 24))


def engine_of(pdf: bytes | None) -> str:
    """Which renderer made the PDF: 'flying-saucer' (iText 2.0.8 producer), 'accessible' (the tagged-PDF
    engine: Creator Salesforce, no iText) or 'other'."""
    if not pdf:
        return "unknown"
    try:
        from pypdf import PdfReader
        info = PdfReader(io.BytesIO(pdf)).metadata or {}
        producer, creator = str(info.get("/Producer") or ""), str(info.get("/Creator") or "")
    except Exception:
        producer = creator = ""
    if "iText" in producer:
        return "flying-saucer"
    if "Salesforce" in creator or "Salesforce" in producer:
        return "accessible"
    return "other"


def collect(session, cases: list, samples: int, data_dir: Path, run_info: dict, workers: int = 1,
            log=print) -> Path:
    """Render every case `samples` times (case order shuffled each pass) and append the timings.

    One file per session: <data_dir>/<UTC timestamp>-<id>.jsonl. The first line describes the
    session (org, patch, local time zone); each other line is one render.
    """
    import random
    from concurrent.futures import ThreadPoolExecutor

    data_dir.mkdir(parents=True, exist_ok=True)
    started = dt.datetime.now(dt.timezone.utc)
    session_id = uuid.uuid4().hex[:8]
    path = data_dir / f"{started.strftime('%Y%m%dT%H%M%SZ')}-{session_id}.jsonl"
    header = {"type": "session", "session": session_id, "startedAt": started.isoformat(timespec="seconds"),
              "localUtcOffsetMin": int(dt.datetime.now().astimezone().utcoffset().total_seconds() // 60),
              "host": platform.node(), "samples": samples, "workers": workers, "cases": len(cases),
              "run": run_info}
    with path.open("w", encoding="utf-8") as f:
        f.write(json.dumps(header) + "\n")

    def one(case, sample):
        t0 = time.perf_counter()
        try:
            r = session.render(case.request)
            err = r["error"]
        except Exception as e:  # network trouble: record it, keep going
            r, err = {"pdf": None, "meta": {}, "httpStatus": None}, f"runner: {type(e).__name__}: {e}"
        rt = round((time.perf_counter() - t0) * 1000)
        meta = r.get("meta") or {}
        now = dt.datetime.now().astimezone()
        return {"type": "render", "session": session_id, "case": case.id, "sample": sample,
                "at": now.isoformat(timespec="seconds"), "localHour": now.hour,
                "ok": r.get("pdf") is not None, "error": (err or None) and str(err)[:200],
                "engine": engine_of(r.get("pdf")) if r.get("pdf") is not None else None,
                "renderCpuMs": meta.get("renderCpuMs"), "renderMs": meta.get("renderMs"),
                "cpuMs": meta.get("cpuMs"), "heapBytes": meta.get("heapBytes"),
                "pdfSize": meta.get("pdfSize") or (len(r["pdf"]) if r.get("pdf") else None),
                "roundTripMs": rt}

    for sample in range(1, samples + 1):
        order = list(cases)
        random.shuffle(order)  # spread warm-up and time-of-day effects over all cases
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(lambda c: one(c, sample), order))
        with path.open("a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row) + "\n")
        ok = [x for x in rows if x["ok"]]
        cpu = sum(x["renderCpuMs"] or 0 for x in ok)
        log(f"  sample {sample}/{samples}: {len(ok)}/{len(rows)} ok, Blob.toPdf CPU {cpu / 1000:.1f} s", flush=True)
    return path


def load(data_dir: Path) -> tuple[list[dict], dict]:
    """All render rows, each tagged with its session's patch; and the session headers by id."""
    rows, sessions = [], {}
    for p in sorted(data_dir.glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except ValueError:  # a session cut off mid-line
                continue
            if rec.get("type") == "session":
                sessions[rec["session"]] = rec
            elif rec.get("type") == "render":
                rows.append(rec)
    for r in rows:
        run = (sessions.get(r["session"]) or {}).get("run") or {}
        r["patch"] = run.get("patch") or run.get("release") or "?"
    return rows, sessions


def _pct(values: list[float], p: float) -> float:
    """Nearest-rank percentile."""
    v = sorted(values)
    return v[max(0, min(len(v) - 1, int(-(-p * len(v) // 1)) - 1))]


def _daypart(hour: int) -> str:
    return next(name for name, lo, hi in DAYPARTS if lo <= hour < hi)


def summarize_group(rows: list[dict]) -> dict:
    """Per-case statistics and totals for one engine + patch."""
    by_case: dict[str, list[dict]] = {}
    for r in rows:
        by_case.setdefault(r["case"], []).append(r)
    cases = {}
    for cid, rs in sorted(by_case.items()):
        ok = [r for r in rs if r["ok"] and r.get("renderCpuMs") is not None]
        entry = {"samples": len(rs), "ok": len(ok)}
        if ok:
            cpu = [r["renderCpuMs"] for r in ok]
            wall = [r["renderMs"] for r in ok if r.get("renderMs") is not None]
            rt = [r["roundTripMs"] for r in ok if r.get("roundTripMs") is not None]
            size = [r["pdfSize"] for r in ok if r.get("pdfSize")]
            entry.update(cpuMedian=statistics.median(cpu), cpuP95=_pct(cpu, 0.95), cpuMin=min(cpu), cpuMax=max(cpu),
                         wallMedian=statistics.median(wall) if wall else None,
                         wallP95=_pct(wall, 0.95) if wall else None,
                         roundTripMedian=statistics.median(rt) if rt else None,
                         pdfSizeMedian=statistics.median(size) if size else None)
        cases[cid] = entry
    timed = [c for c in cases.values() if "cpuMedian" in c]
    parts = {}
    for name, lo, hi in DAYPARTS:
        part = [r for r in rows if r["ok"] and r.get("renderCpuMs") is not None and lo <= r.get("localHour", -1) < hi]
        if part:
            parts[name] = {"renders": len(part), "cpuMedian": statistics.median(r["renderCpuMs"] for r in part),
                           "wallMedian": statistics.median(r["renderMs"] for r in part if r.get("renderMs") is not None)
                           if any(r.get("renderMs") is not None for r in part) else None}
    # Warm-up: the first pass of each session against the later ones (sum of CPU per pass).
    per_pass: dict[tuple, int] = {}
    for r in rows:
        if r["ok"] and r.get("renderCpuMs") is not None:
            k = (r["session"], r.get("sample"))
            per_pass[k] = per_pass.get(k, 0) + r["renderCpuMs"]
    first = [v for (sess, n), v in per_pass.items() if n == 1]
    later = [v for (sess, n), v in per_pass.items() if n and n > 1]
    warmup = {"firstPassCpuMs": statistics.median(first) if first else None,
              "laterPassCpuMs": statistics.median(later) if later else None}
    ats = sorted(r["at"] for r in rows)
    return {
        "renders": len(rows), "sessions": len({r["session"] for r in rows}),
        "from": ats[0] if ats else None, "to": ats[-1] if ats else None,
        "cases": cases,
        "totalCpuMedianMs": sum(c["cpuMedian"] for c in timed),
        "totalWallMedianMs": sum(c["wallMedian"] or 0 for c in timed),
        "caseCpuMedianOfMedians": statistics.median(c["cpuMedian"] for c in timed) if timed else None,
        "dayparts": parts,
        "warmup": warmup,
    }


def compare(base: dict | None, cur: dict) -> dict:
    """Flags against an earlier group summary (same engine and patch or not: the caller says which)."""
    out = {"slower": [], "faster": [], "totalRatio": None, "flagged": False}
    if not base:
        return out
    for cid, c in cur["cases"].items():
        b = base["cases"].get(cid)
        if not b or "cpuMedian" not in b or "cpuMedian" not in c:
            continue
        if min(b["ok"], c["ok"]) < MIN_SAMPLES:
            continue
        old, new = b["cpuMedian"], c["cpuMedian"]
        if new >= old * CASE_RATIO and new - old >= CASE_MIN_DELTA_MS:
            out["slower"].append({"case": cid, "from": old, "to": new})
        elif old >= new * CASE_RATIO and old - new >= CASE_MIN_DELTA_MS:
            out["faster"].append({"case": cid, "from": old, "to": new})
    common = [cid for cid in cur["cases"] if "cpuMedian" in cur["cases"][cid]
              and "cpuMedian" in (base["cases"].get(cid) or {})]
    old_total = sum(base["cases"][c]["cpuMedian"] for c in common)
    new_total = sum(cur["cases"][c]["cpuMedian"] for c in common)
    if old_total:
        out["totalRatio"] = round(new_total / old_total, 3)
        out["totalFrom"], out["totalTo"] = old_total, new_total
    out["slower"].sort(key=lambda x: x["to"] - x["from"], reverse=True)
    out["faster"].sort(key=lambda x: x["from"] - x["to"], reverse=True)
    out["flagged"] = bool(out["slower"]) or (out["totalRatio"] or 0) >= TOTAL_RATIO
    return out


def summarize(data_dir: Path, previous: dict | None) -> dict:
    """The whole summary: one group per (engine, patch), the newest marked current, compared with
    the current group of the previous summary."""
    rows, sessions = load(data_dir)
    # The engine is a property of the org, so a session gets the engine most of its PDFs show (a case
    # that sets its own Creator or Producer does not split it off), and failed renders get it too.
    from collections import Counter
    votes: dict[str, Counter] = {}
    for r in rows:
        if r.get("engine"):
            votes.setdefault(r["session"], Counter())[r["engine"]] += 1
    for r in rows:
        r["engine"] = votes[r["session"]].most_common(1)[0][0] if r["session"] in votes else "unknown"
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(f'{r["engine"]} · {r["patch"]}', []).append(r)
    summary = {"generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "thresholds": {"caseRatio": CASE_RATIO, "caseMinDeltaMs": CASE_MIN_DELTA_MS,
                              "totalRatio": TOTAL_RATIO, "minSamples": MIN_SAMPLES},
               "groups": {k: summarize_group(v) for k, v in sorted(groups.items())}}
    if not rows:
        summary["current"] = None
        return summary
    newest = max(rows, key=lambda r: r["at"])
    summary["current"] = f'{newest["engine"]} · {newest["patch"]}'
    prev_key = (previous or {}).get("current")
    prev_group = ((previous or {}).get("groups") or {}).get(prev_key) if prev_key else None
    # Against the previous summary's current group; also against every other group in this one.
    summary["vsPrevious"] = dict(compare(prev_group, summary["groups"][summary["current"]]), group=prev_key)
    summary["vsGroups"] = {k: compare(g, summary["groups"][summary["current"]])
                           for k, g in summary["groups"].items() if k != summary["current"]}
    return summary


def _ms(v) -> str:
    return "–" if v is None else (f"{v / 1000:.2f} s" if v >= 1000 else f"{v:g} ms")


def write_markdown(summary: dict, path: Path, top: int = 15) -> None:
    lines = ["# Blob.toPdf() performance", "",
             "Collected on a workstation with `scripts/topdfcanary.py bench` and summarised with "
             "`scripts/topdfcanary.py perf-summary` (see README, *Performance*). The raw samples are kept "
             "outside the repository. CPU is the Apex CPU time of the Blob.toPdf() call; wall is its "
             "elapsed time inside Apex.", "", f"Generated {summary['generatedAt']}.", ""]
    cur_key = summary.get("current")
    if not cur_key:
        path.write_text("\n".join(lines + ["No samples yet."]) + "\n", encoding="utf-8")
        return
    lines += ["## Groups", "", "| Engine and patch | Sessions | Renders | From | To | Sum of case median CPU | "
              "Median case CPU |", "|---|---|---|---|---|---|---|"]
    for k, g in summary["groups"].items():
        mark = " (current)" if k == cur_key else ""
        lines.append(f"| {k}{mark} | {g['sessions']} | {g['renders']} | {(g['from'] or '')[:16]} | {(g['to'] or '')[:16]} | "
                     f"{_ms(g['totalCpuMedianMs'])} | {_ms(g['caseCpuMedianOfMedians'])} |")
    lines.append("")

    vp = summary.get("vsPrevious") or {}
    lines += ["## Change since the previous summary", ""]
    if not vp.get("group"):
        lines += ["No previous summary to compare with.", ""]
    else:
        same = vp["group"] == cur_key
        lines.append(f"Previous summary's current group: **{vp['group']}**" + ("" if same else
                     f" (now **{cur_key}**: the engine or patch changed)") + ".")
        if vp.get("totalRatio") is not None:
            lines.append(f"Sum of per-case median CPU: {_ms(vp['totalFrom'])} → {_ms(vp['totalTo'])} "
                         f"(×{vp['totalRatio']}).")
        verdict = ("**Flagged:** something got slower. Collect more samples to confirm before acting."
                   if vp["flagged"] else "Nothing flagged.")
        lines += ["", verdict, ""]
        for title, key in (("Slower", "slower"), ("Faster", "faster")):
            if vp[key]:
                lines += [f"{title} (median CPU, at least ×{CASE_RATIO} and {CASE_MIN_DELTA_MS} ms):", ""]
                lines += [f"- `{x['case']}`: {_ms(x['from'])} → {_ms(x['to'])}" for x in vp[key][:top]]
                lines.append("")
    for k, cmp in (summary.get("vsGroups") or {}).items():
        if cmp.get("totalRatio") is None:
            continue
        lines += [f"## Current group vs {k}", "",
                  f"Sum of per-case median CPU: {_ms(cmp['totalFrom'])} → {_ms(cmp['totalTo'])} (×{cmp['totalRatio']}); "
                  f"{len(cmp['slower'])} cases slower, {len(cmp['faster'])} faster.", ""]
        lines += [f"- `{x['case']}`: {_ms(x['from'])} → {_ms(x['to'])}" for x in cmp["slower"][:10]]
        lines.append("")

    g = summary["groups"][cur_key]
    w = g.get("warmup") or {}
    if w.get("firstPassCpuMs") and w.get("laterPassCpuMs"):
        lines += ["## Warm-up", "", f"CPU for one pass over every case: first pass of a session {_ms(w['firstPassCpuMs'])}, "
                  f"later passes {_ms(w['laterPassCpuMs'])} (medians). Per-case medians absorb this; a session of "
                  "a few samples reads slower than a long one.", ""]
    if g["dayparts"]:
        lines += ["## Time of day (current group, local time of the Mac)", "",
                  "| Part of day | Renders | Median CPU | Median wall |", "|---|---|---|---|"]
        lines += [f"| {k} | {v['renders']} | {_ms(v['cpuMedian'])} | {_ms(v['wallMedian'])} |"
                  for k, v in g["dayparts"].items()]
        lines.append("")
    timed = sorted(((cid, c) for cid, c in g["cases"].items() if "cpuMedian" in c),
                   key=lambda x: x[1]["cpuMedian"], reverse=True)
    lines += [f"## Slowest cases (current group, by median CPU; {len(timed)} timed)", "",
              "| Case | OK / samples | CPU median | CPU p95 | Wall median | Wall p95 | Round trip | PDF size |",
              "|---|---|---|---|---|---|---|---|"]
    for cid, c in timed[:top * 2]:
        size = f"{c['pdfSizeMedian'] / 1024:.0f} KB" if c.get("pdfSizeMedian") else "–"
        lines.append(f"| `{cid}` | {c['ok']}/{c['samples']} | {_ms(c['cpuMedian'])} | {_ms(c['cpuP95'])} | "
                     f"{_ms(c['wallMedian'])} | {_ms(c['wallP95'])} | {_ms(c['roundTripMedian'])} | {size} |")
    errs = [(cid, c) for cid, c in g["cases"].items() if c["ok"] < c["samples"]]
    if errs:
        lines += ["", "## Cases with failed renders (not timed when every render failed)", ""]
        lines += [f"- `{cid}`: {c['samples'] - c['ok']} of {c['samples']} failed" for cid, c in errs]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
