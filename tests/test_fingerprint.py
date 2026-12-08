"""Tests for the Flying Saucer fingerprint scorer (no org needed)."""
import json
import re
import sys
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from topdfcanary import fingerprint as fpm  # noqa: E402
from topdfcanary.cases import Case, load_cases  # noqa: E402
from test_pipeline import run  # noqa: E402

CHECK_TYPES = {"text", "text_count", "pages", "page_size", "info", "pixel", "region", "region_ratio", "words", "tagged",
               "producer", "embedded_font", "page_text", "outline", "font", "catalog", "struct_alt", "any",
               "struct_tag", "link_annot", "struct_attr", "struct_alt_order", "xmp", "fonts"}


def test_fingerprint_cases_are_well_formed():
    cases = [c for c in load_cases(ROOT / "cases") if c.fingerprint]
    ids = [c.fingerprint["id"] for c in cases]
    assert sorted(ids) == sorted([f"FP-{i:02d}" for i in range(1, 22)] + [f"FUT-{i:02d}" for i in range(1, 17)]
                               + [f"AUMS-{i:02d}" for i in range(1, 3)] + [f"PM-{i:02d}" for i in range(1, 15)]
                               + [f"PX-{i:02d}" for i in range(1, 7)] + [f"ENG-{i:02d}" for i in range(1, 10)]
                               + ["MK-01"] + [f"PW-{i:02d}" for i in range(1, 11)]
                               + [f"IDEA-{i:02d}" for i in range(1, 7)] + [f"KI-{i:02d}" for i in range(1, 11)]
                               + [f"AX-{i:02d}" for i in range(1, 13)] + [f"DP-{i:02d}" for i in range(1, 5)]
                               + [f"FI-{i:02d}" for i in range(1, 11)] + [f"UC-{i:02d}" for i in range(1, 25)]
                               + [f"RG-{i:02d}" for i in range(1, 7)] + [f"RG-P{i:02d}" for i in range(1, 9)])
    for c in cases:
        fp = c.fingerprint
        assert fp["kind"] in ("fingerprint", "future", "engine-change", "feature", "report", "font", "quirk",
                              "idea", "known-issue", "accessibility", "regression", "inventory"), c.id
        assert (fp["kind"] == "regression") == c.id.startswith("regressions/"), c.id
        assert (fp["kind"] == "known-issue") == c.id.startswith("known-issues/"), c.id
        if fp["kind"] == "known-issue":
            assert c.known_issues and all(re.match(r"W-\d+$", i["id"]) and
                                          i["url"].startswith("https://help.salesforce.com/s/issue?id=")
                                          for i in c.known_issues), c.id
        assert (fp["kind"] == "idea") == c.id.startswith("ideas/"), c.id
        if fp["kind"] == "idea":
            assert c.ideas and all(i["url"].startswith("https://ideas.salesforce.com/s/idea/") for i in c.ideas), c.id
        assert (fp["kind"] == "engine-change") == (fp["since"] == "none" and fp["id"].startswith("ENG")) or \
            fp["kind"] == "feature", c.id
        assert fp["kind"] == "report" or (fp["checks"] and fp["since"] and (fp["date"] or fp["since"] == "none")), c.id
        # A parsing case scores a failed render as fail (render_error), so it needs no sentinel.
        assert fp.get("sentinel") or fp.get("render_error") == "fail", \
            f"{c.id} needs a sentinel so a broken render reads as inconclusive"
        for chk in fp["checks"] + fp.get("sentinel", []):
            assert chk["type"] in CHECK_TYPES, (c.id, chk)
            for key in ("pattern",):
                if key in chk:
                    re.compile(chk[key])
        fpm.version_key(fp["since"] or "0")
        assert "fingerprint/" in c.id or "future/" in c.id or c.id.startswith(
            ("fonts/aums-", "page/p", "markup/", "quirks/pw", "ideas/idea", "known-issues/ki", "accessibility/", "regressions/",
             "fonts/inventory-", "i18n/coverage-"))


