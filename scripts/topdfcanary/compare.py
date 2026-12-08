"""Compare a run (out/cases) to committed baselines (baselines/cases) and write a report."""
from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageChops

from .org import describe_run

# A pixel counts as changed when any channel differs by more than this (0-255).
PIXEL_THRESHOLD = 24
# A page counts as changed when more than this fraction of its pixels changed.
PAGE_TOLERANCE = 0.0005


@dataclass
class CaseDiff:
    id: str
    status: str  # same | changed | new | missing
    title: str = ""
    details: list[str] = field(default_factory=list)
    text_diff: str = ""
    image_diffs: list[dict] = field(default_factory=list)
    expectation_failures: list[str] = field(default_factory=list)
    byte_only: str = ""  # set when only the canonical PDF hash moved (informational, status stays "same")


def _load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _json_changes(a, b, path="") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"`{path}{k}` added: `{json.dumps(b[k], ensure_ascii=False)[:200]}`")
            elif k not in b:
                out.append(f"`{path}{k}` removed (was `{json.dumps(a[k], ensure_ascii=False)[:200]}`)")
            else:
                out += _json_changes(a[k], b[k], f"{path}{k}.")
        return out
    if a != b:
        return [f"`{path.rstrip('.')}`: `{json.dumps(a, ensure_ascii=False)[:200]}` → `{json.dumps(b, ensure_ascii=False)[:200]}`"]
    return []


def compare_images(base: Path, cur: Path, diff_out: Path) -> dict:
    a = Image.open(base).convert("RGB")
    b = Image.open(cur).convert("RGB")
    if a.size != b.size:
        return {"page": base.name, "changed": True, "reason": f"size {a.size} → {b.size}", "ratio": 1.0}
    diff = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > PIXEL_THRESHOLD else 0)
    hist = diff.histogram()
    changed_px = hist[255]
    ratio = changed_px / (a.size[0] * a.size[1])
    result = {"page": base.name, "changed": ratio > PAGE_TOLERANCE, "ratio": round(ratio, 6)}
    if result["changed"]:
        # Side by side: baseline | current | changes in red over a faded current page.
        faded = Image.blend(b, Image.new("RGB", b.size, "white"), 0.7)
        red = Image.new("RGB", b.size, (230, 0, 0))
        overlay = Image.composite(red, faded, diff)
        sheet = Image.new("RGB", (a.size[0] * 3 + 20, a.size[1]), (128, 128, 128))
        sheet.paste(a, (0, 0)); sheet.paste(b, (a.size[0] + 10, 0)); sheet.paste(overlay, (a.size[0] * 2 + 20, 0))
        diff_out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(diff_out)
        overlay_out = diff_out.with_name(diff_out.stem + "-overlay.png")
        overlay.save(overlay_out)
        result["diffImage"] = str(diff_out)
        result["overlayImage"] = str(overlay_out)
    return result


def check_expectations(expect: dict, observed: dict, text: str) -> list[str]:
    fails = []
    if "ok" in expect and observed.get("ok") != expect["ok"]:
        fails.append(f"expected ok={expect['ok']}, got ok={observed.get('ok')} ({observed.get('error')})")
    if "pages" in expect and observed.get("pageCount") != expect["pages"]:
        fails.append(f"expected {expect['pages']} pages, got {observed.get('pageCount')}")
    if "min_pages" in expect and (observed.get("pageCount") or 0) < expect["min_pages"]:
        fails.append(f"expected at least {expect['min_pages']} pages, got {observed.get('pageCount')}")
    for s in expect.get("text_contains", []):
        if s not in text:
            fails.append(f"text does not contain {s!r}")
    for s in expect.get("text_not_contains", []):
        if s in text:
            fails.append(f"text unexpectedly contains {s!r}")
    for f in expect.get("fonts_include", []):
        if not any(f in x for x in observed.get("fonts", [])):
            fails.append(f"no embedded font matching {f!r}")
    return fails


def compare_case(case, base_dir: Path, cur_dir: Path, diff_dir: Path) -> CaseDiff:
    d = CaseDiff(id=case.id, status="same", title=case.title)
    cur_obs = _load_json(cur_dir / "observed.json")
    if cur_obs is None:
        d.status = "missing"
        d.details.append("No output for this case in the current run.")
        return d
    cur_text = (cur_dir / "text.txt").read_text(encoding="utf-8") if (cur_dir / "text.txt").exists() else ""
    d.expectation_failures = check_expectations(case.expect, cur_obs, cur_text)

    base_obs = _load_json(base_dir / "observed.json")
    if base_obs is None:
        d.status = "new"
        return d

    d.details += _json_changes(base_obs, cur_obs)

    base_text = (base_dir / "text.txt").read_text(encoding="utf-8") if (base_dir / "text.txt").exists() else ""
    if base_text != cur_text:
        d.text_diff = "".join(difflib.unified_diff(
            base_text.splitlines(keepends=True), cur_text.splitlines(keepends=True),
            "baseline/text.txt", "current/text.txt", n=1))
        d.details.append("Extracted text changed.")

    base_pages = sorted(p.name for p in base_dir.glob("page-*.png"))
    cur_pages = sorted(p.name for p in cur_dir.glob("page-*.png"))
    if base_pages != cur_pages:
        d.details.append(f"Rendered page images: {len(base_pages)} → {len(cur_pages)}")
    for name in sorted(set(base_pages) & set(cur_pages)):
        r = compare_images(base_dir / name, cur_dir / name, diff_dir / case.id / name)
        if r["changed"]:
            d.image_diffs.append(r)
    if d.image_diffs:
        d.details.append("Page images changed: " + ", ".join(
            f"{r['page']} ({r.get('reason') or format(r['ratio'], '.2%') + ' of pixels'})" for r in d.image_diffs))

    if d.details:
        d.status = "changed"
    else:
        d.byte_only = byte_only_change(_load_json(base_dir / "bytes.json"), _load_json(cur_dir / "bytes.json"))
    return d


