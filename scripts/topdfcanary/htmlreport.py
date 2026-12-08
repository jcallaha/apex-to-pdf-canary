"""Write out/report.html: every case's current pages next to its baseline, differences highlighted.

The page is a single HTML file with relative links, so it works when opened from the out/ folder
or from the downloaded to-pdf-canary-output artifact. Baseline page images are copied into
out/report-files/ so the artifact does not depend on the repository checkout.

It reads what the other commands wrote: out/report.json (compare) and, if present,
out/fingerprint.json (fingerprint) and out/support-matrix.json (matrix). Run `topdfcanary.py html` after both, or let them call it.
"""
from __future__ import annotations

import html
import json
import os
import shutil
from pathlib import Path

from .matrix import html_section as matrix_section
from .org import describe_run

STATUS_ORDER = {"changed": 0, "missing": 1, "new": 2, "same": 3}
STATUS_LABEL = {"changed": "Changed", "missing": "Missing", "new": "New", "same": "Unchanged"}

CSS = """
:root { --bg:#f6f7f9; --card:#fff; --ink:#1d2330; --muted:#667085; --line:#e3e6ea;
  --changed:#c2410c; --new:#1d4ed8; --missing:#7c3aed; --same:#15803d; --fail:#b91c1c; }
* { box-sizing: border-box; }
body { margin:0; font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); }
header { position:sticky; top:0; z-index:5; background:#fff; border-bottom:1px solid var(--line); padding:12px 24px; }
h1 { font-size:18px; margin:0 0 4px; }
.meta { color:var(--muted); font-size:13px; }
.bar { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-top:10px; }
.bar label { display:inline-flex; align-items:center; gap:4px; padding:3px 10px; border:1px solid var(--line); border-radius:999px; cursor:pointer; user-select:none; }
.bar input[type=search], .bar select { padding:5px 8px; border:1px solid var(--line); border-radius:6px; font:inherit; }
main { padding:16px 24px 64px; max-width:1500px; margin:0 auto; }
.summary { display:flex; flex-wrap:wrap; gap:12px; margin-bottom:16px; }
.tile { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:10px 16px; min-width:120px; }
.tile b { display:block; font-size:22px; }
.case { background:var(--card); border:1px solid var(--line); border-left:5px solid var(--line); border-radius:8px; margin:0 0 12px; }
.case.changed { border-left-color:var(--changed); } .case.new { border-left-color:var(--new); }
.case.missing { border-left-color:var(--missing); } .case.same { border-left-color:var(--same); }
.case > summary { list-style:none; cursor:pointer; padding:10px 14px; display:flex; gap:10px; align-items:baseline; flex-wrap:wrap; }
.case > summary::-webkit-details-marker { display:none; }
.case > summary code { font-size:13px; }
.badge { font-size:11px; font-weight:600; text-transform:uppercase; letter-spacing:.03em; padding:2px 8px; border-radius:999px; color:#fff; }
.badge.changed { background:var(--changed); } .badge.new { background:var(--new); } .badge.missing { background:var(--missing); }
.badge.same { background:var(--same); } .badge.fail { background:var(--fail); } .badge.err { background:#475467; }
.badge.bytes { background:#a16207; } .badge.fp { background:#0f766e; } .badge.fp.fail { background:#9a3412; } .badge.fp.inconclusive { background:#667085; }
.body { padding:0 14px 14px; }
.notes { color:var(--muted); margin:0 0 8px; }
ul.details { margin:6px 0 10px; padding-left:20px; }
.err { color:var(--fail); font-family:ui-monospace,monospace; font-size:12px; white-space:pre-wrap; }
.pages { display:flex; flex-direction:column; gap:14px; }
.page { border-top:1px solid var(--line); padding-top:10px; }
.page h4 { margin:0 0 6px; font-size:13px; display:flex; gap:10px; align-items:center; }
.cols { max-width:var(--cols-w, 1100px); display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:10px; }
.cols.two { grid-template-columns:repeat(2, minmax(0,1fr)); max-width:calc(var(--cols-w, 1100px) * 2 / 3); }
figure { margin:0; } figcaption { font-size:12px; color:var(--muted); margin-bottom:3px; }
figure img { width:100%; border:1px solid var(--line); background:#fff; display:block; }
.empty { border:1px dashed var(--line); color:var(--muted); padding:30px 10px; text-align:center; font-size:12px; }
button.blink { font:inherit; font-size:12px; padding:2px 8px; border:1px solid var(--line); border-radius:6px; background:#fff; cursor:pointer; }
pre.diff { background:#0f172a; color:#e2e8f0; padding:10px; border-radius:6px; overflow:auto; font-size:12px; max-height:360px; }
pre.diff .a { color:#86efac; } pre.diff .d { color:#fca5a5; } pre.diff .h { color:#93c5fd; }
table.fp { border-collapse:collapse; width:100%; background:#fff; font-size:13px; }
table.fp td, table.fp th { border:1px solid var(--line); padding:4px 8px; text-align:left; vertical-align:top; }
a { color:#1d4ed8; }
.hidden { display:none !important; }
"""