def make_pdf(path: Path, draw, pagesize=letter, producer=None):
    c = canvas.Canvas(str(path), pagesize=pagesize, invariant=1)
    if producer:
        c.setProducer(producer)
    draw(c, pagesize[1])
    c.showPage()
    c.save()


def case_dir(tmp_path, name, draw, **kw):
    d = tmp_path / name
    d.mkdir()
    make_pdf(d / "output.pdf", draw, **kw)
    (d / "observed.json").write_text(json.dumps({"ok": True}))
    return d


def fp_case(checks, sentinel=(), kind="fingerprint", fid="FP-99", since="9.0.8"):
    return Case(id="fingerprint/x", path=Path("x"), title="t",
                fingerprint={"id": fid, "kind": kind, "since": since, "date": "2015", "guess": "fail",
                             "checks": list(checks), "sentinel": list(sentinel)})


def inch(v):
    return v * 72


def test_pixel_region_and_words(tmp_path):
    def draw(c, h):
        c.setFillColorRGB(40 / 255, 80 / 255, 220 / 255)
        c.roundRect(inch(1), h - inch(2), inch(2), inch(1), inch(0.4), stroke=0, fill=1)
        c.setFillColorRGB(0, 0, 0)
        c.setFont("Helvetica", 10)
        c.drawString(inch(1), h - inch(3), "TABMARK")
    d = case_dir(tmp_path, "a", draw)
    rounded = fp_case([{"type": "pixel", "at_in": [1.04, 1.04], "color": "#ffffff"}],
                      [{"type": "pixel", "at_in": [2.0, 1.5], "color": "#2850dc"}])
    assert fpm.score_case(rounded, d).result == "pass"
    square = fp_case([{"type": "pixel", "at_in": [1.04, 1.04], "color": "#2850dc"}])
    assert fpm.score_case(square, d).result == "fail"
    region = fp_case([{"type": "region", "rect_in": [1, 1, 3, 2], "color": "#2850dc", "min_frac": 0.8}])
    assert fpm.score_case(region, d).result == "pass"
    w_ok = fp_case([{"type": "words", "pattern": "TABMARK", "min_in": 0.9, "max_in": 2.0}])
    assert fpm.score_case(w_ok, d).result == "pass"
    w_bad = fp_case([{"type": "words", "pattern": "TABMARK", "min_in": 2.0}])
    assert fpm.score_case(w_bad, d).result == "fail"
    # TABMARK's glyph box top sits a little above the 3in baseline
    w_box = fp_case([{"type": "words", "pattern": "TABMARK", "left_in": [0.95, 1.05], "top_in": [2.8, 3.0]}])
    assert fpm.score_case(w_box, d).result == "pass"
    w_low = fp_case([{"type": "words", "pattern": "TABMARK", "top_in": [5, 6]}])
    assert fpm.score_case(w_low, d).result == "fail"


def test_page_text_pages_max_and_outline(tmp_path):
    d = tmp_path / "multi"
    d.mkdir()
    c = canvas.Canvas(str(d / "output.pdf"), pagesize=letter, invariant=1)
    for i, word in enumerate(["ONEWORD", "TWOWORD"]):
        c.setFont("Helvetica", 12)
        c.drawString(72, 700, word)
        c.bookmarkPage(f"p{i}")
        c.addOutlineEntry(f"Chapter {word}", f"p{i}", level=0)
        c.showPage()
    c.save()
    (d / "observed.json").write_text(json.dumps({"ok": True}))
    good = fp_case([{"type": "page_text", "page": 2, "pattern": "TWOWORD"},
                    {"type": "page_text", "page": 1, "pattern": "TWOWORD", "present": False},
                    {"type": "pages", "min": 2, "max": 2},
                    {"type": "outline", "min": 2, "pattern": "TWOWORD"}])
    assert fpm.score_case(good, d).result == "pass"
    assert fpm.score_case(fp_case([{"type": "pages", "max": 1}]), d).result == "fail"
    assert fpm.score_case(fp_case([{"type": "page_text", "page": 1, "pattern": "TWOWORD"}]), d).result == "fail"
    assert fpm.score_case(fp_case([{"type": "outline", "min": 3}]), d).result == "fail"


