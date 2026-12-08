# HTML / XHTML support matrix

Org: Winter '27 Patch 14.3 / 264.14.3 (API 68.0, instance USA1044)

211 features: 115 Supported, 19 Partial, 77 Ignored.

Supported = every check passes; Partial = some do; Ignored = renders, but none do (usually shown as plain text); Error = Blob.toPdf() fails on it alone; Inconclusive = its page went missing.

## Summary by area

| Area | Supported | Partial | Ignored | Error | Inconclusive |
|---|---|---|---|---|---|
| Presentational and global attributes | 19 |  | 23 |  |  |
| Doctype, namespace and parsing | 15 | 1 |  |  |  |
| Elements: document and head | 3 | 1 | 2 |  |  |
| Character entities | 15 | 1 | 1 |  |  |
| Form controls | 3 | 9 | 21 |  |  |
| Elements: HTML 4.01 / XHTML 1.0 | 49 | 2 | 8 |  |  |
| Elements: HTML5 | 5 | 5 | 22 |  |  |
| Elements: tables | 6 |  |  |  |  |

## Presentational and global attributes

| Feature | Status | Expected | Evidence |
|---|---|---|---|
| &lt;p align="center"&gt; | **Supported** | centred | ok: center: TARGET centre +0.00 in from page centre |
| &lt;p align="right"&gt; | **Supported** | right-aligned | ok: right: TARGET right edge 0.00 in from the right margin |
| &lt;div align="center"&gt; | **Supported** | centred | ok: center: TARGET centre +0.00 in from page centre |
| &lt;table align="center"&gt; | **Supported** | table centred | ok: center: TARGET centre -0.00 in from page centre |
| &lt;table width="100%"&gt; | **Supported** | table fills the line | ok: gap: gap TARGET..CELLB 3.47 in |
| &lt;table width="480"&gt; | **Supported** | table 480px (5in) wide | ok: gap: gap TARGET..CELLB 2.09 in |
| &lt;td width="300"&gt; | **Supported** | cell 300px wide | ok: gap: gap TARGET..CELLB 2.51 in |
| &lt;td height="120"&gt; | **Supported** | cell 120px tall | ok: dy: dy 0.74 in |
| &lt;td align="right"&gt; | **Supported** | cell text right-aligned | ok: right: TARGET right edge 0.03 in from the right margin |
| &lt;td valign="bottom/top"&gt; | **Supported** | bottom cell text sits lower than top cell text | ok: dy: dy 1.04 in |
| &lt;td nowrap&gt; | **Ignored** | no wrapping in a narrow table | no: same_line: TARGET y 1.31-1.46, LASTW y 1.68-1.83 |
| &lt;table bgcolor&gt; | **Supported** | red background | ok: bg: 0.81 of TARGET box is #ff0000 |
| &lt;tr bgcolor&gt; | **Ignored** | red background | no: bg: 0.00 of TARGET box is #ff0000 |
| &lt;td bgcolor&gt; | **Supported** | red background | ok: bg: 0.75 of TARGET box is #ff0000 |
| &lt;td background&gt; | **Supported** | image tiled behind the cell | ok: ink_box: #dc2828 box x 0.52-2.63, y 1.26-2.31 (2.11 x 1.05 in) |
| &lt;table border="1"&gt; | **Supported** | cell borders drawn | ok: vline_left: best column 1.00 inked left of TARGET |
| &lt;table cellpadding="24"&gt; | **Supported** | text 24px inside the cell | ok: dx: TARGET indent 0.29 in |
| &lt;table cellspacing="24"&gt; | **Supported** | cells 24px apart | ok: dx: TARGET indent 0.28 in |
| &lt;td colspan="2"&gt; | **Supported** | red cell spans both columns | ok: pixel_at: pixel = #ff0000 (want #ff0000) |
| &lt;td rowspan="2"&gt; | **Supported** | red cell spans both rows | ok: pixel_at: pixel = #ff0000 (want #ff0000) |
| &lt;caption align="bottom"&gt; | **Ignored** | caption below the table | no: dy: dy -0.24 in |
| &lt;table rules="all" frame="void"&gt; | **Ignored** | rule between the cells, none outside | no: ink_between: 0.000 inked over a 0.15 in gap TARGET..CELLB |
| &lt;ol type="a/A/i/I"&gt; | **Ignored** | markers a. A. i. I. | no: text: /\ba\.\s*TA\b/ not found; no: text: /\bA\.\s*TB\b/ not found; no: text: /\bi\.\s*TC\b/ not found; no: text: /\bI\.\s*TD\b/ not found |
| &lt;ol start="5"&gt; | **Ignored** | first item numbered 5 | no: text: /5\.\s*TARGET/ not found |
| &lt;ol reversed&gt; (HTML5) | **Ignored** | counts down: 2, 1 | no: text: /2\.\s*TARGET/ not found |
| &lt;li value="7"&gt; | **Ignored** | item numbered 7 | no: text: /7\.\s*TARGET/ not found |
| &lt;ul type="square"&gt; | **Ignored** | square bullet | no: marker_fill: marker 0.19 x 0.19 in, 0.78 filled |
| &lt;ul type="circle"&gt; | **Ignored** | hollow circle bullet | no: marker_fill: marker 0.19 x 0.19 in, 0.78 filled |
| &lt;img width="192" height="48"&gt; | **Ignored** | image scaled to 192 x 48 px | no: ink_box: #dc2828 box x 1.18-1.68, y 1.06-1.56 (0.50 x 0.50 in) |
| &lt;img alt&gt; (missing image) | **Ignored** | alt text shown in place of the image | no: text: /TARGET/ not found |
| &lt;img align="right"&gt; | **Ignored** | image floats to the right margin | no: ink_box: #dc2828 box x 7.00-7.50, y 1.06-1.56 (0.50 x 0.50 in) |
| &lt;img hspace="48"&gt; | **Ignored** | 48px space beside the image | no: ink_box: #dc2828 box x 0.50-1.00, y 1.24-1.74 (0.50 x 0.50 in) |
| &lt;img vspace="48"&gt; | **Ignored** | 48px space above the image | no: ink_box: #dc2828 box x 0.50-1.00, y 1.24-1.74 (0.50 x 0.50 in) |
| &lt;img border="4"&gt; | **Ignored** | 4px black border round the image | no: ink_box: #000000 box x 0.75-1.25, y 1.30-1.81 (0.50 x 0.51 in) |
| &lt;hr width="50%" align="left"&gt; | **Ignored** | rule half the line, at the left | no: ink_box: ink box x 0.50-8.00, y 1.06-1.08 (7.50 x 0.03 in) |
| &lt;hr size="10"&gt; | **Ignored** | rule 10px thick | no: ink_box: ink box x 0.50-8.00, y 1.06-1.08 (7.50 x 0.03 in) |
| &lt;br clear="all"&gt; | **Ignored** | next line starts below the floated image | no: dy: dy 0.19 in |
| &lt;p dir="rtl"&gt; | **Ignored** | paragraph aligned right | no: right: TARGET right edge 6.84 in from the right margin |
| hidden (HTML5) | **Ignored** | not rendered | no: text: /TARGET/ found |
| style attribute | **Supported** | inline CSS applies | ok: color: TARGET ink #ff0000 (want #ff0000) |
| &lt;body background&gt; | **Ignored** | image tiled over the page | no: ink_box: no #dc2828 ink |
| &lt;body bgcolor text link&gt; | **Ignored** | yellow page, red text, green links | no: bg: 0.00 of CTRL box is #ffff00; no: color: BEFORE ink #000000 (want #ff0000); no: color: LINKW ink #0000ff (want #00ff00) |

