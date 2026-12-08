"""Score fingerprint and future cases against the rendered PDFs.

A case opts in with a "fingerprint" block in its metadata:

  "fingerprint": {
    "id": "FP-11", "kind": "fingerprint" | "future" | "engine-change" | "feature" | "report" | "font"
                          | "quirk" | "idea" | "known-issue" | "accessibility" | "regression" | "inventory",
    "since": "9.0.8", "date": "2015-09",          # first Flying Saucer release with the change
    "guess": "fail",                              # what we expect Salesforce to do today (a guess)
    "checks":   [ ... ],                          # all must hold for "pass"
    "sentinel": [ ... ]                           # must hold, or the result is "inconclusive"
    "render_error": "fail"                        # optional: a failed render scores fail, not inconclusive
  }

Check types (coordinates are inches from the top-left corner of the page):
  {"type": "text", "pattern": re, "present": true|false}
  {"type": "text_count", "pattern": re, "min": n}
  {"type": "pages", "min": n, "max": n}
  {"type": "page_text", "page": n, "pattern": re, "present": true|false}   # text on one page only
  {"type": "outline", "min": n, "pattern": re}                 # PDF bookmarks: count, and one title matching
  {"type": "page_size", "size_pt": [w, h], "tol": 3}           # either orientation
  {"type": "info", "field": "Producer", "pattern": re}
  {"type": "pixel", "at_in": [x, y], "color": "#rrggbb", "tol": 70, "negate": false}
  {"type": "region", "rect_in": [x0, y0, x1, y1], "color": "#rrggbb", "tol": 70,
   "min_frac": f, "max_frac": f}
  {"type": "region_ratio", "rect_in": [...], "ref_rect_in": [...], "color": "#rrggbb", "tol": 70, "min_ratio": r,
   "max_ratio": r}
                                                               # colour coverage of rect vs ref_rect
                                                               # ("ref_color" counts another colour in ref_rect)
  {"type": "words", "pattern": re, "min_in": x, "max_in": x, "min_y_in": y, "max_y_in": y,
   "left_in": [lo, hi], "top_in": [lo, hi],
   "page": n, "mode": "all"|"any"}                             # word edges: left/right, top/bottom
  {"type": "tagged"}                                           # StructTreeRoot + MarkInfo/Marked
  {"type": "embedded_font", "name": re, "glyphs": n, "head_modified": iso}
                                                               # glyph count (maxp) and/or head.modified date
                                                               # of the embedded font file
  {"type": "producer"}                                         # report only: classify the PDF library
  {"type": "font", "name": re, "present": true|false}          # any /BaseFont on any page matches
  {"type": "catalog", "key": "Lang", "pattern": re}            # document catalog entry, e.g. /Lang
  {"type": "struct_alt", "pattern": re}                        # a structure element carries /Alt text
  {"type": "any", "checks": [ ... ]}                           # at least one of the nested checks holds
  {"type": "struct_tag", "tag": "TH", "min": 1}                # structure elements with /S = tag (tagged PDFs)
  {"type": "link_annot", "internal": true, "min": 1}           # Link annotations; internal = /Dest or GoTo
  {"type": "struct_attr", "tag": "TH", "key": "Scope", "pattern": "Column", "min": 1}
                                                               # elements (any tag if none) whose own key or
                                                               # attribute (/A) matches, e.g. /Lang, /Scope
  {"type": "struct_alt_order", "patterns": [re, re, ...]}      # /Alt texts appear in this order in the tree
  {"type": "xmp", "pattern": re, "present": true|false}        # the catalog's XMP metadata stream
  {"type": "fonts"}                                            # report: every font, embedded or not, subset

Kind "font" checks which font file Salesforce ships (pass = still Arial Unicode MS 1.01); a fail means the
font was swapped. It does not feed the version estimate. Kind "feature" checks a behaviour the spec (CSS 2.1 paged media, or a Flying Saucer
extension present since R8) defines; pass = the renderer does what the spec says. Kind "engine-change" is a
CSS3 paged-media or GCPM feature that no Flying Saucer release (up to 10.8.0) implements: one passing means
Salesforce replaced or heavily patched the engine, not merely upgraded it.
Kind "quirk" records a behaviour another project measured on Blob.toPdf (mostly Portwood, an Apache-2.0
docgen built on it): pass = the quirk is still there, so a fail means Salesforce changed it. Kind "idea" watches
a Salesforce IdeaExchange idea: pass = the idea looks delivered. A case may list its ideas under a top-level
"ideas" key ([{"url", "title", "status", "points", "checked"}]); they are shown in docs/CASES.md and in the report.
Kind "known-issue" watches a Salesforce Known Issue (issues.salesforce.com): pass = the PDF is correct, i.e. the
bug is not there (fixed, or never present on this engine). Cases list their issues under a top-level
"known_issues" key ([{"id": "W-...", "url", "title", "status", "checked"}]); other cases may carry the key too.

Kind "accessibility" checks the tagged-PDF output (structure tags, /Alt, /Lang, PDF/UA metadata, document
properties): pass = the PDF carries it. Kind "regression" watches something that worked on Flying Saucer and broke
on the accessible (tagged) PDF engine: pass = it works, so a case that newly passes may mean Salesforce fixed it.
Kind "inventory" only records what it finds (every check's message), with result "info".

Results: pass | fail | inconclusive (render failed or a sentinel did not hold) | info (report cases).
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field, asdict
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

DPI = 150

# Producer strings written by the PDF libraries Flying Saucer has shipped with.
PRODUCERS = [
    (r"(?i)flying\s*saucer", "Flying Saucer 10.0.3 or later (writes its own version)"),
    (r"(?i)openpdf", "OpenPDF: Flying Saucer 9.4.0 or later (Dec 2023+)"),
    (r"iText\S*\s*5\.", "iText 5: the flying-saucer-pdf-itext5 build (9.0.x to 9.7.x)"),
    (r"iText\s*2\.1\.", "iText 2.1.x: Flying Saucer 9.0.0 to 9.3.x (2012 to 2023)"),
    (r"iText\s*2\.0\.", "iText 2.0.x: Flying Saucer R8 era (2008 to 2011)"),
    (r"(?i)itext|lowagie", "Some iText version"),
]


def version_key(v: str) -> tuple:
    """'R8' < '8.99.x' < '9.0.2' < '10.0.3' < 'none' (no release)."""
    if v.strip() == "none":
        return (10 ** 6,)
    v = v.strip().lstrip("vR")
    return tuple(int(p) if p.isdigit() else 0 for p in v.split("."))


@dataclass
class Score:
    id: str
    case: str
    kind: str
    since: str
    date: str
    guess: str
    title: str
    result: str
    details: list[str] = field(default_factory=list)
    value: str | None = None
    ideas: list = field(default_factory=list)
    known_issues: list = field(default_factory=list)


def ki_cell(issues: list) -> str:
    """Markdown links for a case's Salesforce Known Issues, with the status seen when the case was written."""
    out = []
    for i in issues or []:
        bits = [b for b in (i.get("status"), f"checked {i['checked']}" if i.get("checked") else None) if b]
        out.append(f"[{i['id']} {i.get('title', '')}".rstrip() + f"]({i['url']})" + (f" ({', '.join(bits)})" if bits else ""))
    return "; ".join(out)