def test_engine_change_is_reported_separately(tmp_path):
    d = case_dir(tmp_path, "e", lambda c, h: c.drawString(72, 700, "ENGMARK"))
    eng = fp_case([{"type": "text", "pattern": "ENGMARK"}], kind="engine-change", fid="ENG-99", since="none")
    s = fpm.score_case(eng, d)
    assert s.result == "pass"
    delta = fpm.write_report([s], fpm.estimate([s]), None, tmp_path / "f.md", tmp_path / "f.json")
    assert delta["enginePassing"] == ["ENG-99"] and delta["futurePassing"] == []
    assert "replaced the renderer" in (tmp_path / "f.md").read_text()
    assert fpm.version_key("none") > fpm.version_key("10.8.0")


def test_font_catalog_and_idea_report(tmp_path):
    def draw(c, h):
        c.setFont("Helvetica", 12)
        c.drawString(72, 700, "FONTMARK")
    d = case_dir(tmp_path, "f", draw)
    assert fpm.score_case(fp_case([{"type": "font", "name": "Helvetica"}]), d).result == "pass"
    assert fpm.score_case(fp_case([{"type": "font", "name": "(?i)roboto", "present": False}]), d).result == "pass"
    assert fpm.score_case(fp_case([{"type": "catalog", "key": "Lang", "pattern": "en"}]), d).result == "fail"
    assert fpm.score_case(fp_case([{"type": "struct_alt", "pattern": "x"}]), d).result == "fail"
    idea = Case(id="ideas/x", path=Path("x"), title="Watch", ideas=[
        {"url": "https://ideas.salesforce.com/s/idea/a0B1", "title": "More fonts", "status": "Open", "points": 5,
         "checked": "2026-12-06"}],
        fingerprint={"id": "IDEA-99", "kind": "idea", "since": "none", "date": "", "guess": "fail",
                     "checks": [{"type": "font", "name": "Helvetica"}], "sentinel": []})
    quirk = fp_case([{"type": "font", "name": "(?i)roboto"}], kind="quirk", fid="PW-99", since="none")
    scores = [fpm.score_case(idea, d), fpm.score_case(quirk, d)]
    assert [s.result for s in scores] == ["pass", "fail"]
    delta = fpm.write_report(scores, fpm.estimate(scores), None, tmp_path / "i.md", tmp_path / "i.json",
                             [("images/data-uri", idea.ideas)])
    md = (tmp_path / "i.md").read_text()
    assert delta["ideaPassing"] == ["IDEA-99"] and delta["quirksGone"] == ["PW-99"]
    assert "[More fonts](https://ideas.salesforce.com/s/idea/a0B1) (Open, 5 points, checked 2026-12-06)" in md
    assert "`images/data-uri`" in md and "Recorded quirks no longer seen" in md


def test_region_ratio_ref_color(tmp_path):
    def draw(c, h):
        c.setFillColorRGB(1, 0, 0)
        c.rect(inch(1), h - inch(2), inch(2), inch(1), stroke=0, fill=1)
        c.setFillColorRGB(0, 0, 1)
        c.rect(inch(1), h - inch(4), inch(3), inch(1), stroke=0, fill=1)
    d = case_dir(tmp_path, "r", draw)
    chk = {"type": "region_ratio", "rect_in": [0.5, 3, 5, 4], "ref_rect_in": [0.5, 1, 5, 2],
           "color": "#0000ff", "ref_color": "#ff0000", "tol": 60, "min_ratio": 1.4}
    assert fpm.score_case(fp_case([chk]), d).result == "pass"
    assert fpm.score_case(fp_case([dict(chk, min_ratio=1.6)]), d).result == "fail"
    assert fpm.score_case(fp_case([dict(chk, min_ratio=1.0, max_ratio=1.6)]), d).result == "pass"
    assert fpm.score_case(fp_case([dict(chk, min_ratio=1.0, max_ratio=1.3)]), d).result == "fail"
    red = {"type": "region", "rect_in": [1.1, 1.1, 2.9, 1.9], "color": "#ff0000", "tol": 60, "min_frac": 0.8}
    green = dict(red, color="#00ff00")
    assert fpm.score_case(fp_case([{"type": "any", "checks": [green, red]}]), d).result == "pass"
    assert fpm.score_case(fp_case([{"type": "any", "checks": [green]}]), d).result == "fail"


