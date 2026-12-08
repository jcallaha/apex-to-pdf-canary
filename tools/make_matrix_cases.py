"""Write cases/matrix/*.html, the HTML/XHTML feature support matrix: python tools/make_matrix_cases.py

Every feature is a probe: one page with a label (PROBE <id>), a control line (CTRL control, unstyled) and the
feature written around the words BEFORE, TARGET and AFTER. Probes of one area share a fixture (one page each);
features that need their own document (doctype, head elements, body attributes) get a doc-*.html fixture.
topdfcanary.py matrix scores each probe as Supported / Partial / Ignored / Error (see scripts/topdfcanary/matrix.py).

Edit the tables below, re-run this script, and commit the regenerated files.
"""
from __future__ import annotations

import html as H
import json
import re
import shutil
import sys
from html.entities import name2codepoint
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "cases" / "matrix"
PER_FILE = 8

E4 = "Elements: HTML 4.01 / XHTML 1.0"
ET = "Elements: tables"
EH = "Elements: document and head"
E5 = "Elements: HTML5"
AT = "Presentational and global attributes"
FC = "Form controls"
EN = "Character entities"
DT = "Doctype, namespace and parsing"

IMG = "{{ASSETS}}/sample.png"     # 96 x 96: red top-left quadrant, green top-right, blue bottom-left
RED_Q = "#dc2828"                 # the image's top-left quadrant


# ---- check shorthands ---------------------------------------------------------------------------------
def present(re_="TARGET"): return {"t": "text", "re": re_}
def absent(re_="TARGET"): return {"t": "text", "re": re_, "present": False}
def font(f, word="TARGET"): return {"t": "font", "font": f, "word": word}
BOLD, ITALIC, MONO = font("Bold"), font("Italic|Oblique"), font("Courier|Mono")
INLINE = {"t": "same_line", "a": "BEFORE", "b": "TARGET"}
BLOCK = {"t": "same_line", "a": "BEFORE", "b": "TARGET", "want": False}
def size(lo=0, hi=1e9, word="TARGET"): return {"t": "size", "word": word, "min": lo, "max": hi}
def indent(lo, word="TARGET"): return {"t": "dx", "word": word, "min": lo}
def under(): return {"t": "line", "where": "under"}
def through(): return {"t": "line", "where": "through"}
def color(c, word="TARGET", tol=70): return {"t": "color", "color": c, "word": word, "tol": tol}
def bg(c, word="TARGET"): return {"t": "bg", "color": c, "word": word}
def below(a, b, lo=0.05): return {"t": "dy", "a": a, "b": b, "min": lo}           # b sits lower than a
def center(): return {"t": "center", "tol": 0.35}
def right(): return {"t": "right", "tol": 0.35}
def red_img(**kw): return dict({"t": "ink_box", "color": RED_Q, "tol": 50}, **kw)
def boxed(word="TARGET"): return {"t": "box_around", "word": word, "min": 0.02}
ACROFORM = {"t": "acroform", "info": True}
def widget(gap=0.08, a="BEFORE", b="AFTER"): return {"t": "ink_between", "a": a, "b": b, "gap": gap, "min": 0.01}
def text_has(s): return present(re.escape(s))


def P(id_, area, feature, expects, html_, checks, **kw):
    return dict(id=id_, area=area, feature=feature, expects=expects, html=html_, checks=checks, **kw)


