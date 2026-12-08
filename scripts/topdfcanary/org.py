"""Talk to the org: get a session from the sf CLI and call the ToPdfCanaryService REST endpoint."""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Public release names by REST API version. Guess for versions past what was published
# when this was written; the report also shows the raw API version, which is authoritative.
RELEASES = {
    60: "Spring '24", 61: "Summer '24", 62: "Winter '25", 63: "Spring '25", 64: "Summer '25",
    65: "Winter '26", 66: "Spring '26", 67: "Summer '26", 68: "Winter '27", 69: "Spring '27",
    70: "Summer '27", 71: "Winter '28",
}


TRUST_API = "https://api.status.salesforce.com/v1/instances/{}/status"


def trust_status(instance: str, timeout: int = 30) -> dict:
    """Release and patch the instance runs, from Salesforce Trust's public status API.

    Returns e.g. {"patch": "Winter '27 Patch 14.2", "releaseNumber": "264.14.2"}. The API needs no
    login. Failures are recorded, not raised: the patch level is informational.
    """
    try:
        req = urllib.request.Request(TRUST_API.format(instance), headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        return {"patch": data.get("releaseVersion"), "releaseNumber": data.get("releaseNumber"),
                "maintenanceWindow": data.get("maintenanceWindow")}
    except Exception as e:  # network, unknown instance, API change
        return {"trustError": f"{type(e).__name__}: {e}"}


def describe_run(run: dict) -> str:
    """One line for reports: release, patch, API version and instance."""
    patch = run.get("patch") or run.get("release", "?")
    num = f" / {run['releaseNumber']}" if run.get("releaseNumber") else ""
    return f"{patch}{num} (API {run.get('apiVersion', '?')}, instance {run.get('instance', '?')})"


# {{FILE:Vera.ttf}} in a case becomes /sfc/servlet.shepherd/version/download/<ContentVersion Id> for that file,
# uploaded to Salesforce Files from FILES_DIR, or ASSETS_DIR if it is not there (title "topdfcanary-file-<name>"),
# and uploaded again whenever the local file's MD5 differs from the org copy's Checksum.
# Every file the suite saves in the org starts with "topdfcanary-": "topdfcanary-file-*" are kept and reused,
# "topdfcanary-tmp-*" are temporary (same-transaction files and async results) and get cleaned up.
FILE_TITLE_PREFIX = "topdfcanary-file-"
TEMP_TITLE_PREFIX = "topdfcanary-tmp-"
ASSETS_DIR = Path(__file__).resolve().parents[2] / "force-app/main/default/staticresources/ToPdfCanaryAssets"
FILES_DIR = ASSETS_DIR / "fonts"
FILE_TOKEN = re.compile(r"\{\{FILE:([A-Za-z0-9._-]+)\}\}")
# {{TXFILE:pw-red.png}} is different: the runner sends the file's bytes with the request and the Apex service
# saves it to Files in the same transaction as the Blob.toPdf() call (see ToPdfCanaryService.saveTxFiles).
TXFILE_TOKEN = re.compile(r"\{\{TXFILE:([A-Za-z0-9._-]+)\}\}")


def asset_path(name: str) -> Path:
    p = FILES_DIR / name
    return p if p.exists() else ASSETS_DIR / name


def soql(query: str) -> str:
    """A SOQL statement as a URL query value."""
    return urllib.parse.quote(query, safe="")


def soql_string(value: str) -> str:
    """A quoted SOQL string literal."""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


# Transient failures worth another try: the connection dropped or timed out, or a gateway hiccup.
RETRY_STATUSES = {502, 503, 504}
RETRY_DELAYS = (5, 20)  # seconds before the 2nd and 3rd attempt


def looks_like_token(token: str) -> bool:
    """A Salesforce session id is '<15-char org id>!<secret>'; a redacted one is masked or empty."""
    return bool(re.fullmatch(r"00D\w{12,15}![\w.]{20,}", token or ""))


def token_from_json(result) -> str:
    """`sf org auth show-access-token --json` result: a string, or an object holding the token."""
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        for key in ("accessToken", "token", "access_token"):
            if isinstance(result.get(key), str):
                return result[key]
    return ""


class OrgSession:
    def __init__(self, instance_url: str, access_token: str):
        self.instance_url = instance_url.rstrip("/")
        self.access_token = access_token
        self._files: dict[str, str] = {}
        self._files_lock = threading.Lock()

    def file_version_id(self, name: str) -> str:
        """ContentVersion Id of FILES_DIR/name in Salesforce Files, uploading it the first time."""
        with self._files_lock:
            if name in self._files:
                return self._files[name]
            title = FILE_TITLE_PREFIX + name
            api = f"v{self._api()}"
            data = asset_path(name).read_bytes()
            q = soql(f"SELECT Id, Checksum FROM ContentVersion WHERE Title = {soql_string(title)} "
                     "AND IsLatest = true ORDER BY CreatedDate DESC")
            recs = self.get_json(f"/services/data/{api}/query?q={q}")["records"]
            if recs and recs[0].get("Checksum") == hashlib.md5(data).hexdigest():
                cv = recs[0]["Id"]
            else:  # not uploaded yet, or the repo copy changed since
                body = json.dumps({"Title": title, "PathOnClient": name,
                                   "VersionData": base64.b64encode(data).decode(),
                                   "Description": "Test file for the Blob.toPdf stress suite"}).encode()
                status, _, resp = self._request("POST", f"/services/data/{api}/sobjects/ContentVersion", body)
                if status != 201:
                    raise RuntimeError(f"upload {name} -> {status}: {resp[:300]!r}")
                cv = json.loads(resp)["id"]
            self._files[name] = cv
            return cv

    def resolve_files(self, html: str | None) -> str | None:
        if not html or "{{FILE:" not in html:
            return html
        return FILE_TOKEN.sub(lambda m: "/sfc/servlet.shepherd/version/download/" + self.file_version_id(m.group(1)),
                              html)

    @classmethod
    def from_env_or_cli(cls, target_org: str | None) -> "OrgSession":
        token = os.environ.get("SF_ACCESS_TOKEN")
        url = os.environ.get("SF_INSTANCE_URL")
        if token and url:
            return cls(url, token)
        sf = shutil.which("sf")
        if not sf:
            raise SystemExit("Need the Salesforce CLI (sf) or SF_ACCESS_TOKEN + SF_INSTANCE_URL.")
        org = ["--target-org", target_org] if target_org else []
        out = subprocess.run([sf, "org", "display", "--json", *org], check=True, capture_output=True, text=True).stdout
        result = json.loads(out)["result"]
        token = result.get("accessToken") or ""
        if not looks_like_token(token):
            # sf CLI releases from mid-2026 redact the token in `org display`; this command still returns it.
            out = subprocess.run([sf, "org", "auth", "show-access-token", "--json", *org],
                                 check=True, capture_output=True, text=True).stdout
            token = token_from_json(json.loads(out).get("result"))
        if not looks_like_token(token):
            raise SystemExit("The sf CLI did not return a usable access token for the org "
                             "(tried `sf org display` and `sf org auth show-access-token`).")
        return cls(result["instanceUrl"], token)

    def _request(self, method: str, path: str, body: bytes | None = None, timeout: int = 300,
                 retries: int = len(RETRY_DELAYS)):
        """(status, headers, body). Dropped connections, timeouts and 502/503/504 are retried `retries` times."""
        for attempt in range(retries + 1):
            req = urllib.request.Request(self.instance_url + path, data=body, method=method)
            req.add_header("Authorization", f"Bearer {self.access_token}")
            if body is not None:
                req.add_header("Content-Type", "application/json")
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return resp.status, dict(resp.headers), resp.read()
            except urllib.error.HTTPError as e:
                result = e.code, dict(e.headers), e.read()
                if e.code not in RETRY_STATUSES or attempt == retries:
                    return result
            except (urllib.error.URLError, socket.timeout, ConnectionError):
                if attempt == retries:
                    raise
            time.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])
        raise AssertionError("unreachable")

    def get_json(self, path: str):
        status, _, body = self._request("GET", path)
        if status != 200:
            raise RuntimeError(f"GET {path} -> {status}: {body[:500]!r}")
        return json.loads(body)

    def run_info(self) -> dict:
        versions = self.get_json("/services/data/")
        latest = max(versions, key=lambda v: float(v["version"]))
        api = latest["version"]
        info = {"apiVersion": api, "release": RELEASES.get(int(float(api)), "unknown")}
        try:
            q = "SELECT+Id,InstanceName,OrganizationType,IsSandbox+FROM+Organization"
            org = self.get_json(f"/services/data/v{api}/query?q={q}")["records"][0]
            info.update(instance=org.get("InstanceName"), orgType=org.get("OrganizationType"),
                        isSandbox=org.get("IsSandbox"))
        except Exception as e:  # informational only
            info["orgQueryError"] = str(e)
        if info.get("instance"):
            info.update(trust_status(info["instance"]))
        return info

    def render(self, request: dict, timeout: int = 300) -> dict:
        """Returns {"httpStatus", "meta", "pdf" (bytes or None), "error" (str or None)}."""
        if isinstance(request.get("html"), str) and "{{FILE:" in request["html"]:
            request = dict(request, html=self.resolve_files(request["html"]))
        if isinstance(request.get("html"), str) and "{{TXFILE:" in request["html"]:
            names = sorted(set(TXFILE_TOKEN.findall(request["html"])))
            request = dict(request, txFiles={n: base64.b64encode(asset_path(n).read_bytes()).decode() for n in names})
        body = json.dumps(request).encode("utf-8")
        # An async render enqueues a job, so it is not retried (a retry could start a second one).
        status, headers, payload = self._request("POST", "/services/apexrest/toPdfCanary/v1/render", body,
                                                 timeout=timeout,
                                                 retries=0 if request.get("async") else len(RETRY_DELAYS))
        headers = {k.lower(): v for k, v in headers.items()}
        if status == 202:
            return self._wait_async(json.loads(payload)["jobId"])
        ctype = headers.get("content-type", "")
        if status == 200 and ctype.startswith("application/pdf"):
            meta = json.loads(headers.get("x-topdfcanary-meta", "{}"))
            return {"httpStatus": status, "meta": meta, "pdf": payload, "error": None}
        try:
            parsed = json.loads(payload)
        except ValueError:
            parsed = {"raw": payload[:2000].decode("utf-8", "replace")}
        if isinstance(parsed, dict):
            meta = parsed
            err = f"{parsed.get('errorType')}: {parsed.get('errorMessage')}"
        else:  # platform errors come back as a list of {errorCode, message}
            meta = {"platformErrors": parsed}
            err = "; ".join(f"{e.get('errorCode')}: {e.get('message')}" for e in parsed if isinstance(e, dict))
        return {"httpStatus": status, "meta": meta, "pdf": None, "error": err}

    # ---- async renders (size-limit ladder) ------------------------------------------------

    POLL_SECONDS = 5
    ASYNC_TIMEOUT = 20 * 60

    def _api(self) -> str:
        if not getattr(self, "_api_version", None):
            versions = self.get_json("/services/data/")
            self._api_version = max(versions, key=lambda v: float(v["version"]))["version"]
        return self._api_version

    def _wait_async(self, job_id: str) -> dict:
        """Poll the Queueable, then fetch the saved file with the standard REST API and delete it."""
        deadline = time.monotonic() + self.ASYNC_TIMEOUT
        st: dict = {}
        while time.monotonic() < deadline:
            st = self.get_json(f"/services/apexrest/toPdfCanary/v1/job/{job_id}")
            if st.get("status") in ("Completed", "Failed", "Aborted"):
                break
            time.sleep(self.POLL_SECONDS)
        meta = dict(st.get("meta") or {})
        meta.update({"async": True, "jobStatus": st.get("status"), "extendedStatus": st.get("extendedStatus"),
                     "contentSize": st.get("contentSize")})
        if st.get("status") not in ("Completed", "Failed", "Aborted"):
            return {"httpStatus": 202, "meta": meta, "pdf": None, "error": f"runner: async job {st.get('status')} after timeout"}
        data = None
        if st.get("contentVersionId"):
            status, _, data = self._request(
                "GET", f"/services/data/v{self._api()}/sobjects/ContentVersion/{st['contentVersionId']}/VersionData")
            if status != 200:
                data = None
            self._delete_document(st["contentDocumentId"])
        if data is not None and st.get("fileExtension") == "pdf":
            return {"httpStatus": 200, "meta": meta, "pdf": data, "error": None}
        if data is not None:  # error.json from a caught exception
            meta.update(json.loads(data))
            return {"httpStatus": 200, "meta": meta, "pdf": None,
                    "error": f"{meta.get('errorType')}: {meta.get('errorMessage')}"}
        # Uncatchable limit: the job died before saving anything.
        return {"httpStatus": 200, "meta": meta, "pdf": None,
                "error": f"AsyncApexJob {st.get('status')}: {st.get('extendedStatus')}"}

    # ---- cleanup -----------------------------------------------------------------------------

    def _delete_document(self, doc_id: str) -> bool:
        status, _, body = self._request("DELETE", f"/services/data/v{self._api()}/sobjects/ContentDocument/{doc_id}")
        if status not in (200, 204):
            print(f"  warning: could not delete ContentDocument {doc_id}: {status} {body[:200]!r}", file=sys.stderr)
            return False
        return True

    def cleanup_temp_files(self, min_age_minutes: int = 60) -> int:
        """Delete temporary files a crashed or timed-out run left behind; returns how many.

        Developer Edition orgs have about 20 MB of file storage, so leftovers from the size ladder
        would soon make later inserts fail. Files newer than min_age_minutes are left alone in case
        another run is using them. Also catches the titles older versions of the suite used.
        """
        cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=min_age_minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")
        q = soql("SELECT ContentDocumentId FROM ContentVersion WHERE IsLatest = true AND CreatedDate < " + cutoff +
                 f" AND (Title LIKE {soql_string(TEMP_TITLE_PREFIX + '%')}"
                 " OR Title LIKE 'topdfcanary-tx-%' OR Title LIKE 'topdfcanary-707%')")
        try:
            recs = self.get_json(f"/services/data/v{self._api()}/query?q={q}")["records"]
        except Exception as e:  # cleanup must never stop a run
            print(f"  warning: could not look for leftover files: {e}", file=sys.stderr)
            return 0
        return sum(self._delete_document(r["ContentDocumentId"]) for r in recs)
