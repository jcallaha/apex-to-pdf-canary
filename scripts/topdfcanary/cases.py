"""Load test cases from the cases/ folder.

Two kinds of case file:
  *.html  - markup sent to Blob.toPdf(). Optional header comment with JSON settings:
              <!--topdfcanary
              {"title": "...", "notes": "...", "expect": {...}, "render_pages": 3,
               "fingerprint": {...}, "matrix": {...}}   (see topdfcanary/fingerprint.py, matrix.py)
              -->
  *.json  - settings plus either "generator"/"params" (markup built in Apex by
            ToPdfCanaryGenerators) or a literal "html" value (may be null).
            "async": true renders in a Queueable (12 MB heap, 60 s CPU); "limits": true (the
            size-limit ladder and other slow cases) skips the case unless the run asks for it with
            --with-limits (the workflow does monthly).

The case id is its path under cases/ without the extension, e.g. "fonts/font-families".
File names are lowercase-with-hyphens. Series that are cross-referenced elsewhere carry a numbered
prefix: fpNN- (fingerprint), ideaNN- (IdeaExchange watch cases); Portwood-derived cases are named
PW-NN in their notes. Everything a person writes in a case file is snake_case: header keys (render_pages, text_contains,
limits) and generator params (per_row, font_family, repeat_header);
the files the runner writes (observed.json, result.json) use camelCase.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

HEADER_RE = re.compile(r"\A\s*<!--topdfcanary\s*(\{.*?\})\s*-->\s*", re.S)


@dataclass
class Case:
    id: str
    path: Path
    title: str = ""
    notes: str = ""
    expect: dict = field(default_factory=dict)
    render_pages: int = 10
    request: dict = field(default_factory=dict)
    fingerprint: dict = field(default_factory=dict)
    limits: bool = False   # only with --with-limits (monthly)
    matrix: dict = field(default_factory=dict)
    ideas: list = field(default_factory=list)   # IdeaExchange ideas this case watches
    known_issues: list = field(default_factory=list)   # Salesforce Known Issues (W-ids) this case watches

    @property
    def category(self) -> str:
        return self.id.split("/", 1)[0] if "/" in self.id else ""


# Keys renamed on 2026-12-06; an old key would otherwise be ignored without a word.
RENAMED_KEYS = {"manual": "limits"}
RENAMED_PARAMS = {"perRow": "per_row", "fontFamily": "font_family", "repeatHeader": "repeat_header"}


def _check_keys(meta: dict, path: Path) -> None:
    for old, new in RENAMED_KEYS.items():
        if old in meta:
            raise ValueError(f"{path}: \"{old}\" is now \"{new}\"")
    for old, new in RENAMED_PARAMS.items():
        if old in (meta.get("params") or {}):
            raise ValueError(f"{path}: generator parameter \"{old}\" is now \"{new}\"")


def load_case(path: Path, root: Path) -> Case:
    case_id = path.relative_to(root).with_suffix("").as_posix()
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        meta = json.loads(text)
        _check_keys(meta, path)
        if "generator" in meta:
            request = {"generator": meta["generator"], "params": meta.get("params") or {}}
        else:
            request = {"html": meta.get("html")}
        if meta.get("async"):
            request["async"] = True
    else:
        meta = {}
        m = HEADER_RE.match(text)
        if m:
            meta = json.loads(m.group(1))
            _check_keys(meta, path)
            text = text[m.end():]
        request = {"html": text}
    return Case(
        id=case_id,
        path=path,
        title=meta.get("title", case_id),
        notes=meta.get("notes", ""),
        expect=meta.get("expect") or {},
        render_pages=int(meta.get("render_pages", 10)),
        request=request,
        fingerprint=meta.get("fingerprint") or {},
        limits=bool(meta.get("limits")),
        matrix=meta.get("matrix") or {},
        ideas=meta.get("ideas") or [],
        known_issues=meta.get("known_issues") or [],
    )


def load_cases(root: Path, only: list[str] | None = None, include_limits: bool = False) -> list[Case]:
    """Cases marked "limits" are left out unless include_limits, or a --only names them explicitly."""
    cases = []
    for p in sorted(root.rglob("*")):
        if p.suffix not in (".html", ".json") or not p.is_file():
            continue
        c = load_case(p, root)
        if only and not any(c.id == o or c.id.startswith(o.rstrip("/") + "/") for o in only):
            continue
        if c.limits and not include_limits and not only:
            continue
        cases.append(c)
    return cases
