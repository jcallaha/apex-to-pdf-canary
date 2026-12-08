"""Does Blob.toPdf() behave differently depending on the API version of the calling class?

Apex runs each class with the behaviour of the API version it was saved at, and Salesforce gates some
changes on that version. ToPdfCanaryApiNN classes (tools/add_api_shim.py) each call Blob.toPdf() from a
class saved at API NN.0. `topdfcanary.py apiversions` renders the probe cases through every shim the org
has and compares each with the main run (ToPdfCanaryService, at its own saved version), using the same
checks as `compare`. A shim at the service's own version is the control: any difference it shows is
run-to-run noise, not versioning.

It also flags an org that offers a newer API version than the newest shim (for example 69.0 after the
Spring '27 upgrade), so a shim can be added for it.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .org import describe_run

# Categories rendered at every API version: rendering, fonts, text and page layout. Left out: the support
# matrix (re-renders failing probes one by one), size limits, stress, and slow external images.
PROBE_PREFIXES = ("basics", "css", "fingerprint", "fonts", "i18n", "page", "quirks", "tables")

SHIM_RE = re.compile(r"^ToPdfCanaryApi(\d+)\.cls-meta\.xml$")
API_RE = re.compile(r"<apiVersion>([\d.]+)</apiVersion>")


def probe_cases(cases: list, explicit: bool) -> list:
    """The cases to render per version: all given ones when --only picked them, else the probe categories."""
    keep = [c for c in cases if not c.matrix and not c.request.get("async") and not c.limits]
    return keep if explicit else [c for c in keep if c.category in PROBE_PREFIXES]


def repo_shims(classes_dir: Path) -> list[str]:
    """API versions of the shim classes in the repository, e.g. ["64.0", ..., "68.0"], oldest first."""
    out = []
    for meta in classes_dir.glob("ToPdfCanaryApi*.cls-meta.xml"):
        if SHIM_RE.match(meta.name):
            m = API_RE.search(meta.read_text(encoding="utf-8"))
            if m:
                out.append(f"{float(m.group(1)):.1f}")
    return sorted(set(out), key=float)


def org_shims(info: dict) -> list[str]:
    """API versions of the shims deployed in the org, from the service's GET info reply."""
    return sorted({f"{float(v):.1f}" for v in (info.get("shims") or {}).values()}, key=float)


def new_api_version(org_max: str | None, shims: list[str]) -> str | None:
    """The org's newest API version when no shim covers it yet, else None."""
    if not org_max or not shims:
        return None
    return f"{float(org_max):.1f}" if float(org_max) > max(float(s) for s in shims) else None


def write_report(results: dict, run_info: dict, service_version: str | None, repo: list[str],
                 deployed: list[str], new_api: str | None, md: Path, out_json: Path) -> dict:
    """results: {version: [CaseDiff, ...]} (each compared with the main run). Returns the summary."""
    summary = {"run": run_info, "serviceApiVersion": service_version, "repoShims": repo,
               "deployedShims": deployed, "newApiVersion": new_api, "versions": {}}
    lines = ["# Blob.toPdf() by API version", ""]
    if run_info:
        lines.append(f"- **Org:** {describe_run(run_info)}")
    lines.append(f"- **Main run:** ToPdfCanaryService, saved at API {service_version or '?'}")
    lines.append(f"- **Shims compared:** {', '.join(results) or 'none'}")
    if new_api:
        lines.append(f"- **New API version available: {new_api}.** The newest shim is {max(repo + deployed, key=float)}. "
                     f"Add one with `python tools/add_api_shim.py {new_api}`, deploy it, and run `apiversions` again.")
    missing = [v for v in repo if v not in deployed]
    if missing:
        lines.append(f"- **Not deployed yet:** {', '.join(missing)} (in the repository, not in the org)")
    lines.append("")

    rows, detail = [], []
    for ver, diffs in results.items():
        changed = [d for d in diffs if d.status == "changed"]
        missing_out = [d for d in diffs if d.status in ("missing", "new")]
        byte_only = [d for d in diffs if d.byte_only]
        control = " (control)" if service_version and float(ver) == float(service_version) else ""
        summary["versions"][ver] = {
            "cases": len(diffs), "changed": [d.id for d in changed], "byteOnly": [d.id for d in byte_only],
            "incomplete": [d.id for d in missing_out], "control": bool(control)}
        rows.append(f"| {ver}{control} | {len(diffs)} | {len(changed)} | {len(byte_only)} | {len(missing_out)} |")
        if changed:
            detail += [f"## API {ver}{control}: differs from the main run", ""]
            for d in changed:
                detail.append(f"<details><summary><b>{d.id}</b>: {d.title}</summary>\n")
                detail += [f"- {x}" for x in d.details]
                if d.text_diff:
                    td = d.text_diff if len(d.text_diff) < 4000 else d.text_diff[:4000] + "\n... (truncated)\n"
                    detail += ["", "```diff", td.rstrip(), "```"]
                detail.append("\n</details>\n")
        if byte_only:
            detail += [f"### API {ver}: byte-only differences (informational)", ""]
            detail += [f"- **{d.id}**: {d.byte_only}" for d in byte_only] + [""]
    lines += ["| API version | Cases | Differ | Byte-only | No output |", "|---|---|---|---|---|"] + rows + [""]
    variance = [v for v, s in summary["versions"].items() if s["changed"] and not s["control"]]
    noisy = [v for v, s in summary["versions"].items() if s["changed"] and s["control"]]
    summary["variance"] = variance
    if not variance:
        lines.append("No visible difference between API versions" + (
            "." if not noisy else ", but the control shim differs too, so some cases are noisy from run to run.") )
    else:
        lines.append(f"**Blob.toPdf() output depends on the caller's API version:** {', '.join(variance)} differ from "
                     f"the main run." + (" The control differs too, so check for run-to-run noise." if noisy else ""))
    lines.append("")
    md.write_text("\n".join(lines + detail) + "\n", encoding="utf-8")
    out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary
