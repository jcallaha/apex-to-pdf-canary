"""Per-character font coverage: which characters of each Unicode block Blob.toPdf() actually draws.

For every assigned, visible character of each block in BLOCKS, and for each font family in FAMILIES, the
character is rendered once (as a numeric entity, separated by spaces). The PDF is then read glyph by glyph:
a character counts as drawn when a text-showing operator paints a real glyph for it, that is

  * embedded CID fonts (Identity-H): the code's glyph id is not 0 (.notdef) and the embedded glyph has an
    outline (FS keeps every glyph slot but empties the unused ones; the accessible engine subsets);
  * simple fonts (FS's non-embedded base-14 Helvetica / Times / Courier): the byte maps to a named glyph
    other than .notdef in the font's encoding;

and the glyph's Unicode value (ToUnicode, or the glyph name) is the character, after NFKC (so Arabic
presentation forms count for their base letters). The font that drew it is recorded, so a fallback
font shows up.

Run locally (not in the GitHub Action):  python scripts/topdfcanary.py coverage --target-org <alias>
Results: coverage/<engine>.json (committed) and docs/FONT-COVERAGE.md (built from every engine file).
"""
from __future__ import annotations

import collections
import datetime as dt
import io
import json
import re
import struct
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FAMILIES = ["serif", "sans-serif", "monospace", "'Arial Unicode MS'"]

BLOCKS = [  # (name, first, last)
    ("Basic Latin", 0x0020, 0x007E), ("Latin-1 Supplement", 0x00A0, 0x00FF),
    ("Latin Extended-A", 0x0100, 0x017F), ("Latin Extended-B", 0x0180, 0x024F),
    ("IPA Extensions", 0x0250, 0x02AF), ("Spacing Modifier Letters", 0x02B0, 0x02FF),
    ("Combining Diacritical Marks", 0x0300, 0x036F), ("Greek and Coptic", 0x0370, 0x03FF),
    ("Cyrillic", 0x0400, 0x04FF), ("Armenian", 0x0530, 0x058F), ("Hebrew", 0x0590, 0x05FF),
    ("Arabic", 0x0600, 0x06FF), ("Devanagari", 0x0900, 0x097F), ("Bengali", 0x0980, 0x09FF),
    ("Tamil", 0x0B80, 0x0BFF), ("Thai", 0x0E00, 0x0E7F), ("Georgian", 0x10A0, 0x10FF),
    ("Hangul Jamo", 0x1100, 0x11FF), ("Latin Extended Additional", 0x1E00, 0x1EFF),
    ("Greek Extended", 0x1F00, 0x1FFF), ("General Punctuation", 0x2000, 0x206F),
    ("Superscripts and Subscripts", 0x2070, 0x209F), ("Currency Symbols", 0x20A0, 0x20CF),
    ("Letterlike Symbols", 0x2100, 0x214F), ("Number Forms", 0x2150, 0x218F), ("Arrows", 0x2190, 0x21FF),
    ("Mathematical Operators", 0x2200, 0x22FF), ("Miscellaneous Technical", 0x2300, 0x23FF),
    ("Enclosed Alphanumerics", 0x2460, 0x24FF), ("Box Drawing", 0x2500, 0x257F),
    ("Block Elements", 0x2580, 0x259F), ("Geometric Shapes", 0x25A0, 0x25FF),
    ("Miscellaneous Symbols", 0x2600, 0x26FF), ("Dingbats", 0x2700, 0x27BF),
    ("CJK Symbols and Punctuation", 0x3000, 0x303F), ("Hiragana", 0x3040, 0x309F),
    ("Katakana", 0x30A0, 0x30FF), ("Bopomofo", 0x3100, 0x312F),
    ("CJK Unified Ideographs", 0x4E00, 0x9FFF), ("Hangul Syllables", 0xAC00, 0xD7AF),
    ("Alphabetic Presentation Forms", 0xFB00, 0xFB4F), ("Arabic Presentation Forms-A", 0xFB50, 0xFDFF),
    ("Halfwidth and Fullwidth Forms", 0xFF00, 0xFFEF),
    ("Mathematical Alphanumeric Symbols", 0x1D400, 0x1D7FF),
    ("Miscellaneous Symbols and Pictographs", 0x1F300, 0x1F5FF), ("Emoticons", 0x1F600, 0x1F64F),
    ("Supplemental Symbols and Pictographs", 0x1F900, 0x1F9FF),
]
REQUIRE_OUTLINE = True  # False: count any glyph other than .notdef (spaces and other blank glyphs too)
CHUNK = 2000  # characters per render: keeps CJK and Hangul well inside the CPU limit
SKIP_CATEGORIES = {"Cc", "Cf", "Cs", "Co", "Cn", "Zs", "Zl", "Zp"}


