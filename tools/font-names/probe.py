#!/usr/bin/env python3
"""Which font-family names does Blob.toPdf() recognise? Renders one short line per name in names.txt and
prints the font(s) embedded for it, one JSON line per name. Anything other than the default (Times New Roman on
the accessible engine, Times-Roman on Flying Saucer) means the name maps to an installed font.

    .venv/bin/python tools/font-names/probe.py tools/font-names/names.txt topdfcanary > /tmp/names.jsonl

Results of 2026-12-08 are in docs/FONT-NAMES.md.
"""
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from pypdf import PdfReader  # noqa: E402

from topdfcanary import perf  # noqa: E402
from topdfcanary.org import OrgSession  # noqa: E402

GENERIC = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-serif", "ui-sans-serif",
           "ui-monospace", "ui-rounded", "emoji", "math", "fangsong"}


def fonts_of(pdf: bytes) -> list[str]:
    out = set()
    for p in PdfReader(io.BytesIO(pdf)).pages:
        for f in ((p.get("/Resources") or {}).get("/Font") or {}).values():
            out.add(re.sub(r"^/[A-Z]{6}\+|^/", "", str(f.get_object().get("/BaseFont"))))
    return sorted(out)


def main() -> None:
    session = OrgSession.from_env_or_cli(sys.argv[2] if len(sys.argv) > 2 else None)
    names = [ln.strip() for ln in open(sys.argv[1], encoding="utf-8") if ln.strip() and not ln.startswith("#")]
    for name in names:
        # A line starting with "=" is used as the CSS value as written (unquoted names, lists, odd spellings).
        css = name[1:] if name.startswith("=") else name if name in GENERIC else f"'{name}'"
        html = f"<html><body><p style=\"font-family: {css}; font-size: 20pt\">Hamburgefonstiv 0123</p></body></html>"
        for _ in range(3):  # the accessible engine fails some renders at random
            r = session.render({"html": html}, timeout=120)
            if r.get("pdf"):
                break
        if not r.get("pdf"):
            print(json.dumps({"name": name, "error": str(r.get("error"))[:120]}), flush=True)
            continue
        print(json.dumps({"name": name, "fonts": fonts_of(r["pdf"]), "engine": perf.engine_of(r["pdf"])}),
              flush=True)


if __name__ == "__main__":
    main()