def test_text_size_info_and_sentinel(tmp_path):
    def draw(c, h):
        c.setFont("Helvetica", 12)
        c.drawString(72, h - 72, "z. LATIN26")
    d = case_dir(tmp_path, "b", draw, pagesize=(498.9, 708.66), producer="OpenPDF 1.3.30")
    assert fpm.score_case(fp_case([{"type": "text", "pattern": r"z\.\s*LATIN26"},
                                   {"type": "text", "pattern": "@", "present": False},
                                   {"type": "page_size", "size_pt": [708.66, 498.9]}]), d).result == "pass"
    assert fpm.score_case(fp_case([{"type": "info", "field": "Producer", "pattern": "(?i)flying"}]), d).result == "fail"
    # A failed sentinel means the page did not render as designed: inconclusive, not fail.
    s = fpm.score_case(fp_case([{"type": "text", "pattern": "LATIN26"}], [{"type": "text", "pattern": "NOPE"}]), d)
    assert s.result == "inconclusive"
    rep = fpm.score_case(fp_case([], [{"type": "text", "pattern": "LATIN"}], kind="report", fid="FP-01"), d)
    assert rep.result == "info" and "OpenPDF" in rep.details[-1] and "9.4.0" in rep.details[-1]


def test_failed_render_is_inconclusive(tmp_path):
    d = tmp_path / "c"
    d.mkdir()
    (d / "observed.json").write_text(json.dumps({"ok": False, "error": "boom"}))
    assert fpm.score_case(fp_case([{"type": "text", "pattern": "x"}]), d).result == "inconclusive"


def S(fid, since, result, kind="fingerprint"):
    return fpm.Score(id=fid, case=fid, kind=kind, since=since, date=since, guess="", title="", result=result)


def test_estimate_brackets_and_out_of_order():
    scores = [S("A", "R8", "pass"), S("B", "8.99.x", "pass"), S("C", "9.0.2", "pass"), S("D", "9.0.2", "fail"),
              S("E", "9.0.8", "fail"), S("F", "9.1.14", "pass"), S("G", "9.4.0", "fail"), S("X", "9.0.2", "inconclusive")]
    est = fpm.estimate(scores)
    # One of C/D must be out of order (same version), plus F; the best split is after 8.99.x or after 9.0.2.
    assert len(est["outOfOrder"]) == 2 and "F" in est["outOfOrder"]
    assert est["lower"] in ("8.99.x", "9.0.2")
    assert fpm.version_key("R8") < fpm.version_key("8.99.x") < fpm.version_key("9.0.2") < fpm.version_key("10.0.3")
    all_pass = fpm.estimate([S("A", "R8", "pass"), S("B", "9.0.8", "pass")])
    assert all_pass["upper"] is None and "or later" in all_pass["summary"]