## Doctype, namespace and parsing

| Feature | Status | Expected | Evidence |
|---|---|---|---|
| XHTML &lt;style&gt; wrapped in CDATA | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| Non-XHTML default namespace | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| Fragment: no &lt;html&gt;, &lt;head&gt; or &lt;body&gt; | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| HTML-only syntax: unquoted attributes, unclosed &lt;p&gt;, &lt;br&gt; without slash | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.81 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| HTML 3.2 doctype | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| HTML 4.01 Strict doctype | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| HTML 4.01 Transitional doctype | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| &lt;!DOCTYPE html&gt; | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| Doctype with an internal subset declaring an entity | **Partial** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | no: color: TARGET ink #000000 (want #ff0000); info: text: /INPUTVAL/ not found; no: text: /CUSTOMENT/ not found |
| No doctype, no namespace | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| Upper-case tags and attributes | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| XHTML 1.0 Strict doctype + namespace | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| XHTML 1.0 Transitional doctype + namespace | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| XHTML 1.1 doctype + namespace | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| XML declaration + XHTML 1.0 Strict | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |
| XHTML namespace, no doctype | **Supported** | rendered; a CSS class rule, &lt;b&gt;, &copy; and &lt;table bgcolor&gt; all work (input value reported only) | ok: text: /TARGET/ found; ok: color: TARGET ink #ff0000 (want #ff0000); ok: font: BOLDW in Times-Bold (want /Bold/); ok: text: /\[copy:©\]/ found; ok: bg: 0.82 of BGCELL box is #00ff00; info: text: /INPUTVAL/ not found |

