#!/usr/bin/env python3
"""Dry-run the support matrix (cases/matrix) on a local Flying Saucer build, no Salesforce needed.

Renders each matrix case with Render.java, re-renders probes alone the way `topdfcanary.py run` does when a group
fails, scores everything and writes <out>/support-matrix.md. Salesforce cleans the markup before its renderer
sees it, so entity and HTML-syntax results differ here; this checks the fixtures and the scorer, not Salesforce.

  python tools/fs-validate/matrix_local.py R8 /tmp/matrix-r8 [cases-dir]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(HERE))
from topdfcanary import matrix  # noqa: E402
from topdfcanary.cases import load_cases  # noqa: E402
from validate import fetch  # noqa: E402


def render_many(version: str, jobs: list[tuple[str, Path]]) -> None:
    """jobs: (html, output pdf). Writes result.json/observed.json beside each PDF."""
    d = fetch(version)
    tmp = Path(tempfile.mkdtemp())
    args = []
    for i, (html, pdf) in enumerate(jobs):
        src = tmp / f"{i}.html"
        src.write_text(html, encoding="utf-8")
        pdf.parent.mkdir(parents=True, exist_ok=True)
        pdf.unlink(missing_ok=True)
        args += [str(src), str(pdf)]
    env = dict(os.environ)
    env.setdefault("FS_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    res = subprocess.run(["java", "-Djava.awt.headless=true", "-cp", f"{d}/lib/*:{d}/classes", "Render",
                          str(REPO / "force-app/main/default/staticresources/ToPdfCanaryAssets"), *args],
                         env=env, capture_output=True, text=True)
    errors = {}
    for line in res.stdout.splitlines():
        if line.startswith("ERR "):
            path, _, msg = line[4:].partition(" ")
            errors[path] = msg
    for i, (_, pdf) in enumerate(jobs):
        ok = pdf.exists() and pdf.stat().st_size > 0
        err = None if ok else errors.get(str(tmp / f"{i}.html"), "render failed")
        (pdf.parent / "observed.json").write_text(json.dumps({"ok": ok, "error": err}))


def main(version: str, out: Path, cases_dir: Path = REPO / "cases") -> int:
    cases = [c for c in load_cases(cases_dir, ["matrix"]) if c.matrix]
    render_many(version, [(c.request["html"], out / "cases" / c.id / "output.pdf") for c in cases])
    iso = []
    for c in cases:
        for pid in matrix.needs_isolation(c, out / "cases" / c.id):
            iso.append((matrix.isolate_html(c.request["html"], pid), out / "cases" / c.id / "isolate" / pid / "output.pdf"))
    if iso:
        print(f"re-rendering {len(iso)} probe(s) alone")
        render_many(version, iso)
    rows = [r for c in cases for r in matrix.score_case(c, out / "cases" / c.id)]
    res = matrix.write_report(rows, None, out / "support-matrix.md", out / "support-matrix.json",
                              f"local Flying Saucer {version}")
    print(json.dumps(res["counts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "R8", Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/matrix-local"),
                  Path(sys.argv[3]) if len(sys.argv) > 3 else REPO / "cases"))