def test_cli_fingerprint_against_mock_org(org, tmp_path):  # noqa: F811
    only = ["--only", "fingerprint/fp01-pdf-producer,fingerprint/fp03-last-child,future/fut11-has-selector"]
    assert run(tmp_path, *only, "run") == 0
    assert run(tmp_path, *only, "fingerprint", "--fail-on", "future") == 0
    rep = json.loads((tmp_path / "out/fingerprint.json").read_text())
    by_id = {c["id"]: c for c in rep["cases"]}
    # The mock ignores CSS, so hidden markers stay visible: real fails, not errors.
    assert by_id["FP-03"]["result"] == "fail"
    assert by_id["FUT-11"]["result"] == "fail"
    assert by_id["FP-01"]["result"] == "info"
    assert "Estimate" in (tmp_path / "out/fingerprint.md").read_text()
    # accept stores the fingerprint baseline; a later flip of a future case to pass is flagged.
    assert run(tmp_path, "accept") == 0
    assert (tmp_path / "base/fingerprint.json").exists()
    base = json.loads((tmp_path / "base/fingerprint.json").read_text())
    for c in base["cases"]:
        if c["id"] == "FUT-11":
            c["result"] = "fail"
    (tmp_path / "base/fingerprint.json").write_text(json.dumps(base))
    out_case = tmp_path / "out/cases/future/fut11-has-selector"
    make_pdf(out_case / "output.pdf", lambda c, h: (c.setFont("Helvetica", 12), c.drawString(72, h - 72, "HASSENTINEL")))
    assert run(tmp_path, *only, "fingerprint", "--fail-on", "future") == 2
    rep = json.loads((tmp_path / "out/fingerprint.json").read_text())
    assert rep["futurePassing"] == ["FUT-11"]
    assert rep["changes"] == [{"id": "FUT-11", "case": "future/fut11-has-selector", "kind": "future",
                               "from": "fail", "to": "pass"}]


def test_known_issue_checks_and_report(tmp_path):
    def draw(c, h):
        c.setFont("Helvetica", 12)
        c.drawString(72, 700, "KIMARK")
        c.bookmarkPage("s1")
        c.linkRect("", "s1", (72, 690, 200, 710), relative=0)
        c.linkURL("https://example.com", (72, 650, 200, 670), relative=0)
    d = case_dir(tmp_path, "k", draw)
    assert fpm.score_case(fp_case([{"type": "link_annot", "internal": True, "min": 1}]), d).result == "pass"
    assert fpm.score_case(fp_case([{"type": "link_annot", "internal": False, "min": 1}]), d).result == "pass"
    assert fpm.score_case(fp_case([{"type": "link_annot", "internal": True, "min": 2}]), d).result == "fail"
    assert fpm.score_case(fp_case([{"type": "struct_tag", "tag": "TH"}]), d).result == "fail"
    ki = Case(id="known-issues/x", path=Path("x"), title="KI", known_issues=[
        {"id": "W-1", "url": "https://help.salesforce.com/s/issue?id=a02x", "title": "Bug", "status": "Closed",
         "checked": "2026-12-07"}],
        fingerprint={"id": "KI-99", "kind": "known-issue", "since": "none", "date": "", "guess": "fail",
                     "checks": [{"type": "text", "pattern": "KIMARK"}], "sentinel": []})
    s = fpm.score_case(ki, d)
    delta = fpm.write_report([s], fpm.estimate([s]), None, tmp_path / "k.md", tmp_path / "k.json", [],
                             [("css/lists", ki.known_issues)])
    md = (tmp_path / "k.md").read_text()
    assert delta["knownIssuePassing"] == ["KI-99"]
    assert "[W-1 Bug](https://help.salesforce.com/s/issue?id=a02x) (Closed, checked 2026-12-07)" in md
    assert "Known Issues linked to other cases" in md and "`css/lists`" in md
    # A failed render is inconclusive unless the case says render_error: fail.
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "observed.json").write_text('{"ok": false, "error": "PDF generation failed"}')
    assert fpm.score_case(ki, bad).result == "inconclusive"
    ki.fingerprint["render_error"] = "fail"
    assert fpm.score_case(ki, bad).result == "fail"


