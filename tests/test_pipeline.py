"""End-to-end test of run -> compare -> accept against the mock org."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import mock_org  # noqa: E402
from topdfcanary.cases import load_cases  # noqa: E402

spec_path = ROOT / "scripts" / "topdfcanary.py"
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("topdfcanary_cli", spec_path)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


def test_all_cases_parse():
    cases = load_cases(ROOT / "cases")
    assert len(cases) >= 60
    ids = [c.id for c in cases]
    assert len(ids) == len(set(ids))
    for c in cases:
        assert c.title
        assert c.request.get("generator") or "html" in c.request


def run(tmp, *args):
    return cli.main(["--out", str(tmp / "out"), "--baselines", str(tmp / "base"), *args])


def test_pipeline_detects_change(org, tmp_path, monkeypatch):
    only = ["--only", "basics,fonts/default-font"]
    assert run(tmp_path, *only, "run") == 0
    # No baselines yet: everything is new, nothing fails.
    assert run(tmp_path, *only, "compare", "--fail-on", "change") == 0
    rep = json.loads((tmp_path / "out/report.json").read_text())
    assert rep["counts"]["changed"] == 0 and rep["counts"]["same"] == 0 and rep["counts"]["new"] > 10

    obs = json.loads((tmp_path / "out/cases/basics/empty-string/observed.json").read_text())
    assert obs["ok"] is False and "<id>" in obs["error"]
    obs = json.loads((tmp_path / "out/cases/basics/minimal/observed.json").read_text())
    assert obs["ok"] and obs["pageCount"] == 1 and obs["fonts"]
    assert (tmp_path / "out/cases/basics/minimal/page-001.png").exists()

    assert run(tmp_path, *only, "accept") == 0
    assert run(tmp_path, *only, "compare", "--fail-on", "change") == 0  # same output twice

    monkeypatch.setenv("MOCK_VARIANT", "1")  # simulate a new Salesforce release
    assert run(tmp_path, *only, "run") == 0
    assert run(tmp_path, *only, "compare", "--fail-on", "change") == 2
    rep = json.loads((tmp_path / "out/report.json").read_text())
    changed = {c["id"]: c for c in rep["cases"] if c["status"] == "changed"}
    assert "basics/minimal" in changed
    assert any("fonts" in d for d in changed["basics/minimal"]["details"])
    assert changed["basics/minimal"]["image_diffs"]
    assert Path(changed["basics/minimal"]["image_diffs"][0]["diffImage"]).exists()
    assert "Changed since baseline" in (tmp_path / "out/report.md").read_text()
    page = (tmp_path / "out/report.html").read_text()
    assert 'data-status="changed"' in page and "Differences (red)" in page
    assert (tmp_path / "out/report-files/baseline/basics/minimal/page-001.png").exists()
    assert "page-001-overlay.png" in page


def test_expectations(org, tmp_path):
    assert run(tmp_path, "--only", "basics/minimal", "run") == 0
    assert run(tmp_path, "--only", "basics/minimal", "compare", "--fail-on", "expectation") == 0


def test_limits_cases_are_monthly_and_async_renders(org, tmp_path):
    ids = {c.id for c in load_cases(ROOT / "cases")}
    assert not any(i.startswith("limits/") for i in ids), "the size ladder must not run every week"
    every = {c.id: c for c in load_cases(ROOT / "cases", include_limits=True)}
    assert "limits/input-16mb-async" in every and every["limits/input-16mb-async"].request["async"] is True
    assert run(tmp_path, "--only", "limits/pages-5000-async", "run") == 0
    res = json.loads((tmp_path / "out/cases/limits/pages-5000-async/result.json").read_text())
    assert res["ok"] and res["stats"]["async"] is True and res["stats"]["jobStatus"] == "Completed"
    assert any("/sobjects/ContentDocument/" in d for d in mock_org.DELETED), "async files are cleaned up"


def test_accept_refuses_runner_errors(tmp_path):
    case_dir = tmp_path / "out/cases/basics/minimal"
    case_dir.mkdir(parents=True)
    (case_dir / "observed.json").write_text('{"ok": false}')
    (case_dir / "result.json").write_text(json.dumps({"ok": False, "error": "runner: URLError: down"}))
    assert run(tmp_path, "--only", "basics/minimal", "accept") == 1
    assert not (tmp_path / "base/cases/basics/minimal").exists()
    assert run(tmp_path, "--only", "basics/minimal", "accept", "--force") == 0
    assert (tmp_path / "base/cases/basics/minimal/observed.json").exists()


def test_run_fails_when_the_runner_is_broken(monkeypatch, tmp_path):
    monkeypatch.setenv("SF_INSTANCE_URL", "http://127.0.0.1:9")  # nothing listens here
    monkeypatch.setenv("SF_ACCESS_TOKEN", "mock")
    from topdfcanary import org as org_mod
    monkeypatch.setattr(org_mod.OrgSession, "run_info", lambda self: {"apiVersion": "68.0"})
    monkeypatch.setattr(org_mod.OrgSession, "cleanup_temp_files", lambda self: 0)
    monkeypatch.setattr(org_mod.time, "sleep", lambda _: None)
    assert run(tmp_path, "--only", "basics/minimal", "run") == 3


def test_error_ids_are_masked_with_or_without_a_minus_sign():
    a = cli.normalize_error("System.VisualforceException: render failed (-1234567-89)")
    b = cli.normalize_error("System.VisualforceException: render failed (1234567-89)")
    assert a == b == "System.VisualforceException: render failed (<id>)"
    assert cli.normalize_error("Class.ToPdfCanaryService.render: line 12, column 3") == "Class.ToPdfCanaryService.render"