JS = """
const q = s => document.querySelectorAll(s);
function applyFilters() {
  const on = new Set([...q('.bar input[data-status]')].filter(i => i.checked).map(i => i.dataset.status));
  const cat = document.getElementById('cat').value;
  const text = document.getElementById('find').value.toLowerCase();
  const onlyFail = document.getElementById('onlyfail').checked;
  let shown = 0;
  q('.case[data-status]').forEach(c => {
    const ok = on.has(c.dataset.status) && (!cat || c.dataset.cat === cat)
      && (!text || c.dataset.search.includes(text)) && (!onlyFail || c.dataset.fail === '1');
    c.classList.toggle('hidden', !ok); if (ok) shown++;
  });
  document.getElementById('shown').textContent = shown;
}
q('.bar input, #cat').forEach(el => el.addEventListener('input', applyFilters));
document.getElementById('expand').addEventListener('click', () => q('.case:not(.hidden)').forEach(c => c.open = true));
document.getElementById('collapse').addEventListener('click', () => q('.case').forEach(c => c.open = false));
// Blink: swap the current image with the baseline in place, so small shifts are easy to see.
q('button.blink').forEach(b => b.addEventListener('click', () => {
  const img = b.closest('.page').querySelector('img[data-alt]');
  if (!img) return;
  if (b._t) { clearInterval(b._t); b._t = null; img.src = img.dataset.cur; b.textContent = 'Blink'; return; }
  img.dataset.cur = img.src; let flip = false;
  b._t = setInterval(() => { flip = !flip; img.src = flip ? img.dataset.alt : img.dataset.cur; }, 600);
  b.textContent = 'Stop';
}));
document.getElementById('size').addEventListener('input', e => document.body.style.setProperty('--cols-w', e.target.value));
applyFilters();
"""


def _e(x) -> str:
    return html.escape("" if x is None else str(x))


def _rel(path: Path, start: Path) -> str:
    return Path(os.path.relpath(path, start)).as_posix()


def _diff_html(text: str) -> str:
    out = []
    for line in text.splitlines():
        cls = "a" if line.startswith("+") and not line.startswith("+++") else \
              "d" if line.startswith("-") and not line.startswith("---") else \
              "h" if line.startswith("@@") else ""
        out.append(f'<span class="{cls}">{_e(line)}</span>' if cls else _e(line))
    return "\n".join(out)


def _img(src: str | None, caption: str, alt_src: str | None = None) -> str:
    if not src:
        return f'<figure><figcaption>{_e(caption)}</figcaption><div class="empty">none</div></figure>'
    alt = f' data-alt="{_e(alt_src)}"' if alt_src else ""
    return (f'<figure><figcaption>{_e(caption)}</figcaption>'
            f'<a href="{_e(src)}" target="_blank"><img loading="lazy" src="{_e(src)}"{alt} alt="{_e(caption)}"></a></figure>')


def api_versions_section(out: Path, new_api: str | None) -> str:
    """A box for out/api-versions.json (topdfcanary.py apiversions) and a new-API-version alert."""
    data = None
    if (out / "api-versions.json").exists():
        data = json.loads((out / "api-versions.json").read_text(encoding="utf-8"))
        new_api = new_api or data.get("newApiVersion")
    alert = (f'<p><b>New API version available: {_e(new_api)}.</b> Add a shim with '
             f'<code>python tools/add_api_shim.py {_e(new_api)}</code>, deploy it, and run <code>apiversions</code>.</p>'
             if new_api else "")
    if not data:
        return f'<details class="case fpbox" open><summary><b>API versions</b></summary><div class="body">{alert}</div></details>' if alert else ""
    rows = "".join(
        f'<tr><td>{_e(v)}{" (control)" if s.get("control") else ""}</td><td>{s["cases"]}</td>'
        f'<td>{len(s["changed"])}</td><td>{len(s["byteOnly"])}</td><td>{_e(", ".join(s["changed"][:12]))}</td></tr>'
        for v, s in data.get("versions", {}).items())
    verdict = (f'Output differs at API {", ".join(data["variance"])}' if data.get("variance")
               else "No visible difference between API versions")
    return (f'<details class="case fpbox" open><summary><b>Blob.toPdf() by API version</b> <span>{_e(verdict)} '
            f'(main run at API {_e(data.get("serviceApiVersion"))})</span></summary><div class="body">{alert}'
            f'<table class="fp"><tr><th>API</th><th>Cases</th><th>Differ</th><th>Byte-only</th><th>Which</th></tr>'
            f'{rows}</table><p>Details: <code>api-versions.md</code>.</p></div></details>')