def chars(first: int, last: int) -> list[int]:
    return [c for c in range(first, last + 1)
            if unicodedata.category(chr(c)) not in SKIP_CATEGORIES]


def page(family: str, cps: list[int]) -> str:
    body = " ".join(f"&#x{c:X};" for c in cps)
    return ('<html><head><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"/><style>'
            f"@page {{ size: letter; margin: 0.5in; }} body {{ font-family: {family}; font-size: 11pt; }}"
            "</style></head><body>"  # no marker text: it would be drawn too and count as coverage
            f"<p>{body}</p></body></html>")


def ranges(cps) -> str:
    """'U+0100-017F, U+0181' for a sorted list of code points."""
    out, cps = [], sorted(cps)
    i = 0
    while i < len(cps):
        j = i
        while j + 1 < len(cps) and cps[j + 1] == cps[j] + 1:
            j += 1
        out.append(f"U+{cps[i]:04X}" + (f"-{cps[j]:04X}" if j > i else ""))
        i = j + 1
    return ", ".join(out)


# ---- reading the PDF glyph by glyph --------------------------------------------------------------

def _hex(s: str) -> int:
    return int(s, 16)


def parse_tounicode(data: bytes) -> dict[int, str]:
    text = data.decode("latin-1")
    out: dict[int, str] = {}

    def uni(h: str) -> str:
        b = bytes.fromhex(h)
        return b.decode("utf-16-be", "replace")
    for block in re.findall(r"beginbfchar(.*?)endbfchar", text, re.S):
        for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", block):
            out[_hex(src)] = uni(dst)
    for block in re.findall(r"beginbfrange(.*?)endbfrange", text, re.S):
        for lo, hi, rest in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(\[[^\]]*\]|<[0-9A-Fa-f]*>)", block):
            lo, hi = _hex(lo), _hex(hi)
            if rest.startswith("["):
                for k, d in enumerate(re.findall(r"<([0-9A-Fa-f]*)>", rest)):
                    out[lo + k] = uni(d)
            else:
                b = bytes.fromhex(rest[1:-1])
                base = int.from_bytes(b, "big")
                for k in range(hi - lo + 1):
                    out[lo + k] = (base + k).to_bytes(len(b), "big").decode("utf-16-be", "replace")
    return out


def _sfnt_tables(data: bytes) -> dict[bytes, tuple[int, int]]:
    n = struct.unpack(">H", data[4:6])[0]
    return {tag: (off, ln) for tag, _, off, ln in
            (struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i]) for i in range(n))}


def truetype_outlines(data: bytes) -> set[int] | None:
    """Glyph ids that have outline data in an embedded TrueType file (None if it is not TrueType)."""
    try:
        t = _sfnt_tables(data)
        if b"loca" not in t or b"head" not in t:
            return None
        long_loca = struct.unpack(">h", data[t[b"head"][0] + 50:t[b"head"][0] + 52])[0] == 1
        off, ln = t[b"loca"]
        if long_loca:
            loca = struct.unpack(f">{ln // 4}I", data[off:off + ln - ln % 4])
        else:
            loca = [x * 2 for x in struct.unpack(f">{ln // 2}H", data[off:off + ln - ln % 2])]
        return {g for g in range(len(loca) - 1) if loca[g + 1] > loca[g]}
    except Exception:
        return None


def cff_outlines(data: bytes) -> set[int] | None:
    try:
        from fontTools.cffLib import CFFFontSet
        from fontTools.pens.boundsPen import BoundsPen
        cff = CFFFontSet()
        cff.decompile(io.BytesIO(data), None)
        top = cff[cff.fontNames[0]]
        cs = top.CharStrings
        order = top.charset
        out = set()
        for gid, name in enumerate(order):
            pen = BoundsPen(None)
            cs[name].draw(pen)
            if pen.bounds:
                out.add(gid)
        return out
    except Exception:
        return None


