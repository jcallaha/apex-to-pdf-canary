"""A hash of a PDF that changes when its bytes really change, but not from run to run.

Rendering the same case twice in Blob.toPdf gives different files. Measured on Winter '27 (2026-12-06):
  * /CreationDate and /ModDate in the Info dictionary carry the render time;
  * the trailer /ID is random;
  * font objects are written in a different order (iText 2.0.8 keeps them in a hash map), which moves
    every object number and xref offset after them;
  * an embedded font subset gets a random six-letter tag (ABCDEF+ArialUnicodeMS).
Everything else, stream bytes included, is identical.

So instead of hashing the file, `canonical_hash` walks the object graph from the trailer, numbering
indirect objects in the order they are first reached (dictionary keys sorted), drops the three
volatile fields, replaces subset tags with SUBSET+, and hashes each stream's raw (still compressed)
bytes, so a change in compression or content still shows. Subset tags inside a compressed stream
are not touched; the font file itself does not carry the tag, so none has been seen there.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from pypdf import PdfReader
from pypdf.generic import (ArrayObject, BooleanObject, DictionaryObject, FloatObject, IndirectObject,
                           NameObject, NullObject, NumberObject, StreamObject)

VOLATILE_INFO = {"/CreationDate", "/ModDate"}
SUBSET_TAG = re.compile(r"\b[A-Z]{6}\+")

VERSION = 1  # bump when the canonical form changes, so old baselines are not compared against new hashes


def _text(value: str) -> str:
    return SUBSET_TAG.sub("SUBSET+", value)


class _Canon:
    def __init__(self):
        self.ids: dict[tuple[int, int], int] = {}
        self.queue: list[tuple[int, object]] = []

    def ref(self, ind: IndirectObject) -> str:
        key = (ind.idnum, ind.generation)
        if key not in self.ids:
            self.ids[key] = len(self.ids) + 1
            self.queue.append((self.ids[key], ind.get_object()))
        return f"@{self.ids[key]}"

    def value(self, v, skip: set[str] = frozenset()) -> str:
        if isinstance(v, IndirectObject):
            return self.ref(v)
        if isinstance(v, StreamObject):
            raw = v._data if isinstance(getattr(v, "_data", None), (bytes, bytearray)) else v.get_data()
            head = self.value(DictionaryObject({k: x for k, x in v.items() if k != "/Length"}))
            return f"stream{head}#{hashlib.sha256(raw).hexdigest()}"
        if isinstance(v, DictionaryObject):
            parts = [f"{_text(str(k))} {self.value(x)}" for k, x in sorted(v.items()) if k not in skip]
            return "<<" + " ".join(parts) + ">>"
        if isinstance(v, ArrayObject):
            return "[" + " ".join(self.value(x) for x in v) + "]"
        if isinstance(v, BooleanObject):
            return "true" if v else "false"
        if isinstance(v, NullObject) or v is None:
            return "null"
        if isinstance(v, FloatObject):
            return repr(float(v))
        if isinstance(v, NumberObject):
            return str(int(v))
        if isinstance(v, NameObject):
            return _text(str(v))
        if isinstance(v, bytes):
            return "<" + v.hex() + ">"
        return "(" + _text(str(v)) + ")"


def canonical_hash(pdf: Path | bytes) -> str:
    """SHA-256 of the canonical form of a PDF (see module docstring)."""
    reader = PdfReader(pdf if isinstance(pdf, Path) else __import__("io").BytesIO(pdf))
    c = _Canon()
    lines = [f"v{VERSION}", f"header {reader.pdf_header}"]
    trailer = reader.trailer
    lines.append("trailer " + c.value(DictionaryObject({k: v for k, v in trailer.items()
                                                       if k in ("/Root", "/Info", "/Encrypt")})))
    info = trailer.get("/Info")
    info_num = c.ids.get((info.idnum, info.generation)) if isinstance(info, IndirectObject) else None
    i = 0
    while i < len(c.queue):
        num, obj = c.queue[i]
        skip = VOLATILE_INFO if num == info_num else set()
        lines.append(f"{num} {c.value(obj, skip)}")
        i += 1
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def byte_signature(pdf_path: Path) -> dict:
    """What observed.json records: the canonical hash and the raw size in bytes."""
    data = pdf_path.read_bytes()
    try:
        h = canonical_hash(data)
    except Exception as e:  # a PDF pypdf cannot walk: record why instead of failing the analysis
        return {"bytes": len(data), "canonicalSha256": None, "hashError": f"{type(e).__name__}: {e}"}
    return {"bytes": len(data), "canonicalSha256": h}
