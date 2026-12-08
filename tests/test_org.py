import base64
import hashlib
import io
import json
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from topdfcanary import org  # noqa: E402


def test_file_tokens_become_shepherd_urls(monkeypatch):
    s = org.OrgSession("https://example.my.salesforce.com", "token")
    calls = []

    def fake_id(name):
        calls.append(name)
        return "068000000000001AAA"
    monkeypatch.setattr(s, "file_version_id", fake_id)
    html = "src: url('{{FILE:Vera.ttf}}?font.ttf'); x: url('{{ORG_URL}}{{FILE:Vera.ttf}}')"
    assert s.resolve_files(html) == ("src: url('/sfc/servlet.shepherd/version/download/068000000000001AAA?font.ttf'); "
                                     "x: url('{{ORG_URL}}/sfc/servlet.shepherd/version/download/068000000000001AAA')")
    assert calls == ["Vera.ttf", "Vera.ttf"]
    assert s.resolve_files("<p>no tokens</p>") == "<p>no tokens</p>"
    assert (org.FILES_DIR / "Vera.ttf").exists()


def test_describe_run_prefers_patch():
    assert org.describe_run({"release": "Winter '27", "patch": "Winter '27 Patch 14.2", "releaseNumber": "264.14.2",
                             "apiVersion": "68.0", "instance": "USA1044"}) == \
        "Winter '27 Patch 14.2 / 264.14.2 (API 68.0, instance USA1044)"
    assert org.describe_run({"release": "Winter '27", "apiVersion": "68.0"}) == "Winter '27 (API 68.0, instance ?)"


def test_txfile_token_sends_file_bytes(monkeypatch):
    s = org.OrgSession("https://example.my.salesforce.com", "token")
    sent = {}

    def fake_request(method, path, body=None, **kw):
        sent["body"] = body
        return 200, {"Content-Type": "application/pdf", "X-ToPdfCanary-Meta": "{}"}, b"%PDF"
    monkeypatch.setattr(s, "_request", fake_request)
    monkeypatch.setattr(s, "file_version_id", lambda name: "068000000000002AAA")
    s.render({"html": "<img src='{{TXFILE:pw-red.png}}'/><img src='{{FILE:pw-blue.png}}'/>"})
    body = json.loads(sent["body"])
    assert "{{TXFILE:pw-red.png}}" in body["html"] and "068000000000002AAA" in body["html"]
    assert base64.b64decode(body["txFiles"]["pw-red.png"]) == org.asset_path("pw-red.png").read_bytes()
    assert org.asset_path("pw-blue.png").exists() and org.asset_path("Vera.ttf").exists()


def test_file_is_reuploaded_when_the_local_copy_changes(monkeypatch):
    s = org.OrgSession("https://example.my.salesforce.com", "token")
    s._api_version = "68.0"
    local_md5 = hashlib.md5(org.asset_path("Vera.ttf").read_bytes()).hexdigest()
    posts = []
    monkeypatch.setattr(s, "_request", lambda m, p, b=None, **kw: (posts.append(p), (201, {}, b'{"id": "068NEW"}'))[1])

    monkeypatch.setattr(s, "get_json", lambda p: {"records": [{"Id": "068OLD", "Checksum": local_md5}]})
    assert s.file_version_id("Vera.ttf") == "068OLD" and not posts

    s._files.clear()
    monkeypatch.setattr(s, "get_json", lambda p: {"records": [{"Id": "068OLD", "Checksum": "stale"}]})
    assert s.file_version_id("Vera.ttf") == "068NEW" and posts


def test_transient_failures_are_retried(monkeypatch):
    s = org.OrgSession("https://example.my.salesforce.com", "token")
    monkeypatch.setattr(org.time, "sleep", lambda _: None)
    calls = []

    class Resp:
        status = 200
        headers = {}
        def read(self): return b"ok"
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def flaky(req, timeout):
        calls.append(req)
        if len(calls) == 1:
            raise urllib.error.URLError("connection reset")
        if len(calls) == 2:
            raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, io.BytesIO(b""))  # fp=None breaks read() on 3.10
        return Resp()
    monkeypatch.setattr(org.urllib.request, "urlopen", flaky)
    assert s._request("GET", "/x")[2] == b"ok" and len(calls) == 3

    calls.clear()
    monkeypatch.setattr(org.urllib.request, "urlopen", lambda req, timeout: (calls.append(1), (_ for _ in ()).throw(
        urllib.error.URLError("down")))[1])
    try:
        s._request("POST", "/render", b"{}", retries=0)
    except urllib.error.URLError:
        pass
    assert len(calls) == 1, "async renders are not retried"


def test_org_urls_are_scrubbed():
    from topdfcanary import analyze
    assert analyze.scrub_org_urls("see https://acme-dev-ed.develop.my.salesforce.com/resource/X and "
                                  "https://acme--c.vf.force.com/a https://www.salesforce.com") == \
        "see {{ORG_URL}}/resource/X and {{ORG_URL}}/a https://www.salesforce.com"
    assert analyze.scrub_org_urls(None) is None


def test_cleanup_deletes_only_temporary_files(monkeypatch):
    s = org.OrgSession("https://example.my.salesforce.com", "token")
    s._api_version = "68.0"
    queries, deleted = [], []
    monkeypatch.setattr(s, "get_json", lambda p: (queries.append(p), {"records": [{"ContentDocumentId": "069A"}]})[1])
    monkeypatch.setattr(s, "_request", lambda m, p, b=None, **kw: (deleted.append(p), (204, {}, b""))[1])
    assert s.cleanup_temp_files() == 1
    import urllib.parse
    q = urllib.parse.unquote(queries[0])
    assert "'topdfcanary-tmp-%'" in q and "topdfcanary-file-" not in q and "CreatedDate <" in q
    assert deleted == ["/services/data/v68.0/sobjects/ContentDocument/069A"]


def test_redacted_token_is_detected():
    from topdfcanary.org import looks_like_token, token_from_json
    good = "00D" + "A" * 12 + "!" + "x" * 40
    assert looks_like_token(good)
    for bad in ("", "*" * 60, "00D" + "A" * 12 + "!REDACTED", "[REDACTED]"):
        assert not looks_like_token(bad)
    assert token_from_json({"accessToken": good}) == good
    assert token_from_json(good) == good
    assert token_from_json(None) == ""