def idea_cell(ideas: list) -> str:
    """Markdown links for a case's IdeaExchange ideas, with the status seen when the case was written."""
    out = []
    for i in ideas or []:
        bits = [b for b in (i.get("status"), f"{i['points']} points" if i.get("points") else None,
                            f"checked {i['checked']}" if i.get("checked") else None) if b]
        out.append(f"[{i.get('title', 'idea')}]({i['url']})" + (f" ({', '.join(bits)})" if bits else ""))
    return "; ".join(out)


class Evidence:
    """Lazy access to everything the checks look at, from one case output folder."""

    def __init__(self, case_dir: Path):
        self.dir = case_dir
        self.observed = json.loads((case_dir / "observed.json").read_text(encoding="utf-8")) \
            if (case_dir / "observed.json").exists() else {}
        self.pdf = case_dir / "output.pdf"
        self._text = self._words = self._images = self._reader = None

    @property
    def ok(self) -> bool:
        return bool(self.observed.get("ok")) and self.pdf.exists()

    @property
    def reader(self) -> PdfReader:
        if self._reader is None:
            self._reader = PdfReader(str(self.pdf))
        return self._reader

    @property
    def text(self) -> str:
        if self._text is None:
            if shutil.which("pdftotext"):
                out = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(self.pdf), "-"],
                                     capture_output=True, check=True)
                self._text = out.stdout.decode("utf-8", "replace")
            else:
                self._text = "\f".join(p.extract_text() or "" for p in self.reader.pages)
        return self._text

    def words(self, page: int = 1) -> list[tuple[str, float, float, float, float]]:
        """(word, xMin_in, xMax_in, yMin_in, yMax_in) for one page, from pdftotext -bbox."""
        if self._words is None:
            out = subprocess.run(["pdftotext", "-bbox", "-enc", "UTF-8", str(self.pdf), "-"],
                                 capture_output=True, check=True).stdout.decode("utf-8", "replace")
            pages = []
            for chunk in re.split(r"<page\b", out)[1:]:
                pages.append([(html.unescape(m.group(5)), float(m.group(1)) / 72, float(m.group(3)) / 72,
                               float(m.group(2)) / 72, float(m.group(4)) / 72)
                              for m in re.finditer(
                                  r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',
                                  chunk)])
            self._words = pages
        return self._words[page - 1] if page - 1 < len(self._words) else []

    def image(self, page: int = 1) -> tuple[Image.Image, float, float]:
        """Page image plus pixels per inch in x and y."""
        if self._images is None:
            self._images = {}
        if page not in self._images:
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run(["pdftoppm", "-png", "-r", str(DPI), "-f", str(page), "-l", str(page),
                                "-singlefile", str(self.pdf), f"{tmp}/p"], check=True)
                img = Image.open(f"{tmp}/p.png").convert("RGB")
                img.load()
            box = self.reader.pages[page - 1].mediabox
            self._images[page] = (img, img.size[0] / (float(box.width) / 72), img.size[1] / (float(box.height) / 72))
        return self._images[page]