def write_html(out: Path, baselines: Path, cases: list, max_pages: int = 50) -> Path:
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    fp = None
    if (out / "fingerprint.json").exists():
        fp = json.loads((out / "fingerprint.json").read_text(encoding="utf-8"))
    fp_by_case = {c["case"]: c for c in (fp or {}).get("cases", [])}
    case_meta = {c.id: c for c in cases}
    files = out / "report-files"
    shutil.rmtree(files, ignore_errors=True)

    run, base_run, counts = report.get("run") or {}, report.get("baselineRun"), report.get("counts", {})
    diffs = sorted(report["cases"], key=lambda d: (STATUS_ORDER.get(d["status"], 9), not d["expectation_failures"], d["id"]))
    categories = sorted({d["id"].split("/")[0] for d in diffs})

    parts = []
    for d in diffs:
        cid, status = d["id"], d["status"]
        c = case_meta.get(cid)
        cur_dir = out / "cases" / cid
        base_dir = baselines / "cases" / cid
        observed = {}
        if (cur_dir / "observed.json").exists():
            observed = json.loads((cur_dir / "observed.json").read_text(encoding="utf-8"))
        fpc = fp_by_case.get(cid)

        badges = [f'<span class="badge {status}">{STATUS_LABEL.get(status, status)}</span>']
        if d["expectation_failures"]:
            badges.append('<span class="badge fail">Expectation failed</span>')
        if d.get("byte_only"):
            badges.append(f'<span class="badge bytes" title="{_e(d["byte_only"])}">Byte-only change</span>')
        if observed and not observed.get("ok"):
            badges.append('<span class="badge err">Render error</span>')
        if fpc:
            badges.append(f'<span class="badge fp {_e(fpc["result"])}">{_e(fpc["id"])}: {_e(fpc["result"])}</span>')

        body = []
        if c and c.notes:
            body.append(f'<p class="notes">{_e(c.notes)}</p>')
        facts = []
        if observed.get("ok"):
            facts.append(_e(f'{observed.get("pageCount")} page(s)'))
            if observed.get("fonts"):
                facts.append(_e("fonts: " + ", ".join(observed["fonts"])))
            pdf = cur_dir / "output.pdf"
            if pdf.exists():
                facts.append(f'<a href="{_e(_rel(pdf, out))}" target="_blank">open current PDF</a>')
        if facts:
            body.append(f'<p class="meta">{" · ".join(facts)}</p>')
        if observed and not observed.get("ok"):
            body.append(f'<p class="err">{_e(observed.get("error"))}</p>')
        if d["expectation_failures"]:
            body.append('<ul class="details">' + "".join(f'<li class="err">{_e(x)}</li>' for x in d["expectation_failures"]) + "</ul>")
        if d["details"]:
            # details are markdown-ish with `code`; show them as plain text.
            body.append('<ul class="details">' + "".join(f"<li>{_e(x.replace('`', ''))}</li>" for x in d["details"]) + "</ul>")
        if fpc and fpc.get("details"):
            body.append(f'<p class="meta">Fingerprint evidence: {_e("; ".join(fpc["details"]))}</p>')
        if d.get("text_diff"):
            body.append(f'<details><summary>Text diff</summary><pre class="diff">{_diff_html(d["text_diff"])}</pre></details>')

        cur_pages = sorted(p.name for p in cur_dir.glob("page-*.png")) if cur_dir.exists() else []
        base_pages = sorted(p.name for p in base_dir.glob("page-*.png")) if base_dir.exists() else []
        changed = {r["page"]: r for r in d.get("image_diffs", [])}
        names = sorted(set(cur_pages) | set(base_pages))[:max_pages]
        page_html = []
        for name in names:
            cur_src = _rel(cur_dir / name, out) if name in cur_pages else None
            base_src = None
            if name in base_pages:
                dst = files / "baseline" / cid / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(base_dir / name, dst)
                base_src = _rel(dst, out)
            r = changed.get(name)
            head = f"Page {int(name[5:8])}"
            if r:
                head += f' <span class="badge changed">{_e(r.get("reason") or format(r["ratio"], ".2%") + " of pixels")}</span>'
            blink = '<button class="blink" type="button">Blink</button>' if (cur_src and base_src) else ""
            if base_src or status != "new":
                overlay = r.get("overlayImage") if r else None
                overlay_src = _rel(Path(overlay), out) if overlay and Path(overlay).exists() else None
                cols = [_img(base_src, "Baseline"), _img(cur_src, "Current", base_src)]
                if overlay_src:
                    cols.append(_img(overlay_src, "Differences (red)"))
                klass = "cols" if overlay_src else "cols two"
            else:
                cols, klass = [_img(cur_src, "Current (no baseline yet)")], "cols"
            page_html.append(f'<div class="page"><h4>{head} {blink}</h4><div class="{klass}">{"".join(cols)}</div></div>')
        if page_html:
            body.append('<div class="pages">' + "".join(page_html) + "</div>")
        if len(set(cur_pages) | set(base_pages)) > max_pages:
            body.append(f'<p class="meta">Showing the first {max_pages} pages.</p>')

        title = c.title if c else d.get("title", "")
        search = f"{cid} {title} {c.notes if c else ''}".lower()
        is_open = " open" if status in ("changed", "missing") or d["expectation_failures"] else ""
        parts.append(
            f'<details class="case {status}" data-status="{status}" data-cat="{_e(cid.split("/")[0])}" '
            f'data-fail="{1 if d["expectation_failures"] else 0}" data-search="{_e(search)}"{is_open}>'
            f'<summary><code>{_e(cid)}</code> <span>{_e(title)}</span> {"".join(badges)}</summary>'
            f'<div class="body">{"".join(body)}</div></details>')

    exp_fail = report.get("expectationFailures", 0)
    cur = f'{describe_run(run)}, run {run.get("capturedAt", "?")}'
    base = (f'{describe_run(base_run)}, captured {base_run.get("capturedAt", "?")}'
            if base_run else "none yet: every case shows as New")
    tiles = "".join(f'<div class="tile"><b>{v}</b>{label}</div>' for v, label in (
        (counts.get("changed", 0), "changed"), (counts.get("new", 0), "new"), (counts.get("missing", 0), "missing"),
        (counts.get("same", 0), "unchanged"), (exp_fail, "expectation failures"))
        + (((counts["byteOnly"], "byte-only changes (informational)"),) if counts.get("byteOnly") else ()))

    fp_html = ""
    if fp:
        est = fp.get("estimate", {})
        rows = "".join(
            f'<tr><td>{_e(s["id"])}</td><td>{_e(s.get("kind"))}</td><td>{_e(s.get("since"))} ({_e(s.get("date"))})</td>'
            f'<td><span class="badge fp {_e(s["result"])}">{_e(s["result"])}</span></td><td>{_e(s.get("guess"))}</td>'
            f'<td><a href="#" data-find="{_e(s["case"])}" onclick="document.getElementById(\'find\').value=this.dataset.find;applyFilters();return false">{_e(s.get("title"))}</a></td></tr>'
            for s in fp.get("cases", []))
        extra = ""
        if fp.get("futurePassing"):
            extra += f'<p><b>Future cases now passing:</b> {_e(", ".join(fp["futurePassing"]))}</p>'
        if fp.get("changes"):
            extra += "<p><b>Changed since baseline:</b> " + _e(", ".join(f'{x["id"]} {x["from"]}→{x["to"]}' for x in fp["changes"])) + "</p>"
        fp_html = (f'<details class="case fpbox" open><summary><b>Flying Saucer fingerprint</b> <span>{_e(est.get("summary"))}</span></summary>'
                   f'<div class="body">{extra}<table class="fp"><tr><th>ID</th><th>Kind</th><th>Since</th><th>Result</th>'
                   f'<th>Guess</th><th>Case</th></tr>{rows}</table></div></details>')

    api_html = api_versions_section(out, report.get("newApiVersion"))

    status_boxes = "".join(
        f'<label><input type="checkbox" data-status="{s}" checked> {STATUS_LABEL[s]} ({counts.get(s, 0)})</label>'
        for s in ("changed", "missing", "new", "same"))
    cat_opts = '<option value="">All categories</option>' + "".join(f'<option>{_e(x)}</option>' for x in categories)

    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blob.toPdf() results: {_e(run.get("release", ""))}</title><style>{CSS}</style></head>
<body>
<header>
  <h1>Blob.toPdf() stress test results</h1>
  <div class="meta">Current: {_e(cur)} · Baselines: {_e(base)}</div>
  <div class="bar">{status_boxes}
    <label><input type="checkbox" id="onlyfail"> Only expectation failures</label>
    <select id="cat">{cat_opts}</select>
    <input type="search" id="find" placeholder="Search cases">
    <select id="size"><option value="700px">Small pages</option><option value="1100px" selected>Medium pages</option><option value="100%">Large pages</option></select>
    <button class="blink" id="expand" type="button">Expand all</button>
    <button class="blink" id="collapse" type="button">Collapse all</button>
    <span class="meta"><span id="shown"></span> shown</span>
  </div>
</header>
<main>
  <div class="summary">{tiles}</div>
  {api_html}
  {fp_html}
  {matrix_section(out)}
  {"".join(parts)}
</main>
<script>{JS}</script>
</body></html>
"""
    path = out / "report.html"
    path.write_text(doc, encoding="utf-8")
    return path