class FontInfo:
    def __init__(self, font):
        from pypdf._codecs import adobe_glyphs  # glyph name -> character
        f = font.get_object()
        self.name = re.sub(r"^/[A-Z]{6}\+|^/", "", str(f.get("/BaseFont", "?")))
        self.cid = f.get("/Subtype") == "/Type0"
        tu = f.get("/ToUnicode")
        self.tounicode = parse_tounicode(tu.get_object().get_data()) if tu else {}
        self.outlines, self.c2g = None, None
        if self.cid:
            desc = f["/DescendantFonts"][0].get_object()
            c2g = desc.get("/CIDToGIDMap")
            if c2g is not None and not isinstance(c2g.get_object(), str) and hasattr(c2g.get_object(), "get_data"):
                raw = c2g.get_object().get_data()
                self.c2g = struct.unpack(f">{len(raw) // 2}H", raw[:len(raw) - len(raw) % 2])
            fd = desc.get("/FontDescriptor")
        else:
            fd = f.get("/FontDescriptor")
            enc = f.get("/Encoding")
            self.names = _simple_encoding(enc.get_object() if enc is not None else None)
            self.glyphs = adobe_glyphs
        if fd is not None:
            fd = fd.get_object()
            if fd.get("/FontFile2") is not None:
                self.outlines = truetype_outlines(fd["/FontFile2"].get_object().get_data())
            elif fd.get("/FontFile3") is not None:
                self.outlines = cff_outlines(fd["/FontFile3"].get_object().get_data())

    def drawn(self, raw: bytes) -> list[str]:
        """The characters of a text-showing operand that are painted with a real glyph."""
        out = []
        if self.cid:
            for k in range(0, len(raw) - 1, 2):
                code = (raw[k] << 8) | raw[k + 1]
                gid = self.c2g[code] if self.c2g is not None and code < len(self.c2g) else code
                if gid == 0 or (REQUIRE_OUTLINE and self.outlines is not None and gid not in self.outlines):
                    continue
                out.append(self.tounicode.get(code, ""))
        else:
            for b in raw:
                if b in self.tounicode:
                    out.append(self.tounicode[b])
                    continue
                name = self.names.get(b)
                if name and name != ".notdef":
                    out.append(self.glyphs.get("/" + name, "") if isinstance(self.glyphs, dict) else "")
        return out


def _simple_encoding(enc) -> dict[int, str]:
    from pypdf._codecs import _win_encoding  # 256 glyph characters for WinAnsiEncoding
    names = {}
    win = _win_encoding
    for i, ch in enumerate(win):
        if ch and ch != "\x00":
            names[i] = _char_name(ch)
    if hasattr(enc, "get") and enc.get("/Differences") is not None:
        code = 0
        for item in enc["/Differences"]:
            if isinstance(item, int) or str(item).lstrip("-").isdigit():
                code = int(item)
            else:
                names[code] = str(item).lstrip("/")
                code += 1
    return names


_NAME_OF: dict[str, str] = {}


def _char_name(ch: str) -> str:
    if not _NAME_OF:
        from pypdf._codecs import adobe_glyphs
        for k, v in adobe_glyphs.items():
            _NAME_OF.setdefault(v, k.lstrip("/"))
    return _NAME_OF.get(ch, "uni%04X" % ord(ch))


def drawn_chars(pdf: bytes) -> dict[str, collections.Counter]:
    """{character: Counter(font name)} for every character painted with a real glyph."""
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    reader = PdfReader(io.BytesIO(pdf))
    out: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    cache: dict[int, FontInfo] = {}
    for p in reader.pages:
        fonts = (p.get("/Resources") or {}).get_object().get("/Font") or {}
        contents = p.get_contents()
        if contents is None:
            continue
        cur = None
        for operands, op in ContentStream(contents, reader).operations:
            if op == b"Tf":
                ref = fonts.get(operands[0])
                if ref is None:
                    cur = None
                    continue
                key = id(ref.get_object())
                cur = cache.get(key) or cache.setdefault(key, FontInfo(ref))
            elif cur is not None and op in (b"Tj", b"'", b'"', b"TJ"):
                items = operands[0] if op == b"TJ" else [operands[-1]]
                for it in items:
                    if hasattr(it, "original_bytes"):
                        for u in cur.drawn(it.original_bytes):
                            for ch in unicodedata.normalize("NFKC", u) or u:
                                out[ch][cur.name] += 1
                            if u:
                                out[u][cur.name] += 1
    return out


# ---- running and reporting -----------------------------------------------------------------------

def jobs(blocks=None, families=None):
    for name, first, last in BLOCKS:
        if blocks and name not in blocks:
            continue
        cps = chars(first, last)
        for fam in families or FAMILIES:
            for k in range(0, len(cps), CHUNK):
                yield name, fam, cps[k:k + CHUNK]


def run(session, blocks=None, families=None, workers=2, pdf_dir: Path | None = None) -> dict:
    from topdfcanary import perf
    todo = list(jobs(blocks, families))

    def one(job):
        name, fam, cps = job
        html = page(fam, cps)
        for attempt in range(3):  # the accessible engine fails some renders at random under load
            r = session.render({"html": html}, timeout=120)
            if r.get("pdf") or "PDF generation failed" not in str(r.get("error")):
                break
            time.sleep(2)
        if not r.get("pdf"):
            return {"block": name, "family": fam, "first": cps[0], "total": len(cps), "error": r.get("error")}
        if pdf_dir:
            d = pdf_dir / re.sub(r"\W+", "-", fam).strip("-")
            d.mkdir(parents=True, exist_ok=True)
            slug = re.sub(r"\W+", "-", name)
            (d / f"{slug}-{cps[0]:04X}.pdf").write_bytes(r["pdf"])
        drawn = drawn_chars(r["pdf"])
        fonts = collections.Counter()
        missing = []
        for c in cps:
            by = drawn.get(chr(c))
            if by:
                fonts[by.most_common(1)[0][0]] += 1
            else:
                missing.append(c)
        return {"block": name, "family": fam, "first": cps[0], "total": len(cps),
                "drawn": len(cps) - len(missing), "missing": missing, "fonts": dict(fonts),
                "engine": perf.engine_of(r["pdf"])}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        parts = list(pool.map(one, todo))
    return merge(parts)