def _rgb(hexcolor: str) -> tuple[int, int, int]:
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _close(px, target, tol) -> bool:
    return max(abs(a - b) for a, b in zip(px, target)) <= tol


def _glyph_count(ttf: bytes) -> int | None:
    """numGlyphs from the maxp table of a TrueType file (a subset keeps the original count)."""
    import struct
    for i in range(struct.unpack(">H", ttf[4:6])[0]):
        tag, _, off, _ = struct.unpack(">4sIII", ttf[12 + 16 * i:28 + 16 * i])
        if tag == b"maxp":
            return struct.unpack(">H", ttf[off + 4:off + 6])[0]
    return None


def _head_modified(ttf: bytes) -> str | None:
    """The 'modified' date of the head table (UTC, ISO). Subsetters copy head, so it identifies the font
    build even when the embedded file keeps only the glyphs used (the accessible engine renumbers them)."""
    import struct
    for i in range(struct.unpack(">H", ttf[4:6])[0]):
        tag, _, off, _ = struct.unpack(">4sIII", ttf[12 + 16 * i:28 + 16 * i])
        if tag == b"head":
            secs = struct.unpack(">q", ttf[off + 28:off + 36])[0]
            return (dt.datetime(1904, 1, 1) + dt.timedelta(seconds=secs)).isoformat()
    return None


def struct_nodes(reader) -> list[dict]:
    """Every structure element (a dict with /S) in document order; [] for an untagged PDF."""
    root = reader.trailer["/Root"]
    out, seen = [], set()

    def walk(node, depth=0):
        node = node.get_object() if hasattr(node, "get_object") else node
        if depth > 400 or id(node) in seen:
            return
        seen.add(id(node))
        if isinstance(node, dict):
            if "/S" in node:
                out.append(node)
            kids = node.get("/K")
            if kids is not None:
                walk(kids, depth + 1)
        elif isinstance(node, list):
            for k in node:
                walk(k, depth + 1)
    if "/StructTreeRoot" in root:
        walk(root["/StructTreeRoot"])
    return out


def _attr(node: dict, key: str):
    """A structure element's own entry, or one from its attribute dictionaries (/A)."""
    if key in node:
        return node[key]
    attrs = node.get("/A")
    attrs = attrs.get_object() if hasattr(attrs, "get_object") else attrs
    for a in (attrs if isinstance(attrs, list) else [attrs] if attrs is not None else []):
        a = a.get_object() if hasattr(a, "get_object") else a
        if isinstance(a, dict) and key in a:
            return a[key]
    return None


