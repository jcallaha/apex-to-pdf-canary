"""HTML/XHTML feature support matrix: score cases/matrix/* probe by probe.

A matrix case is a group of probes, one per page. Each probe page has a label ("PROBE <id>"), a control line
("CTRL control", unstyled, in the default font) and the feature under test, written around the words BEFORE,
TARGET and AFTER. The case metadata lists the probes and what each should do:

  "matrix": {"probes": [
     {"id": "el-b", "area": "Elements: HTML 4.01 / XHTML 1.0", "feature": "<b>", "expects": "bold",
      "checks": [{"t": "font", "font": "Bold"}]}]}

Every check is scoped to the probe's page (found by its label), so the same marker words repeat on every page.

Status per probe:
  Supported    every counted check passes
  Partial      some pass
  Ignored      the page rendered but no counted check passes (usually: shown as plain text)
  Error        Blob.toPdf() failed on the probe on its own
  Inconclusive the PDF rendered but the probe's page is missing (another probe swallowed it)

When a group fails to render, or a probe's label is missing, `run` re-renders each affected probe on its own
(isolate_html) into out/cases/<case>/isolate/<probe>/, so one bad element does not hide the rest.

Check types ("t"); words default to TARGET, distances are inches, "info": true reports without counting:
  text       {"re", "present"}                 regex on the page text
  font       {"word", "font"}                  BaseFont of the text run holding word matches the regex
  size       {"word", "min", "max"}            font size of word / font size of CTRL
  same_line  {"a", "b", "want"}                vertical extents of the two words overlap
  dy         {"a", "b", "min", "max"}          top(b) - top(a)
  dx         {"word", "min", "max"}            left(word) - left(CTRL)
  gap        {"a", "b", "min", "max"}          left(b) - right(a)
  center     {"word", "tol"}                   word centred on the page
  right      {"word", "tol"}                   word's right edge at the right margin
  line       {"word", "where": under|through}  a horizontal rule across the word
  color      {"word", "color", "tol"}          dominant ink colour inside the word box
  bg         {"word", "color", "min"}          fraction of the (padded) word box in a background colour
  ink_box    {"color", "tol", "w": [lo, hi], "h": [lo, hi], "left": [lo, hi], "right": [lo, hi], "rel_top": [lo, hi]}
                                               bounding box of a colour ("ink" = anything not white) below
                                               the control line; rel_top is measured from there
  abs        {"word", "left": [lo, hi]}        the word's left edge on the page
  ink_left   {"word", "min"}                   ink left of the word (a list marker)
  marker_fill {"word", "min", "max"}           how much of the marker's bounding box is filled (square ~1, circle low)
  hline      {"a", "b", "frac", "thick": [lo, hi]}   horizontal rule between two words, and its thickness
  vline_left {"word"}                          a vertical rule left of the word (a border)
  box_around {"word", "min"}                   non-text ink round the word (an input box, a button)
  ink_between {"a", "b", "min", "gap"}         non-text ink between two words on one line (a widget), and
                                               at least "gap" of space
  ink_more   {"a", "b", "c", "ratio"}          ink(b..c) >= ratio * ink(a..b): checked vs unchecked
  pixel_at   {"x_of", "y_of", "color", "tol"}  pixel at x centre of one word and y centre of another
  info       {"field", "re"}                   PDF document info
  acroform   {"min"}                           interactive form fields (widget annotations) on the page
  link       {"re"}                            a link annotation on the page with a matching URI
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .fingerprint import Evidence, _close, _rgb

STATUSES = ("Supported", "Partial", "Ignored", "Error", "Inconclusive")
PROBE_RE = re.compile(r"<!--probe:([\w.-]+)-->(.*?)<!--/probe:\1-->", re.S)
WHITE = (255, 255, 255)


def isolate_html(html: str, probe_id: str) -> str:
    """The group document with every probe but one removed."""
    probes = list(PROBE_RE.finditer(html))
    if not probes:
        return html
    keep = next((m for m in probes if m.group(1) == probe_id), None)
    if keep is None:
        raise KeyError(probe_id)
    body = keep.group(0).replace('class="pg brk"', 'class="pg"')
    return html[:probes[0].start()] + body + html[probes[-1].end():]


def probe_ids(case) -> list[str]:
    return [p["id"] for p in (case.matrix or {}).get("probes", [])]


class ProbeEvidence(Evidence):
    """Evidence plus per-page text runs with fonts, and word lookup by page."""

    def __init__(self, case_dir: Path):
        super().__init__(case_dir)
        self._runs = {}
        self._pages_text = None

    def page_texts(self) -> list[str]:
        if self._pages_text is None:
            self._pages_text = self.text.split("\f")
        return self._pages_text

    def find_page(self, probe_id: str) -> int | None:
        pat = re.compile(r"PROBE\s+" + re.escape(probe_id) + r"(?![\w-])")
        for i, t in enumerate(self.page_texts()):
            if pat.search(t):
                return i + 1
        return None

    def runs(self, page: int) -> list[tuple[str, str, float]]:
        """(text, BaseFont, effective size in pt) for every text-showing operation on the page."""
        if page not in self._runs:
            out = []

            def visit(text, cm, tm, font, size):
                if not text.strip():
                    return
                base = str((font or {}).get("/BaseFont", "")) if font else ""
                # Effective size: Tf size scaled by the vertical scale of the text and CTM.
                sy = abs(tm[3] * cm[3] + tm[2] * cm[1]) or abs(tm[0] * cm[0]) or 1.0
                out.append((text, base.lstrip("/"), float(size) * sy))
            try:
                self.reader.pages[page - 1].extract_text(visitor_text=visit)
            except Exception:
                pass
            self._runs[page] = out
        return self._runs[page]

    def word(self, page: int, pattern: str, nth: int = 0):
        """A word token matching the pattern, allowing punctuation around it; failing that, a token that
        contains it (an ignored <select> runs its options together: TARGETOTHER)."""
        words = self.words(page)
        ws = [w for w in words if re.search(r"^\W*(?:" + pattern + r")\W*$", w[0])]
        if not ws:
            ws = [w for w in words if re.search(pattern, w[0]) and not w[0].startswith("PROBE")]
        return ws[nth] if len(ws) > nth else None

    def text_mask(self, page: int, pad: float = 0.015):
        """Function telling whether a pixel (x, y in px) lies inside any word box: text is not a border."""
        img, sx, sy = self.image(page)
        boxes = [(int((w[1] - pad) * sx), int((w[3] - pad) * sy), int((w[2] + pad) * sx), int((w[4] + pad) * sy))
                 for w in self.words(page)]
        return lambda x, y: any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)


@dataclass
class Row:
    id: str
    case: str
    area: str
    feature: str
    expects: str
    status: str
    isolated: bool = False
    passed: int = 0
    counted: int = 0
    details: list[str] = field(default_factory=list)


# ---- checks -------------------------------------------------------------------------------------------

def _need(ev, page, name):
    w = ev.word(page, name)
    if w is None:
        raise LookupError(f"no word {name!r} on the page")
    return w


def _crop(ev, page, rect):
    img, sx, sy = ev.image(page)
    x0, y0, x1, y1 = rect
    x0, x1 = max(0, int(x0 * sx)), min(img.size[0], int(x1 * sx))
    y0, y1 = max(0, int(y0 * sy)), min(img.size[1], int(y1 * sy))
    if x1 <= x0 or y1 <= y0:
        return None, sx, sy
    return img.crop((x0, y0, x1, y1)), sx, sy


def _ink(px, tol=40) -> bool:
    return not _close(px, WHITE, tol)


def _frac(crop, pred) -> float:
    if crop is None:
        return 0.0
    raw = crop.tobytes()
    n = len(raw) // 3
    return sum(1 for i in range(0, len(raw), 3) if pred(raw[i:i + 3])) / max(n, 1)


def _rows(crop, pred):
    """Fraction of matching pixels in each row of the crop."""
    w, h = crop.size
    raw = crop.tobytes()
    out = []
    for y in range(h):
        row = raw[y * w * 3:(y + 1) * w * 3]
        out.append(sum(1 for i in range(0, len(row), 3) if pred(row[i:i + 3])) / max(w, 1))
    return out


def _cols(crop, pred):
    w, h = crop.size
    px = crop.load()
    return [sum(1 for y in range(h) if pred(px[x, y])) / max(h, 1) for x in range(w)]


def _nontext_frac(ev, page, rect) -> float:
    """Fraction of the rect that is inked outside every word box."""
    img, sx, sy = ev.image(page)
    in_text = ev.text_mask(page)
    x0, y0 = max(0, int(rect[0] * sx)), max(0, int(rect[1] * sy))
    x1, y1 = min(img.size[0], int(rect[2] * sx)), min(img.size[1], int(rect[3] * sy))
    if x1 <= x0 or y1 <= y0:
        return 0.0
    px = img.load()
    n = hit = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            if in_text(x, y):
                continue
            n += 1
            hit += _ink(px[x, y], 30)
    return hit / max(n, 1)


def _run_font(ev, page, word):
    for text, base, size in ev.runs(page):
        if re.search(word, text):
            return base, size
    return None


def run_check(chk: dict, ev: ProbeEvidence, page: int) -> tuple[bool, str]:
    t = chk["t"]
    word = chk.get("word", "TARGET")
    if t == "text":
        txt = ev.page_texts()[page - 1] if page - 1 < len(ev.page_texts()) else ""
        found = re.search(chk["re"], txt) is not None
        want = chk.get("present", True)
        return found == want, f"/{chk['re']}/ {'found' if found else 'not found'}"
    if t == "font":
        r = _run_font(ev, page, word)
        if r is None:
            return False, f"no text run with {word}"
        return re.search(chk["font"], r[0]) is not None, f"{word} in {r[0]} (want /{chk['font']}/)"
    if t == "size":
        r, c = _run_font(ev, page, word), _run_font(ev, page, "CTRL")
        if r is None or c is None or not c[1]:
            return False, "no size for word or control"
        ratio = r[1] / c[1]
        ok = chk.get("min", 0) <= ratio <= chk.get("max", 1e9)
        return ok, f"{word} {r[1]:.1f}pt = {ratio:.2f}x control"
    if t == "acroform":
        annots = ev.reader.pages[page - 1].get("/Annots", []) or []
        n = sum(1 for a in annots if str(a.get_object().get("/Subtype", "")) == "/Widget")
        return n >= chk.get("min", 1), f"{n} interactive form field(s) on the page"
    if t == "info":
        val = str((ev.reader.metadata or {}).get("/" + chk["field"], ""))
        return re.search(chk["re"], val) is not None, f"{chk['field']} = {val!r}"
    if t == "link":
        uris = []
        for a in ev.reader.pages[page - 1].get("/Annots", []) or []:
            a = a.get_object()
            act = a.get("/A")
            if act is not None:
                uris.append(str(act.get_object().get("/URI", act.get_object().get("/S", ""))))
        return any(re.search(chk["re"], u) for u in uris), f"links {uris[:4]}"

    # Geometry and raster checks need words and page images.
    pw = float(ev.reader.pages[page - 1].mediabox.width) / 72
    if t == "same_line":
        a, b = _need(ev, page, chk["a"]), _need(ev, page, chk.get("b", word))
        same = a[3] < b[4] and b[3] < a[4]
        return same == chk.get("want", True), f"{chk['a']} y {a[3]:.2f}-{a[4]:.2f}, {chk.get('b', word)} y {b[3]:.2f}-{b[4]:.2f}"
    if t == "dy":
        a, b = _need(ev, page, chk["a"]), _need(ev, page, chk.get("b", word))
        d = b[3] - a[3]
        return chk.get("min", -1e9) <= d <= chk.get("max", 1e9), f"dy {d:.2f} in"
    if t == "dx":
        w, c = _need(ev, page, word), _need(ev, page, "CTRL")
        d = w[1] - c[1]
        return chk.get("min", -1e9) <= d <= chk.get("max", 1e9), f"{word} indent {d:.2f} in"
    if t == "gap":
        a, b = _need(ev, page, chk["a"]), _need(ev, page, chk["b"])
        d = b[1] - a[2]
        return chk.get("min", -1e9) <= d <= chk.get("max", 1e9), f"gap {chk['a']}..{chk['b']} {d:.2f} in"
    if t == "center":
        w = _need(ev, page, word)
        off = (w[1] + w[2]) / 2 - pw / 2
        return abs(off) <= chk.get("tol", 0.3), f"{word} centre {off:+.2f} in from page centre"
    if t == "right":
        w, c = _need(ev, page, word), _need(ev, page, "CTRL")
        off = (pw - c[1]) - w[2]   # right margin mirrors the control's left edge
        return abs(off) <= chk.get("tol", 0.3), f"{word} right edge {off:.2f} in from the right margin"
    if t == "line":
        w = _need(ev, page, word)
        h = w[4] - w[3]
        band = (w[3] + 0.78 * h, w[4] + 0.06) if chk.get("where", "under") == "under" else (w[3] + 0.3 * h, w[3] + 0.75 * h)
        crop, _, _ = _crop(ev, page, (w[1] + 0.01, band[0], w[2] - 0.01, band[1]))
        if crop is None:
            return False, "empty band"
        best = max(_rows(crop, lambda p: _ink(p, 90)), default=0)
        return best >= 0.9, f"best row {best:.2f} dark across {word} ({chk.get('where', 'under')})"
    if t == "color":
        w = _need(ev, page, word)
        crop, _, _ = _crop(ev, page, (w[1], w[3], w[2], w[4]))
        if crop is None:
            return False, "empty word box"
        cols = [c for c in crop.getcolors(1 << 20) or [] if _ink(c[1], 90)]
        if not cols:
            return False, f"no ink in {word}"
        dom = max(cols)[1]
        hexc = "#%02x%02x%02x" % dom[:3]
        return _close(dom, _rgb(chk["color"]), chk.get("tol", 70)), f"{word} ink {hexc} (want {chk['color']})"
    if t == "bg":
        w = _need(ev, page, word)
        crop, _, _ = _crop(ev, page, (w[1] - 0.02, w[3] - 0.02, w[2] + 0.02, w[4] + 0.02))
        target = _rgb(chk["color"])
        f = _frac(crop, lambda p: _close(p, target, chk.get("tol", 60)))
        return f >= chk.get("min", 0.3), f"{f:.2f} of {word} box is {chk['color']}"
    if t == "ink_box":
        c = _need(ev, page, "CTRL")
        img, sx, sy = ev.image(page)
        top = c[4] + 0.03
        crop, _, _ = _crop(ev, page, (0, top, pw, img.size[1] / sy))
        if chk["color"] == "ink":
            match = lambda p: _ink(p, chk.get("tol", 30))
        else:
            target, tol = _rgb(chk["color"]), chk.get("tol", 60)
            match = lambda p: _close(p, target, tol)
        w_, h_ = crop.size
        px = crop.load()
        xs, ys = [], []
        for y in range(h_):
            for x in range(w_):
                if match(px[x, y]):
                    xs.append(x)
                    ys.append(y)
        if not xs:
            return False, f"no {chk['color']} ink"
        box = (min(xs) / sx, top + min(ys) / sy, (max(xs) + 1) / sx, top + (max(ys) + 1) / sy)
        bw, bh = box[2] - box[0], box[3] - box[1]
        ok = True
        for key, val in (("w", bw), ("h", bh), ("left", box[0]), ("right", box[2]), ("rel_top", box[1] - top)):
            if key in chk:
                lo, hi = chk[key]
                ok &= lo <= val <= hi
        return ok, f"{chk['color']} box x {box[0]:.2f}-{box[2]:.2f}, y {box[1]:.2f}-{box[3]:.2f} ({bw:.2f} x {bh:.2f} in)"
    if t == "abs":
        w = _need(ev, page, word)
        lo, hi = chk["left"]
        return lo <= w[1] <= hi, f"{word} left edge at {w[1]:.2f} in"
    if t in ("ink_left", "marker_fill"):
        # The list marker: ink in the strip left of the word.
        w = _need(ev, page, word)
        h = w[4] - w[3]
        crop, sx, sy = _crop(ev, page, (w[1] - max(0.3, 1.2 * h), w[3], w[1] - 0.01, w[4]))
        if crop is None:
            return False, "no room left of the word"
        if t == "ink_left":
            f = _frac(crop, lambda p: _ink(p, 60))
            return f >= chk.get("min", 0.01), f"{f:.3f} inked left of {word}"
        px = crop.load()
        pts = [(x, y) for y in range(crop.size[1]) for x in range(crop.size[0]) if _ink(px[x, y], 100)]
        if not pts:
            return False, f"no marker left of {word}"
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        fill = len(pts) / ((x1 - x0 + 1) * (y1 - y0 + 1))
        ok = chk.get("min", 0) <= fill <= chk.get("max", 1)
        return ok, f"marker {(x1 - x0 + 1) / sx:.2f} x {(y1 - y0 + 1) / sy:.2f} in, {fill:.2f} filled"
    if t == "hline":
        a, b = _need(ev, page, chk["a"]), _need(ev, page, chk.get("b", word))
        c = _need(ev, page, "CTRL")
        crop, sx, sy = _crop(ev, page, (c[1], a[4] + 0.005, pw - c[1], b[3] - 0.005))
        if crop is None:
            return False, "no space between the words"
        rows = _rows(crop, lambda p: _ink(p, 30))
        hits = [r >= chk.get("frac", 0.6) for r in rows]
        thick = max((len(m.group(0)) for m in re.finditer("1+", "".join("1" if h else "0" for h in hits))), default=0) / sy
        ok = thick > 0
        if "thick" in chk:
            ok &= chk["thick"][0] <= thick <= chk["thick"][1]
        return ok, f"rule thickness {thick:.3f} in"
    if t == "vline_left":
        w, c = _need(ev, page, word), _need(ev, page, "CTRL")
        crop, _, _ = _crop(ev, page, (c[1] - 0.1, w[3] - 0.05, w[1] - 0.01, w[4] + 0.05))
        if crop is None:
            return False, "no room left of the word"
        best = max(_cols(crop, lambda p: _ink(p, 30)), default=0)
        return best >= 0.85, f"best column {best:.2f} inked left of {word}"
    if t == "box_around":
        # Ink in a ring round the word, ignoring every word box (neighbouring text is not a border).
        w = _need(ev, page, word)
        f = _nontext_frac(ev, page, (w[1] - 0.12, w[3] - 0.1, w[2] + 0.12, w[4] + 0.1))
        return f >= chk.get("min", 0.03), f"{f:.3f} of the area round {word} inked (text excluded)"
    if t in ("ink_between", "ink_more"):
        def between(x, y):
            a, b = _need(ev, page, x), _need(ev, page, y)
            rect = (a[2] + 0.02, min(a[3], b[3]) - 0.08, b[1] - 0.02, max(a[4], b[4]) + 0.08)
            return _nontext_frac(ev, page, rect), b[1] - a[2]
        if t == "ink_between":
            f, gap = between(chk["a"], chk["b"])
            return f >= chk.get("min", 0.02) and gap >= chk.get("gap", 0.08), \
                f"{f:.3f} inked over a {gap:.2f} in gap {chk['a']}..{chk['b']}"
        f1, _ = between(chk["a"], chk["b"])
        f2, _ = between(chk["b"], chk["c"])
        return f2 >= chk.get("ratio", 1.2) * f1 and f2 > 0, f"ink {f1:.3f} then {f2:.3f}"
    if t == "pixel_at":
        x, y = _need(ev, page, chk["x_of"]), _need(ev, page, chk["y_of"])
        img, sx, sy = ev.image(page)
        px_x = min(int(((x[1] + x[2]) / 2 + chk.get("dx", 0)) * sx), img.size[0] - 1)
        px_y = min(int(((y[3] + y[4]) / 2) * sy), img.size[1] - 1)
        px = img.getpixel((px_x, px_y))
        return _close(px, _rgb(chk["color"]), chk.get("tol", 60)), \
            f"pixel = #{px[0]:02x}{px[1]:02x}{px[2]:02x} (want {chk['color']})"
    raise ValueError(f"unknown matrix check {t!r}")


def score_probe(probe: dict, case_id: str, ev: ProbeEvidence, page: int | None, isolated: bool) -> Row:
    row = Row(id=probe["id"], case=case_id, area=probe["area"], feature=probe["feature"],
              expects=probe.get("expects", ""), status="Inconclusive", isolated=isolated)
    if not ev.ok:
        row.status = "Error"
        row.details.append("render failed: " + str(ev.observed.get("error") or "no PDF"))
        return row
    if page is None:
        row.details.append("probe page not found in the PDF")
        return row
    for chk in probe["checks"]:
        try:
            ok, msg = run_check(chk, ev, page)
        except LookupError as e:
            ok, msg = False, str(e)
        except Exception as e:  # a broken PDF or tool failure: note it, count as not passing
            ok, msg = False, f"error: {type(e).__name__}: {e}"
        tag = "info" if chk.get("info") else ("ok" if ok else "no")
        row.details.append(f"{tag}: {chk['t']}: {msg}")
        if not chk.get("info"):
            row.counted += 1
            row.passed += ok
    if row.counted == 0 or row.passed == row.counted:
        row.status = "Supported"
    elif row.passed == 0:
        row.status = "Ignored"
    else:
        row.status = "Partial"
    return row


def _page_for(ev: ProbeEvidence, probe_id: str, n_probes: int) -> int | None:
    page = ev.find_page(probe_id) if ev.ok else None
    if page is None and ev.ok and n_probes == 1:
        page = 1  # a solo document whose label did not render (e.g. a frameset): score page 1
    return page


def needs_isolation(case, case_dir: Path) -> list[str]:
    """Probes to re-render alone: all of them when the group failed, else those whose page is missing."""
    ids = probe_ids(case)
    if len(ids) < 2:
        return []
    ev = ProbeEvidence(case_dir)
    if not ev.ok:
        return ids
    try:
        return [i for i in ids if ev.find_page(i) is None]
    except Exception:
        return ids


def isolate_request(case, probe_id: str) -> dict:
    req = dict(case.request)
    req["html"] = isolate_html(case.request["html"], probe_id)
    return req


def score_case(case, case_dir: Path) -> list[Row]:
    probes = case.matrix.get("probes", [])
    group = ProbeEvidence(case_dir)
    rows = []
    for p in probes:
        iso = case_dir / "isolate" / p["id"]
        if (iso / "observed.json").exists():
            ev = ProbeEvidence(iso)
            rows.append(score_probe(p, case.id, ev, _page_for(ev, p["id"], 1), True))
        else:
            rows.append(score_probe(p, case.id, group, _page_for(group, p["id"], len(probes)), False))
    return rows


# ---- report -------------------------------------------------------------------------------------------

def write_report(rows: list[Row], base: dict | None, out_md: Path, out_json: Path, run_line: str = "") -> dict:
    base_status = {r["id"]: r["status"] for r in (base or {}).get("rows", [])}
    changes = [{"id": r.id, "feature": r.feature, "area": r.area, "from": base_status[r.id], "to": r.status}
               for r in rows if r.id in base_status and base_status[r.id] != r.status]
    new = [r.id for r in rows if base and r.id not in base_status]
    areas: dict[str, list[Row]] = {}
    for r in rows:
        areas.setdefault(r.area, []).append(r)
    counts = {s: sum(1 for r in rows if r.status == s) for s in STATUSES}
    lines = ["# HTML / XHTML support matrix", ""]
    if run_line:
        lines += [f"Org: {run_line}", ""]
    lines += [f"{len(rows)} features: " + ", ".join(f"{counts[s]} {s}" for s in STATUSES if counts[s]) + ".", "",
              "Supported = every check passes; Partial = some do; Ignored = renders, but none do (usually shown as "
              "plain text); Error = Blob.toPdf() fails on it alone; Inconclusive = its page went missing.", ""]
    if changes:
        lines += ["## Changed since baseline", ""] + \
                 [f"- **{c['feature']}** (`{c['id']}`): {c['from']} → {c['to']}" for c in changes] + [""]
    lines += ["## Summary by area", "", "| Area | " + " | ".join(STATUSES) + " |", "|---|" + "---|" * len(STATUSES)]
    for area, rs in areas.items():
        lines.append(f"| {area} | " + " | ".join(str(sum(1 for r in rs if r.status == s) or "") for s in STATUSES) + " |")
    lines.append("")
    for area, rs in areas.items():
        lines += [f"## {area}", "", "| Feature | Status | Expected | Evidence |", "|---|---|---|---|"]
        for r in rs:
            ev = "; ".join(d for d in r.details if not d.startswith("ok:")) if r.status != "Supported" else \
                "; ".join(r.details)
            if r.isolated:
                ev = "(rendered alone) " + ev
            esc = lambda s: s.replace("|", "/").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ")
            lines.append(f"| {esc(r.feature)} | **{r.status}** | {esc(r.expects)} | {esc(ev)[:260]} |")
        lines.append("")
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out_json.write_text(json.dumps({"counts": counts, "changes": changes, "new": new,
                                    "rows": [asdict(r) for r in rows]}, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    return {"changes": changes, "new": new, "counts": counts}


STATUS_COLOUR = {"Supported": "#15803d", "Partial": "#b45309", "Ignored": "#667085", "Error": "#b91c1c",
                 "Inconclusive": "#7c3aed"}


def html_section(out: Path) -> str:
    """The support matrix as a collapsible block for out/report.html ("" when matrix has not run)."""
    import html as _h
    path = out / "support-matrix.json"
    if not path.exists():
        return ""
    data = json.loads(path.read_text(encoding="utf-8"))
    e = lambda x: _h.escape(str(x))
    badge = lambda s: (f'<span class="badge" style="background:{STATUS_COLOUR.get(s, "#475467")}">{e(s)}</span>')
    changed = {c["id"]: c for c in data.get("changes", [])}
    areas: dict[str, list] = {}
    for r in data["rows"]:
        areas.setdefault(r["area"], []).append(r)
    blocks = []
    for area, rows in areas.items():
        counts = " ".join(f'{badge(s)} {sum(1 for r in rows if r["status"] == s)}' for s in STATUSES
                          if any(r["status"] == s for r in rows))
        trs = "".join(
            f'<tr><td>{e(r["feature"])}</td><td>{badge(r["status"])}'
            + (f' <span class="badge changed">was {e(changed[r["id"]]["from"])}</span>' if r["id"] in changed else "")
            + f'</td><td>{e(r["expects"])}</td>'
            f'<td><a href="#" onclick="document.getElementById(\'find\').value=\'{e(r["case"])}\';applyFilters();return false">'
            f'{e(r["case"].split("/")[-1])}</a>{" (alone)" if r.get("isolated") else ""}</td>'
            f'<td class="meta">{e("; ".join(r["details"]))[:400]}</td></tr>' for r in rows)
        blocks.append(f'<details><summary><b>{e(area)}</b> {counts}</summary><table class="fp"><tr><th>Feature</th>'
                      f'<th>Status</th><th>Expected</th><th>Case</th><th>Evidence</th></tr>{trs}</table></details>')
    total = " · ".join(f'{v} {k}' for k, v in data.get("counts", {}).items() if v)
    note = f'<p><b>Changed since baseline:</b> {len(changed)}</p>' if changed else ""
    return (f'<details class="case fpbox" open><summary><b>HTML / XHTML support matrix</b> <span>{e(total)}</span>'
            f'</summary><div class="body">{note}{"".join(blocks)}</div></details>')
