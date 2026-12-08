"""bench -> perf-summary against the mock org; the raw data goes to a temp folder, not the repo."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from topdfcanary import perf  # noqa: E402
from test_pipeline import cli  # noqa: E402


def test_percentile_and_daypart():
    assert perf._pct([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.95) == 10
    assert perf._pct([5], 0.95) == 5
    assert perf._daypart(0) == "night" and perf._daypart(13) == "afternoon" and perf._daypart(23) == "evening"


def test_compare_thresholds():
    base = {"cases": {"a": {"ok": 5, "cpuMedian": 10}, "b": {"ok": 5, "cpuMedian": 100}, "c": {"ok": 5, "cpuMedian": 100}}}
    cur = {"cases": {"a": {"ok": 5, "cpuMedian": 25}, "b": {"ok": 5, "cpuMedian": 160}, "c": {"ok": 5, "cpuMedian": 50}}}
    r = perf.compare(base, cur)
    assert [x["case"] for x in r["slower"]] == ["b"]      # a: x2.5 but only +15 ms
    assert [x["case"] for x in r["faster"]] == ["c"]
    assert r["flagged"] and r["totalRatio"] == round(235 / 210, 3)
    assert not perf.compare(None, cur)["flagged"]


def test_bench_and_summary(org, tmp_path, monkeypatch):
    data = tmp_path / "perf-data"
    monkeypatch.setattr(cli, "REPO", tmp_path)  # perf/ is written under REPO
    only = ["--cases", str(ROOT / "cases"), "--only", "basics/minimal,css/text,fonts/default-font"]
    assert cli.main([*only, "bench", "--samples", "3", "--data", str(data)]) == 0
    rows, sessions = perf.load(data)
    assert len(sessions) == 1 and len(rows) == 9 and all(r["renderCpuMs"] is not None for r in rows)
    assert cli.main(["perf-summary", "--data", str(data), "--fail-on-change"]) == 0
    s = json.loads((tmp_path / "perf/summary.json").read_text())
    assert s["current"].startswith("other · ") and s["groups"][s["current"]]["cases"]["css/text"]["ok"] == 3
    assert "No previous summary" in (tmp_path / "perf/SUMMARY.md").read_text()

    # A slower renderer: the next summary (all data, newest group) compares with the committed one.
    monkeypatch.setenv("MOCK_SLOW", "1")
    for f in data.glob("*.jsonl"):
        f.unlink()
    assert cli.main([*only, "bench", "--samples", "3", "--data", str(data)]) == 0
    assert cli.main(["perf-summary", "--data", str(data), "--fail-on-change"]) == 2
    md = (tmp_path / "perf/SUMMARY.md").read_text()
    assert "**Flagged:**" in md and "`css/text`" in md
