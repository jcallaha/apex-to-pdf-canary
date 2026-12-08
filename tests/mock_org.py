"""A stand-in for a Salesforce org, for testing the runner without one.

Serves /services/data/, the Organization query and /services/apexrest/toPdfCanary/v1/render, plus the
async path: 202 + job id, /toPdfCanary/v1/job/<id>, ContentVersion VersionData and ContentDocument DELETE.
"Renders" by stripping tags and drawing the text with reportlab. It is NOT Blob.toPdf();
it only exercises the plumbing. MOCK_VARIANT=1 shifts the layout to simulate a release change.
API-version shims: GET info lists ToPdfCanaryApi64 and ToPdfCanaryApi66 (service at 66.0); a render with
"apiVersion": "64.0" uses the shifted layout, to simulate versioned behaviour. MOCK_MAX_API sets the
newest version /services/data/ offers (default 68.0).
"""
from __future__ import annotations

import io
import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def fake_render(html: str, variant: int) -> bytes:
    text = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    text = re.sub(r"<style.*?</style>", "", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "\n", text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter, invariant=1)
    c.setTitle("mock")
    y = 740
    font = "Helvetica" if variant == 0 else "Times-Roman"
    for ln in lines:
        if y < 60:
            c.showPage(); y = 740
        c.setFont(font, 11)
        c.drawString(54 + 6 * variant, y, ln[:95])
        y -= 14
    c.showPage()
    c.save()
    return buf.getvalue()


JOBS: dict[str, bytes] = {}
DELETED: list[str] = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body: bytes, ctype="application/json", headers=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/services/data/":
            top = os.environ.get("MOCK_MAX_API", "68.0")
            return self._send(200, json.dumps([{"version": top}, {"version": "67.0"}]).encode())
        if self.path.endswith("/toPdfCanary/v1/info"):
            return self._send(200, json.dumps({"serviceApiVersion": 66.0, "generators": [],
                                               "shims": {"ToPdfCanaryApi64": 64.0, "ToPdfCanaryApi66": 66.0}}).encode())
        if "/toPdfCanary/v1/job/" in self.path:
            jid = self.path.rsplit("/", 1)[1]
            if jid not in JOBS:
                return self._send(200, json.dumps({"status": "NotFound"}).encode())
            return self._send(200, json.dumps({
                "status": "Completed", "contentVersionId": "CV" + jid, "contentDocumentId": "CD" + jid,
                "fileExtension": "pdf", "contentSize": len(JOBS[jid]), "meta": {"ok": True, "async": True}}).encode())
        if "/sobjects/ContentVersion/" in self.path and self.path.endswith("/VersionData"):
            jid = self.path.split("/ContentVersion/CV", 1)[1].split("/", 1)[0]
            return self._send(200, JOBS[jid], "application/octet-stream")
        if "/query" in self.path and "ContentVersion" in self.path:
            return self._send(200, json.dumps({"records": []}).encode())
        if "/query" in self.path:
            return self._send(200, json.dumps({"records": [{"InstanceName": "MOCK1", "OrganizationType": "Developer Edition", "IsSandbox": False}]}).encode())
        self._send(404, b"[]")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
        variant = int(os.environ.get("MOCK_VARIANT", "0"))
        if body.get("apiVersion") not in (None, "64.0", "66.0"):
            err = {"ok": False, "errorType": "ToPdfCanaryService.ShimException", "errorMessage": "No shim class"}
            return self._send(422, json.dumps(err).encode())
        if body.get("apiVersion") == "64.0":
            variant = 1
        html = body.get("html")
        if body.get("generator"):
            if body["generator"] == "RawText":
                html = body["params"].get("text", "")
            else:
                html = f"<p>generator {body['generator']} {json.dumps(body.get('params'), sort_keys=True)}</p>"
        if not html:
            err = {"ok": False, "errorType": "System.NullPointerException" if html is None else "System.VisualforceException",
                   "errorMessage": "mock failure (id 1234567-89)"}
            return self._send(422, json.dumps(err).encode())
        pdf = fake_render(html, variant)
        if body.get("async"):
            jid = f"J{len(JOBS) + 1}"
            JOBS[jid] = pdf
            return self._send(202, json.dumps({"ok": True, "async": True, "jobId": jid}).encode())
        cpu = len(html) // 20 * (3 if os.environ.get("MOCK_SLOW") else 1)  # MOCK_SLOW: a 3x slower renderer
        self._send(200, pdf, "application/pdf", {"X-ToPdfCanary-Meta": json.dumps(
            {"ok": True, "pdfSize": len(pdf), "renderCpuMs": cpu, "renderMs": cpu + 5})})


    def do_DELETE(self):
        DELETED.append(self.path)
        self._send(204, b"")


def start(port=0):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == "__main__":
    s = start(8765)
    print("mock org on http://127.0.0.1:8765")
    threading.Event().wait()
