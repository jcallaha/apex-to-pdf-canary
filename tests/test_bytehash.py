import json
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from topdfcanary import bytehash, compare  # noqa: E402
from topdfcanary.cases import Case  # noqa: E402


def build_pdf(order=(1, 2, 3, 4, 5), date="20261206044115Z", file_id="9be4ab3e", tag="QNZPHY",
              text=b"BT /F1 12 Tf 72 720 Td (Hello) Tj ET", level=6) -> bytes:
    """A tiny PDF laid out like iText's: objects written in `order`, Info dates, random /ID, a subset tag."""
    content = zlib.compress(text, level)
    objs = {
        1: b"<</Type/Catalog/Pages 2 0 R>>",
        2: b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        3: b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Resources<</Font<</F1 4 0 R>>>>/Contents 5 0 R>>",
        4: b"<</Type/Font/Subtype/Type1/BaseFont/" + tag.encode() + b"+Helvetica>>",
        5: b"<</Length " + str(len(content)).encode() + b"/Filter/FlateDecode>>stream\n" + content + b"\nendstream",
        6: b"<</Producer(iText 2.0.8 \\(by lowagie.com\\))/ModDate(D:" + date.encode() +
           b")/CreationDate(D:" + date.encode() + b")>>",
    }
    out = bytearray(b"%PDF-1.4\n")
    offsets = {}
    for n in list(order) + [6]:
        offsets[n] = len(out)
        out += f"{n} 0 obj".encode() + objs[n] + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 7\n0000000000 65535 f \n" + b"".join(f"{offsets[n]:010d} 00000 n \n".encode() for n in range(1, 7))
    out += b"trailer\n<</Size 7/Root 1 0 R/Info 6 0 R/ID [<" + file_id.encode() + b"><" + file_id.encode() + b">]>>\n"
    out += f"startxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def test_per_run_fields_do_not_change_the_hash():
    base = bytehash.canonical_hash(build_pdf())
    # A second render: new dates, new /ID, fonts written in another order, a new subset tag.
    again = build_pdf(order=(4, 1, 2, 3, 5), date="20261206044128Z", file_id="d2fdb9fa", tag="ABCDEF")
    assert build_pdf() != again
    assert bytehash.canonical_hash(again) == base


def test_real_byte_changes_change_the_hash():
    base = bytehash.canonical_hash(build_pdf())
    assert bytehash.canonical_hash(build_pdf(text=b"BT /F1 12 Tf 72 720 Td (Hellp) Tj ET")) != base
    assert bytehash.canonical_hash(build_pdf(level=1)) != base  # same content, different compression


def test_byte_signature_records_size_and_hash(tmp_path):
    p = tmp_path / "output.pdf"
    p.write_bytes(build_pdf())
    sig = bytehash.byte_signature(p)
    assert sig["bytes"] == len(build_pdf()) and len(sig["canonicalSha256"]) == 64
    p.write_bytes(b"not a pdf")
    sig = bytehash.byte_signature(p)
    assert sig["canonicalSha256"] is None and "hashError" in sig


def _case_dir(root: Path, h: str, text="Hello"):
    root.mkdir(parents=True)
    (root / "observed.json").write_text(json.dumps({"ok": True, "pageCount": 1}))
    (root / "text.txt").write_text(text)
    (root / "bytes.json").write_text(json.dumps({"bytes": 100, "canonicalSha256": h}))
    return root


def test_hash_change_alone_is_byte_only_and_not_a_failure(tmp_path):
    case = Case(id="basics/x", path=Path("x"), title="t")
    base = _case_dir(tmp_path / "base", "a" * 64)
    cur = _case_dir(tmp_path / "cur", "b" * 64)
    d = compare.compare_case(case, base, cur, tmp_path / "diff")
    assert d.status == "same" and d.byte_only.startswith("PDF bytes changed")
    same = _case_dir(tmp_path / "cur2", "a" * 64)
    assert compare.compare_case(case, base, same, tmp_path / "diff").byte_only == ""
    # A visible change is reported as changed; the hash adds nothing to it.
    vis = _case_dir(tmp_path / "cur3", "b" * 64, text="Other")
    d = compare.compare_case(case, base, vis, tmp_path / "diff")
    assert d.status == "changed" and d.byte_only == ""
    # Baselines from before this check have no bytes.json: nothing to report.
    (base / "bytes.json").unlink()
    assert compare.compare_case(case, base, cur, tmp_path / "diff").byte_only == ""


def test_report_lists_byte_only_changes(tmp_path):
    d = compare.CaseDiff(id="basics/x", status="same", title="t", byte_only="PDF bytes changed with no visible change")
    compare.write_report([d], {}, {"apiVersion": "68.0"}, tmp_path / "r.md", tmp_path / "r.json")
    md = (tmp_path / "r.md").read_text()
    assert "Byte-only changes:** 1" in md and "## Byte-only changes (informational)" in md
    assert json.loads((tmp_path / "r.json").read_text())["counts"]["byteOnly"] == 1