def _font_list(reader) -> list[str]:
    """'Name (Subtype, embedded|not embedded[, subset])' for every font on every page."""
    out = {}
    for page in reader.pages:
        for f in (page.get("/Resources", {}).get_object().get("/Font", {}) or {}).values():
            f = f.get_object()
            base = str(f.get("/BaseFont", "?")).lstrip("/")
            desc = f["/DescendantFonts"][0].get_object() if "/DescendantFonts" in f else f
            fd = desc.get("/FontDescriptor")
            fd = fd.get_object() if fd is not None else {}
            emb = any(k in fd for k in ("/FontFile", "/FontFile2", "/FontFile3"))
            sub = "+" in base and len(base.split("+")[0]) == 6
            name = base.split("+", 1)[1] if sub else base
            out[name] = f"{name} ({str(f.get('/Subtype', '')).lstrip('/')}, {'embedded' if emb else 'not embedded'}" \
                        f"{', subset' if sub else ''})"
    return sorted(out.values())


def run_check(chk: dict, ev: Evidence) -> tuple[bool, str]:
    t = chk["type"]
    if t == "any":
        results = [run_check(c, ev) for c in chk["checks"]]
        return any(ok for ok, _ in results), "any of: " + "; ".join(("yes " if ok else "no ") + m for ok, m in results)
    if t == "text":
        found = re.search(chk["pattern"], ev.text) is not None
        want = chk.get("present", True)
        return found == want, f"text /{chk['pattern']}/ {'found' if found else 'not found'}"
    if t == "text_count":
        n = len(re.findall(chk["pattern"], ev.text))
        return n >= chk["min"], f"text /{chk['pattern']}/ found {n}x (need {chk['min']})"
    if t == "pages":
        n = len(ev.reader.pages)
        ok = n >= chk.get("min", 0) and n <= chk.get("max", 10 ** 9)
        return ok, f"{n} page(s)"
    if t == "page_text":
        pages = ev.text.split("\f")
        page = chk["page"]
        txt = pages[page - 1] if page - 1 < len(pages) else ""
        found = re.search(chk["pattern"], txt) is not None
        want = chk.get("present", True)
        return found == want, f"page {page}: text /{chk['pattern']}/ {'found' if found else 'not found'}"
    if t == "outline":
        titles = []

        def walk(items):
            for it in items:
                if isinstance(it, list):
                    walk(it)
                else:
                    titles.append(str(it.title))
        walk(ev.reader.outline)
        ok = len(titles) >= chk.get("min", 1)
        if "pattern" in chk:
            ok &= any(re.search(chk["pattern"], t) for t in titles)
        return ok, f"{len(titles)} outline entries {titles[:5]}"
    if t == "page_size":
        box = ev.reader.pages[chk.get("page", 1) - 1].mediabox
        got = sorted([float(box.width), float(box.height)])
        want = sorted(chk["size_pt"])
        tol = chk.get("tol", 3)
        ok = all(abs(a - b) <= tol for a, b in zip(got, want))
        return ok, f"page {got[0]:.1f} x {got[1]:.1f} pt (want {want[0]:.1f} x {want[1]:.1f})"
    if t == "info":
        val = str((ev.reader.metadata or {}).get("/" + chk["field"], ""))
        return re.search(chk["pattern"], val) is not None, f"{chk['field']} = {val!r}"
    if t == "pixel":
        img, sx, sy = ev.image(chk.get("page", 1))
        x, y = chk["at_in"]
        px = img.getpixel((min(int(x * sx), img.size[0] - 1), min(int(y * sy), img.size[1] - 1)))
        hit = _close(px, _rgb(chk["color"]), chk.get("tol", 70))
        ok = (not hit) if chk.get("negate") else hit
        return ok, f"pixel at ({x}, {y}) in = #{px[0]:02x}{px[1]:02x}{px[2]:02x}" \
                   f" ({'not ' if chk.get('negate') else ''}{chk['color']} wanted)"
    if t == "region":
        img, sx, sy = ev.image(chk.get("page", 1))
        x0, y0, x1, y1 = chk["rect_in"]
        crop = img.crop((int(x0 * sx), int(y0 * sy), int(x1 * sx), int(y1 * sy)))
        target, tol = _rgb(chk["color"]), chk.get("tol", 70)
        raw = crop.tobytes()
        px = [raw[i:i + 3] for i in range(0, len(raw), 3)]
        frac = sum(1 for p in px if _close(p, target, tol)) / max(len(px), 1)
        ok = frac >= chk.get("min_frac", 0) and frac <= chk.get("max_frac", 1)
        return ok, f"{frac:.4f} of region near {chk['color']}"
    if t == "region_ratio":
        img, sx, sy = ev.image(chk.get("page", 1))
        target, tol = _rgb(chk["color"]), chk.get("tol", 70)

        def cover(rect, target=target):
            x0, y0, x1, y1 = rect
            raw = img.crop((int(x0 * sx), int(y0 * sy), int(x1 * sx), int(y1 * sy))).tobytes()
            return sum(1 for i in range(0, len(raw), 3) if _close(raw[i:i + 3], target, tol))
        a = cover(chk["rect_in"])
        b = cover(chk["ref_rect_in"], _rgb(chk["ref_color"]) if chk.get("ref_color") else target)
        ratio = a / b if b else 0.0
        lo, hi = chk.get("min_ratio", 0), chk.get("max_ratio", float("inf"))
        want = f">= {lo}" if hi == float("inf") else f"{lo} to {hi}"
        return lo <= ratio <= hi, f"{chk['color']} coverage ratio {ratio:.2f} (need {want})"
    if t == "words":
        ws = [w for w in ev.words(chk.get("page", 1)) if re.search(chk["pattern"], w[0])]
        if not ws:
            return False, f"no word matching /{chk['pattern']}/"

        def fits(w):
            return (w[1] >= chk["min_in"] - 0.02 if "min_in" in chk else True) and \
                   (w[2] <= chk["max_in"] + 0.02 if "max_in" in chk else True) and \
                   (w[3] >= chk["min_y_in"] - 0.02 if "min_y_in" in chk else True) and \
                   (w[4] <= chk["max_y_in"] + 0.02 if "max_y_in" in chk else True) and \
                   (chk["left_in"][0] <= w[1] <= chk["left_in"][1] if "left_in" in chk else True) and \
                   (chk["top_in"][0] <= w[3] <= chk["top_in"][1] if "top_in" in chk else True)
        good = [fits(w) for w in ws]
        ok = all(good) if chk.get("mode", "all") == "all" else any(good)
        span = f"x {min(w[1] for w in ws):.2f} to {max(w[2] for w in ws):.2f} in"
        if any(k in chk for k in ("min_y_in", "max_y_in", "top_in")):
            span += f", y {min(w[3] for w in ws):.2f} to {max(w[4] for w in ws):.2f} in"
        return ok, f"{len(ws)} word(s) /{chk['pattern']}/ at {span}"
    if t == "embedded_font":
        found = []
        for page in ev.reader.pages:
            for f in (page.get("/Resources", {}).get_object().get("/Font", {}) or {}).values():
                f = f.get_object()
                desc = f["/DescendantFonts"][0].get_object() if "/DescendantFonts" in f else f
                fd = desc.get("/FontDescriptor")
                base = str(f.get("/BaseFont", ""))
                if fd is None or not re.search(chk["name"], base):
                    continue
                ff = fd.get_object().get("/FontFile2")
                if ff is None:
                    continue
                data = ff.get_object().get_data()
                n, mod = _glyph_count(data), _head_modified(data)
                found.append(f"{base.lstrip('/')} has {n} glyphs, head modified {mod}")
                if ("glyphs" not in chk or n == chk["glyphs"]) and \
                        ("head_modified" not in chk or mod == chk["head_modified"]):
                    return True, found[-1]
            if found:
                break
        return False, "; ".join(found) or f"no embedded font file matching /{chk['name']}/"
    if t == "tagged":
        root = ev.reader.trailer["/Root"]
        mark = root.get("/MarkInfo")
        marked = bool(mark and mark.get_object().get("/Marked"))
        has_tree = "/StructTreeRoot" in root
        return marked and has_tree, f"MarkInfo/Marked={marked}, StructTreeRoot={has_tree}"
    if t == "font":
        names = set()
        for page in ev.reader.pages:
            for f in (page.get("/Resources", {}).get_object().get("/Font", {}) or {}).values():
                names.add(str(f.get_object().get("/BaseFont", "")).lstrip("/"))
        hits = sorted(n for n in names if re.search(chk["name"], n))
        want = chk.get("present", True)
        return bool(hits) == want, f"fonts matching /{chk['name']}/: {hits or 'none'} (all: {sorted(names)[:8]})"
    if t == "catalog":
        val = ev.reader.trailer["/Root"].get("/" + chk["key"])
        val = "" if val is None else str(val.get_object())
        return re.search(chk.get("pattern", "."), val) is not None, f"/{chk['key']} = {val!r}"
    if t == "struct_alt":
        root = ev.reader.trailer["/Root"]
        alts, seen = [], set()

        def walk(node, depth=0):
            node = node.get_object() if hasattr(node, "get_object") else node
            if depth > 60 or id(node) in seen:
                return
            seen.add(id(node))
            if isinstance(node, dict):
                if "/Alt" in node:
                    alts.append(str(node["/Alt"]))
                kids = node.get("/K")
                if kids is not None:
                    walk(kids, depth + 1)
            elif isinstance(node, list):
                for k in node:
                    walk(k, depth + 1)
        if "/StructTreeRoot" in root:
            walk(root["/StructTreeRoot"])
        ok = any(re.search(chk.get("pattern", "."), a) for a in alts)
        return ok, f"/Alt texts: {alts[:5] or 'none'}"
    if t == "struct_tag":
        root = ev.reader.trailer["/Root"]
        tags, seen = [], set()

        def walk_s(node, depth=0):
            node = node.get_object() if hasattr(node, "get_object") else node
            if depth > 200 or id(node) in seen:
                return
            seen.add(id(node))
            if isinstance(node, dict):
                if "/S" in node:
                    tags.append(str(node["/S"]).lstrip("/"))
                kids = node.get("/K")
                if kids is not None:
                    walk_s(kids, depth + 1)
            elif isinstance(node, list):
                for k in node:
                    walk_s(k, depth + 1)
        if "/StructTreeRoot" in root:
            walk_s(root["/StructTreeRoot"])
        n = sum(1 for x in tags if x == chk["tag"])
        return n >= chk.get("min", 1), f"{n} /{chk['tag']} element(s) (tags seen: {sorted(set(tags))[:12] or 'none'})"
    if t == "link_annot":
        internal = external = 0
        for page in ev.reader.pages:
            for a in page.get("/Annots", []) or []:
                a = a.get_object()
                if a.get("/Subtype") != "/Link":
                    continue
                act = a.get("/A")
                act = act.get_object() if act is not None else None
                if "/Dest" in a or (act is not None and act.get("/S") == "/GoTo"):
                    internal += 1
                else:
                    external += 1
        n = internal if chk.get("internal", True) else external
        return n >= chk.get("min", 1), f"{internal} internal and {external} other link annotation(s)"
    if t == "producer":
        val = str((ev.reader.metadata or {}).get("/Producer", ""))
        return True, val
    if t == "struct_attr":
        key = "/" + chk["key"].lstrip("/")
        nodes = [n for n in struct_nodes(ev.reader) if "tag" not in chk or str(n["/S"]).lstrip("/") == chk["tag"]]
        vals = [str(v.get_object() if hasattr(v, "get_object") else v).lstrip("/")
                for v in (_attr(n, key) for n in nodes) if v is not None]
        n = sum(1 for v in vals if re.search(chk.get("pattern", "."), v))
        where = f"/{chk['tag']}" if "tag" in chk else "elements"
        return n >= chk.get("min", 1), f"{n} {where} with {key} /{chk.get('pattern', '.')}/ (values: {vals[:8] or 'none'})"
    if t == "struct_alt_order":
        alts = [str(n["/Alt"]) for n in struct_nodes(ev.reader) if "/Alt" in n]
        idx = []
        for pat in chk["patterns"]:
            hit = next((i for i, a in enumerate(alts) if re.search(pat, a)), None)
            idx.append(hit)
        ok = None not in idx and idx == sorted(idx)
        return ok, f"/Alt order: {alts[:12] or 'none'}"
    if t == "xmp":
        md = ev.reader.trailer["/Root"].get("/Metadata")
        xmp = md.get_object().get_data().decode("utf-8", "replace") if md is not None else ""
        m = re.search(chk["pattern"], xmp)
        want = chk.get("present", True)
        shown = m.group(0)[:80] if m else ("no XMP metadata" if not xmp else "not found")
        return bool(m) == want, f"XMP /{chk['pattern']}/: {shown}"
    if t == "fonts":
        return True, "fonts: " + ("; ".join(_font_list(ev.reader)) or "none")
    raise ValueError(f"unknown check type {t!r}")


