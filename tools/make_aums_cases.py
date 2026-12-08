"""Write cases/fonts/aums-*.html: python tools/make_aums_cases.py cases/fonts

Two checks on which font Salesforce ships for extended characters. Both pass while it is Arial Unicode MS 1.01;
a fail means Salesforce swapped the font (for example to Noto) and the font-dependent baselines will move.
"""
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
HEAD = ('<html><head><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"/><style>'
        '@page { size: letter; margin: 0; } body { margin: 0; font-family: "Arial Unicode MS"; } '
        '.p { position: absolute; left: 1.5in; line-height: 1; white-space: nowrap; } '
        '.lab { position: absolute; left: 0.3in; font-family: monospace; font-size: 7pt; color: #555; } '
        '.r { color: #ff0000; }</style></head><body>')
SRC = "https://en.wikipedia.org/wiki/Arial_Unicode_MS"


def case(name, meta, body):
    (OUT / f"{name}.html").write_text("<!--topdfcanary\n" + json.dumps(meta, indent=2, ensure_ascii=False) +
                                      "\n-->\n" + HEAD + body + "</body></html>\n", encoding="utf-8")


def probe(top, pt, html, label):
    return (f'<div class="lab" style="top:{top}in">{label}</div>'
            f'<div class="p" style="top:{top}in; font-size:{pt}pt">{html}</div>')


# 1. The embedded font file is Arial Unicode MS 1.01 (50,377 glyphs; 0.84 has 51,180).
case("aums-01-font-identity", {
    "title": "Arial Unicode MS: the embedded font is version 1.01 (50,377 glyphs)",
    "notes": "Identifies the font Salesforce uses for extended characters by the glyph count of the embedded file "
             "(a subset keeps the original count). 1.01 has 50,377 glyphs, 0.84 has 51,180. A fail means the font "
             "was swapped. " + SRC,
    "expect": {"ok": True, "fonts_include": ["ArialUnicodeMS"]},
    "fingerprint": {"id": "AUMS-01", "kind": "font", "since": "1.01", "date": "font", "guess": "pass",
                    "checks": [{"type": "embedded_font", "name": "ArialUnicodeMS", "glyphs": 50377}],
                    "sentinel": [{"type": "text", "pattern": "FONTID"}]}},
     probe(0.5, 24, 'FONTID &#x4e2d;&#x6587; &#x0915; &#x0e01;', "Arial Unicode MS"))

# 2. No glyphs for scripts added after Unicode 2.1.
chars = [(0x20AC, "euro (2.1)"), (0x0E01, "Thai"), (0x0915, "Devanagari"), (0x0D85, "Sinhala (3.0)"),
         (0x1000, "Myanmar (3.0)"), (0x1200, "Ethiopic (3.0)"), (0x13A0, "Cherokee (3.0)"),
         (0x1780, "Khmer (3.0)"), (0x1820, "Mongolian (3.0)"), (0x2801, "Braille (3.0)"),
         (0x20B9, "rupee (6.0)"), (0x20BF, "bitcoin (10.0)")]
body, checks, sentinel = "", [], []
for i, (cp, nm) in enumerate(chars):
    top = 0.4 + 0.8 * i
    body += probe(top, 40, f'<span class="r">&#x{cp:x};</span>', f'U+{cp:04X} {nm}')
    rect = [1.4, top, 2.6, top + 0.75]
    if i < 3:
        sentinel.append({"type": "region", "rect_in": rect, "color": "#ff0000", "min_frac": 0.01})
    else:
        checks.append({"type": "region", "rect_in": rect, "color": "#ff0000", "max_frac": 0.001})
case("aums-02-unicode-coverage", {
    "title": "Arial Unicode MS: no glyphs for scripts added after Unicode 2.1",
    "notes": "Arial Unicode MS covers a large subset of Unicode 2.1, so Sinhala, Myanmar, Ethiopic, Cherokee, Khmer, "
             "Mongolian, Braille, the rupee and bitcoin signs render blank. Pass = all blank (still Arial Unicode MS); "
             "a fail means a newer font now covers them. Controls: euro, Thai, Devanagari. " + SRC,
    "expect": {"ok": True},
    "fingerprint": {"id": "AUMS-02", "kind": "font", "since": "1.01", "date": "font", "guess": "pass",
                    "checks": checks, "sentinel": sentinel}}, body)
print("written to", OUT)