# ---- HTML 4.01 / XHTML 1.0 elements -------------------------------------------------------------------
PROBES = [
    P("el-a-href", E4, "<a href>", "blue, underlined, PDF link annotation",
      '<a href="https://example.com/matrix">TARGET</a>',
      [INLINE, {"t": "link", "re": r"example\.com/matrix"}, color("#0000ff", tol=110), under()]),
    P("el-a-name", E4, "<a name> (anchor)", "plain inline text, no link styling",
      '<a name="anchor1">TARGET</a>', [INLINE, present(), color("#000000", tol=60)]),
    P("el-abbr", E4, "<abbr title>", "inline, text shown (no default style in HTML 4)",
      '<abbr title="Abbreviation">TARGET</abbr>', [INLINE, present()]),
    P("el-acronym", E4, "<acronym title>", "inline, text shown",
      '<acronym title="Acronym">TARGET</acronym>', [INLINE, present()]),
    P("el-b", E4, "<b>", "bold", "<b>TARGET</b>", [INLINE, BOLD]),
    P("el-strong", E4, "<strong>", "bold", "<strong>TARGET</strong>", [INLINE, BOLD]),
    P("el-i", E4, "<i>", "italic", "<i>TARGET</i>", [INLINE, ITALIC]),
    P("el-em", E4, "<em>", "italic", "<em>TARGET</em>", [INLINE, ITALIC]),
    P("el-cite", E4, "<cite>", "italic", "<cite>TARGET</cite>", [INLINE, ITALIC]),
    P("el-dfn", E4, "<dfn>", "italic", "<dfn>TARGET</dfn>", [INLINE, ITALIC]),
    P("el-var", E4, "<var>", "italic", "<var>TARGET</var>", [INLINE, ITALIC]),
    P("el-code", E4, "<code>", "monospace", "<code>TARGET</code>", [INLINE, MONO]),
    P("el-kbd", E4, "<kbd>", "monospace", "<kbd>TARGET</kbd>", [INLINE, MONO]),
    P("el-samp", E4, "<samp>", "monospace", "<samp>TARGET</samp>", [INLINE, MONO]),
    P("el-tt", E4, "<tt>", "monospace", "<tt>TARGET</tt>", [INLINE, MONO]),
    P("el-big", E4, "<big>", "larger text", "<big>TARGET</big>", [INLINE, size(1.08)]),
    P("el-small", E4, "<small>", "smaller text", "<small>TARGET</small>", [INLINE, size(0, 0.93)]),
    P("el-sub", E4, "<sub>", "lowered and smaller", "<sub>TARGET</sub>",
      [INLINE, size(0, 0.95), {"t": "dy", "a": "BEFORE", "b": "TARGET", "min": 0.015}]),
    P("el-sup", E4, "<sup>", "raised and smaller", "<sup>TARGET</sup>",
      [INLINE, size(0, 0.95), {"t": "dy", "a": "BEFORE", "b": "TARGET", "max": -0.015}]),
    P("el-u", E4, "<u>", "underlined", "<u>TARGET</u>", [INLINE, under()]),
    P("el-ins", E4, "<ins>", "underlined", "<ins>TARGET</ins>", [INLINE, under()]),
    P("el-s", E4, "<s>", "struck through", "<s>TARGET</s>", [INLINE, through()]),
    P("el-strike", E4, "<strike>", "struck through", "<strike>TARGET</strike>", [INLINE, through()]),
    P("el-del", E4, "<del>", "struck through", "<del>TARGET</del>", [INLINE, through()]),
    P("el-q", E4, "<q>", "quotation marks added around the text", "<q>TARGET</q>",
      [present(r"[“\"«]\s*TARGET\s*[”\"»]")]),
    P("el-bdo", E4, '<bdo dir="rtl">', "characters drawn right to left (TARGET reads TEGRAT)",
      '<bdo dir="rtl">TARGET</bdo>', [present("TEGRAT")]),
    P("el-span", E4, "<span>", "inline, no style", "<span>TARGET</span>", [INLINE, present()]),
    P("el-font", E4, '<font color size face>', "red, size 6 (about 2x), Courier",
      '<font color="#ff0000" size="6" face="Courier">TARGET</font>',
      [color("#ff0000"), size(1.3), font("Courier")]),
    P("el-basefont", E4, '<basefont size="6">', "following text larger (HTML 4); HTML5 browsers ignore it",
      '<basefont size="6"/>TARGET', [size(1.3)]),
    P("el-br", E4, "<br>", "line break", "<br/>TARGET", [BLOCK]),
    P("el-img", E4, "<img>", "image drawn at 96 x 96 px", f'<img src="{IMG}"/>',
      [red_img(w=[0.42, 0.56], h=[0.42, 0.56])]),
    P("el-map-area", E4, "<map> / <area>", "image drawn; area alt text not shown",
      f'<img src="{IMG}" usemap="#m1" width="96" height="96"/><map name="m1">'
      '<area shape="rect" coords="0,0,48,48" href="https://example.com/area" alt="TARGET"/></map>',
      [red_img(), absent(), {"t": "link", "re": "area", "info": True}]),
    P("el-object-img", E4, "<object> (image)", "image drawn, fallback text hidden",
      f'<object data="{IMG}" type="image/png" width="96" height="96">TARGET</object>', [red_img(), absent()]),
    P("el-object-fallback", E4, "<object> (unknown type)", "fallback content shown",
      '<object data="movie.swf" type="application/x-shockwave-flash" width="100" height="40">TARGET</object>',
      [present()]),
    P("el-param", E4, "<param>", "not rendered", '<object type="application/x-unknown">'
      '<param name="p1" value="PARAMVAL"/>TARGET</object>', [absent("PARAMVAL")]),
    P("el-applet", E4, "<applet>", "fallback content shown (no Java)",
      '<applet code="Missing.class" width="100" height="40">TARGET</applet>', [present()]),
    P("el-iframe", E4, "<iframe>", "a 200 x 60 px frame box; fallback text hidden",
      '<iframe src="about:blank" width="200" height="60">TARGET</iframe>', [absent(), widget(1.5)]),
    P("el-noscript", E4, "<noscript>", "content shown (there is no scripting)", "<noscript>TARGET</noscript>",
      [present()]),
    P("el-script", E4, "<script>", "neither shown nor run",
      '<script type="text/javascript">document.write("JSRAN");</script>TARGET', [absent("JSRAN"), present()]),
    P("el-style-body", E4, "<style> in body", "rules apply",
      '<style type="text/css">.sb { color: #ff0000; }</style><span class="sb">TARGET</span>', [color("#ff0000")]),
    P("el-address", E4, "<address>", "block, italic", "<address>TARGET</address>", [BLOCK, ITALIC]),
    P("el-blockquote", E4, "<blockquote>", "block, indented 40px", "<blockquote>TARGET</blockquote>",
      [BLOCK, indent(0.3)]),
    P("el-center", E4, "<center>", "centred", "<center>TARGET</center>", [BLOCK, center()]),
    P("el-div", E4, "<div>", "block", "<div>TARGET</div>", [BLOCK]),
    P("el-dl", E4, "<dl> / <dt> / <dd>", "dt on its own line, dd indented 40px",
      "<dl><dt>TARGET</dt><dd>DDWORD</dd></dl>", [BLOCK, indent(0.3, "DDWORD")]),
    P("el-ul", E4, "<ul> / <li>", "bullet, indented", "<ul><li>TARGET</li></ul>",
      [indent(0.3), {"t": "ink_left", "word": "TARGET"}]),
    P("el-ol", E4, "<ol>", "numbered 1., indented", "<ol><li>TARGET</li></ol>",
      [indent(0.3), present(r"1\.\s*TARGET")]),
    P("el-dir", E4, "<dir>", "list: bullet, indented", "<dir><li>TARGET</li></dir>",
      [indent(0.3), {"t": "ink_left", "word": "TARGET"}]),
    P("el-menu", E4, "<menu>", "list: bullet, indented", "<menu><li>TARGET</li></menu>",
      [indent(0.3), {"t": "ink_left", "word": "TARGET"}]),
] + [
    P(f"el-h{n}", E4, f"<h{n}>", f"block, bold, about {r}x", f"<h{n}>TARGET</h{n}>", [BLOCK, BOLD, size(lo, hi)])
    for n, r, lo, hi in ((1, 2, 1.8, 2.2), (2, 1.5, 1.35, 1.65), (3, 1.17, 1.07, 1.3),
                         (4, 1, 0.93, 1.18), (5, 0.83, 0.74, 0.9), (6, 0.67, 0.6, 0.8))
] + [
    P("el-hr", E4, "<hr>", "horizontal rule across the page", "<hr/>TARGET",
      [BLOCK, {"t": "hline", "a": "BEFORE", "b": "TARGET"}]),
    P("el-isindex", E4, "<isindex prompt>", "prompt text and a text field (HTML 4; dropped in HTML5)",
      '<isindex prompt="TARGET"/>', [present()]),
    P("el-p", E4, "<p>", "block with 1em vertical margins", "<p>TARGET</p>",
      [BLOCK, {"t": "dy", "a": "BEFORE", "b": "TARGET", "min": 0.28}]),
    P("el-pre", E4, "<pre>", "monospace, spaces kept", "<pre>TARGET       GAP</pre>",
      [BLOCK, MONO, {"t": "gap", "a": "TARGET", "b": "GAP", "min": 0.3}]),

    # Tables
    P("tb-table", ET, "<table> / <tr> / <td>", "cells side by side, table on its own line",
      "<table><tr><td>TARGET</td><td>CELLB</td></tr></table>",
      [BLOCK, {"t": "same_line", "a": "TARGET", "b": "CELLB"}]),
    P("tb-th", ET, "<th>", "bold", "<table><tr><th>TARGET</th></tr></table>", [BOLD]),
    P("tb-caption", ET, "<caption>", "above the table", '<table border="1"><caption>TARGET</caption>'
      "<tr><td>CELLB</td></tr></table>", [below("TARGET", "CELLB")]),
    P("tb-sections", ET, "<thead> / <tfoot> / <tbody>", "head, then body, then foot (tfoot written before tbody)",
      "<table><thead><tr><td>TARGET</td></tr></thead><tfoot><tr><td>FOOT</td></tr></tfoot>"
      "<tbody><tr><td>BODYROW</td></tr></tbody></table>", [below("TARGET", "BODYROW"), below("BODYROW", "FOOT")]),
    P("tb-col", ET, "<col>", "column width from the col (3in)",
      '<table><col style="width:3in"/><col/><tr><td>TARGET</td><td>CELLB</td></tr></table>',
      [{"t": "gap", "a": "TARGET", "b": "CELLB", "min": 1.8}]),
    P("tb-colgroup", ET, "<colgroup>", "column width from the colgroup's col (288px)",
      '<table><colgroup><col width="288"/></colgroup><tr><td>TARGET</td><td>CELLB</td></tr></table>',
      [{"t": "gap", "a": "TARGET", "b": "CELLB", "min": 1.8}]),

    # HTML5
    *[P(f"h5-{t}", E5, f"<{t}>", "block", f"<{t}>TARGET</{t}>", [BLOCK])
      for t in ("article", "aside", "footer", "header", "nav", "section", "main", "hgroup", "search")],
    P("h5-figure", E5, "<figure>", "block, 40px side margins", "<figure>TARGET</figure>", [BLOCK, indent(0.3)]),
    P("h5-figcaption", E5, "<figcaption>", "block", "<figure><figcaption>TARGET</figcaption></figure>", [BLOCK]),
    P("h5-mark", E5, "<mark>", "yellow background", "<mark>TARGET</mark>", [INLINE, bg("#ffff00")]),
    *[P(f"h5-{t}", E5, f"<{t}>", "inline text", f"<{t}{a}>TARGET</{t}>", [INLINE, present()])
      for t, a in (("time", ' datetime="2026-12-06"'), ("data", ' value="1"'), ("output", ""), ("bdi", ""))],
    P("h5-wbr", E5, "<wbr>", "a narrow line breaks at <wbr>, and not at a plain element boundary",
      '<div style="width:1in">TARGETAAAAAAAA<wbr/>SECONDBBBBBBBB</div>'
      '<div style="width:1in">NOWBRAAAAAAAA<span>NOWBRBBBBBBBB</span></div>',
      [{"t": "same_line", "a": "TARGETA+", "b": "SECONDB+", "want": False},
       {"t": "same_line", "a": "NOWBRA+", "b": "NOWBRB+"}]),
    P("h5-details", E5, "<details> / <summary> (closed)", "summary shown, body hidden",
      "<details><summary>TARGET</summary>HIDDENBODY</details>", [present(), absent("HIDDENBODY")]),
    P("h5-dialog", E5, "<dialog> (closed)", "hidden", "<dialog>TARGET</dialog>", [absent()]),
    P("h5-dialog-open", E5, "<dialog open>", "shown, with a border", '<dialog open="open">TARGET</dialog>',
      [present(), boxed()]),
    P("h5-template", E5, "<template>", "content not rendered", "<template>TARGET</template>", [absent()]),
    P("h5-progress", E5, "<progress>", "a bar; fallback text hidden",
      '<progress value="70" max="100">TARGET</progress>', [absent(), widget(0.5)]),
    P("h5-meter", E5, "<meter>", "a gauge; fallback text hidden", '<meter value="0.7">TARGET</meter>',
      [absent(), widget(0.5)]),
    P("h5-video", E5, "<video>", "a 160 x 90 px box; fallback text hidden",
      '<video width="160" height="90" controls="controls">TARGET</video>', [absent(), widget(1.2)]),
    P("h5-audio", E5, "<audio>", "fallback text hidden", '<audio controls="controls">TARGET</audio>', [absent()]),
    P("h5-canvas", E5, "<canvas>", "a 160 x 90 px box; fallback text hidden",
      '<canvas width="160" height="90">TARGET</canvas>', [absent(), {"t": "gap", "a": "BEFORE", "b": "AFTER", "min": 1.2}]),
    P("h5-picture", E5, "<picture> / <source>", "the img inside is drawn",
      f'<picture><source srcset="{IMG}" type="image/png"/><img src="{IMG}" width="96" height="96"/></picture>',
      [red_img()]),
    P("h5-embed", E5, "<embed>", "image drawn", f'<embed src="{IMG}" type="image/png" width="96" height="96"/>',
      [red_img()]),
    P("h5-svg", E5, "<svg> (inline)", "red 100 x 50 px rectangle",
      '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50"><rect width="100" height="50" fill="#ff0000"/></svg>',
      [{"t": "ink_box", "color": "#ff0000", "tol": 50, "w": [0.95, 1.12], "h": [0.45, 0.58]}]),
    P("h5-math", E5, "<math> (MathML)", "fraction: numerator above denominator",
      '<math xmlns="http://www.w3.org/1998/Math/MathML"><mfrac><mi>TARGET</mi><mi>DENOM</mi></mfrac></math>',
      [below("TARGET", "DENOM")]),
    P("h5-ruby", E5, "<ruby> / <rt> / <rp>", "annotation above the base text, parentheses hidden",
      "<ruby>TARGET<rp>(</rp><rt>RUBYTEXT</rt><rp>)</rp></ruby>",
      [below("RUBYTEXT", "TARGET"), absent(r"\(\s*RUBYTEXT")]),
    P("h5-datalist", E5, "<datalist>", "hidden", "<datalist><option>TARGET</option></datalist>", [absent()]),

    # Attributes
    P("at-p-align-center", AT, '<p align="center">', "centred", '<p align="center">TARGET</p>', [center()]),
    P("at-p-align-right", AT, '<p align="right">', "right-aligned", '<p align="right">TARGET</p>', [right()]),
    P("at-div-align-center", AT, '<div align="center">', "centred", '<div align="center">TARGET</div>', [center()]),
    P("at-table-align", AT, '<table align="center">', "table centred",
      '<table align="center" border="1"><tr><td>TARGET</td></tr></table>', [center()]),
    P("at-table-width-pct", AT, '<table width="100%">', "table fills the line",
      '<table width="100%"><tr><td>TARGET</td><td>CELLB</td></tr></table>',
      [{"t": "gap", "a": "TARGET", "b": "CELLB", "min": 2.0}]),
    P("at-table-width-px", AT, '<table width="480">', "table 480px (5in) wide",
      '<table width="480"><tr><td>TARGET</td><td>CELLB</td></tr></table>',
      [{"t": "gap", "a": "TARGET", "b": "CELLB", "min": 1.3}]),
    P("at-td-width", AT, '<td width="300">', "cell 300px wide",
      '<table><tr><td width="300">TARGET</td><td>CELLB</td></tr></table>',
      [{"t": "gap", "a": "TARGET", "b": "CELLB", "min": 2.0}]),
    P("at-td-height", AT, '<td height="120">', "cell 120px tall",
      '<table><tr><td height="120">TARGET</td></tr></table>', [below("TARGET", "AFTER", 0.5)]),
    P("at-td-align", AT, '<td align="right">', "cell text right-aligned",
      '<table width="100%"><tr><td align="right">TARGET</td></tr></table>', [right()]),
    P("at-td-valign", AT, '<td valign="bottom|top">', "bottom cell text sits lower than top cell text",
      '<table><tr><td height="120" valign="bottom">TARGET</td><td height="120" valign="top">CELLB</td></tr></table>',
      [below("CELLB", "TARGET", 0.7)]),
    P("at-td-nowrap", AT, '<td nowrap>', "no wrapping in a narrow table",
      '<table style="width:1.2in"><tr><td nowrap="nowrap">TARGET one two three four LASTW</td></tr></table>',
      [{"t": "same_line", "a": "TARGET", "b": "LASTW"}]),
    P("at-table-bgcolor", AT, '<table bgcolor>', "red background",
      '<table bgcolor="#ff0000"><tr><td>TARGET</td></tr></table>', [bg("#ff0000")]),
    P("at-tr-bgcolor", AT, '<tr bgcolor>', "red background", '<table><tr bgcolor="#ff0000"><td>TARGET</td></tr></table>',
      [bg("#ff0000")]),
    P("at-td-bgcolor", AT, '<td bgcolor>', "red background", '<table><tr><td bgcolor="#ff0000">TARGET</td></tr></table>',
      [bg("#ff0000")]),
    P("at-td-background", AT, '<td background>', "image tiled behind the cell",
      f'<table><tr><td background="{IMG}" width="200" height="100">TARGET</td></tr></table>', [red_img()]),
    P("at-table-border", AT, '<table border="1">', "cell borders drawn",
      '<table border="1"><tr><td>TARGET</td></tr></table>', [{"t": "vline_left", "word": "TARGET"}]),
    P("at-cellpadding", AT, '<table cellpadding="24">', "text 24px inside the cell",
      '<table border="1" cellpadding="24"><tr><td>TARGET</td></tr></table>', [indent(0.24)]),
    P("at-cellspacing", AT, '<table cellspacing="24">', "cells 24px apart",
      '<table border="1" cellspacing="24"><tr><td>TARGET</td></tr></table>', [indent(0.24)]),
    P("at-colspan", AT, '<td colspan="2">', "red cell spans both columns",
      '<table><tr><td colspan="2" style="background-color:#ff0000">TARGET</td></tr>'
      "<tr><td>CELLA</td><td>CELLBBBBBBBB</td></tr></table>",
      [{"t": "pixel_at", "x_of": "CELLB+", "y_of": "TARGET", "color": "#ff0000"}]),
    P("at-rowspan", AT, '<td rowspan="2">', "red cell spans both rows",
      '<table><tr><td rowspan="2" style="background-color:#ff0000; vertical-align:top">TARGET</td><td>CELLA</td></tr>'
      "<tr><td>CELLB</td></tr></table>", [{"t": "pixel_at", "x_of": "TARGET", "y_of": "CELLB", "color": "#ff0000"}]),
    P("at-caption-align", AT, '<caption align="bottom">', "caption below the table",
      '<table border="1"><caption align="bottom">TARGET</caption><tr><td>CELLB</td></tr></table>',
      [below("CELLB", "TARGET")]),
    P("at-table-rules", AT, '<table rules="all" frame="void">', "rule between the cells, none outside",
      '<table rules="all" frame="void" cellpadding="6"><tr><td>TARGET</td><td>CELLB</td></tr></table>',
      [{"t": "ink_between", "a": "TARGET", "b": "CELLB", "gap": 0, "min": 0.01}]),
    P("at-ol-type", AT, '<ol type="a|A|i|I">', "markers a. A. i. I.",
      '<ol type="a"><li>TA</li></ol><ol type="A"><li>TB</li></ol><ol type="i"><li>TC</li></ol>'
      '<ol type="I"><li>TD</li></ol>',
      [present(r"\ba\.\s*TA\b"), present(r"\bA\.\s*TB\b"), present(r"\bi\.\s*TC\b"), present(r"\bI\.\s*TD\b")]),
    P("at-ol-start", AT, '<ol start="5">', "first item numbered 5", '<ol start="5"><li>TARGET</li></ol>',
      [present(r"5\.\s*TARGET")]),
    P("at-ol-reversed", AT, "<ol reversed> (HTML5)", "counts down: 2, 1",
      '<ol reversed="reversed"><li>TARGET</li><li>SECOND</li></ol>', [present(r"2\.\s*TARGET")]),
    P("at-li-value", AT, '<li value="7">', "item numbered 7", '<ol><li value="7">TARGET</li></ol>',
      [present(r"7\.\s*TARGET")]),
    P("at-ul-type-square", AT, '<ul type="square">', "square bullet",
      '<ul type="square" style="font-size:36pt"><li>TARGET</li></ul>',
      [{"t": "marker_fill", "word": "TARGET", "min": 0.88}]),
    P("at-ul-type-circle", AT, '<ul type="circle">', "hollow circle bullet",
      '<ul type="circle" style="font-size:36pt"><li>TARGET</li></ul>',
      [{"t": "marker_fill", "word": "TARGET", "max": 0.6}]),
    P("at-img-size", AT, '<img width="192" height="48">', "image scaled to 192 x 48 px",
      f'<img src="{IMG}" width="192" height="48"/>', [red_img(w=[0.9, 1.1], h=[0.2, 0.3])]),
    P("at-img-alt", AT, "<img alt> (missing image)", "alt text shown in place of the image",
      '<img src="{{ASSETS}}/no-such-image.png" alt="TARGET"/>', [present()]),
    P("at-img-align", AT, '<img align="right">', "image floats to the right margin",
      f'<img src="{IMG}" align="right" width="96" height="96"/>', [red_img(left=[7.4, 7.6])]),
    P("at-img-hspace", AT, '<img hspace="48">', "48px space beside the image",
      f'<br/><img src="{IMG}" hspace="48" width="96" height="96"/>', [red_img(left=[0.95, 1.1])]),
    P("at-img-vspace", AT, '<img vspace="48">', "48px space above the image",
      f'<br/><img src="{IMG}" vspace="48" width="96" height="96"/>', [red_img(rel_top=[0.6, 1.0])]),
    P("at-img-border", AT, '<img border="4">', "4px black border round the image",
      f'<img src="{IMG}" border="4" width="96" height="96"/>',
      [{"t": "ink_box", "color": "#000000", "tol": 60, "w": [1.0, 1.15], "h": [1.0, 1.15]}], bare=True),
    P("at-hr-width", AT, '<hr width="50%" align="left">', "rule half the line, at the left",
      '<hr width="50%" align="left"/>', [{"t": "ink_box", "color": "ink", "w": [3.3, 4.1], "left": [0.4, 0.65]}],
      bare=True),
    P("at-hr-size", AT, '<hr size="10">', "rule 10px thick", '<hr size="10"/>',
      [{"t": "ink_box", "color": "ink", "h": [0.08, 0.16]}], bare=True),
    P("at-br-clear", AT, '<br clear="all">', "next line starts below the floated image",
      f'<img src="{IMG}" align="left" width="96" height="96"/>BEFORE<br clear="all"/>TARGET',
      [below("BEFORE", "TARGET", 0.85)], bare=True),
    P("at-dir-rtl", AT, '<p dir="rtl">', "paragraph aligned right", '<p dir="rtl">TARGET</p>', [right()]),
    P("at-hidden", AT, "hidden (HTML5)", "not rendered", '<span hidden="hidden">TARGET</span>', [absent()]),
    P("at-style", AT, "style attribute", "inline CSS applies", '<span style="color:#ff0000">TARGET</span>',
      [color("#ff0000")]),

    # Form controls
    P("fc-form", FC, "<form>", "block, content shown", '<form action="https://example.com/"><div>TARGET</div></form>',
      [BLOCK, present()]),
    P("fc-text", FC, '<input type="text">', "box with the value in it", '<input type="text" value="TARGET"/>',
      [present(), boxed()]),
    P("fc-password", FC, '<input type="password">', "box; value not shown as plain text",
      '<input type="password" value="TARGET"/>', [absent(), widget(0.5)]),
    P("fc-checkbox", FC, '<input type="checkbox"> (and checked)', "a box; the checked one shows a mark",
      '<input type="checkbox"/> MID <input type="checkbox" checked="checked"/>',
      [widget(0.08, "BEFORE", "MID"), {"t": "ink_more", "a": "BEFORE", "b": "MID", "c": "AFTER", "ratio": 1.15}]),
    P("fc-radio", FC, '<input type="radio"> (and checked)', "a circle; the checked one shows a dot",
      '<input type="radio" name="r"/> MID <input type="radio" name="r" checked="checked"/>',
      [widget(0.08, "BEFORE", "MID"), {"t": "ink_more", "a": "BEFORE", "b": "MID", "c": "AFTER", "ratio": 1.15}]),
    *[P(f"fc-{t}", FC, f'<input type="{t}">', "button with the value as label",
        f'<input type="{t}" value="TARGET"/>', [present(), boxed()]) for t in ("submit", "reset", "button")],
    P("fc-image", FC, '<input type="image">', "the image; alt text hidden",
      f'<input type="image" src="{IMG}" alt="TARGET" width="96" height="96"/>', [red_img(), absent()]),
    P("fc-hidden", FC, '<input type="hidden">', "nothing rendered, no space taken",
      '<input type="hidden" value="TARGET"/>', [absent(), {"t": "gap", "a": "BEFORE", "b": "AFTER", "max": 0.2}]),
    P("fc-file", FC, '<input type="file">', "a file chooser box", '<input type="file"/>', [widget(0.4)]),
] + [
    P(f"fc-{t}", FC, f'<input type="{t}"> (HTML5)', "box with the value in it",
      f'<input type="{t}" value="{v}"/>', [text_has(v), boxed(re.escape(v))])
    for t, v in (("email", "a@b.example"), ("url", "https://example.com/"), ("tel", "5550100"), ("search", "TARGET"),
                 ("number", "12345"), ("date", "2026-12-06"), ("time", "12:30"), ("datetime-local", "2026-12-06T12:30"),
                 ("month", "2026-12"), ("week", "2026-W49"))
] + [
    P("fc-range", FC, '<input type="range"> (HTML5)', "a slider", '<input type="range" value="70"/>', [widget(0.5)]),
    P("fc-color", FC, '<input type="color"> (HTML5)', "a red swatch", '<input type="color" value="#ff0000"/>',
      [{"t": "ink_box", "color": "#ff0000", "tol": 50, "w": [0.1, 1.0]}]),
    P("fc-select", FC, "<select>", "box showing the first option only",
      "<select><option>TARGET</option><option>OTHER</option></select>", [present(), absent("OTHER"), boxed()]),
    P("fc-select-multiple", FC, '<select multiple size="3">', "list box showing every option",
      '<select multiple="multiple" size="3"><option>TARGET</option><option>OTHER</option></select>',
      [present(), present("OTHER"), boxed()]),
    P("fc-option-selected", FC, "<option selected>", "the selected option shown",
      '<select><option>OTHER</option><option selected="selected">TARGET</option></select>',
      [present(), absent("OTHER")]),
    P("fc-optgroup", FC, "<optgroup label>", "group label and option in a list box",
      '<select size="3"><optgroup label="GROUPLBL"><option>TARGET</option></optgroup></select>',
      [present(), present("GROUPLBL")]),
    P("fc-textarea", FC, "<textarea>", "box with the text", '<textarea rows="3" cols="20">TARGET</textarea>',
      [present(), boxed()]),
    P("fc-button-element", FC, "<button>", "button with the content as label", '<button type="button">TARGET</button>',
      [present(), boxed()]),
    P("fc-fieldset", FC, "<fieldset> / <legend>", "border round the content, legend shown",
      "<fieldset><legend>LEGENDW</legend><div>TARGET</div></fieldset>", [present("LEGENDW"), {"t": "vline_left", "word": "TARGET"}],
      bare=True),
    P("fc-label", FC, "<label>", "inline text", "<label>TARGET</label>", [INLINE, present()]),
    P("fc-placeholder", FC, "placeholder (HTML5)", "placeholder text shown in the empty box",
      '<input type="text" placeholder="TARGET"/>', [present()]),
    P("fc-size", FC, '<input size="40">', "box about 40 characters wide", '<input type="text" size="40"/>',
      [widget(2.0)]),
]

