import io

from reportlab.pdfgen import canvas

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from topdfcanary import coverage  # noqa: E402


def test_ranges_and_chars():
    assert coverage.ranges([0x100, 0x101, 0x102, 0x105]) == "U+0100-0102, U+0105"
    cps = coverage.chars(0x0000, 0x0041)
    assert 0x0041 in cps and 0x0020 not in cps and 0x0009 not in cps


def test_parse_tounicode():
    cmap = (b"1 beginbfchar\n<0003> <0041>\nendbfchar\n2 beginbfrange\n<0010> <0012> <03B1>\n"
            b"<0020> <0021> [<05D0> <FB01>]\nendbfrange\n")
    m = coverage.parse_tounicode(cmap)
    assert m[3] == "A" and m[0x11] == "β" and m[0x20] == "א" and m[0x21] == "ﬁ"


def test_drawn_chars_simple_font():
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.setFont("Helvetica", 12)
    c.drawString(72, 720, "Aé")
    c.showPage()
    c.save()
    drawn = coverage.drawn_chars(buf.getvalue())
    assert "A" in drawn and "é" in drawn
    assert "Helvetica" in drawn["A"]
