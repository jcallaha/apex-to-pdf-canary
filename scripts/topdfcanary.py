#!/usr/bin/env python3
"""Blob.toPdf() stress test CLI.

  run      Render every case in the org with Blob.toPdf() and analyze the PDFs.
  analyze  Re-analyze PDFs already in the output folder (no org needed).
  compare  Compare the output folder to the baselines and write report.md / report.json.
  fingerprint  Score the fingerprint/future cases and estimate the Flying Saucer version (out/fingerprint.md).
  matrix   Score the HTML/XHTML support matrix (cases/matrix): Supported / Partial / Ignored / Error per feature.
  accept   Copy the current observations into baselines/ (review the diff before committing).
  html     Rebuild out/report.html: each case's pages beside the baseline, changes in red.
  bench    Render each case many times for performance data (kept outside the repo; run locally).
  coverage Which characters of each Unicode block each font family draws (docs/FONT-COVERAGE.md).
  parallel Render one trivial page many times at once; does Blob.toPdf() fail under concurrency?
  perf-summary  Summarise that data into perf/SUMMARY.md and flag slowdowns since the last summary.
  apiversions  Render the probe cases through Apex classes saved at other API versions; compare with the run.
  list     Print the cases as a markdown table (used for docs/CASES.md).

Typical local use (after `sf org login web --alias topdfcanary`):
  python scripts/topdfcanary.py run --target-org topdfcanary
  python scripts/topdfcanary.py compare
  python scripts/topdfcanary.py fingerprint
  python scripts/topdfcanary.py matrix
  python scripts/topdfcanary.py accept         # when the changes are expected
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from topdfcanary import analyze, apiversions, perf, bytehash, compare, fingerprint, htmlreport, matrix  # noqa: E402
from topdfcanary.cases import load_cases  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BASELINE_FILES = ("observed.json", "text.txt", "bytes.json")
# `run` exits non-zero when more than this share of cases failed in the runner itself (network, auth),
# so a broken run is not read as Salesforce drift.
MAX_RUNNER_ERROR_SHARE = 0.10
RUNNER_ERROR_PREFIX = "runner: "


def tool_versions() -> dict:
    """Versions of everything that turns a PDF into observations. A change here can move every case."""
    import PIL
    import pypdf
    versions = {"python": sys.version.split()[0], "pypdf": pypdf.__version__, "Pillow": PIL.__version__}
    for tool in ("pdftoppm", "pdftotext"):
        try:
            out = subprocess.run([tool, "-v"], capture_output=True, text=True, timeout=30)
            versions[tool] = (out.stderr or out.stdout).splitlines()[0].split()[-1]
        except (OSError, IndexError, subprocess.SubprocessError):
            versions[tool] = None
    return versions


def normalize_error(msg: str | None) -> str | None:
    if not msg:
        return msg
    # Platform errors carry request-specific ids; mask them so they don't read as changes.
    msg = re.sub(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F-]{9,}\b", "<id>", msg)
    # The same id is printed with or without a leading minus sign from run to run: "(-1234567-89)" / "(1234567-89)".
    msg = re.sub(r"(?<![\w.])-?\d{6,}(-\d+)*\b", "<id>", msg)
    # Apex stack lines move whenever the service class is edited; keep the class and method only.
    msg = re.sub(r"(Class\.[\w.]+): line \d+, column \d+", r"\1", msg)
    return analyze.scrub_org_urls(msg)


def analyze_case(case, case_dir: Path, dpi: int) -> dict:
    result = json.loads((case_dir / "result.json").read_text(encoding="utf-8"))
    observed = {"ok": result.get("ok", False), "error": normalize_error(result.get("error"))}
    pdf = case_dir / "output.pdf"
    for stale in [case_dir / "text.txt", case_dir / "bytes.json", *case_dir.glob("page-*.png")]:
        stale.unlink(missing_ok=True)
    if observed["ok"] and pdf.exists():
        try:
            observed.update(analyze.structure(pdf))
            # Kept out of observed.json: a byte-only change is reported but never fails a run.
            (case_dir / "bytes.json").write_text(json.dumps(bytehash.byte_signature(pdf), indent=2) + "\n")
            analyze.extract_text(pdf, case_dir / "text.txt")
            analyze.render_pages(pdf, case_dir, case.render_pages, dpi)
        except Exception as e:
            observed["analyzeError"] = f"{type(e).__name__}: {e}"
    (case_dir / "observed.json").write_text(json.dumps(observed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return observed


def render_case(session, case, request: dict, case_dir: Path, dpi: int) -> dict:
    """Render one request in the org, save output.pdf and result.json, and analyze them."""
    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "output.pdf").unlink(missing_ok=True)
    try:
        r = session.render(request)
    except Exception as e:  # network trouble etc.
        r = {"httpStatus": None, "meta": {}, "pdf": None, "error": f"{RUNNER_ERROR_PREFIX}{type(e).__name__}: {e}"}
    if r["pdf"] is not None:
        (case_dir / "output.pdf").write_bytes(r["pdf"])
    (case_dir / "result.json").write_text(json.dumps({
        "ok": r["pdf"] is not None, "httpStatus": r["httpStatus"], "error": r["error"], "stats": r["meta"],
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return analyze_case(case, case_dir, dpi)


def cmd_run(args) -> int:
    from topdfcanary import org
    from topdfcanary.org import OrgSession
    cases = load_cases(args.cases, args.only, args.with_limits)
    if not cases:
        print("No cases matched.")
        return 1
    session = OrgSession.from_env_or_cli(args.target_org)
    out = args.out
    (out / "cases").mkdir(parents=True, exist_ok=True)
    run_info = session.run_info()
    run_info["capturedAt"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    run_info["tools"] = tool_versions()
    (out / "run.json").write_text(json.dumps(run_info, indent=2) + "\n", encoding="utf-8")
    print(f"Org: {org.describe_run(run_info)}; {len(cases)} cases")
    removed = session.cleanup_temp_files()
    if removed:
        print(f"Deleted {removed} temporary file(s) left in the org by earlier runs")

    def render_to(case, request, case_dir):
        return render_case(session, case, request, case_dir, args.dpi)

    def one(case) -> bool:
        """Renders one case; returns True when the runner itself failed (not Blob.toPdf)."""
        case_dir = out / "cases" / case.id
        try:
            obs = render_to(case, case.request, case_dir)
            state = f"{obs.get('pageCount')} pages" if obs["ok"] else f"ERROR {obs['error']}"
            print(f"  {case.id}: {state}", flush=True)
            if case.matrix:
                # A support-matrix group that failed (or lost a probe's page) is re-rendered one probe at a time,
                # so one bad element does not hide the verdict on the others.
                shutil.rmtree(case_dir / "isolate", ignore_errors=True)
                for pid in matrix.needs_isolation(case, case_dir):
                    iso = render_to(case, matrix.isolate_request(case, pid), case_dir / "isolate" / pid)
                    print(f"    {pid} alone: {'ok' if iso['ok'] else 'ERROR ' + str(iso['error'])[:120]}", flush=True)
            return str(obs.get("error") or "").startswith(RUNNER_ERROR_PREFIX)
        except Exception as e:  # one broken case must not stop the others
            print(f"  {case.id}: RUNNER FAILURE {type(e).__name__}: {e}", flush=True)
            return True

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        runner_errors = sum(pool.map(one, cases))
    if runner_errors > MAX_RUNNER_ERROR_SHARE * len(cases):
        print(f"{runner_errors} of {len(cases)} cases failed in the runner (network, auth or a runner bug), "
              "not in Blob.toPdf(). Treating the run as broken.")
        return 3
    return 0


def cmd_bench(args) -> int:
    """Render each case many times and append the timings to the local raw data folder."""
    from topdfcanary.org import OrgSession, describe_run
    cases = [c for c in load_cases(args.cases, args.only, args.with_limits)
             if args.only or not c.request.get("async")]
    if not cases:
        print("No cases matched.")
        return 1
    session = OrgSession.from_env_or_cli(args.target_org)
    run_info = session.run_info()
    print(f"Org: {describe_run(run_info)}; {len(cases)} cases x {args.samples} samples, {args.workers} at a time")
    path = perf.collect(session, cases, args.samples, args.data, run_info, args.workers)
    print(f"Raw timings: {path}")
    return 0


def cmd_perf_summary(args) -> int:
    """Summarise the raw timings into perf/SUMMARY.md and perf/summary.json (the committed part)."""
    out_dir = REPO / "perf"
    out_dir.mkdir(exist_ok=True)
    prev_path = out_dir / "summary.json"
    previous = json.loads(prev_path.read_text(encoding="utf-8")) if prev_path.exists() else None
    summary = perf.summarize(args.data, previous)
    if not summary.get("current"):
        print(f"No samples in {args.data}. Run `bench` first.")
        return 1
    prev_path.write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    perf.write_markdown(summary, out_dir / "SUMMARY.md")
    print((out_dir / "SUMMARY.md").read_text(encoding="utf-8"))
    return 2 if args.fail_on_change and summary["vsPrevious"]["flagged"] else 0


def cmd_apiversions(args) -> int:
    """Render the probe cases through each API-version shim and compare them with the main run."""
    from topdfcanary.org import OrgSession
    cases = apiversions.probe_cases(load_cases(args.cases, args.only, args.with_limits), bool(args.only))
    run_info = json.loads((args.out / "run.json").read_text(encoding="utf-8")) if (args.out / "run.json").exists() else {}
    session = OrgSession.from_env_or_cli(args.target_org)
    if not run_info:
        run_info = session.run_info()
    info = session.get_json("/services/apexrest/toPdfCanary/v1/info")
    service = info.get("serviceApiVersion")
    service = f"{float(service):.1f}" if service is not None else None
    deployed = apiversions.org_shims(info)
    repo = apiversions.repo_shims(REPO / "force-app/main/default/classes")
    versions = [v.strip() for v in args.versions.split(",")] if args.versions else deployed
    new_api = apiversions.new_api_version(run_info.get("apiVersion"), repo + deployed)
    root = args.out / "api-versions"
    shutil.rmtree(root, ignore_errors=True)
    print(f"Main run: ToPdfCanaryService at API {service}; shims {', '.join(versions) or 'none'}; {len(cases)} probe cases")
    missing_main = [c.id for c in cases if not (args.out / "cases" / c.id / "observed.json").exists()]
    if missing_main:
        print(f"  {len(missing_main)} probe case(s) have no main-run output; run `run` first for a full comparison")

    results = {}
    for ver in versions:
        def one(case, ver=ver):
            d = root / ver / "cases" / case.id
            render_case(session, case, dict(case.request, apiVersion=ver), d, args.dpi)
            return compare.compare_case(case, args.out / "cases" / case.id, d, root / ver / "diffs")
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            diffs = list(pool.map(one, cases))
        results[ver] = diffs
        changed = [x.id for x in diffs if x.status == "changed"]
        print(f"  API {ver}: {len(changed)} of {len(diffs)} differ" + (f" ({', '.join(changed[:8])})" if changed else ""),
              flush=True)
    summary = apiversions.write_report(results, run_info, service, repo, deployed, new_api,
                                       args.out / "api-versions.md", args.out / "api-versions.json")
    print((args.out / "api-versions.md").read_text(encoding="utf-8"))
    if args.fail_on in ("variance", "any") and summary["variance"]:
        return 2
    if args.fail_on in ("new-api", "any") and new_api:
        return 2
    return 0


def cmd_analyze(args) -> int:
    for case in load_cases(args.cases, args.only, args.with_limits):
        case_dir = args.out / "cases" / case.id
        if (case_dir / "result.json").exists():
            analyze_case(case, case_dir, args.dpi)
    return 0


def write_html(args, cases) -> None:
    path = htmlreport.write_html(args.out, args.baselines, cases)
    print(f"Side-by-side report: {path}")


def cmd_html(args) -> int:
    if not (args.out / "report.json").exists():
        print("Run compare first: report.html is built from out/report.json.")
        return 1
    write_html(args, load_cases(args.cases, args.only, args.with_limits))
    return 0


def cmd_compare(args) -> int:
    cases = load_cases(args.cases, args.only, args.with_limits)
    diff_dir = args.out / "diffs"
    shutil.rmtree(diff_dir, ignore_errors=True)
    diffs = [compare.compare_case(c, args.baselines / "cases" / c.id, args.out / "cases" / c.id, diff_dir) for c in cases]
    run_info = json.loads((args.out / "run.json").read_text(encoding="utf-8")) if (args.out / "run.json").exists() else {}
    base_run = (json.loads((args.baselines / "run.json").read_text(encoding="utf-8"))
                if (args.baselines / "run.json").exists() else None)
    report_md = args.out / "report.md"
    new_api = apiversions.new_api_version(run_info.get("apiVersion"),
                                          apiversions.repo_shims(REPO / "force-app/main/default/classes"))
    compare.write_report(diffs, run_info, base_run, report_md, args.out / "report.json", args.artifact_hint, new_api)
    print(report_md.read_text())
    write_html(args, cases)
    changed = any(d.status in ("changed", "missing") for d in diffs)
    failed = any(d.expectation_failures for d in diffs)
    if (args.fail_on in ("change", "any") and changed) or (args.fail_on in ("expectation", "any") and failed):
        return 2
    return 0


def cmd_fingerprint(args) -> int:
    all_cases = load_cases(args.cases, args.only, args.with_limits)
    cases = [c for c in all_cases if c.fingerprint]
    if not cases:
        print("No fingerprint cases matched.")
        return 0
    scores = [fingerprint.score_case(c, args.out / "cases" / c.id) for c in cases]
    est = fingerprint.estimate(scores)
    base_path = args.baselines / "fingerprint.json"
    base = json.loads(base_path.read_text(encoding="utf-8")) if base_path.exists() else None
    md = args.out / "fingerprint.md"
    linked = [(c.id, c.ideas) for c in all_cases if c.ideas and c.fingerprint.get("kind") != "idea"]
    ki_linked = [(c.id, c.known_issues) for c in all_cases if c.known_issues and c.fingerprint.get("kind") != "known-issue"]
    delta = fingerprint.write_report(scores, est, base, md, args.out / "fingerprint.json", linked, ki_linked)
    print(md.read_text(encoding="utf-8"))
    if (args.out / "report.json").exists():
        write_html(args, all_cases)
    # A future case counts as news when it passes now and did not pass in the baseline (or there is none).
    base_pass = {c["id"] for c in (base or {}).get("cases", []) if c["result"] == "pass"}
    new_future = [i for i in delta["futurePassing"] + delta["enginePassing"] + delta["ideaPassing"]
                  + delta["knownIssuePassing"] + delta["regressionPassing"] if i not in base_pass]
    fj = args.out / "fingerprint.json"
    data = json.loads(fj.read_text(encoding="utf-8"))
    data["newlyPassing"] = new_future
    fj.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.fail_on == "future" and new_future:
        return 2
    if args.fail_on == "change" and (delta["changes"] or new_future):
        return 2
    return 0


def cmd_matrix(args) -> int:
    all_cases = load_cases(args.cases, args.only, args.with_limits)
    cases = [c for c in all_cases if c.matrix]
    if not cases:
        print("No support-matrix cases matched.")
        return 0
    rows = [r for c in cases for r in matrix.score_case(c, args.out / "cases" / c.id)]
    base_path = args.baselines / "support-matrix.json"
    base = json.loads(base_path.read_text(encoding="utf-8")) if base_path.exists() else None
    run_info = json.loads((args.out / "run.json").read_text(encoding="utf-8")) if (args.out / "run.json").exists() else {}
    from topdfcanary.org import describe_run
    delta = matrix.write_report(rows, base, args.out / "support-matrix.md", args.out / "support-matrix.json",
                                describe_run(run_info) if run_info else "")
    print((args.out / "support-matrix.md").read_text(encoding="utf-8"))
    if (args.out / "report.json").exists():
        write_html(args, all_cases)
    if args.fail_on == "change" and delta["changes"]:
        return 2
    return 0


def runner_error(case_dir: Path) -> str | None:
    """The error when the runner (not Blob.toPdf) failed for this case, else None."""
    try:
        err = json.loads((case_dir / "result.json").read_text(encoding="utf-8")).get("error") or ""
    except (OSError, ValueError):
        return None
    return err if err.startswith(RUNNER_ERROR_PREFIX) else None


def cmd_accept(args) -> int:
    cases = load_cases(args.cases, args.only, args.with_limits)
    broken = [(c.id, e) for c in cases if (e := runner_error(args.out / "cases" / c.id))]
    if broken and not args.force:
        print(f"Not accepting: {len(broken)} case(s) failed in the runner, so their output says nothing about "
              "Blob.toPdf(). Re-run them, or pass --force to accept anyway:")
        for cid, err in broken[:20]:
            print(f"  {cid}: {err[:160]}")
        return 1
    accepted = 0
    for c in cases:
        src = args.out / "cases" / c.id
        if not (src / "observed.json").exists():
            continue
        dst = args.baselines / "cases" / c.id
        shutil.rmtree(dst, ignore_errors=True)
        dst.mkdir(parents=True)
        for name in BASELINE_FILES:
            if (src / name).exists():
                shutil.copy2(src / name, dst / name)
        for png in src.glob("page-*.png"):
            shutil.copy2(png, dst / png.name)
        accepted += 1
    if not args.only:
        # Drop baselines for cases that were deleted.
        known = {c.id for c in load_cases(args.cases, None, True)}
        root = args.baselines / "cases"
        for obs in root.rglob("observed.json") if root.exists() else []:
            cid = obs.parent.relative_to(root).as_posix()
            if cid not in known:
                shutil.rmtree(obs.parent)
                print(f"removed stale baseline {cid}")
    if (args.out / "run.json").exists() and not args.only:
        # With --only, most baselines still come from the earlier run, so its run.json stays.
        shutil.copy2(args.out / "run.json", args.baselines / "run.json")
    if (args.out / "fingerprint.json").exists() and not args.only:
        shutil.copy2(args.out / "fingerprint.json", args.baselines / "fingerprint.json")
    if (args.out / "support-matrix.json").exists() and not args.only:
        # The accepted matrix doubles as the published support table (baselines/SUPPORT-MATRIX.md).
        shutil.copy2(args.out / "support-matrix.json", args.baselines / "support-matrix.json")
        shutil.copy2(args.out / "support-matrix.md", args.baselines / "SUPPORT-MATRIX.md")
    print(f"Accepted {accepted} case(s) into {args.baselines}")
    return 0


def cmd_list(args) -> int:
    def cell(t: str) -> str:
        return t.replace("|", "/").replace("<", "&lt;").replace(">", "&gt;")

    cases = load_cases(args.cases, args.only, args.with_limits)
    print("| Case | What it tests | Expectations | Notes |\n|---|---|---|---|")
    for c in cases:
        exp = ", ".join(f"{k}={v}" for k, v in c.expect.items()) or ""
        src = f"generator `{c.request['generator']}`" if c.request.get("generator") else ""
        ideas = ("Idea: " + fingerprint.idea_cell(c.ideas)) if c.ideas else ""
        kis = ("Known Issue: " + fingerprint.ki_cell(c.known_issues)) if c.known_issues else ""
        notes = " ".join(x for x in (c.notes, src, ideas, kis) if x)
        print(f"| `{c.id}` | {cell(c.title)} | {cell(exp)} | {cell(notes)} |")
    return 0


def cmd_parallel(args) -> int:
    """Render one trivial page many times at several concurrency levels (see topdfcanary/parallel.py)."""
    from topdfcanary import parallel
    from topdfcanary.org import OrgSession, describe_run
    session = OrgSession.from_env_or_cli(args.target_org)
    info = describe_run(session.run_info())
    levels = []
    for w in [int(x) for x in args.levels.split(",")]:
        lv = parallel.run_level(session, w, args.renders, args.idle if w > 1 else 0)
        bursts = f", {lv['burstsFailed']}/{lv['bursts']} bursts with a failure" if lv["bursts"] else ""
        print(f"{w:3d} at a time: {lv['failed']}/{lv['renders']} failed{bursts}, {lv['slow']} over "
              f"{parallel.SLOW_S}s, in {lv['wallS']}s {lv['errors'] or ''} {lv['engines']}", flush=True)
        levels.append(lv)
    parallel.write(levels, info, args.out)
    print(f"Wrote {args.out / 'parallel.md'}")
    runner = any(str(e).startswith("RUNNER") for lv in levels for e in lv["errors"])
    if runner:
        return 3
    if args.fail_on_error and any(lv["failed"] for lv in levels if lv["workers"] > 1):
        return 2
    return 0


def cmd_coverage(args) -> int:
    """Per-character font coverage (see topdfcanary/coverage.py): coverage/<engine>.json + docs/FONT-COVERAGE.md."""
    from topdfcanary import coverage
    if not args.report_only:
        from topdfcanary.org import OrgSession, describe_run
        session = OrgSession.from_env_or_cli(args.target_org)
        info = describe_run(session.run_info())
        blocks = [b.strip() for b in args.blocks.split(",")] if args.blocks else None
        families = [f.strip() for f in args.families.split(",")] if args.families else None
        result = coverage.run(session, blocks, families, args.workers, args.out / "coverage")
        if blocks or families:
            print(json.dumps(result, indent=1, ensure_ascii=False)[:20000])
            return 0
        path = coverage.save(result, info, REPO / "coverage")
        print(f"Wrote {path}")
    coverage.write_markdown(REPO / "coverage", REPO / "docs" / "FONT-COVERAGE.md")
    print(f"Wrote {REPO / 'docs' / 'FONT-COVERAGE.md'}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cases", type=Path, default=REPO / "cases")
    p.add_argument("--out", type=Path, default=REPO / "out")
    p.add_argument("--baselines", type=Path, default=REPO / "baselines")
    p.add_argument("--only", action="append",
                   help="case id or category prefix; repeat or comma-separate, e.g. --only fonts,images/formats")
    p.add_argument("--dpi", type=int, default=60, help="page image resolution (keep in sync with baselines)")
    p.add_argument("--with-limits", action="store_true",
                   help='include cases marked "limits": true (the size-limit ladder and other slow cases); run monthly or by hand')
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--target-org", help="sf CLI alias or username (default: CLI default org)")
    r.add_argument("--workers", type=int, default=3)
    sub.add_parser("analyze")
    sub.add_parser("html", help="rebuild out/report.html (side-by-side pages) from the last compare")
    sub.add_parser("list", help="print the cases as a markdown table")
    c = sub.add_parser("compare")
    c.add_argument("--fail-on", choices=["none", "change", "expectation", "any"], default="none")
    c.add_argument("--artifact-hint", default="")
    f = sub.add_parser("fingerprint", help="score fingerprint/future cases and estimate the Flying Saucer version")
    f.add_argument("--fail-on", choices=["none", "future", "change"], default="none",
                   help="exit 2 when a future or engine-change case starts passing (future) or any result changes (change)")
    m = sub.add_parser("matrix", help="score the HTML/XHTML support matrix (out/support-matrix.md)")
    m.add_argument("--fail-on", choices=["none", "change"], default="none",
                   help="exit 2 when a feature's status differs from baselines/support-matrix.json")
    acc = sub.add_parser("accept")
    acc.add_argument("--force", action="store_true", help="accept even cases that failed in the runner (network, auth)")
    a = sub.add_parser("apiversions", help="render the probe cases through each API-version shim (out/api-versions.md)")
    a.add_argument("--target-org", help="sf CLI alias or username (default: CLI default org)")
    a.add_argument("--workers", type=int, default=3)
    a.add_argument("--versions", help="comma-separated API versions (default: every shim deployed in the org)")
    a.add_argument("--fail-on", choices=["none", "variance", "new-api", "any"], default="none",
                   help="exit 2 when a shim's output differs from the main run, or the org has an API version with no shim")
    b = sub.add_parser("bench", help="render each case many times; raw timings go to a local folder (not the repo)")
    b.add_argument("--target-org", help="sf CLI alias or username (default: CLI default org)")
    b.add_argument("--samples", type=int, default=10, help="renders per case (default 10)")
    b.add_argument("--workers", type=int, default=1,
                   help="renders at a time (default 1: parallel renders compete and inflate the timings)")
    b.add_argument("--data", type=Path, default=perf.DEFAULT_DATA_DIR,
                   help=f"raw data folder (default {perf.DEFAULT_DATA_DIR}, or $TOPDFCANARY_PERF_DIR)")
    ps = sub.add_parser("perf-summary", help="summarise the raw timings into perf/SUMMARY.md (committed)")
    ps.add_argument("--data", type=Path, default=perf.DEFAULT_DATA_DIR)
    ps.add_argument("--fail-on-change", action="store_true", help="exit 2 when the summary flags a slowdown")
    cv = sub.add_parser("coverage", help="which characters of each Unicode block each font family draws")
    cv.add_argument("--target-org", help="sf CLI alias or username (default: CLI default org)")
    cv.add_argument("--workers", type=int, default=2)
    cv.add_argument("--blocks", help="only these blocks (comma-separated names); prints instead of saving")
    cv.add_argument("--families", help="only these CSS families (comma-separated); prints instead of saving")
    cv.add_argument("--report-only", action="store_true", help="rebuild docs/FONT-COVERAGE.md from coverage/*.json")
    pa = sub.add_parser("parallel", help="render one trivial page many times at once (out/parallel.md)")
    pa.add_argument("--target-org", help="sf CLI alias or username (default: CLI default org)")
    pa.add_argument("--levels", default="1,20",
                    help="renders at a time, comma-separated (default 1,20: one at a time is the control)")
    pa.add_argument("--renders", type=int, default=200, help="renders per level (default 200)")
    pa.add_argument("--idle", type=float, default=15,
                    help="above 1 at a time, send the renders in bursts that start together, with this many seconds "
                         "of quiet between bursts (default 15; 0 keeps every worker busy)")
    pa.add_argument("--fail-on-error", action="store_true", help="exit 2 when any parallel render failed")
    args = p.parse_args(argv)
    if args.only:
        args.only = [o.strip() for item in args.only for o in item.split(",") if o.strip()]
    return {"run": cmd_run, "analyze": cmd_analyze, "compare": cmd_compare, "accept": cmd_accept, "list": cmd_list, "html": cmd_html,
            "fingerprint": cmd_fingerprint, "matrix": cmd_matrix, "apiversions": cmd_apiversions,
            "bench": cmd_bench, "perf-summary": cmd_perf_summary, "parallel": cmd_parallel, "coverage": cmd_coverage}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
