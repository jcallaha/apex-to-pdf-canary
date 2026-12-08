#!/usr/bin/env python3
"""Check the fingerprint/future cases against real Flying Saucer releases (no Salesforce needed).

For each version: fetch it from Maven Central, render every case with Render.java, score with
topdfcanary.fingerprint, and print a matrix. A '*' marks a result that disagrees with the version the
case claims to identify. Needs Java 21, Maven, poppler-utils.

  python tools/fs-validate/validate.py R8 9.0.1 9.0.7 9.1.22 9.13.3 10.8.0

FS_FONT (a regular-only TTF) stands in for Arial Unicode MS, so FP-14 and FUT-07 behave as on
Salesforce; FS_TAGGED=1 turns on tagging for FUT-14. Both are set by default below.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from topdfcanary import fingerprint as fpm  # noqa: E402
from topdfcanary.cases import load_cases  # noqa: E402

WORK = Path(os.environ.get("FS_VALIDATE_DIR", Path(tempfile.gettempdir()) / "fs-validate"))
SLF4J = ("<dependency><groupId>org.slf4j</groupId><artifactId>slf4j-api</artifactId><version>2.0.16</version></dependency>"
         "<dependency><groupId>org.slf4j</groupId><artifactId>slf4j-nop</artifactId><version>2.0.16</version></dependency>")


def fetch(version: str) -> Path:
    d = WORK / f"fs-{version}"
    if (d / "classes" / "Render.class").exists():
        return d
    d.mkdir(parents=True, exist_ok=True)
    dep = ("<dependency><groupId>org.xhtmlrenderer</groupId><artifactId>core-renderer</artifactId><version>R8</version></dependency>"
           if version == "R8" else
           f"<dependency><groupId>org.xhtmlrenderer</groupId><artifactId>flying-saucer-pdf</artifactId><version>{version}</version></dependency>"
           + SLF4J)
    (d / "pom.xml").write_text(
        '<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>'
        f"<groupId>x</groupId><artifactId>fs</artifactId><version>1</version><dependencies>{dep}</dependencies></project>")
    subprocess.run(["mvn", "-q", "dependency:copy-dependencies", "-DoutputDirectory=lib"], cwd=d, check=True)
    (d / "classes").mkdir(exist_ok=True)
    subprocess.run(["javac", "-nowarn", "-cp", f"{d}/lib/*", "-d", str(d / "classes"), str(HERE / "Render.java")], check=True)
    return d


def render(version: str, cases) -> Path:
    d = fetch(version)
    out = WORK / "pdf" / version
    out.mkdir(parents=True, exist_ok=True)
    args = []
    for c in cases:
        args += [str(c.path), str(out / f"{c.path.stem}.pdf")]
    env = dict(os.environ)
    env.setdefault("FS_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    env.setdefault("FS_TAGGED", "1")
    res = subprocess.run(["java", "-Djava.awt.headless=true", "-cp", f"{d}/lib/*:{d}/classes", "Render",
                          str(REPO / "force-app/main/default/staticresources/ToPdfCanaryAssets"), *args],
                         env=env, capture_output=True, text=True)
    for line in res.stdout.splitlines():
        if line.startswith("ERR"):
            print(f"  {version}: {line[:200]}")
    return out


def main(versions: list[str]) -> int:
    cases = [c for c in load_cases(REPO / "cases") if c.fingerprint]
    versions = sorted(versions, key=fpm.version_key)
    table, mismatches = {}, 0
    for v in versions:
        pdfs = render(v, cases)
        tmp = Path(tempfile.mkdtemp())
        scores = []
        for c in cases:
            cd = tmp / c.id
            cd.mkdir(parents=True)
            pdf = pdfs / f"{c.path.stem}.pdf"
            ok = pdf.exists() and pdf.stat().st_size > 0
            if ok:
                shutil.copy(pdf, cd / "output.pdf")
            (cd / "observed.json").write_text(json.dumps({"ok": ok}))
            scores.append(fpm.score_case(c, cd))
        for c, s in zip(cases, scores):
            fp = c.fingerprint
            mark = {"pass": "P", "fail": "f", "inconclusive": "?", "info": "i"}[s.result]
            # "font" cases score a font defect, not a Flying Saucer version; "exceptions" lists releases
            # known to differ from the case's version (e.g. a one-release regression).
            if fp["kind"] not in ("report", "font", "quirk", "idea", "known-issue") and v not in fp.get("exceptions", {}):
                if fp["since"] == "none":  # engine-change cases, and spec behaviour no release has
                    want = "fail"
                else:
                    want = "pass" if fpm.version_key(v) >= fpm.version_key(fp["since"]) else "fail"
                if s.result != want and not (s.result == "inconclusive" and v in fp.get("inconclusive_in", [])):
                    mark += "*"
                    mismatches += 1
            if v in fp.get("exceptions", {}) and s.result != fp["exceptions"][v]:
                mark += "*"
                mismatches += 1
            table.setdefault(fp["id"], (fp.get("since", ""), {}))[1][v] = mark
        print(f"{v:>8}: {fpm.estimate(scores)['summary']}")
    print("\n" + " " * 16 + "".join(f"{v:>8}" for v in versions))
    for fid, (since, row) in table.items():
        print(f"{fid:7}{since:>9}" + "".join(f"{row[v]:>8}" for v in versions))
    print(f"\n{mismatches} result(s) disagree with the case's version (marked *).")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["R8", "9.0.1", "9.0.2", "9.0.7", "9.0.8", "9.1.0", "9.1.14", "9.1.17",
                                   "9.4.0", "9.6.1", "9.9.3", "9.11.0", "9.12.0", "9.13.3", "10.0.3",
                                   "10.0.7", "10.3.0", "10.4.0", "10.5.0", "10.6.0", "10.8.0"]))
