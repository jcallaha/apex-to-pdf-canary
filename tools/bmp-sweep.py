#!/usr/bin/env python3
"""Render every Basic Multilingual Plane code point in one font family and count what is drawn.

The embedded font is a subset with no character map, so this is the only way to see the font's full
character coverage through Blob.toPdf(). Every BMP code point is rendered except surrogates and C0/C1
controls; unassigned and private-use code points are included. That is 63,421 code points in 32 renders.

    .venv/bin/python tools/bmp-sweep.py "'Arial Unicode MS'" topdfcanary

Prints the totals, any glyphs that are mapped but blank (spaces), and the drawn characters that fall
outside the blocks `coverage` sweeps. Results of 2026-12-08: docs/ARIAL-UNICODE-MS.md.
"""
import collections
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from topdfcanary import coverage as cv  # noqa: E402
from topdfcanary.org import OrgSession  # noqa: E402


def main() -> None:
    family = sys.argv[1] if len(sys.argv) > 1 else "'Arial Unicode MS'"
    session = OrgSession.from_env_or_cli(sys.argv[2] if len(sys.argv) > 2 else None)
    cps = [c for c in range(0x20, 0xFFFE)
           if not 0xD800 <= c <= 0xDFFF and unicodedata.category(chr(c)) != "Cc"]
    drawn, mapped = set(), set()
    for k in range(0, len(cps), 2000):
        chunk = cps[k:k + 2000]
        html = cv.page(family, chunk)
        for _ in range(4):  # the accessible engine fails some renders at random
            r = session.render({"html": html}, timeout=180)
            if r.get("pdf"):
                break
            time.sleep(3)
        if not r.get("pdf"):
            print(f"U+{chunk[0]:04X}: {r.get('error')}")
            continue
        cv.REQUIRE_OUTLINE = True
        d = cv.drawn_chars(r["pdf"])
        cv.REQUIRE_OUTLINE = False
        m = cv.drawn_chars(r["pdf"])
        drawn |= {c for c in chunk if chr(c) in d}
        mapped |= {c for c in chunk if chr(c) in m}
    print(f"{family}: {len(cps)} code points tried, {len(mapped)} mapped to a glyph, {len(drawn)} drawn with an outline")
    print("mapped but blank:", cv.ranges(mapped - drawn))
    swept = {c for _, a, b in cv.BLOCKS for c in cv.chars(a, b)}
    outside = sorted(drawn - swept)
    print(f"drawn outside the coverage blocks: {len(outside)}")
    for hi, n in sorted(collections.Counter(c >> 8 for c in outside).items()):
        print(f"  U+{hi << 8:04X}-{(hi << 8) + 255:04X}: {n}")


if __name__ == "__main__":
    main()
