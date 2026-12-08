"""API-version shims: the variance run against the mock org, and new-version detection."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))

from topdfcanary import apiversions  # noqa: E402
from test_pipeline import run  # noqa: E402


def test_new_api_version():
    assert apiversions.new_api_version("69.0", ["64.0", "68.0"]) == "69.0"
    assert apiversions.new_api_version("68.0", ["64.0", "68.0"]) is None
    assert apiversions.new_api_version("68.0", []) is None
    assert apiversions.new_api_version(None, ["68.0"]) is None


def test_repo_has_shims_through_68():
    shims = apiversions.repo_shims(ROOT / "force-app/main/default/classes")
    assert {"64.0", "65.0", "66.0", "67.0", "68.0"} <= set(shims)


def test_add_api_shim(tmp_path):
    import add_api_shim
    cls = add_api_shim.add_shim("69", tmp_path)
    assert cls.name == "ToPdfCanaryApi69.cls"
    assert "implements ToPdfCanaryService.Renderer" in cls.read_text()
    assert apiversions.repo_shims(tmp_path) == ["69.0"]


def test_variance_run(org, tmp_path, monkeypatch):
    only = ["--only", "basics/minimal,fonts/default-font"]
    assert run(tmp_path, *only, "run") == 0
    assert run(tmp_path, *only, "apiversions", "--fail-on", "variance") == 2
    summary = json.loads((tmp_path / "out/api-versions.json").read_text())
    assert summary["serviceApiVersion"] == "66.0"
    assert summary["versions"]["66.0"]["control"] and not summary["versions"]["66.0"]["changed"]
    assert "basics/minimal" in summary["versions"]["64.0"]["changed"]
    assert summary["variance"] == ["64.0"]
    assert (tmp_path / "out/api-versions/64.0/cases/basics/minimal/output.pdf").exists()
    md = (tmp_path / "out/api-versions.md").read_text()
    assert "depends on the caller's API version" in md and "(control)" in md

    # The repository's newest shim (68.0) covers the org; a 69.0 org is flagged in both reports.
    assert run(tmp_path, *only, "apiversions", "--versions", "66.0", "--fail-on", "new-api") == 0
    monkeypatch.setenv("MOCK_MAX_API", "69.0")
    (tmp_path / "out/run.json").unlink()
    assert run(tmp_path, *only, "apiversions", "--versions", "66.0", "--fail-on", "new-api") == 2
    assert json.loads((tmp_path / "out/api-versions.json").read_text())["newApiVersion"] == "69.0"
    assert run(tmp_path, *only, "run") == 0
    assert run(tmp_path, *only, "compare") == 0
    assert "New API version available: 69.0" in (tmp_path / "out/report.md").read_text()
    assert "add_api_shim.py 69.0" in (tmp_path / "out/report.html").read_text()