def score_case(case, case_dir: Path) -> Score:
    fp = case.fingerprint
    s = Score(id=fp["id"], case=case.id, ideas=list(getattr(case, "ideas", []) or []),
              known_issues=list(getattr(case, "known_issues", []) or []), kind=fp.get("kind", "fingerprint"), since=fp.get("since", ""),
              date=fp.get("date", ""), guess=fp.get("guess", "unknown"), title=case.title, result="inconclusive")
    ev = Evidence(case_dir)
    if not ev.ok:
        s.details.append("no PDF: " + str(ev.observed.get("error") or "case not run"))
        if fp.get("render_error") == "fail" and ev.observed:
            s.result = "fail"
        return s
    try:
        for chk in fp.get("sentinel", []):
            ok, msg = run_check(chk, ev)
            s.details.append(("sentinel ok: " if ok else "SENTINEL FAILED: ") + msg)
            if not ok:
                return s
        if s.kind == "inventory":
            for chk in fp.get("checks", []):
                s.details.append(run_check(chk, ev)[1])
            s.result = "info"
            return s
        if s.kind == "report":
            producer = str((ev.reader.metadata or {}).get("/Producer", ""))
            s.value = producer
            label = next((lab for pat, lab in PRODUCERS if re.search(pat, producer)), None)
            s.details.append(f"Producer = {producer!r}" + (f": {label}" if label else ": not a known library string"))
            s.result = "info"
            return s
        all_ok = True
        for chk in fp.get("checks", []):
            ok, msg = run_check(chk, ev)
            s.details.append(("ok: " if ok else "no: ") + msg)
            all_ok &= ok
        s.result = "pass" if all_ok else "fail"
    except Exception as e:  # a broken PDF or missing tool is inconclusive, not a fail
        s.details.append(f"error: {type(e).__name__}: {e}")
        s.result = "inconclusive"
    return s