# Interactive PDF fields are reported for every form control, without counting towards its status.
for _p in PROBES:
    if _p["area"] == FC and _p["id"] != "fc-form":
        _p["checks"].append(ACROFORM)

# ---- entities -----------------------------------------------------------------------------------------
INVISIBLE = {"nbsp", "ensp", "emsp", "thinsp", "zwnj", "zwj", "lrm", "rlm", "shy"}


def ent_check(name, ch):
    if name in INVISIBLE:
        return {"t": "text", "re": rf"\[{name}:\s*[^\]&a-z\s]?\s*\]"}
    return {"t": "text", "re": rf"\[{name}:{re.escape(ch)}\]"}


def ent_probe(id_, feature, expects, items):
    body = "".join(f"<div>[{n}:&{n};]</div>" for n, _ in items)
    return P(id_, EN, feature, expects, body, [ent_check(n, c) for n, c in items], bare=True, entity=True)


names = sorted(name2codepoint.items(), key=lambda kv: kv[1])
latin1 = [(n, chr(c)) for n, c in names if 160 <= c <= 255]
special = [(n, chr(c)) for n, c in names if c < 160 or (256 <= c < 0x391) or (0x2000 <= c < 0x2100 and n in (
    "ensp", "emsp", "thinsp", "zwnj", "zwj", "lrm", "rlm", "ndash", "mdash", "lsquo", "rsquo", "sbquo", "ldquo",
    "rdquo", "bdquo", "dagger", "Dagger", "permil", "lsaquo", "rsaquo", "euro"))] + [("apos", "'")]
