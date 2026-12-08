"""Tests for the HTML/XHTML support matrix (generator, isolation, scorer); no org needed."""
import json
import re
import subprocess
import sys
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from topdfcanary import matrix  # noqa: E402
from topdfcanary.cases import Case, load_cases  # noqa: E402
from test_pipeline import run  # noqa: E402

CHECKS = {"text", "font", "size", "same_line", "dy", "dx", "gap", "center", "right", "line", "color", "bg", "ink_box",
          "hline", "vline_left", "box_around", "ink_between", "ink_more", "pixel_at", "info", "link", "abs",
          "ink_left", "marker_fill", "acroform"}


def matrix_cases():
    return [c for c in load_cases(ROOT / "cases", ["matrix"]) if c.matrix]


def test_generated_files_are_up_to_date(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "tools/make_matrix_cases.py"), str(tmp_path)], check=True,
                   capture_output=True)
    want = {p.name: p.read_text(encoding="utf-8") for p in tmp_path.glob("*.html")}
    have = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "cases/matrix").glob("*.html")}
    assert want == have, "cases/matrix is stale: run python tools/make_matrix_cases.py"


def test_matrix_cases_are_well_formed():
    cases = matrix_cases()
    ids = [p["id"] for c in cases for p in c.matrix["probes"]]
    assert len(ids) == len(set(ids)) and len(ids) >= 200
    for c in cases:
        html = c.request["html"]
        probes = c.matrix["probes"]
        assert c.render_pages >= len(probes)
        for p in probes:
            assert p["area"] and p["feature"] and p["checks"], p["id"]
            assert re.search(r"PROBE\s+" + re.escape(p["id"]) + r"\b", html) or p["id"] == "el-frameset", p["id"]
            for chk in p["checks"]:
                assert chk["t"] in CHECKS, (p["id"], chk)
                for key in ("re", "font", "word", "a", "b", "c", "x_of", "y_of"):
                    if key in chk:
                        re.compile(chk[key])
        if len(probes) > 1:
            for p in probes:
                one = matrix.isolate_html(html, p["id"])
                assert one.count("<!--probe:") == 1 and f"PROBE {p['id']}" in one
                assert 'class="pg brk"' not in one and one.rstrip().endswith("</html>")


def test_every_entity_is_covered():
    from html.entities import name2codepoint
    text = "".join(c.request["html"] for c in matrix_cases())
    missing = [n for n in list(name2codepoint) + ["apos"] if f"&{n};" not in text]
    assert not missing


def make_pdf(path, pages):
    """pages: list of callables drawing on a reportlab canvas (letter, y up)."""
    c = canvas.Canvas(str(path), pagesize=letter, invariant=1)
    for draw in pages:
        draw(c)
        c.showPage()
    c.save()


def probe_page(pid, target_font="Times-Roman", target_size=12, red=False, link=False):
    def draw(c):
        c.setFont("Courier", 8)
        c.drawString(36, 750, f"PROBE {pid} feature")
        c.setFont("Times-Roman", 12)
        c.drawString(36, 730, "CTRL control")
        c.drawString(36, 700, "BEFORE")
        c.setFont(target_font, target_size)
        if red:
            c.setFillColorRGB(1, 0, 0)
        c.drawString(90, 700, "TARGET")
        c.setFillColorRGB(0, 0, 0)
        c.setFont("Times-Roman", 12)
        c.drawString(160, 700, "AFTER")
        if link:
            c.linkURL("https://example.com/matrix", (90, 695, 150, 712))
    return draw


def write_case(tmp_path, name, pages, ok=True):
    d = tmp_path / name
    d.mkdir(parents=True)
    if ok:
        make_pdf(d / "output.pdf", pages)
    (d / "observed.json").write_text(json.dumps({"ok": ok, "error": None if ok else "System.VisualforceException: boom"}))
    return d


def case_with(probes, html="<html></html>"):
    return Case(id="matrix/test", path=Path("x.html"), request={"html": html}, matrix={"probes": probes})