def estimate(scores: list[Score]) -> dict:
    """Find the version split that best explains the fingerprint results.

    Cases ordered by 'since'; ideally everything up to some version passes and everything after fails.
    We pick the split with the fewest cases out of order and report those as likely backports or bugs.
    """
    fps = sorted([s for s in scores if s.kind == "fingerprint" and s.result in ("pass", "fail")],
                 key=lambda s: (version_key(s.since), s.id))
    if not fps:
        return {"summary": "No conclusive fingerprint results yet.", "outOfOrder": []}
    best = None
    for k in range(len(fps) + 1):
        # Cases with the same 'since' must land on the same side of the split.
        if 0 < k < len(fps) and version_key(fps[k - 1].since) == version_key(fps[k].since):
            continue
        bad = [s for s in fps[:k] if s.result == "fail"] + [s for s in fps[k:] if s.result == "pass"]
        if best is None or len(bad) < len(best[1]):
            best = (k, bad)
    k, bad = best
    lower = fps[k - 1] if k > 0 else None
    upper = fps[k] if k < len(fps) else None
    if lower and upper:
        summary = (f"Behaves like Flying Saucer {lower.since} ({lower.date}) or later, "
                   f"but older than {upper.since} ({upper.date}).")
    elif lower:
        summary = f"Passes every fingerprint case: Flying Saucer {lower.since} ({lower.date}) or later."
    else:
        summary = f"Fails every fingerprint case: older than Flying Saucer {upper.since} ({upper.date})."
    return {"summary": summary, "lower": lower.since if lower else None, "upper": upper.since if upper else None,
            "outOfOrder": [s.id for s in bad]}