def merge(parts: list[dict]) -> dict:
    res: dict = {}
    engines = collections.Counter(p.get("engine") for p in parts if p.get("engine"))
    for p in parts:
        key = (p["block"], p["family"])
        r = res.setdefault(key, {"block": p["block"], "family": p["family"], "total": 0, "drawn": 0,
                                 "missing": [], "fonts": collections.Counter(), "errors": []})
        r["total"] += p["total"]
        if p.get("error"):
            r["errors"].append(f"U+{p['first']:04X}: {p['error']}")
            continue
        r["drawn"] += p["drawn"]
        r["missing"] += p["missing"]
        r["fonts"].update(p["fonts"])
    rows = []
    for (block, fam), r in res.items():
        rows.append({"block": block, "family": fam.strip("'"), "total": r["total"], "drawn": r["drawn"],
                     "fonts": dict(r["fonts"].most_common()), "missing": ranges(r["missing"]),
                     "errors": r["errors"]})
    return {"engine": engines.most_common(1)[0][0] if engines else "unknown", "rows": rows}


def save(result: dict, run_info: str, coverage_dir: Path) -> Path:
    coverage_dir.mkdir(parents=True, exist_ok=True)
    result = dict(result, org=run_info, when=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    path = coverage_dir / f"{result['engine']}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def write_markdown(coverage_dir: Path, md: Path) -> None:
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(coverage_dir.glob("*.json"))]
    fams = [f.strip("'") for f in FAMILIES]
    lines = ["# Font coverage: which characters Blob.toPdf() draws", "",
             "Every assigned, visible character of each Unicode block, rendered in each font family; a "
             "character counts when a real glyph (not .notdef, not empty) is painted for it. Built by "
             "`python scripts/topdfcanary.py coverage` (see `scripts/topdfcanary/coverage.py`). The blocks are a sample: "
             "Arial Unicode MS maps 38,917 characters in all, see [ARIAL-UNICODE-MS.md](ARIAL-UNICODE-MS.md).", ""]
    for r in runs:
        lines.append(f"- **{r['engine']}**: {r['org']}, {r['when']}")
    lines += ["", "Cells: characters drawn / characters in the block."]
    head = "| Block | Chars | " + " | ".join(f"{f} ({r['engine']})" for f in fams for r in runs) + " |"
    lines += ["", head, "|" + "---|" * (2 + len(fams) * len(runs))]
    by = {(r["engine"], row["block"], row["family"]): row for r in runs for row in r["rows"]}
    for name, *_ in BLOCKS:
        total = next((row["total"] for (e, b, f), row in by.items() if b == name), None)
        if total is None:
            continue
        cells = []
        for f in fams:
            for r in runs:
                row = by.get((r["engine"], name, f))
                cells.append("-" if row is None else ("error" if row["errors"] and not row["drawn"]
                                                      else f"{row['drawn']}"))
        lines.append(f"| {name} | {total} | " + " | ".join(cells) + " |")
    lines += ["", "## Which font drew the characters", ""]
    for r in runs:
        lines.append(f"**{r['engine']}**")
        lines.append("")
        for f in fams:
            fonts = collections.Counter()
            for row in r["rows"]:
                if row["family"] == f:
                    fonts.update(row["fonts"])
            lines.append(f"- {f}: " + (", ".join(f"{k} {v:,}" for k, v in fonts.most_common()) or "nothing"))
        lines.append("")
    lines += ["## Missing characters", "",
              "Characters not drawn, per engine, family and block (blocks where everything was drawn are left out).", ""]
    for r in runs:
        lines.append(f"<details><summary><b>{r['engine']}</b></summary>")
        lines.append("")
        for row in r["rows"]:
            if row["missing"] or row["errors"]:
                extra = f" (render errors: {'; '.join(e[:80] for e in row['errors'])})" if row["errors"] else ""
                lines.append(f"- {row['family']} / {row['block']}: {row['missing'] or 'none'}{extra}")
        lines += ["", "</details>", ""]
    md.write_text("\n".join(lines), encoding="utf-8")
