import json

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from topdfcanary import parallel  # noqa: E402


class FakeSession:
    """Fails every third render, like the accessible engine under load (but deterministic)."""
    def render(self, request, timeout=300):
        n = int(request["html"].split("PARALLEL render ")[1].split("<")[0])
        if n % 3 == 2:
            return {"error": "UNKNOWN_EXCEPTION: PDF generation failed.  Check the page markup is valid.", "pdf": None}
        return {"error": None, "pdf": None}


def test_overlaps():
    rows = [{"startS": 0, "endS": 2}, {"startS": 1, "endS": 3}, {"startS": 5, "endS": 6}]
    assert [parallel.overlaps(rows, r) for r in rows] == [1, 1, 0]


def test_run_level_and_report(tmp_path):
    lv = parallel.run_level(FakeSession(), workers=3, renders=9)
    assert lv["failed"] == 3 and len(lv["rows"]) == 9
    assert list(lv["errors"].values()) == [3]
    parallel.write([lv], "Test org", tmp_path)
    data = json.loads((tmp_path / "parallel.json").read_text())
    assert data["levels"][0]["failed"] == 3
    md = (tmp_path / "parallel.md").read_text()
    assert "| 3 | 9 | 3 | 33.3% | - | 0 |" in md and "PDF generation failed" in md


def test_bursts():
    lv = parallel.run_level(FakeSession(), workers=3, renders=9, idle=0.01)
    assert lv["bursts"] == 3 and lv["burstsFailed"] == 3