used = {n for n, _ in latin1 + special}
symbols = [(n, chr(c)) for n, c in names if n not in used]
assert len(latin1) + len(special) + len(symbols) == 253, (len(latin1), len(special), len(symbols))


def chunks(xs, k):
    n = -(-len(xs) // k)
    size_ = -(-len(xs) // n)
    return [xs[i:i + size_] for i in range(0, len(xs), size_)]


for i, part in enumerate(chunks(latin1, 32), 1):
    PROBES.append(ent_probe(f"en-latin1-{i}", f"HTML 4 Latin-1 entities ({part[0][0]} … {part[-1][0]})",
                            "each named entity becomes its character", part))
PROBES.append(ent_probe("en-special", "HTML 4 special entities + &apos; (quot … euro)",
                        "each named entity becomes its character", special))
for i, part in enumerate(chunks(symbols, 32), 1):
    PROBES.append(ent_probe(f"en-symbols-{i}", f"HTML 4 symbol and Greek entities ({part[0][0]} … {part[-1][0]})",
                            "each named entity becomes its character", part))
PROBES += [
    ent_probe("en-html5-only", "HTML5-only named entities", "each becomes its character (not in HTML 4 or XHTML 1)",
              [("check", "✓"), ("cross", "✗"), ("star", "☆"), ("bigstar", "★"),
               ("phone", "☎"), ("female", "♀"), ("male", "♂"), ("dollar", "$"), ("comma", ","),
               ("lbrack", "["), ("copysr", "℗"), ("hyphen", "‐")]),
    P("en-numeric", EN, "Numeric references (&#169; &#x20AC; &#X20AC; &#00169;)", "decimal, hex, upper-case X, "
      "leading zeros all resolve",
      "<div>[dec:&#169;]</div><div>[hex:&#x20AC;]</div><div>[HEX:&#X20AC;]</div><div>[zeros:&#00169;]</div>",
      [text_has("[dec:©]"), text_has("[hex:€]"), text_has("[HEX:€]"), text_has("[zeros:©]")],
      bare=True, entity=True),
    P("en-astral", EN, "Astral reference (&#x1F600;)", "resolves (the glyph may be missing from the font)",
      "<div>[astral:&#x1F600;]</div>", [present(r"\[astral:[^\]&#]{0,2}\]")], bare=True, entity=True),
    P("en-c1", EN, "C1 reference &#150;", "HTML maps it to an en dash (XML would give U+0096)",
      "<div>[c1:&#150;]</div>", [text_has("[c1:–]")], bare=True, entity=True),
    P("en-nosemi", EN, "Entity without semicolon (&copy 2026)", "HTML parsers still resolve it",
      "<div>[nosemi:&copy 2026]</div>", [text_has("[nosemi:© 2026]")], bare=True, entity=True),
    P("en-bare-amp", EN, "Bare ampersand (AT&T)", "kept as text", "<div>[bare:AT&T]</div>", [text_has("[bare:AT&T]")],
      bare=True, entity=True),
    P("en-unknown", EN, "Unknown named entity (&bogus;)", "kept as literal text", "<div>[unknown:&bogus;]</div>",
      [text_has("[unknown:&bogus;]")], bare=True, entity=True),
    P("en-nul", EN, "&#0;", "replaced (U+FFFD) or dropped, document still renders", "<div>[nul:&#0;]</div>",
      [present(r"\[nul:[^\]&#]{0,2}\]")], bare=True, entity=True),
    P("en-surrogate", EN, "Lone surrogate &#xD800;", "replaced (U+FFFD) or dropped, document still renders",
      "<div>[sur:&#xD800;]</div>", [present(r"\[sur:[^\]&#]{0,2}\]")], bare=True, entity=True),
]

# ---- probes that need their own document ---------------------------------------------------------------
DOCS = [
    P("el-title", EH, "<title>", "not drawn; becomes the PDF Title", "TARGETX",
      [absent("TITLEWORD"), {"t": "info", "field": "Title", "re": "TITLEWORD"}],
      head="<title>TITLEWORD document</title>"),
    P("el-meta", EH, "<meta name=author|subject|keywords>", "copied to the PDF document info",
      "TARGET", [{"t": "info", "field": "Author", "re": "MetaAuthor"}, {"t": "info", "field": "Subject", "re": "MetaSubject"},
                 {"t": "info", "field": "Keywords", "re": "MetaKeywords"}],
      head='<meta name="author" content="MetaAuthor"/><meta name="subject" content="MetaSubject"/>'
           '<meta name="keywords" content="MetaKeywords"/>'),
    P("el-link", EH, '<link rel="stylesheet">', "external stylesheet applies (static resource matrix.css)",
      '<span class="lnk">TARGET</span>', [color("#ff0000")],
      head='<link rel="stylesheet" type="text/css" href="{{ASSETS}}/matrix.css"/>'),
    P("el-base", EH, "<base href>", "relative image URL resolved against it",
      '<img src="sample.png" width="96" height="96"/>', [red_img()], head='<base href="{{ASSETS}}/"/>'),
    P("el-body-margin", EH, "<body> default margin", "8px margin round the page content", "TARGET",
      [{"t": "abs", "word": "CTRL", "left": [0.56, 0.62]}], reset=False),
    P("at-body-colors", AT, '<body bgcolor text link>', "yellow page, red text, green links",
      '<a href="https://example.com/">LINKW</a>', [bg("#ffff00", "CTRL"), color("#ff0000", "BEFORE"),
                                                   color("#00ff00", "LINKW", 110)],
      body_attrs='bgcolor="#ffff00" text="#ff0000" link="#00ff00"'),
    P("at-body-background", AT, '<body background>', "image tiled over the page", "TARGET",
      [red_img(w=[3, 9])], body_attrs=f'background="{IMG}"'),
]

DOC_STYLE = (".c { color: #ff0000; } .lab { font-family: monospace; font-size: 8pt; color: #666666; } "
             "@page { size: letter; margin: 0.5in; } body { margin: 0; }")
DOC_BODY = ('<div class="lab">PROBE {id}</div><div>CTRL control</div>'
            '<p class="c">TARGET <b>BOLDW</b> [copy:&copy;]</p>'
            '<table bgcolor="#00ff00"><tr><td>BGCELL</td></tr></table><p><input type="text" value="INPUTVAL"/></p>')
# The <input value> check is reported but not counted: Salesforce never draws input values (first org run,
# 2026-12-06), so counting it made every doctype read Partial. fc-text scores inputs on their own.
DOC_CHECKS = [present(), color("#ff0000"), font("Bold", "BOLDW"), text_has("[copy:\u00a9]"), bg("#00ff00", "BGCELL"),
              dict(present("INPUTVAL"), info=True)]
XS = '<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Strict//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-strict.dtd">'
XT = ('<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" '
      '"http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">')
NS = ' xmlns="http://www.w3.org/1999/xhtml"'


def std_doc(prolog, html_attrs="", style=DOC_STYLE, body=DOC_BODY):
    return (f'{prolog}<html{html_attrs}><head><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"/>'
            f'<style type="text/css">{style}</style></head><body>{body}</body></html>')


DOCTYPES = [
    ("dt-none", "No doctype, no namespace", std_doc("")),
    ("dt-html5", "<!DOCTYPE html>", std_doc("<!DOCTYPE html>\n")),
    ("dt-html401-strict", "HTML 4.01 Strict doctype",
     std_doc('<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01//EN" "http://www.w3.org/TR/html4/strict.dtd">\n')),
    ("dt-html401-trans", "HTML 4.01 Transitional doctype",
     std_doc('<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN" "http://www.w3.org/TR/html4/loose.dtd">\n')),
    ("dt-html32", "HTML 3.2 doctype", std_doc('<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 3.2 Final//EN">\n')),
    ("dt-xhtml1-strict", "XHTML 1.0 Strict doctype + namespace", std_doc(XS + "\n", NS)),
    ("dt-xhtml1-trans", "XHTML 1.0 Transitional doctype + namespace", std_doc(XT + "\n", NS)),
    ("dt-xhtml11", "XHTML 1.1 doctype + namespace",
     std_doc('<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">\n', NS)),
    ("dt-xmlns-only", "XHTML namespace, no doctype", std_doc("", NS)),
    ("dt-xml-decl", "XML declaration + XHTML 1.0 Strict",
     std_doc('<?xml version="1.0" encoding="UTF-8"?>\n' + XS + "\n", NS)),
    ("dt-foreign-ns", "Non-XHTML default namespace", std_doc("", ' xmlns="http://example.com/not-xhtml"')),
    ("dt-uppercase", "Upper-case tags and attributes",
     std_doc("", "", DOC_STYLE, '<DIV CLASS="lab">PROBE {id}</DIV><DIV>CTRL control</DIV>'
             '<P CLASS="c">TARGET <B>BOLDW</B> [copy:&copy;]</P><TABLE BGCOLOR="#00ff00"><TR><TD>BGCELL</TD></TR></TABLE>'
             '<P><INPUT TYPE="text" VALUE="INPUTVAL"/></P>').replace("<html", "<HTML").replace("</html>", "</HTML>")
     .replace("<body>", "<BODY>").replace("</body>", "</BODY>")),
    ("dt-html-syntax", "HTML-only syntax: unquoted attributes, unclosed <p>, <br> without slash",
     std_doc("", "", DOC_STYLE, '<div class=lab>PROBE {id}</div><div>CTRL control</div>'
             '<p class=c>TARGET <b>BOLDW</b> [copy:&copy;]<br><table bgcolor=#00ff00><tr><td>BGCELL</table>'
             '<p><input type=text value=INPUTVAL>')),
    ("dt-fragment", "Fragment: no <html>, <head> or <body>",
     f'<style type="text/css">{DOC_STYLE}</style>' + DOC_BODY),
    ("dt-internal-subset", "Doctype with an internal subset declaring an entity",
     std_doc('<!DOCTYPE html [<!ENTITY custom "CUSTOMENT">]>\n', "", DOC_STYLE,
             DOC_BODY.replace("</p>", " &custom;</p>"))),
    ("dt-cdata-style", "XHTML <style> wrapped in CDATA",
     std_doc(XS + "\n", NS, "/*<![CDATA[*/ " + DOC_STYLE + " /*]]>*/")),
]
for id_, feature, doc in DOCTYPES:
    checks = list(DOC_CHECKS) + ([present("CUSTOMENT")] if id_ == "dt-internal-subset" else [])
    DOCS.append(P(id_, DT, feature, "rendered; a CSS class rule, <b>, &copy; and <table bgcolor> all work (input value reported only)", None, checks,
                  raw=doc.replace("{id}", id_)))

DOCS.append(P("el-frameset", EH, "<frameset> / <frame> / <noframes>", "noframes content rendered",
              None, [present()],
              raw='<html><head><style type="text/css">' + DOC_STYLE + '</style></head><frameset cols="50%,50%">'
                  '<frame src="about:blank"/><frame src="about:blank"/><noframes><body>'
                  '<div class="lab">PROBE el-frameset</div><div>CTRL control</div>TARGET</body></noframes>'
                  '</frameset></html>'))

# ---- writing ------------------------------------------------------------------------------------------
STYLE = ("@page { size: letter; margin: 0.5in; } {reset}"
         ".lab { font-family: monospace; font-size: 8pt; color: #666666; white-space: nowrap; margin-bottom: 0.1in; } "
         ".ctl { margin-bottom: 0.15in; } .brk { page-break-before: always; } "
         '.ent { font-family: "Arial Unicode MS"; font-size: 9pt; }')


def head(extra="", reset=True):
    return ('<html><head><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"/>'
            f'<style type="text/css">{STYLE.replace("{reset}", "body { margin: 0; } " if reset else "")}</style>'
            f"{extra}</head>")


def page(p, first):
    slot = p["html"] if p.get("bare") else f'BEFORE {p["html"]} AFTER'
    cls = ' class="slot ent"' if p.get("entity") else ' class="slot"'
    return (f'<!--probe:{p["id"]}--><div class="pg{"" if first else " brk"}">'
            f'<div class="lab">PROBE {p["id"]} {H.escape(p["feature"], quote=False)}</div>'
            f'<div class="ctl">CTRL control</div><div{cls}>{slot}</div></div><!--/probe:{p["id"]}-->')


def meta(title, notes, probes):
    return {"title": title, "notes": notes, "render_pages": max(1, len(probes)),
            "matrix": {"probes": [{k: p[k] for k in ("id", "area", "feature", "expects", "checks")} for p in probes]}}


def write(name, m, body):
    (OUT / f"{name}.html").write_text("<!--topdfcanary\n" + json.dumps(m, indent=1, ensure_ascii=False) + "\n-->\n"
                                      + body + "\n", encoding="utf-8")


def slug(area):
    return {E4: "html4", ET: "tables", E5: "html5", AT: "attributes", FC: "forms", EN: "entities"}[area]


def main():
    ids = [p["id"] for p in PROBES + DOCS]
    assert len(ids) == len(set(ids)), "duplicate probe id"
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    areas: dict[str, list] = {}
    for p in PROBES:
        areas.setdefault(p["area"], []).append(p)
    n_files = 0
    for area, ps in areas.items():
        for i, part in enumerate(chunks(ps, PER_FILE), 1):
            body = head() + "<body>" + "".join(page(p, j == 0) for j, p in enumerate(part)) + "</body></html>"
            write(f"{slug(area)}-{i:02d}", meta(f"Matrix: {area} ({i})",
                                               "Support matrix group; " + ", ".join(p["feature"] for p in part), part), body)
            n_files += 1
    for p in DOCS:
        if p.get("raw"):
            body = p["raw"]
        else:
            attrs = (" " + p["body_attrs"]) if p.get("body_attrs") else ""
            body = (head(p.get("head", ""), p.get("reset", True)) + f"<body{attrs}>" + page(p, True)[len(f'<!--probe:{p["id"]}-->'):]
                    .rsplit("<!--/probe:", 1)[0] + "</body></html>")
        write(f"doc-{p['id']}", meta(f"Matrix: {p['feature']}", f"Support matrix, own document ({p['area']})", [p]), body)
        n_files += 1
    print(f"{len(ids)} probes in {n_files} files written to {OUT}")


if __name__ == "__main__":
    main()