INLINE = {"t": "same_line", "a": "BEFORE", "b": "TARGET"}


def test_statuses(tmp_path):
    probes = [
        {"id": "t-bold", "area": "A", "feature": "<b>", "checks": [INLINE, {"t": "font", "font": "Bold"}]},
        {"id": "t-plain", "area": "A", "feature": "<i>", "checks": [{"t": "font", "font": "Italic"},
                                                                  {"t": "size", "min": 1.1}]},
        {"id": "t-red", "area": "B", "feature": "red", "checks": [{"t": "color", "color": "#ff0000"},
                                                                {"t": "link", "re": "example"},
                                                                {"t": "size", "min": 1.3}]},
        {"id": "t-gone", "area": "B", "feature": "gone", "checks": [INLINE]},
    ]
    d = write_case(tmp_path, "g", [probe_page("t-bold", "Times-Bold"), probe_page("t-plain"),
                                   probe_page("t-red", red=True, link=True)])
    rows = {r.id: r for r in matrix.score_case(case_with(probes), d)}
    assert rows["t-bold"].status == "Supported", rows["t-bold"].details
    assert rows["t-plain"].status == "Ignored", rows["t-plain"].details
    assert rows["t-red"].status == "Partial", rows["t-red"].details
    assert rows["t-gone"].status == "Inconclusive"
    assert matrix.needs_isolation(case_with(probes), d) == ["t-gone"]


def test_failed_group_is_isolated(tmp_path):
    probes = [{"id": "t-a", "area": "A", "feature": "a", "checks": [INLINE]},
              {"id": "t-b", "area": "A", "feature": "b", "checks": [INLINE]}]
    html = ('<html><body><!--probe:t-a--><div class="pg">A</div><!--/probe:t-a-->'
            '<!--probe:t-b--><div class="pg brk">B</div><!--/probe:t-b--></body></html>')
    c = case_with(probes, html)
    d = write_case(tmp_path, "g", [], ok=False)
    assert matrix.needs_isolation(c, d) == ["t-a", "t-b"]
    assert matrix.isolate_request(c, "t-b")["html"] == '<html><body><!--probe:t-b--><div class="pg">B</div><!--/probe:t-b--></body></html>'
    # t-a fails alone too (Error); t-b renders alone.
    write_case(d / "isolate", "t-a", [], ok=False)
    write_case(d / "isolate", "t-b", [probe_page("t-b")])
    rows = {r.id: r for r in matrix.score_case(c, d)}
    assert rows["t-a"].status == "Error" and rows["t-a"].isolated
    assert rows["t-b"].status == "Supported" and rows["t-b"].isolated


def test_report_flags_changes(tmp_path):
    rows = [matrix.Row(id="t-1", case="matrix/x", area="A", feature="<b>", expects="bold", status="Supported")]
    base = {"rows": [{"id": "t-1", "status": "Ignored"}]}
    delta = matrix.write_report(rows, base, tmp_path / "support-matrix.md", tmp_path / "support-matrix.json")
    assert delta["changes"] == [{"id": "t-1", "feature": "<b>", "area": "A", "from": "Ignored", "to": "Supported"}]
    assert "Ignored → Supported" in (tmp_path / "support-matrix.md").read_text()
    section = matrix.html_section(tmp_path)
    assert "HTML / XHTML support matrix" in section and "was Ignored" in section


def test_matrix_command_against_mock(org, tmp_path):  # noqa: F811
    only = ["--only", "matrix/tables-01,matrix/doc-el-title"]
    assert run(tmp_path, *only, "run") == 0
    assert run(tmp_path, *only, "matrix") == 0
    data = json.loads((tmp_path / "out/support-matrix.json").read_text())
    assert len(data["rows"]) == 7
    assert not any(r["status"] == "Inconclusive" for r in data["rows"])
    assert run(tmp_path, "accept") == 0
    assert (tmp_path / "base/SUPPORT-MATRIX.md").exists() and (tmp_path / "base/support-matrix.json").exists()
    assert run(tmp_path, *only, "matrix", "--fail-on", "change") == 0