def tagged_case_dir(tmp_path):
    """A minimal tagged PDF: TH cells with Scope, an element /Lang, Figures with /Alt, PDF/UA XMP."""
    from pypdf import PdfWriter
    from pypdf.generic import (ArrayObject, BooleanObject, DecodedStreamObject, DictionaryObject, NameObject,
                               TextStringObject)
    w = PdfWriter()
    w.add_blank_page(612, 792)

    def el(tag, **kw):
        d = DictionaryObject({NameObject("/S"): NameObject("/" + tag)})
        for k, v in kw.items():
            d[NameObject("/" + k)] = v
        return d

    def scope(v):
        return DictionaryObject({NameObject("/O"): NameObject("/Table"), NameObject("/Scope"): NameObject("/" + v)})
    kids = ArrayObject([
        el("TH", A=scope("Column")), el("TH", A=ArrayObject([scope("Row")])),
        el("P", Lang=TextStringObject("de-DE")),
        el("Figure", Alt=TextStringObject("ORDER-1")), el("Figure", Alt=TextStringObject("ORDER-2"))])
    root = w._root_object
    root[NameObject("/StructTreeRoot")] = w._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/StructTreeRoot"),
        NameObject("/K"): el("Document", K=kids)}))
    root[NameObject("/MarkInfo")] = DictionaryObject({NameObject("/Marked"): BooleanObject(True)})
    xmp = DecodedStreamObject()
    xmp.set_data(b"<x:xmpmeta><pdfuaid:part>1</pdfuaid:part></x:xmpmeta>")
    xmp[NameObject("/Type")] = NameObject("/Metadata")
    root[NameObject("/Metadata")] = w._add_object(xmp)
    d = tmp_path / "tagged"
    d.mkdir()
    with open(d / "output.pdf", "wb") as f:
        w.write(f)
    (d / "observed.json").write_text(json.dumps({"ok": True}))
    return d


def test_structure_attribute_order_and_xmp_checks(tmp_path):
    d = tagged_case_dir(tmp_path)
    ok = lambda chk: fpm.score_case(fp_case([chk]), d).result  # noqa: E731
    assert ok({"type": "struct_attr", "tag": "TH", "key": "Scope", "pattern": "Column"}) == "pass"
    assert ok({"type": "struct_attr", "tag": "TH", "key": "Scope", "pattern": "Row"}) == "pass"  # /A as an array
    assert ok({"type": "struct_attr", "tag": "TH", "key": "Scope", "pattern": "Both"}) == "fail"
    assert ok({"type": "struct_attr", "key": "Lang", "pattern": "^de"}) == "pass"
    assert ok({"type": "struct_alt_order", "patterns": ["ORDER-1", "ORDER-2"]}) == "pass"
    assert ok({"type": "struct_alt_order", "patterns": ["ORDER-2", "ORDER-1"]}) == "fail"
    assert ok({"type": "struct_alt_order", "patterns": ["ORDER-1", "ORDER-9"]}) == "fail"
    assert ok({"type": "xmp", "pattern": "<pdfuaid:part>1</pdfuaid:part>"}) == "pass"
    assert ok({"type": "xmp", "pattern": "pdfaid:part", "present": False}) == "pass"


def test_inventory_and_regression_kinds(tmp_path):
    def draw(c, h):
        c.setFont("Courier", 12)
        c.drawString(72, 700, "INV")
    d = case_dir(tmp_path, "inv", draw)
    inv = fp_case([{"type": "fonts"}])
    inv.fingerprint["kind"] = "inventory"
    s = fpm.score_case(inv, d)
    assert s.result == "info" and "Courier (Type1, not embedded)" in s.details[0]
    rg = fp_case([{"type": "text", "pattern": "INV"}])
    rg.fingerprint.update(kind="regression", id="RG-99")
    r = fpm.score_case(rg, d)
    delta = fpm.write_report([s, r], fpm.estimate([s, r]), None, tmp_path / "r.md", tmp_path / "r.json")
    assert delta["regressionPassing"] == ["RG-99"]
    md = (tmp_path / "r.md").read_text()
    assert "Accessible-engine regressions" in md and "Inventory (recorded, not scored)" in md
