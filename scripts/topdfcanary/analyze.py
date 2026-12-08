"""Turn a rendered PDF into stable, diffable observations.

For each case we write:
  observed.json  - structure: pages, page sizes, fonts, images, links, outline, info, renderer
  text.txt       - text extracted with pdftotext -layout (sensitive to reflow)
  page-NNN.png   - page images from pdftoppm (first render_pages pages)
Anything volatile (creation dates, document IDs, timings) is left out so a diff means a real change.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from pypdf import PdfReader
from pypdf.generic import IndirectObject

VOLATILE_INFO_KEYS = {"/CreationDate", "/ModDate"}
SUBSET_PREFIX = re.compile(r"^[A-Z]{6}\+")
# The org's own URLs ({{ORG_URL}}, {{ASSETS}}, Files links) end up in link targets and text. They are put back
# to the token so baselines don't publish which org the suite runs against and stay valid in a new org.
ORG_URL = re.compile(r"https?://[A-Za-z0-9.-]+\.(?:my\.salesforce|force|my\.salesforce-sites|my\.site)\.com",
                     re.IGNORECASE)


def scrub_org_urls(text):
    return ORG_URL.sub("{{ORG_URL}}", text) if isinstance(text, str) else text


def _resolve(obj):
    while isinstance(obj, IndirectObject):
        obj = obj.get_object()
    return obj


def _link_target(target, page_numbers: dict) -> str | None:
    """A URI, or an internal destination as 'page N /XYZ ...' (str() of a page reference holds a memory address)."""
    if target is None:
        return None
    if isinstance(target, (list, tuple)) and target:
        first = target[0]
        ref = first.idnum if isinstance(first, IndirectObject) else None
        rest = " ".join(str(_resolve(x)) for x in target[1:])
        return f"page {page_numbers.get(ref, '?')} {rest}".strip()
    return str(target)


def _font_names(resources, seen_xobjects=None) -> set[str]:
    names: set[str] = set()
    seen_xobjects = seen_xobjects if seen_xobjects is not None else set()
    resources = _resolve(resources)
    if not resources:
        return names
    fonts = _resolve(resources.get("/Font")) or {}
    for f in fonts.values():
        f = _resolve(f)
        base = str(f.get("/BaseFont", f.get("/Subtype", "?")))
        names.add(f"{SUBSET_PREFIX.sub('', base.lstrip('/'))} ({str(f.get('/Subtype', '?')).lstrip('/')})")
    xobjects = _resolve(resources.get("/XObject")) or {}
    for x in xobjects.values():
        key = getattr(x, "idnum", None)
        x = _resolve(x)
        if x.get("/Subtype") == "/Form" and key not in seen_xobjects:
            seen_xobjects.add(key)
            names |= _font_names(x.get("/Resources"), seen_xobjects)
    return names


def _image_count(resources) -> int:
    resources = _resolve(resources)
    if not resources:
        return 0
    count = 0
    for x in (_resolve(resources.get("/XObject")) or {}).values():
        x = _resolve(x)
        if x.get("/Subtype") == "/Image":
            count += 1
        elif x.get("/Subtype") == "/Form":
            count += _image_count(x.get("/Resources"))
    return count


def _outline(reader: PdfReader) -> list:
    def walk(items):
        out = []
        for it in items:
            if isinstance(it, list):
                if out and isinstance(out[-1], dict):
                    out[-1]["children"] = walk(it)
                else:
                    out.append({"children": walk(it)})
            else:
                out.append({"title": str(it.title)})
        return out
    try:
        return walk(reader.outline)
    except Exception as e:  # malformed outlines are an observation too
        return [{"error": str(e)}]


def structure(pdf_path: Path) -> dict:
    reader = PdfReader(str(pdf_path))
    header = pdf_path.read_bytes()[:16].split(b"\n")[0].decode("latin-1", "replace").strip()
    info = {}
    if reader.metadata:
        for k, v in reader.metadata.items():
            if k not in VOLATILE_INFO_KEYS:
                info[k.lstrip("/")] = scrub_org_urls(str(v))
    page_numbers = {p.indirect_reference.idnum: n for n, p in enumerate(reader.pages, start=1)
                    if p.indirect_reference is not None}
    pages, fonts, links = [], set(), []
    total_images = 0
    for i, page in enumerate(reader.pages, start=1):
        box = page.mediabox
        pages.append([round(float(box.width), 2), round(float(box.height), 2), int(page.get("/Rotate", 0) or 0)])
        fonts |= _font_names(page.get("/Resources"))
        total_images += _image_count(page.get("/Resources"))
        for a in _resolve(page.get("/Annots")) or []:
            a = _resolve(a)
            if a.get("/Subtype") != "/Link":
                continue
            action = _resolve(a.get("/A")) or {}
            target = action.get("/URI") or action.get("/D") or a.get("/Dest")
            links.append({"page": i, "target": scrub_org_urls(_link_target(_resolve(target), page_numbers))})
    # Collapse page sizes into runs so a 1000-page document stays readable.
    size_runs = []
    for p in pages:
        if size_runs and size_runs[-1]["size"] == p:
            size_runs[-1]["count"] += 1
        else:
            size_runs.append({"size": p, "count": 1})
    return {
        "pdfHeader": header,
        "pageCount": len(pages),
        "pageSizes": size_runs,
        "fonts": sorted(fonts),
        "imageXObjects": total_images,
        "links": links[:200],
        "linkCount": len(links),
        "outline": _outline(reader),
        "info": dict(sorted(info.items())),
        "encrypted": reader.is_encrypted,
    }


def extract_text(pdf_path: Path, out_txt: Path) -> None:
    if shutil.which("pdftotext"):
        subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf_path), str(out_txt)], check=True)
    else:  # fallback; layout differs, so baselines should come from the same tool
        reader = PdfReader(str(pdf_path))
        out_txt.write_text("\f".join(p.extract_text() or "" for p in reader.pages), encoding="utf-8")
    # Normalize trailing whitespace so tool noise does not register as change.
    lines = [scrub_org_urls(ln.rstrip()) for ln in out_txt.read_text(encoding="utf-8", errors="replace").splitlines()]
    out_txt.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def render_pages(pdf_path: Path, out_dir: Path, max_pages: int, dpi: int) -> list[Path]:
    for old in out_dir.glob("page-*.png"):
        old.unlink()
    if max_pages <= 0:
        return []
    if not shutil.which("pdftoppm"):
        raise SystemExit("pdftoppm (poppler-utils) is required to render page images.")
    subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", "1", "-l", str(max_pages),
                    str(pdf_path), str(out_dir / "page")], check=True)
    # pdftoppm pads numbers by page count (page-1 / page-01 / page-001); normalize to 3 digits.
    result = []
    for p in sorted(out_dir.glob("page-*.png")):
        n = int(p.stem.split("-")[1])
        target = out_dir / f"page-{n:03d}.png"
        if p != target:
            p.rename(target)
        result.append(target)
    return sorted(result)
