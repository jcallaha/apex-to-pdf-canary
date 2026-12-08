#!/usr/bin/env python3
"""Write the cases drawn from the Flying Saucer vs accessible (tagged) PDF engine comparison (2026-12-07).

  cases/accessibility/  AX-xx  tagged structure, /Alt, /Lang, reading order, PDF/UA metadata (kind accessibility)
                        DP-xx  document properties: title, subject, keywords, author (kind accessibility)
  cases/fonts/          FI-xx  which font each CSS family becomes, embedded or not (kind inventory)
  cases/i18n/           UC-xx  each script copies out as the same text (kind feature)
  cases/regressions/    RG-xx  worked on Flying Saucer, broke on the accessible engine (kind regression:
                               pass = works; newly passing opens a regression-fixed issue)
                        RG-Pxx stricter parsing: markup Flying Saucer accepted that now errors
  cases/limits/         cpu-table-*  CPU ladder towards the 10 s synchronous limit (monthly)

Run from the repository root: python tools/make_engine_cases.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "cases"
STYLE = "@page { size: letter; margin: 0.75in; } body { font-family: sans-serif; font-size: 12pt; margin: 0; }"


def page(body: str, title: str = "", head: str = "", style: str = "", lang: str = "") -> str:
    t = f"<title>{title}</title>" if title else ""
    la = f' lang="{lang}"' if lang else ""
    return (f'<html{la}>\n<head>\n<meta http-equiv="Content-Type" content="text/html; charset=UTF-8"/>{t}{head}\n'
            f"<style>\n{STYLE}\n{style}\n</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n")


def write(rel: str, meta: dict, markup: str) -> None:
    path = ROOT / f"{rel}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("<!--topdfcanary\n" + json.dumps(meta, indent=1, ensure_ascii=False) + "\n-->\n" + markup,
                    encoding="utf-8")


def fp(fid: str, kind: str, checks: list, sentinel: list | None = None, guess: str = "unknown", **extra) -> dict:
    d = {"id": fid, "kind": kind, "since": "accessible engine", "date": "Winter '27 beta", "guess": guess,
         "checks": checks}
    if sentinel:
        d["sentinel"] = sentinel
    d.update(extra)
    return d


def text(p, present=True):
    return {"type": "text", "pattern": p, "present": present}


def tag(t, n=1):
    return {"type": "struct_tag", "tag": t, "min": n}


ENGINE_NOTE = ("Added from the engine comparison of 2026-12-07 (release update 'Render Visualforce Pages as "
               "Accessible (Tagged) PDFs (Beta)'). ")


def accessibility() -> None:
    sq = '<img src="{{ASSETS}}/sample.png" style="width:0.5in;height:0.5in" alt="%s"/>'
    cases = [
        ("ax01-headings", "Headings h1 to h6 become H1 to H6 structure elements",
         "".join(f"<h{i}>AX01 HEADING {i}</h{i}>" for i in range(1, 7)),
         [tag(f"H{i}") for i in range(1, 7)], "AX01"),
        ("ax02-lists", "Ordered and unordered lists become L / LI / Lbl / LBody",
         "<ul><li>AX02 one</li><li>two</li></ul><ol><li>three</li><li>four</li></ol>",
         [tag("L", 2), tag("LI", 4), tag("LBody", 4)], "AX02"),
        ("ax03-table-scope", "Table header cells are TH with Scope Column / Row",
         "<table border='1'><thead><tr><th scope='col'>AX03 NAME</th><th scope='col'>VALUE</th></tr></thead>"
         "<tbody><tr><th scope='row'>ROW A</th><td>1</td></tr><tr><th scope='row'>ROW B</th><td>2</td></tr></tbody></table>",
         [tag("Table"), tag("TH", 4), tag("TD", 2),
          {"type": "struct_attr", "tag": "TH", "key": "Scope", "pattern": "Column", "min": 2},
          {"type": "struct_attr", "tag": "TH", "key": "Scope", "pattern": "Row", "min": 2}], "AX03"),
        ("ax04-link-tags", "External and internal links get Link structure elements",
         "<p><a href='https://example.com/'>AX04 external</a></p><p><a href='#t'>internal</a></p>"
         "<h2 id='t'>TARGET</h2>",
         [tag("Link", 2)], "AX04"),
        ("ax05-image-alt", "An image's alt attribute becomes /Alt on its Figure",
         "<p>AX05</p>" + sq % "AX05 red square",
         [tag("Figure"), {"type": "struct_alt", "pattern": "^AX05 red square$"}], "AX05"),
        ("ax07-lang-page", "The html lang attribute becomes the catalog /Lang",
         "<p>AX07 Bonjour</p>",
         [{"type": "catalog", "key": "Lang", "pattern": "(?i)^fr-CA$"}], "AX07"),
        ("ax08-lang-elements", "lang on an element becomes /Lang on its structure element",
         "<p>AX08 English, <span lang='de'>Guten Tag</span>.</p><p lang='es'>Hola, mundo.</p>",
         [{"type": "struct_attr", "key": "Lang", "pattern": "(?i)^de", "min": 1},
          {"type": "struct_attr", "key": "Lang", "pattern": "(?i)^es", "min": 1}], "AX08"),
        ("ax09-order-floats", "Reading order follows the HTML when a float moves content to the right",
         "<div style='float:right;width:2in'>" + sq % "ORDER-1" + "<p>first in HTML, drawn right</p></div>"
         "<div>" + sq % "ORDER-2" + "<p>AX09 second in HTML, drawn left</p></div>"
         "<div style='clear:both'>" + sq % "ORDER-3" + "</div>",
         [{"type": "struct_alt_order", "patterns": ["ORDER-1", "ORDER-2", "ORDER-3"]}], "AX09"),
        ("ax10-order-absolute", "Reading order follows the HTML when absolute positioning draws content first",
         "<div style='margin-top:2in'>" + sq % "ORDER-1" + "<p>AX10 first in HTML, drawn lower</p></div>"
         "<div style='position:absolute;top:0;left:0'>" + sq % "ORDER-2" + "<p>second in HTML, drawn at top</p></div>",
         [{"type": "struct_alt_order", "patterns": ["ORDER-1", "ORDER-2"]}], "AX10"),
        ("ax11-order-columns", "Reading order goes down the first column before the second (floated columns)",
         "<div style='float:left;width:3in'>" + sq % "ORDER-1" + "<p>AX11 column one, top</p>" + sq % "ORDER-2" +
         "</div><div style='float:left;width:3in'>" + sq % "ORDER-3" + "<p>column two</p>" + sq % "ORDER-4" + "</div>",
         [{"type": "struct_alt_order", "patterns": ["ORDER-1", "ORDER-2", "ORDER-3", "ORDER-4"]}], "AX11"),
        ("ax12-pdfua-metadata", "The PDF claims PDF/UA-1 in its XMP metadata and shows the title in the viewer",
         "<p>AX12</p>",
         [{"type": "tagged"}, {"type": "xmp", "pattern": r"<pdfuaid:part>1</pdfuaid:part>"},
          {"type": "catalog", "key": "ViewerPreferences", "pattern": "DisplayDocTitle"}], "AX12"),
    ]
    for name, title, body, checks, sentinel in cases:
        lang = "fr-CA" if name == "ax07-lang-page" else "en"
        write(f"accessibility/{name}", {
            "title": title, "notes": ENGINE_NOTE + "Pass = the tagged PDF carries it; Flying Saucer output is untagged.",
            "render_pages": 1,
            "fingerprint": fp(name[:4].upper().replace("AX", "AX-"), "accessibility", checks, [text(sentinel)])},
            page(body, title="AX " + sentinel, lang=lang))
    # Empty, missing and decorative alt: record what the engine does (no right answer to score).
    body = ("<p>AX06</p>" + sq % "AX06 described" +
            '<img src="{{ASSETS}}/sample.png" style="width:0.5in;height:0.5in" alt=""/>'
            '<img src="{{ASSETS}}/sample.png" style="width:0.5in;height:0.5in"/>'
            '<img src="{{ASSETS}}/sample.png" style="width:0.5in;height:0.5in" role="presentation" alt="AX06 presentation"/>'
            '<img src="{{ASSETS}}/sample.png" style="width:0.5in;height:0.5in" aria-hidden="true" alt="AX06 hidden"/>')
    write("accessibility/ax06-empty-and-decorative-alt", {
        "title": "Images with empty, missing, role=presentation and aria-hidden alt: which become Figures",
        "notes": ENGINE_NOTE + "Five images, one with real alt text. Recorded, not scored: how many Figure elements "
                 "and which /Alt texts appear (PDF/UA wants decorative images as artifacts, not Figures).",
        "render_pages": 1,
        "fingerprint": fp("AX-06", "inventory", [{"type": "struct_tag", "tag": "Figure", "min": 0},
                                                 {"type": "struct_alt", "pattern": "."}], [text("AX06")])},
        page(body, title="AX AX06", lang="en"))


def docprops() -> None:
    meta = ('<meta name="subject" content="DP02 subject"/><meta name="keywords" content="dp02, keywords"/>'
            '<meta name="author" content="DP02 Author"/><meta name="description" content="DP02 description"/>')
    cases = [
        ("dp01-title", "The title element becomes the PDF Title", "DP01 TITLE", "",
         [{"type": "info", "field": "Title", "pattern": "^DP01 TITLE$"}], "DP01"),
        ("dp02-subject-keywords-author", "meta subject, keywords and author fill the PDF document properties",
         "DP02 TITLE", meta,
         [{"type": "info", "field": "Subject", "pattern": "DP02 subject"},
          {"type": "info", "field": "Keywords", "pattern": "dp02"},
          {"type": "info", "field": "Author", "pattern": "DP02 Author"}], "DP02"),
        ("dp03-no-title", "With no title element the PDF Title is the 'Generated PDF' default", "", "",
         [{"type": "info", "field": "Title", "pattern": "^Generated PDF$"}], "DP03"),
        ("dp04-non-ascii-title", "A non-ASCII title survives into the PDF Title and the XMP dc:title",
         "Zürich – 東京 – Ελληνικά", "",
         [{"type": "info", "field": "Title", "pattern": "^Zürich – 東京 – Ελληνικά$"},
          {"type": "xmp", "pattern": "Zürich – 東京 – Ελληνικά"}], "DP04"),
    ]
    for name, title, doc_title, head, checks, sentinel in cases:
        write(f"accessibility/{name}", {
            "title": title, "notes": ENGINE_NOTE + "Flying Saucer left these properties empty.", "render_pages": 1,
            "fingerprint": fp(name[:4].upper().replace("DP", "DP-"), "accessibility", checks, [text(sentinel)])},
            page(f"<p>{sentinel}</p>", title=doc_title, head=head, lang="en"))


FAMILIES = [("serif", "serif"), ("sans-serif", "sans-serif"), ("monospace", "monospace"), ("arial", "Arial"),
            ("helvetica", "Helvetica"), ("times-new-roman", "'Times New Roman'"), ("courier", "Courier"),
            ("arial-unicode-ms", "'Arial Unicode MS'"), ("unknown-family", "NoSuchFontFamily"),
            ("sans-serif-bold-italic", "sans-serif; font-weight: bold; font-style: italic")]


def fonts() -> None:
    for i, (name, css) in enumerate(FAMILIES, 1):
        write(f"fonts/inventory-{name}", {
            "title": f"Font inventory: font-family {css.split(';')[0]}",
            "notes": ENGINE_NOTE + "Recorded, not scored: which font the family becomes, whether it is embedded and "
                     "subset. Flying Saucer names a standard PDF font; the accessible engine embeds one.",
            "render_pages": 1,
            "fingerprint": fp(f"FI-{i:02d}", "inventory", [{"type": "fonts"}], [text(f"FI{i:02d}")])},
            page(f"<p style=\"font-family: {css}\">FI{i:02d} Hamburgefonstiv 0123456789 àéîõü €</p>",
                 title=f"FI{i:02d}", lang="en"))


SCRIPTS = [
    ("latin-1", "Latin-1", "ÀÉÎÕÜ àéîõü ß ñ ç"),
    ("latin-ext-a", "Latin Extended-A", "őłčšžĞış ŁĆŹ"),
    ("greek", "Greek", "Ελληνικά αβγδε"),
    ("cyrillic", "Cyrillic", "Русский язык"),
    ("hebrew", "Hebrew", "עברית"),
    ("arabic", "Arabic", "العربية"),
    ("devanagari", "Devanagari", "हिन्दी"),
    ("thai", "Thai", "ภาษาไทย"),
    ("cjk", "CJK ideographs", "中文漢字"),
    ("hangul", "Hangul", "한국어"),
    ("kana", "Hiragana and Katakana", "ひらがな カタカナ"),
    ("symbols", "Arrows, maths and currency", "→ ⇒ ∑ ∞ ≠ € £ ¥ ₹"),
]


def scripts() -> None:
    for f, (family, css, suffix) in enumerate((("sans-serif", "sans-serif", ""),
                                               ("Arial Unicode MS", "'Arial Unicode MS'", "-aums"))):
        for i, (name, label, sample) in enumerate(SCRIPTS, 1):
            n = i + f * len(SCRIPTS)
            sid = f"UC{n:02d}"
            write(f"i18n/coverage{suffix}-{name}", {
                "title": f"Unicode coverage: {label} draws and copies out as the same text ({family})",
                "notes": ENGINE_NOTE + "Pass = pdftotext gets the sample back exactly, so the font has the glyphs "
                         "and a usable ToUnicode map. Complex scripts may draw correctly yet copy out reordered.",
                "render_pages": 1,
                "fingerprint": fp(f"UC-{n:02d}", "feature", [text(sample.replace(" ", r"\s*"))], [text(sid)])},
                page(f"<p style='font-size:18pt'>{sid}</p><p style=\"font-size:18pt; font-family: {css}\">{sample}</p>",
                     title=sid, lang="en"))


def regressions() -> None:
    rows = "".join(f"<tr><td>RG01-ROW-{i}</td></tr>" for i in range(1, 41))
    fixed_body = "".join(f"<p style='height:1in'>RG02 paragraph {i}</p>" for i in range(1, 25))
    cases = [
        ("rg01-repeating-table-header", "A thead repeats at the top of every page a table spans",
         "table.t { width:100%; border-collapse:collapse; -fs-table-paginate: paginate; } .t td, .t th { font-size:20pt; height:0.4in; border:1px solid #999; }",
         f"<table class='t'><thead><tr><th>RG01HEAD</th></tr></thead><tbody>{rows}</tbody></table>",
         [{"type": "page_text", "page": 2, "pattern": "RG01HEAD", "present": True}],
         [{"type": "pages", "min": 2}, {"type": "page_text", "page": 2, "pattern": "RG01-ROW-", "present": True}]),
        ("rg02-repeating-fixed-header", "A position:fixed header and footer repeat on every page",
         ".hd { position: fixed; top: 0; left: 0; right: 0; } .ft { position: fixed; bottom: 0; left: 0; right: 0; } body { padding: 0.4in 0; }",
         "<div class='hd'>RG02FIXEDHEAD</div><div class='ft'>RG02FIXEDFOOT</div>" + fixed_body,
         [{"type": "text_count", "pattern": "RG02FIXEDHEAD", "min": 3},
          {"type": "text_count", "pattern": "RG02FIXEDFOOT", "min": 3}],
         [{"type": "pages", "min": 3}]),
        ("rg03-page-background", "@page background fills the margins and the root background the page area",
         "@page { background: #2850dc; } html { background: #dc2828; }",
         "<p>RG03BGTEXT</p>",
         [{"type": "pixel", "at_in": [0.3, 0.3], "color": "#2850dc"},
          {"type": "pixel", "at_in": [4.0, 6.0], "color": "#dc2828"}],
         [text("RG03BGTEXT")]),
        ("rg04-internal-link", "An #anchor link is a clickable link annotation to its target",
         "", "<p><a href='#target'>RG04 go to target</a></p><div style='height:9in'></div><h2 id='target'>RG04TARGET</h2>",
         [{"type": "link_annot", "internal": True, "min": 1}],
         [text("RG04TARGET")]),
        ("rg05-avoid-break-row", "A page-break-inside: avoid table row moves whole to the next page (and is drawn)",
         "", "<div style='height:8.5in'>RG05SPACER</div><table style='border-collapse:collapse'><tr style='page-break-inside:avoid'>"
         "<td style='border:1px solid #888'>RG05ROWTOP<div style='height:1.5in'></div>RG05ROWBOTTOM</td></tr></table>",
         [text("RG05ROWBOTTOM"), {"type": "page_text", "page": 2, "pattern": "RG05ROWTOP", "present": True}],
         [text("RG05SPACER")]),
        ("rg06-custom-font-embedded", "An @font-face font (Bitstream Vera from a static resource) is embedded and used",
         "@font-face { font-family: 'Bitstream Vera Sans'; src: url('{{ASSETS}}/fonts/Vera.ttf'); "
         "-fs-pdf-font-embed: embed; -fs-pdf-font-encoding: Identity-H; } .c { font-family: 'Bitstream Vera Sans', serif; font-size: 20pt; }",
         "<p class='c'>RG06 CUSTOMFONT Hamburgefonstiv</p>",
         [{"type": "font", "name": "(?i)vera", "present": True}],
         [text("RG06")]),
    ]
    for name, title, style, body, checks, sentinel in cases:
        write(f"regressions/{name}", {
            "title": title,
            "notes": ENGINE_NOTE + "Worked on Flying Saucer, broken on the accessible engine when it was measured. "
                     "Pass = it works; a newly passing case opens a regression-fixed issue.",
            "render_pages": 3,
            "fingerprint": fp(name[:4].upper().replace("RG", "RG-"), "regression", checks, sentinel, guess="fail")},
            page(body, title=name[:4].upper(), style=style, lang="en"))

    parsing = [
        ("rgp01-fragment", "A fragment with no html, head or body element renders", "<p>RGP01 fragment</p>\n"),
        ("rgp02-no-head", "html with a body but no head renders",
         "<html><body><p>RGP02 no head</p></body></html>\n"),
        ("rgp03-no-body", "html with a head but content outside any body renders",
         "<html><head><title>RGP03</title></head><p>RGP03 no body</p></html>\n"),
        ("rgp04-unclosed-tags", "Unclosed p and li elements (valid HTML, invalid XML) render",
         page("<p>RGP04 first<p>second<ul><li>one<li>two</ul>", title="RGP04")),
        ("rgp05-void-elements", "Void elements without a closing slash (br, hr, img) render",
         page("<p>RGP05 line<br>next</p><hr><img src='{{ASSETS}}/sample.png' style='width:0.3in'>", title="RGP05")),
        ("rgp06-html-entities", "HTML named entities beyond the XML five (&amp;nbsp; &amp;copy; &amp;eacute;) render",
         page("<p>RGP06 a&nbsp;b &copy; caf&eacute;</p>", title="RGP06")),
        ("rgp07-figure-figcaption", "figure and figcaption render",
         page("<figure><img src='{{ASSETS}}/sample.png' style='width:0.5in' alt='x'/><figcaption>RGP07 caption</figcaption></figure>",
              title="RGP07")),
        ("rgp08-unquoted-attributes", "Unquoted and boolean attributes render",
         page("<p class=x>RGP08 unquoted</p><input type=checkbox checked disabled/>", title="RGP08")),
    ]
    for i, (name, title, markup) in enumerate(parsing, 1):
        sid = f"RGP0{i}"
        write(f"regressions/{name}", {
            "title": title,
            "notes": ENGINE_NOTE + "Stricter parsing: Flying Saucer (or Salesforce's cleanup before it) accepted this "
                     "markup. Pass = it renders; fail = the render errors.",
            "render_pages": 1,
            "fingerprint": fp(f"RG-P{i:02d}", "regression", [text(sid)], guess="fail", render_error="fail")},
            markup)


def cpu_ladder() -> None:
    for rows in (10000, 15000, 20000, 30000):
        path = ROOT / f"limits/cpu-table-{rows // 1000:02d}k.json"
        path.write_text(json.dumps({
            "limits": True, "render_pages": 1,
            "title": f"CPU ladder: {rows:,}-row table (synchronous, 10 s CPU limit)",
            "generator": "LargeTable", "params": {"rows": rows},
            "notes": "Where Blob.toPdf() CPU crosses the 10 s synchronous limit. Measured 2026-12-07: the 5,000-row "
                     "table took about 1.5 s CPU on Flying Saucer and 2.9 s on the accessible engine. Flying Saucer: "
                     "10k 3.9 s / 2.9 MB, 15k 7.8 s, 20k 9.7 s / 5.7 MB, 30k CPU limit. Accessible: 10k 8.6 s / "
                     "23.8 MB, 15k 12.6 s / 35.8 MB, 20k CPU limit, 30k 60 MB size limit. result.json records "
                     "renderCpuMs and pdfSize."}, indent=2) + "\n", encoding="utf-8")


def woff1(sfnt: bytes) -> bytes:
    """Wrap a TrueType font as WOFF 1.0 (zlib per table), stdlib only."""
    import struct
    import zlib
    flavor, num = struct.unpack(">IH", sfnt[:6])
    recs = [struct.unpack(">4sIII", sfnt[12 + 16 * i:28 + 16 * i]) for i in range(num)]
    offset, body, dirs = 44 + 20 * num, b"", b""
    for tag_, checksum, off, length in recs:
        raw = sfnt[off:off + length]
        comp = zlib.compress(raw)
        comp = comp if len(comp) < length else raw
        dirs += struct.pack(">4sIIII", tag_, offset + len(body), len(comp), length, checksum)
        body += comp + b"\0" * ((4 - len(comp) % 4) % 4)
    sfnt_size = 12 + 16 * num + sum((r[3] + 3) & ~3 for r in recs)
    return struct.pack(">IIIHHIHHIIIII", 0x774F4646, flavor, 44 + 20 * num + len(body), num, 0, sfnt_size,
                       1, 0, 0, 0, 0, 0, 0) + dirs + body


def vera_variants(vera: bytes) -> dict:
    """OTF (CFF outlines), WOFF from OTF and WOFF2 builds of Bitstream Vera. Needs: pip install fonttools brotli."""
    import io
    try:
        from fontTools.fontBuilder import FontBuilder
        from fontTools.pens.t2CharStringPen import T2CharStringPen
        from fontTools.ttLib import TTFont
    except ImportError:
        raise SystemExit("IDEA-05 needs fontTools and brotli: pip install fonttools brotli")
    tt = TTFont(io.BytesIO(vera))
    glyphs, order = tt.getGlyphSet(), tt.getGlyphOrder()
    charstrings = {}
    for g in order:
        pen = T2CharStringPen(tt["hmtx"][g][0], glyphs)
        glyphs[g].draw(pen)
        charstrings[g] = pen.getCharString()
    fb = FontBuilder(tt["head"].unitsPerEm, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(tt.getBestCmap())
    fb.setupCFF("VeraOTF-Regular", {"FullName": "Vera OTF"}, charstrings, {})
    fb.setupHorizontalMetrics({g: tt["hmtx"][g] for g in order})
    fb.setupHorizontalHeader(ascent=tt["hhea"].ascent, descent=tt["hhea"].descent)
    fb.setupNameTable({"familyName": "Vera OTF", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=tt["OS/2"].sTypoAscender, usWinAscent=tt["OS/2"].usWinAscent,
                usWinDescent=tt["OS/2"].usWinDescent)
    fb.setupPost()

    def save(font, flavor=None) -> bytes:
        font.flavor = flavor
        out = io.BytesIO()
        font.save(out)
        return out.getvalue()

    otf = save(fb.font)
    return {"otf": otf, "otf-woff2": save(TTFont(io.BytesIO(otf)), "woff2"),
            "ttf-woff2": save(TTFont(io.BytesIO(vera)), "woff2")}


def custom_font_routes() -> None:
    """IDEA-05: Bitstream Vera by every @font-face route tried on 2026-12-08. Pass = any route embeds Vera.
    Every data: URI keeps its format() hint: without one the whole render fails ('Error accessing PDF resource')."""
    import base64
    vera = (ROOT.parent / "force-app/main/default/staticresources/ToPdfCanaryAssets/fonts/Vera.ttf").read_bytes()
    ttf, woff = base64.b64encode(vera).decode(), base64.b64encode(woff1(vera)).decode()
    more = {k: base64.b64encode(v).decode() for k, v in vera_variants(vera).items()}
    res = "{{ASSETS}}/fonts/Vera.ttf"
    fs = "-fs-pdf-font-embed: embed; -fs-pdf-font-encoding: Identity-H;"
    linked = base64.b64encode(
        f"@font-face {{ font-family: 'Vera Link'; src: url('data:font/ttf;base64,{ttf}') format('truetype'); }}"
        .encode()).decode()
    routes = [  # (family, @font-face src and descriptors, or None when the family is declared elsewhere)
        ("Vera Data TTF", f"url('data:font/ttf;base64,{ttf}') format('truetype')"),
        ("Vera Data WOFF", f"url('data:font/woff;base64,{woff}') format('woff')"),
        ("Vera Data OTF", f"url('data:font/otf;base64,{more['otf']}') format('opentype')"),
        ("Vera Data WOFF2", f"url('data:font/woff2;base64,{more['ttf-woff2']}') format('woff2')"),
        ("Vera Data OTF WOFF2", f"url('data:font/woff2;base64,{more['otf-woff2']}') format('woff2')"),
        ("Vera Resource", f"url('{res}') format('truetype'); font-weight: normal; font-style: normal; {fs}"),
        ("Vera Local", f"local('Bitstream Vera Sans'), url('{res}')"),
        ("sans-serif", f"url('{res}'); {fs}"),
        ("Vera Link", None),
    ]
    faces = "\n".join(f"@font-face {{ font-family: '{f}'; src: {src}; }}" for f, src in routes if src)
    body = "\n".join(f"<p style=\"font-family: '{f}', serif; font-size: 20pt\">IDEA05 {f}: Hamburgefonstiv</p>"
                     for f, _ in routes)
    head = f"<link rel='stylesheet' type='text/css' href='data:text/css;base64,{linked}'/>"
    write("ideas/idea05-custom-font-any-route", {
        "title": "A custom @font-face font is used by any route (TTF, OTF, WOFF or WOFF2, data URI, static resource, linked CSS, "
                 "generic alias)",
        "notes": "Measured 2026-12-08 on the accessible engine: 67 variants (TTF, OTF with CFF outlines, WOFF and WOFF2, format() hints, weight "
                 "and style descriptors, -fs-pdf-font-* on and off, static resource, Files, data URI, linked and "
                 "@import stylesheet, style attribute, font shorthand, local(), generic and built-in names as "
                 "aliases, Google Fonts and a CDN URL) all fell back to the built-in fonts. On both engines a data: "
                 "URI font without a format() hint fails the whole render ('Error accessing PDF resource'), "
                 "whatever its MIME type; with the hint it renders and falls back. "
                 "Java logical names Dialog, SansSerif and Monospaced map to Helvetica and Courier. Pass = Bitstream Vera is embedded by any of these routes.",
        "ideas": [{"url": "https://ideas.salesforce.com/s/idea/a0B8W00000GdiIeUAJ",
                   "title": "Add More Font Support for PDF Generation", "status": "Open / Submitted",
                   "points": 6990, "checked": "2026-12-06"}],
        "render_pages": 1,
        "fingerprint": fp("IDEA-05", "idea", [{"type": "font", "name": "(?i)vera", "present": True}],
                          [text("IDEA05 Vera Data TTF")], guess="fail", since="none", date=""),
    }, page(body, head=head, style=faces))


def solid_png(rgb: tuple, size: int = 16) -> bytes:
    """A one-colour PNG, stdlib only."""
    import struct
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw = b"".join(b"\0" + bytes(rgb) * size for _ in range(size))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def data_uri_images() -> None:
    """IDEA-06: a data: URI image is drawn (today <img> shows a broken-image icon, CSS backgrounds nothing)."""
    import base64
    red = "data:image/png;base64," + base64.b64encode(solid_png((204, 0, 0))).decode()
    body = (f"<img src='{red}' style='display:block; width:1in; height:1in; margin:0'/>"
            f"<div style=\"width:1in; height:1in; margin-top:0.25in; background-image:url('{red}'); "
            f"background-size:1in 1in\"></div><p>IDEA06 data URI images</p>")
    region = lambda y0: {"type": "region", "rect_in": [0.85, y0 + 0.1, 1.65, y0 + 0.9], "color": "#cc0000",
                         "tol": 70, "min_frac": 0.5}
    write("ideas/idea06-data-uri-image-drawn", {
        "title": "A data: URI image is drawn (img src and CSS background-image)",
        "notes": "Measured 2026-12-08: no data: URI image is drawn by either engine. Every <img> data: URI (PNG, "
                 "JPEG, GIF, WebP, SVG, right or wrong MIME type, no MIME type, truncated, empty, not an image) "
                 "draws the same 48x48 broken-image icon on both engines, and so does list-style-image. "
                 "background-image draws that icon on Flying Saucer and nothing on the accessible engine; ::before "
                 "content draws nothing on either. Unlike fonts, no data: URI image variant fails the render. "
                 "Pass = the red PNG is drawn by <img> or by background-image. See also images/data-uri.",
        "ideas": [{"url": "https://ideas.salesforce.com/s/idea/a0B8W00000GdhkhUAB",
                   "title": "Support inline (data: uri scheme) images for pdf output in VisualForce pages",
                   "status": "Open / Submitted", "points": 1070, "checked": "2026-12-06"}],
        "render_pages": 1,
        "fingerprint": fp("IDEA-06", "idea", [{"type": "any", "checks": [region(0.75), region(2.0)]}],
                          [text("IDEA06")], guess="fail", since="none", date=""),
    }, page(body, style="body { margin: 0; }"))


if __name__ == "__main__":
    accessibility()
    docprops()
    fonts()
    scripts()
    regressions()
    cpu_ladder()
    custom_font_routes()
    data_uri_images()
    print("written")
