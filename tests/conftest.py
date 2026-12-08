"""Shared fixtures: `org` starts the mock org (tests/mock_org.py) and points the runner at it."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mock_org  # noqa: E402


@pytest.fixture()
def org(monkeypatch):
    srv = mock_org.start()
    monkeypatch.setenv("SF_INSTANCE_URL", f"http://127.0.0.1:{srv.server_address[1]}")
    monkeypatch.setenv("SF_ACCESS_TOKEN", "mock")
    monkeypatch.delenv("MOCK_VARIANT", raising=False)
    yield
    srv.shutdown()