def write_report(scores: list[Score], est: dict, base: dict | None, out_md: Path, out_json: Path,
                 idea_links: list | None = None, ki_links: list | None = None) -> dict:
    """Write fingerprint.md / fingerprint.json and return what changed since the baseline."""
    base_results = {c["id"]: c["result"] for c in (base or {}).get("cases", [])}
    changes = [{"id": s.id, "case": s.case, "kind": s.kind, "from": base_results[s.id], "to": s.result}
               for s in scores if s.id in base_results and base_results[s.id] != s.result
               and "inconclusive" not in (base_results[s.id], s.result)]
    future_passing = [s.id for s in scores if s.kind == "future" and s.result == "pass"]
    engine_passing = [s.id for s in scores if s.kind == "engine-change" and s.result == "pass"]
    idea_passing = [s.id for s in scores if s.kind == "idea" and s.result == "pass"]
    quirk_gone = [s.id for s in scores if s.kind == "quirk" and s.result == "fail"]
    ki_passing = [s.id for s in scores if s.kind == "known-issue" and s.result == "pass"]
    regression_passing = [s.id for s in scores if s.kind == "regression" and s.result == "pass"]
    lines = ["# Flying Saucer fingerprint", "", f"**Estimate:** {est['summary']}", ""]
    if est.get("outOfOrder"):
        lines += [f"Out of order (likely Salesforce backports or quirks): {', '.join(est['outOfOrder'])}", ""]
    report = next((s for s in scores if s.kind == "report"), None)
    if report:
        lines += [f"**PDF Producer:** {'; '.join(report.details) or report.result}", ""]
    if future_passing:
        lines += [f"**Future cases now passing:** {', '.join(future_passing)}. "
                  "Salesforce may have upgraded or patched the renderer.", ""]
    if engine_passing:
        lines += [f"**Engine-change cases now passing:** {', '.join(engine_passing)}. No Flying Saucer release "
                  "has these features, so Salesforce may have replaced the renderer.", ""]
    if idea_passing:
        lines += [f"**IdeaExchange watch cases now passing:** {', '.join(idea_passing)}. "
                  "An idea may have been delivered; check the linked idea.", ""]
    if quirk_gone:
        lines += [f"**Recorded quirks no longer seen:** {', '.join(quirk_gone)}.", ""]
    if ki_passing:
        lines += [f"**Known Issue cases passing (bug not seen):** {', '.join(ki_passing)}. "
                  "Compare with the baseline: a case that newly passes may mean the issue was fixed.", ""]
    if changes:
        lines += ["## Changed since baseline", ""] + \
                 [f"- **{c['id']}** (`{c['case']}`): {c['from']} → {c['to']}" for c in changes] + [""]
    for kind, heading in (("fingerprint", "Fingerprint cases"), ("future", "Future cases"),
                          ("engine-change", "Engine-change cases (in no Flying Saucer release)"),
                          ("feature", "Spec behaviour (pass = renderer follows the spec)"),
                          ("font", "Font identity (pass = Salesforce still ships Arial Unicode MS 1.01)"),
                          ("quirk", "Recorded quirks (pass = the quirk is still there)"),
                          ("idea", "IdeaExchange watch (pass = the idea looks delivered)"),
                          ("known-issue", "Salesforce Known Issues (pass = the bug is not seen)"),
                          ("accessibility", "Accessibility and document properties (pass = the PDF carries it)"),
                          ("regression", "Accessible-engine regressions (pass = works as on Flying Saucer)"),
                          ("inventory", "Inventory (recorded, not scored)")):
        group = sorted([s for s in scores if s.kind == kind], key=lambda s: (version_key(s.since), s.id))
        if not group:
            continue
        lines += [f"## {heading}", "", "| ID | Since | Result | Guess | What | Evidence |", "|---|---|---|---|---|---|"]
        for s in group:
            ev = "; ".join(s.details).replace("|", "/")
            what = s.title.replace('|', '/') + (f" ({idea_cell(s.ideas).replace('|', '/')})" if s.ideas else "") \
                + (f" ({ki_cell(s.known_issues).replace('|', '/')})" if s.known_issues else "")
            lines.append(f"| {s.id} | {s.since} ({s.date}) | **{s.result}** | {s.guess} | {what} | {ev[:300]} |")
        lines.append("")
    if idea_links:
        lines += ["## IdeaExchange ideas linked to other cases", "", "| Case | Idea |", "|---|---|"] + \
                 [f"| `{cid}` | {idea_cell(ideas).replace('|', '/')} |" for cid, ideas in idea_links] + [""]
    if ki_links:
        lines += ["## Known Issues linked to other cases", "", "| Case | Known Issue |", "|---|---|"] + \
                 [f"| `{cid}` | {ki_cell(kis).replace('|', '/')} |" for cid, kis in ki_links] + [""]
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out_json.write_text(json.dumps({"estimate": est, "changes": changes, "futurePassing": future_passing,
                                    "enginePassing": engine_passing, "ideaPassing": idea_passing,
                                    "quirksGone": quirk_gone, "knownIssuePassing": ki_passing,
                                    "regressionPassing": regression_passing,
                                    "cases": [asdict(s) for s in scores]}, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    return {"changes": changes, "futurePassing": future_passing, "enginePassing": engine_passing,
            "ideaPassing": idea_passing, "quirksGone": quirk_gone, "knownIssuePassing": ki_passing,
            "regressionPassing": regression_passing}
