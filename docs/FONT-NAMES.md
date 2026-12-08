# Font names the accessible engine recognises

On 2026-12-08 (Winter '27 patch 14.3, accessible (tagged) PDF engine in a test run), `tools/font-names/probe.py`
tried 262 font-family names, one render each:
- CSS generics and system keywords
- Java logical names
- PDF base-14 and PostScript names
- Adobe, Linux, Noto/Google, Salesforce, Windows and Apple families

The list is in [tools/font-names/names.txt](../tools/font-names/names.txt).

Only these names reach a font other than the default (Times New Roman):

| font-family | Embedded font |
|---|---|
| `sans-serif`, `Dialog`, `SansSerif` | Helvetica |
| `monospace`, `DialogInput`, `Monospaced`, `Courier` | CourierStd |
| `'Arial Unicode MS'` | ArialUnicodeMS |
| `serif` and every other name | TimesNewRomanPSMT |

Dialog, DialogInput, SansSerif and Monospaced are Java's logical font names. This suggests the engine runs on
Java and resolves families through a small, fixed font table.

Each family has four faces. Weight and style select them:
- Times New Roman: TimesNewRomanPSMT, -BoldMT, -ItalicMT, -BoldItalicMT
- Helvetica: Helvetica, -Bold, -Oblique, -BoldOblique
- Courier: CourierStd, -Bold, -Oblique, -BoldOblique
- Arial Unicode MS: one face only

All fonts are embedded subsets.

Names that do **not** work include the following, each of which falls back to Times New Roman:
- Arial, Helvetica, Helvetica Neue, Courier New, Times New Roman itself (it is the default anyway)
- Noto (CJK and emoji too), DejaVu, Liberation
- Roboto, Open Sans, Lato
- Salesforce Sans
- Segoe UI, Calibri, Verdana, Georgia
- Lucida Sans
- Symbol, ZapfDingbats

Note that `Helvetica` by name gives Times, but `sans-serif` gives Helvetica.
Which characters each font draws: [FONT-COVERAGE.md](FONT-COVERAGE.md).