def byte_only_change(base: dict | None, cur: dict | None) -> str:
    """Describe a canonical-hash change, or return "" (also when either side has no hash yet)."""
    if not base or not cur or not base.get("canonicalSha256") or not cur.get("canonicalSha256"):
        return ""
    if base["canonicalSha256"] == cur["canonicalSha256"]:
        return ""
    return (f"PDF bytes changed with no visible change: canonical SHA-256 {base['canonicalSha256'][:12]} → "
            f"{cur['canonicalSha256'][:12]}, size {base.get('bytes', '?')} → {cur.get('bytes', '?')} bytes")


def write_report(diffs: list[CaseDiff], run_info: dict, base_run: dict | None, report_md: Path, report_json: Path,
                 artifact_hint: str = "", new_api: str | None = None) -> None:
    counts = {s: sum(1 for d in diffs if d.status == s) for s in ("changed", "new", "missing", "same")}
    byte_only = [d for d in diffs if d.byte_only]
    counts["byteOnly"] = len(byte_only)
    exp_fail = [d for d in diffs if d.expectation_failures]
    lines = ["# Blob.toPdf() stress test report", ""]
    lines.append(f"- **Current run:** {describe_run(run_info)}")
    if base_run:
        lines.append(f"- **Baselines from:** {describe_run(base_run)}, captured {base_run.get('capturedAt', '?')}")
        if run_info.get("releaseNumber") and base_run.get("releaseNumber") \
                and run_info["releaseNumber"] != base_run["releaseNumber"]:
            lines.append(f"- **Salesforce patch changed:** {base_run.get('patch')} ({base_run['releaseNumber']}) "
                         f"→ {run_info.get('patch')} ({run_info['releaseNumber']})")
        tools, base_tools = run_info.get("tools") or {}, base_run.get("tools") or {}
        moved = [f"{k} {base_tools.get(k)} → {tools.get(k)}" for k in sorted(set(tools) | set(base_tools))
                 if base_tools and tools and base_tools.get(k) != tools.get(k)]
        if moved:
            lines.append(f"- **Warning: analysis tools changed** ({', '.join(moved)}). Differences below may come from "
                         "these tools rather than from Salesforce; re-accept baselines with the new tools if so.")
    else:
        lines.append("- **Baselines:** none yet. Run the workflow with *accept baselines* to record them.")
    lines.append(f"- **Cases:** {len(diffs)} total, {counts['changed']} changed, {counts['new']} new, "
                 f"{counts['missing']} missing, {counts['same']} unchanged")
    lines.append(f"- **Expectation failures:** {len(exp_fail)}")
    if new_api:
        lines.append(f"- **New API version available: {new_api}.** No ToPdfCanaryApi shim covers it yet: run "
                     f"`python tools/add_api_shim.py {new_api}`, deploy, and run `apiversions` to see whether "
                     f"Blob.toPdf() behaves differently when called from a class saved at {new_api}.")
    if byte_only:
        lines.append(f"- **Byte-only changes:** {len(byte_only)} (informational: same pages, text and images)")
    if artifact_hint:
        lines.append(f"- {artifact_hint}")
    lines.append("")

    if exp_fail:
        lines += ["## Expectation failures", "", "Cases whose documented behaviour (the `expect` block) did not hold.", ""]
        for d in exp_fail:
            lines.append(f"- **{d.id}**: " + "; ".join(d.expectation_failures))
        lines.append("")

    changed = [d for d in diffs if d.status == "changed"]
    if changed:
        lines += ["## Changed since baseline", ""]
        for d in changed:
            lines.append(f"<details><summary><b>{d.id}</b>: {d.title}</summary>\n")
            for det in d.details:
                lines.append(f"- {det}")
            if d.text_diff:
                td = d.text_diff if len(d.text_diff) < 6000 else d.text_diff[:6000] + "\n... (truncated)\n"
                lines += ["", "```diff", td.rstrip(), "```"]
            lines.append("\n</details>\n")

    if byte_only:
        lines += ["## Byte-only changes (informational)", "",
                  "The PDF's bytes changed (after blanking dates, the document ID, object order and font subset tags), "
                  "but its structure, text and page images did not: for example new compression or a new PDF library "
                  "build. This does not fail the run.", ""]
        lines += [f"- **{d.id}**: {d.byte_only}" for d in byte_only] + [""]

    for status, heading in (("new", "New cases (no baseline yet)"), ("missing", "Missing output")):
        group = [d for d in diffs if d.status == status]
        if group:
            lines += [f"## {heading}", ""] + [f"- **{d.id}**: {d.title}" for d in group] + [""]

    report_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    report_json.write_text(json.dumps({
        "run": run_info, "baselineRun": base_run, "counts": counts,
        "expectationFailures": len(exp_fail), "newApiVersion": new_api,
        "cases": [d.__dict__ for d in diffs],
    }, indent=2, ensure_ascii=False), encoding="utf-8")