## Elements: document and head

| Feature | Status | Expected | Evidence |
|---|---|---|---|
| &lt;base href&gt; | **Ignored** | relative image URL resolved against it | no: ink_box: no #dc2828 ink |
| &lt;body&gt; default margin | **Supported** | 8px margin round the page content | ok: abs: CTRL left edge at 0.58 in |
| &lt;frameset&gt; / &lt;frame&gt; / &lt;noframes&gt; | **Supported** | noframes content rendered | ok: text: /TARGET/ found |
| &lt;link rel="stylesheet"&gt; | **Supported** | external stylesheet applies (static resource matrix.css) | ok: color: TARGET ink #ff0000 (want #ff0000) |
| &lt;meta name=author/subject/keywords&gt; | **Ignored** | copied to the PDF document info | no: info: Author = ''; no: info: Subject = ''; no: info: Keywords = '' |
| &lt;title&gt; | **Partial** | not drawn; becomes the PDF Title | no: info: Title = '' |

## Character entities

| Feature | Status | Expected | Evidence |
|---|---|---|---|
| HTML 4 Latin-1 entities (nbsp … iquest) | **Supported** | each named entity becomes its character | ok: text: /\[nbsp:\s*[^\]&a-z\s]?\s*\]/ found; ok: text: /\[iexcl:¡\]/ found; ok: text: /\[cent:¢\]/ found; ok: text: /\[pound:£\]/ found; ok: text: /\[curren:¤\]/ found; ok: text: /\[yen:¥\]/ found; ok: text: /\[brvbar:¦\]/ found; ok: text: /\[sect:§\]/ found |
| HTML 4 Latin-1 entities (Agrave … szlig) | **Supported** | each named entity becomes its character | ok: text: /\[Agrave:À\]/ found; ok: text: /\[Aacute:Á\]/ found; ok: text: /\[Acirc:Â\]/ found; ok: text: /\[Atilde:Ã\]/ found; ok: text: /\[Auml:Ä\]/ found; ok: text: /\[Aring:Å\]/ found; ok: text: /\[AElig:Æ\]/ found; ok: text: /\[Ccedil:Ç\]/ found; ok: text: |
| HTML 4 Latin-1 entities (agrave … yuml) | **Supported** | each named entity becomes its character | ok: text: /\[agrave:à\]/ found; ok: text: /\[aacute:á\]/ found; ok: text: /\[acirc:â\]/ found; ok: text: /\[atilde:ã\]/ found; ok: text: /\[auml:ä\]/ found; ok: text: /\[aring:å\]/ found; ok: text: /\[aelig:æ\]/ found; ok: text: /\[ccedil:ç\]/ found; ok: text: |
| HTML 4 special entities + &apos; (quot … euro) | **Supported** | each named entity becomes its character | ok: text: /\[quot:"\]/ found; ok: text: /\[amp:\&\]/ found; ok: text: /\[lt:&lt;\]/ found; ok: text: /\[gt:&gt;\]/ found; ok: text: /\[OElig:Œ\]/ found; ok: text: /\[oelig:œ\]/ found; ok: text: /\[Scaron:Š\]/ found; ok: text: /\[scaron:š\]/ found; ok: text: /\ |
| HTML 4 symbol and Greek entities (Alpha … eta) | **Supported** | each named entity becomes its character | ok: text: /\[Alpha:Α\]/ found; ok: text: /\[Beta:Β\]/ found; ok: text: /\[Gamma:Γ\]/ found; ok: text: /\[Delta:Δ\]/ found; ok: text: /\[Epsilon:Ε\]/ found; ok: text: /\[Zeta:Ζ\]/ found; ok: text: /\[Eta:Η\]/ found; ok: text: /\[Theta:Θ\]/ found; ok: text: /\[I |
| HTML 4 symbol and Greek entities (theta … trade) | **Supported** | each named entity becomes its character | ok: text: /\[theta:θ\]/ found; ok: text: /\[iota:ι\]/ found; ok: text: /\[kappa:κ\]/ found; ok: text: /\[lambda:λ\]/ found; ok: text: /\[mu:μ\]/ found; ok: text: /\[nu:ν\]/ found; ok: text: /\[xi:ξ\]/ found; ok: text: /\[omicron:ο\]/ found; ok: text: /\[pi:π\] |
| HTML 4 symbol and Greek entities (alefsym … cap) | **Supported** | each named entity becomes its character | ok: text: /\[alefsym:ℵ\]/ found; ok: text: /\[larr:←\]/ found; ok: text: /\[uarr:↑\]/ found; ok: text: /\[rarr:→\]/ found; ok: text: /\[darr:↓\]/ found; ok: text: /\[harr:↔\]/ found; ok: text: /\[crarr:↵\]/ found; ok: text: /\[lArr:⇐\]/ found; ok: text: /\[uAr |
| HTML 4 symbol and Greek entities (cup … diams) | **Partial** | each named entity becomes its character | no: text: /\[lang:〈\]/ not found; no: text: /\[rang:〉\]/ not found |
| HTML5-only named entities | **Supported** | each becomes its character (not in HTML 4 or XHTML 1) | ok: text: /\[check:✓\]/ found; ok: text: /\[cross:✗\]/ found; ok: text: /\[star:☆\]/ found; ok: text: /\[bigstar:★\]/ found; ok: text: /\[phone:☎\]/ found; ok: text: /\[female:♀\]/ found; ok: text: /\[male:♂\]/ found; ok: text: /\[dollar:\$\]/ found; ok: text: |
| Numeric references (&#169; &#x20AC; &#X20AC; &#00169;) | **Supported** | decimal, hex, upper-case X, leading zeros all resolve | ok: text: /\[dec:©\]/ found; ok: text: /\[hex:€\]/ found; ok: text: /\[HEX:€\]/ found; ok: text: /\[zeros:©\]/ found |
| Astral reference (&#x1F600;) | **Supported** | resolves (the glyph may be missing from the font) | ok: text: /\[astral:[^\]&#]{0,2}\]/ found |
| C1 reference &#150; | **Supported** | HTML maps it to an en dash (XML would give U+0096) | ok: text: /\[c1:–\]/ found |
| Entity without semicolon (&copy 2026) | **Supported** | HTML parsers still resolve it | ok: text: /\[nosemi:©\ 2026\]/ found |
| Bare ampersand (AT&T) | **Supported** | kept as text | ok: text: /\[bare:AT\&T\]/ found |
| Unknown named entity (&bogus;) | **Supported** | kept as literal text | ok: text: /\[unknown:\&bogus;\]/ found |
| &#0; | **Ignored** | replaced (U+FFFD) or dropped, document still renders | no: text: /\[nul:[^\]&#]{0,2}\]/ not found |
| Lone surrogate &#xD800; | **Supported** | replaced (U+FFFD) or dropped, document still renders | ok: text: /\[sur:[^\]&#]{0,2}\]/ found |

## Form controls

| Feature | Status | Expected | Evidence |
|---|---|---|---|
| &lt;form&gt; | **Supported** | block, content shown | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.28-1.43; ok: text: /TARGET/ found |
| &lt;input type="text"&gt; | **Ignored** | box with the value in it | no: text: /TARGET/ not found; no: box_around: no word 'TARGET' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="password"&gt; | **Partial** | box; value not shown as plain text | no: ink_between: 0.000 inked over a 0.04 in gap BEFORE..AFTER; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="checkbox"&gt; (and checked) | **Ignored** | a box; the checked one shows a mark | no: ink_between: 0.000 inked over a 0.04 in gap BEFORE..MID; no: ink_more: ink 0.000 then 0.000; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="radio"&gt; (and checked) | **Ignored** | a circle; the checked one shows a dot | no: ink_between: 0.000 inked over a 0.04 in gap BEFORE..MID; no: ink_more: ink 0.000 then 0.000; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="submit"&gt; | **Ignored** | button with the value as label | no: text: /TARGET/ not found; no: box_around: no word 'TARGET' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="reset"&gt; | **Ignored** | button with the value as label | no: text: /TARGET/ not found; no: box_around: no word 'TARGET' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="button"&gt; | **Ignored** | button with the value as label | no: text: /TARGET/ not found; no: box_around: no word 'TARGET' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="image"&gt; | **Partial** | the image; alt text hidden | no: ink_box: no #dc2828 ink; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="hidden"&gt; | **Supported** | nothing rendered, no space taken | ok: text: /TARGET/ not found; ok: gap: gap BEFORE..AFTER 0.04 in; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="file"&gt; | **Ignored** | a file chooser box | no: ink_between: 0.000 inked over a 0.04 in gap BEFORE..AFTER; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="email"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /a@b\.example/ not found; no: box_around: no word 'a@b\\.example' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="url"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /https://example\.com// not found; no: box_around: no word 'https://example\\.com/' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="tel"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /5550100/ not found; no: box_around: no word '5550100' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="search"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /TARGET/ not found; no: box_around: no word 'TARGET' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="number"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /12345/ not found; no: box_around: no word '12345' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="date"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /2026\-12\-06/ not found; no: box_around: no word '2026\\-12\\-06' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="time"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /12:30/ not found; no: box_around: no word '12:30' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="datetime-local"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /2026\-12\-06T12:30/ not found; no: box_around: no word '2026\\-12\\-06T12:30' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="month"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /2026\-12/ not found; no: box_around: no word '2026\\-12' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="week"&gt; (HTML5) | **Ignored** | box with the value in it | no: text: /2026\-W49/ not found; no: box_around: no word '2026\\-W49' on the page; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="range"&gt; (HTML5) | **Ignored** | a slider | no: ink_between: 0.000 inked over a 0.04 in gap BEFORE..AFTER; info: acroform: 0 interactive form field(s) on the page |
| &lt;input type="color"&gt; (HTML5) | **Ignored** | a red swatch | no: ink_box: no #ff0000 ink; info: acroform: 0 interactive form field(s) on the page |
| &lt;select&gt; | **Partial** | box showing the first option only | no: text: /OTHER/ found; no: box_around: 0.000 of the area round TARGET inked (text excluded); info: acroform: 0 interactive form field(s) on the page |
| &lt;select multiple size="3"&gt; | **Partial** | list box showing every option | no: box_around: 0.000 of the area round TARGET inked (text excluded); info: acroform: 0 interactive form field(s) on the page |
| &lt;option selected&gt; | **Partial** | the selected option shown | no: text: /OTHER/ found; info: acroform: 0 interactive form field(s) on the page |
| &lt;optgroup label&gt; | **Partial** | group label and option in a list box | no: text: /GROUPLBL/ not found; info: acroform: 0 interactive form field(s) on the page |
| &lt;textarea&gt; | **Partial** | box with the text | no: box_around: 0.000 of the area round TARGET inked (text excluded); info: acroform: 0 interactive form field(s) on the page |
| &lt;button&gt; | **Partial** | button with the content as label | no: box_around: 0.000 of the area round TARGET inked (text excluded); info: acroform: 0 interactive form field(s) on the page |
| &lt;fieldset&gt; / &lt;legend&gt; | **Partial** | border round the content, legend shown | no: vline_left: best column 0.00 inked left of TARGET; info: acroform: 0 interactive form field(s) on the page |
| &lt;label&gt; | **Supported** | inline text | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: text: /TARGET/ found; info: acroform: 0 interactive form field(s) on the page |
| placeholder (HTML5) | **Ignored** | placeholder text shown in the empty box | no: text: /TARGET/ not found; info: acroform: 0 interactive form field(s) on the page |
| &lt;input size="40"&gt; | **Ignored** | box about 40 characters wide | no: ink_between: 0.000 inked over a 0.04 in gap BEFORE..AFTER; info: acroform: 0 interactive form field(s) on the page |

## Elements: HTML 4.01 / XHTML 1.0

| Feature | Status | Expected | Evidence |
|---|---|---|---|
| &lt;a href&gt; | **Supported** | blue, underlined, PDF link annotation | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: link: links ['https://example.com/matrix']; ok: color: TARGET ink #0000ff (want #0000ff); ok: line: best row 1.00 dark across TARGET (under) |
| &lt;a name&gt; (anchor) | **Partial** | plain inline text, no link styling | no: color: TARGET ink #0000ff (want #000000) |
| &lt;abbr title&gt; | **Supported** | inline, text shown (no default style in HTML 4) | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: text: /TARGET/ found |
| &lt;acronym title&gt; | **Supported** | inline, text shown | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: text: /TARGET/ found |
| &lt;b&gt; | **Supported** | bold | ok: same_line: BEFORE y 1.10-1.25, TARGET y 1.10-1.25; ok: font: TARGET in Times-Bold (want /Bold/) |
| &lt;strong&gt; | **Supported** | bold | ok: same_line: BEFORE y 1.10-1.25, TARGET y 1.10-1.25; ok: font: TARGET in Times-Bold (want /Bold/) |
| &lt;i&gt; | **Supported** | italic | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: font: TARGET in Times-Italic (want /Italic/Oblique/) |
| &lt;em&gt; | **Supported** | italic | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: font: TARGET in Times-Italic (want /Italic/Oblique/) |
| &lt;cite&gt; | **Supported** | italic | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: font: TARGET in Times-Italic (want /Italic/Oblique/) |
| &lt;dfn&gt; | **Partial** | italic | no: font: TARGET in Times-Roman (want /Italic/Oblique/) |
| &lt;var&gt; | **Supported** | italic | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: font: TARGET in Times-Italic (want /Italic/Oblique/) |
| &lt;code&gt; | **Supported** | monospace | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.12-1.23; ok: font: TARGET in Courier (want /Courier/Mono/) |
| &lt;kbd&gt; | **Supported** | monospace | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.12-1.23; ok: font: TARGET in Courier (want /Courier/Mono/) |
| &lt;samp&gt; | **Supported** | monospace | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.12-1.23; ok: font: TARGET in Courier (want /Courier/Mono/) |
| &lt;tt&gt; | **Supported** | monospace | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.12-1.23; ok: font: TARGET in Courier (want /Courier/Mono/) |
| &lt;big&gt; | **Supported** | larger text | ok: same_line: BEFORE y 1.12-1.27, TARGET y 1.10-1.28; ok: size: TARGET 14.0pt = 1.17x control |
| &lt;small&gt; | **Supported** | smaller text | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.11-1.24; ok: size: TARGET 10.0pt = 0.83x control |
| &lt;sub&gt; | **Supported** | lowered and smaller | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.18-1.30; ok: size: TARGET 10.0pt = 0.83x control; ok: dy: dy 0.08 in |
| &lt;sup&gt; | **Supported** | raised and smaller | ok: same_line: BEFORE y 1.13-1.28, TARGET y 1.09-1.21; ok: size: TARGET 10.0pt = 0.83x control; ok: dy: dy -0.04 in |
| &lt;u&gt; | **Supported** | underlined | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: line: best row 1.00 dark across TARGET (under) |
| &lt;ins&gt; | **Supported** | underlined | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: line: best row 1.00 dark across TARGET (under) |
| &lt;s&gt; | **Supported** | struck through | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: line: best row 1.00 dark across TARGET (through) |
| &lt;strike&gt; | **Supported** | struck through | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: line: best row 1.00 dark across TARGET (through) |
| &lt;del&gt; | **Supported** | struck through | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: line: best row 1.00 dark across TARGET (through) |
| &lt;q&gt; | **Ignored** | quotation marks added around the text | no: text: /[“\"«]\s*TARGET\s*[”\"»]/ not found |
| &lt;bdo dir="rtl"&gt; | **Ignored** | characters drawn right to left (TARGET reads TEGRAT) | no: text: /TEGRAT/ not found |
| &lt;span&gt; | **Supported** | inline, no style | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: text: /TARGET/ found |
| &lt;font color size face&gt; | **Ignored** | red, size 6 (about 2x), Courier | no: color: TARGET ink #000000 (want #ff0000); no: size: TARGET 12.0pt = 1.00x control; no: font: TARGET in Times-Roman (want /Courier/) |
| &lt;basefont size="6"&gt; | **Ignored** | following text larger (HTML 4); HTML5 browsers ignore it | no: size: TARGET 12.0pt = 1.00x control |
| &lt;br&gt; | **Supported** | line break | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.28-1.43 |
| &lt;img&gt; | **Supported** | image drawn at 96 x 96 px | ok: ink_box: #dc2828 box x 1.18-1.68, y 1.06-1.56 (0.50 x 0.50 in) |
| &lt;map&gt; / &lt;area&gt; | **Supported** | image drawn; area alt text not shown | ok: ink_box: #dc2828 box x 1.18-1.68, y 1.06-1.56 (0.50 x 0.50 in); ok: text: /TARGET/ not found; info: link: links [] |
| &lt;object&gt; (image) | **Ignored** | image drawn, fallback text hidden | no: ink_box: no #dc2828 ink; no: text: /TARGET/ found |
| &lt;object&gt; (unknown type) | **Supported** | fallback content shown | ok: text: /TARGET/ found |
| &lt;param&gt; | **Supported** | not rendered | ok: text: /PARAMVAL/ not found |
| &lt;applet&gt; | **Supported** | fallback content shown (no Java) | ok: text: /TARGET/ found |
| &lt;iframe&gt; | **Ignored** | a 200 x 60 px frame box; fallback text hidden | no: text: /TARGET/ found; no: ink_between: 0.000 inked over a 0.74 in gap BEFORE..AFTER |
| &lt;noscript&gt; | **Supported** | content shown (there is no scripting) | ok: text: /TARGET/ found |
| &lt;script&gt; | **Supported** | neither shown nor run | ok: text: /JSRAN/ not found; ok: text: /TARGET/ found |
| &lt;style&gt; in body | **Ignored** | rules apply | no: color: TARGET ink #000000 (want #ff0000) |
| &lt;address&gt; | **Supported** | block, italic | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.28-1.43; ok: font: TARGET in Times-Italic (want /Italic/Oblique/) |
| &lt;blockquote&gt; | **Supported** | block, indented 40px | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.47-1.62; ok: dx: TARGET indent 0.42 in |
| &lt;center&gt; | **Supported** | centred | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.28-1.43; ok: center: TARGET centre +0.00 in from page centre |
| &lt;div&gt; | **Supported** | block | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.28-1.43 |
| &lt;dl&gt; / &lt;dt&gt; / &lt;dd&gt; | **Supported** | dt on its own line, dd indented 40px | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.47-1.62; ok: dx: DDWORD indent 0.42 in |
| &lt;ul&gt; / &lt;li&gt; | **Supported** | bullet, indented | ok: dx: TARGET indent 0.42 in; ok: ink_left: 0.065 inked left of TARGET |
| &lt;ol&gt; | **Supported** | numbered 1., indented | ok: dx: TARGET indent 0.42 in; ok: text: /1\.\s*TARGET/ found |
| &lt;dir&gt; | **Supported** | list: bullet, indented | ok: dx: TARGET indent 0.42 in; ok: ink_left: 0.065 inked left of TARGET |
| &lt;menu&gt; | **Supported** | list: bullet, indented | ok: dx: TARGET indent 0.42 in; ok: ink_left: 0.065 inked left of TARGET |
| &lt;h1&gt; | **Supported** | block, bold, about 2x | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.55-1.85; ok: font: TARGET in Times-Bold (want /Bold/); ok: size: TARGET 24.0pt = 2.00x control |
| &lt;h2&gt; | **Supported** | block, bold, about 1.5x | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.49-1.72; ok: font: TARGET in Times-Bold (want /Bold/); ok: size: TARGET 18.0pt = 1.50x control |
| &lt;h3&gt; | **Supported** | block, bold, about 1.17x | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.45-1.63; ok: font: TARGET in Times-Bold (want /Bold/); ok: size: TARGET 14.0pt = 1.17x control |
| &lt;h4&gt; | **Supported** | block, bold, about 1x | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.47-1.62; ok: font: TARGET in Times-Bold (want /Bold/); ok: size: TARGET 12.0pt = 1.00x control |
| &lt;h5&gt; | **Supported** | block, bold, about 0.83x | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.49-1.61; ok: font: TARGET in Times-Bold (want /Bold/); ok: size: TARGET 10.0pt = 0.83x control |
| &lt;h6&gt; | **Supported** | block, bold, about 0.67x | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.48-1.60; ok: font: TARGET in Times-Bold (want /Bold/); ok: size: TARGET 9.0pt = 0.75x control |
| &lt;hr&gt; | **Supported** | horizontal rule across the page | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.47-1.62; ok: hline: rule thickness 0.020 in |
| &lt;isindex prompt&gt; | **Ignored** | prompt text and a text field (HTML 4; dropped in HTML5) | no: text: /TARGET/ not found |
| &lt;p&gt; | **Supported** | block with 1em vertical margins | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.47-1.62; ok: dy: dy 0.37 in |
| &lt;pre&gt; | **Supported** | monospace, spaces kept | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.41-1.51; ok: font: TARGET in Courier (want /Courier/Mono/); ok: gap: gap TARGET..GAP 0.57 in |

## Elements: HTML5

| Feature | Status | Expected | Evidence |
|---|---|---|---|
| &lt;article&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;aside&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;footer&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;header&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;nav&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;section&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;main&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;hgroup&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;search&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;figure&gt; | **Partial** | block, 40px side margins | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;figcaption&gt; | **Ignored** | block | no: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24 |
| &lt;mark&gt; | **Partial** | yellow background | no: bg: 0.00 of TARGET box is #ffff00 |
| &lt;time&gt; | **Supported** | inline text | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: text: /TARGET/ found |
| &lt;data&gt; | **Supported** | inline text | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: text: /TARGET/ found |
| &lt;output&gt; | **Supported** | inline text | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: text: /TARGET/ found |
| &lt;bdi&gt; | **Supported** | inline text | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.09-1.24; ok: text: /TARGET/ found |
| &lt;wbr&gt; | **Partial** | a narrow line breaks at &lt;wbr&gt;, and not at a plain element boundary | no: same_line: NOWBRA+ y 1.65-1.80, NOWBRB+ y 1.84-1.99 |
| &lt;details&gt; / &lt;summary&gt; (closed) | **Partial** | summary shown, body hidden | no: text: /HIDDENBODY/ found |
| &lt;dialog&gt; (closed) | **Ignored** | hidden | no: text: /TARGET/ found |
| &lt;dialog open&gt; | **Partial** | shown, with a border | no: box_around: 0.000 of the area round TARGET inked (text excluded) |
| &lt;template&gt; | **Ignored** | content not rendered | no: text: /TARGET/ found |
| &lt;progress&gt; | **Ignored** | a bar; fallback text hidden | no: text: /TARGET/ found; no: ink_between: 0.000 inked over a 0.74 in gap BEFORE..AFTER |
| &lt;meter&gt; | **Ignored** | a gauge; fallback text hidden | no: text: /TARGET/ found; no: ink_between: 0.000 inked over a 0.74 in gap BEFORE..AFTER |
| &lt;video&gt; | **Ignored** | a 160 x 90 px box; fallback text hidden | no: text: /TARGET/ found; no: ink_between: 0.000 inked over a 0.74 in gap BEFORE..AFTER |
| &lt;audio&gt; | **Ignored** | fallback text hidden | no: text: /TARGET/ found |
| &lt;canvas&gt; | **Ignored** | a 160 x 90 px box; fallback text hidden | no: text: /TARGET/ found; no: gap: gap BEFORE..AFTER 0.74 in |
| &lt;picture&gt; / &lt;source&gt; | **Supported** | the img inside is drawn | ok: ink_box: #dc2828 box x 1.18-1.68, y 1.06-1.56 (0.50 x 0.50 in) |
| &lt;embed&gt; | **Ignored** | image drawn | no: ink_box: no #dc2828 ink |
| &lt;svg&gt; (inline) | **Ignored** | red 100 x 50 px rectangle | no: ink_box: no #ff0000 ink |
| &lt;math&gt; (MathML) | **Ignored** | fraction: numerator above denominator | no: dy: dy 0.00 in |
| &lt;ruby&gt; / &lt;rt&gt; / &lt;rp&gt; | **Ignored** | annotation above the base text, parentheses hidden | no: dy: dy 0.00 in; no: text: /\(\s*RUBYTEXT/ found |
| &lt;datalist&gt; | **Ignored** | hidden | no: text: /TARGET/ found |

## Elements: tables

| Feature | Status | Expected | Evidence |
|---|---|---|---|
| &lt;table&gt; / &lt;tr&gt; / &lt;td&gt; | **Supported** | cells side by side, table on its own line | ok: same_line: BEFORE y 1.09-1.24, TARGET y 1.31-1.46; ok: same_line: TARGET y 1.31-1.46, CELLB y 1.31-1.46 |
| &lt;th&gt; | **Supported** | bold | ok: font: TARGET in Times-Bold (want /Bold/) |
| &lt;caption&gt; | **Supported** | above the table | ok: dy: dy 0.24 in |
| &lt;thead&gt; / &lt;tfoot&gt; / &lt;tbody&gt; | **Supported** | head, then body, then foot (tfoot written before tbody) | ok: dy: dy 0.23 in; ok: dy: dy 0.23 in |
| &lt;col&gt; | **Supported** | column width from the col (3in) | ok: gap: gap TARGET..CELLB 2.36 in |
| &lt;colgroup&gt; | **Supported** | column width from the colgroup's col (288px) | ok: gap: gap TARGET..CELLB 2.36 in |

