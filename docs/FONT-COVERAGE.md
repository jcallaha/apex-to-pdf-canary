# Font coverage: which characters Blob.toPdf() draws

Every assigned, visible character of each Unicode block, rendered in each font family; a character counts when a real glyph (not .notdef, not empty) is painted for it. Built by `python scripts/topdfcanary.py coverage` (see `scripts/topdfcanary/coverage.py`). The blocks are a sample: Arial Unicode MS maps 38,917 characters in all, see [ARIAL-UNICODE-MS.md](ARIAL-UNICODE-MS.md).

- **accessible**: Winter '27 Patch 14.3 / 264.14.3 (API 68.0, instance USA1044), 2026-12-08T08:11:25+00:00
- **flying-saucer**: Winter '27 Patch 14.3 / 264.14.3 (API 68.0, instance USA1044), 2026-12-08T07:41:18+00:00

Cells: characters drawn / characters in the block.

| Block | Chars | serif (accessible) | serif (flying-saucer) | sans-serif (accessible) | sans-serif (flying-saucer) | monospace (accessible) | monospace (flying-saucer) | Arial Unicode MS (accessible) | Arial Unicode MS (flying-saucer) |
|---|---|---|---|---|---|---|---|---|---|
| Basic Latin | 94 | 94 | 94 | 94 | 94 | 94 | 94 | 94 | 94 |
| Latin-1 Supplement | 94 | 94 | 94 | 94 | 94 | 94 | 94 | 94 | 94 |
| Latin Extended-A | 128 | 128 | 7 | 128 | 7 | 23 | 7 | 128 | 128 |
| Latin Extended-B | 208 | 208 | 1 | 169 | 1 | 1 | 1 | 148 | 148 |
| IPA Extensions | 96 | 96 | 0 | 78 | 0 | 0 | 0 | 89 | 89 |
| Spacing Modifier Letters | 80 | 80 | 2 | 80 | 2 | 9 | 2 | 57 | 57 |
| Combining Diacritical Marks | 112 | 112 | 0 | 111 | 0 | 0 | 0 | 72 | 72 |
| Greek and Coptic | 135 | 126 | 0 | 93 | 0 | 13 | 0 | 105 | 105 |
| Cyrillic | 256 | 253 | 0 | 208 | 0 | 0 | 0 | 226 | 226 |
| Armenian | 91 | 0 | 0 | 0 | 0 | 0 | 0 | 85 | 85 |
| Hebrew | 88 | 87 | 0 | 0 | 0 | 0 | 0 | 82 | 82 |
| Arabic | 247 | 221 | 0 | 0 | 0 | 0 | 0 | 193 | 193 |
| Devanagari | 128 | 0 | 0 | 0 | 0 | 0 | 0 | 104 | 104 |
| Bengali | 96 | 0 | 0 | 0 | 0 | 0 | 0 | 89 | 89 |
| Tamil | 72 | 0 | 0 | 0 | 0 | 0 | 0 | 61 | 61 |
| Thai | 87 | 0 | 0 | 0 | 0 | 0 | 0 | 87 | 87 |
| Georgian | 88 | 0 | 0 | 0 | 0 | 0 | 0 | 78 | 78 |
| Hangul Jamo | 256 | 0 | 0 | 0 | 0 | 0 | 0 | 238 | 238 |
| Latin Extended Additional | 256 | 246 | 0 | 246 | 0 | 0 | 0 | 246 | 246 |
| Greek Extended | 233 | 233 | 0 | 233 | 0 | 0 | 0 | 233 | 233 |
| General Punctuation | 71 | 27 | 15 | 71 | 15 | 20 | 15 | 47 | 47 |
| Superscripts and Subscripts | 42 | 6 | 0 | 34 | 0 | 1 | 0 | 28 | 28 |
| Currency Symbols | 32 | 22 | 1 | 18 | 1 | 3 | 1 | 13 | 13 |
| Letterlike Symbols | 80 | 8 | 1 | 36 | 1 | 4 | 1 | 57 | 57 |
| Number Forms | 60 | 7 | 0 | 35 | 0 | 4 | 0 | 48 | 48 |
| Arrows | 112 | 7 | 0 | 0 | 0 | 7 | 0 | 91 | 91 |
| Mathematical Operators | 256 | 16 | 0 | 14 | 0 | 17 | 0 | 242 | 242 |
| Miscellaneous Technical | 256 | 4 | 0 | 0 | 0 | 6 | 0 | 123 | 123 |
| Enclosed Alphanumerics | 160 | 0 | 0 | 0 | 0 | 0 | 0 | 139 | 139 |
| Box Drawing | 128 | 40 | 0 | 12 | 0 | 40 | 0 | 128 | 128 |
| Block Elements | 32 | 8 | 0 | 1 | 0 | 8 | 0 | 22 | 22 |
| Geometric Shapes | 96 | 16 | 0 | 1 | 0 | 9 | 0 | 80 | 80 |
| Miscellaneous Symbols | 256 | 12 | 0 | 4 | 0 | 12 | 0 | 106 | 106 |
| Dingbats | 192 | 0 | 0 | 0 | 0 | 0 | 0 | 160 | 160 |
| CJK Symbols and Punctuation | 63 | 0 | 0 | 0 | 0 | 0 | 0 | 56 | 56 |
| Hiragana | 93 | 0 | 0 | 0 | 0 | 0 | 0 | 90 | 90 |
| Katakana | 96 | 0 | 0 | 0 | 0 | 0 | 0 | 94 | 94 |
| Bopomofo | 43 | 0 | 0 | 0 | 0 | 0 | 0 | 40 | 40 |
| CJK Unified Ideographs | 20989 | 0 | 0 | 0 | 0 | 0 | 0 | 20902 | 20902 |
| Hangul Syllables | 11172 | 0 | 0 | 0 | 0 | 0 | 0 | 11172 | 11172 |
| Alphabetic Presentation Forms | 58 | 48 | 0 | 2 | 0 | 2 | 0 | 57 | 57 |
| Arabic Presentation Forms-A | 611 | 89 | 0 | 0 | 0 | 0 | 0 | 593 | 593 |
| Halfwidth and Fullwidth Forms | 225 | 0 | 0 | 0 | 0 | 0 | 0 | 222 | 222 |
| Mathematical Alphanumeric Symbols | 996 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Miscellaneous Symbols and Pictographs | 768 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Emoticons | 80 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Supplemental Symbols and Pictographs | 254 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Which font drew the characters

**accessible**

- serif: TimesNewRomanPSMT 2,288
- sans-serif: Helvetica 1,762
- monospace: CourierStd 367
- Arial Unicode MS: ArialUnicodeMS 37,019

**flying-saucer**

- serif: Times-Roman 215
- sans-serif: Helvetica 215
- monospace: Courier 215
- Arial Unicode MS: ArialUnicodeMS 37,019

## Missing characters

Characters not drawn, per engine, family and block (blocks where everything was drawn are left out).

<details><summary><b>accessible</b></summary>

- monospace / Latin Extended-A: U+0100-0110, U+0112-0125, U+0128-0130, U+0134-0137, U+0139-013E, U+0143-0148, U+014C-0151, U+0154-015F, U+0162-0165, U+0168-0177, U+0179-017C, U+017F
- sans-serif / Latin Extended-B: U+0181, U+0184-0185, U+0187-0188, U+018A, U+0193-0195, U+0198-0199, U+019C, U+01A2-01A5, U+01AA-01AD, U+01B2-01B4, U+01BA, U+01BC-01BF, U+01F6, U+0221-0225, U+0234-0236, U+023F-0240
- monospace / Latin Extended-B: U+0180-0191, U+0193-024F
- Arial Unicode MS / Latin Extended-B: U+01F6-01F9, U+0218-024F
- sans-serif / IPA Extensions: U+0255, U+0262-0264, U+026C, U+026E, U+0277, U+0282, U+0286, U+028B, U+0290-0291, U+0293, U+0299, U+029B, U+029D, U+02A5, U+02A8
- monospace / IPA Extensions: U+0250-02AF
- Arial Unicode MS / IPA Extensions: U+02A9-02AF
- monospace / Spacing Modifier Letters: U+02B0-02C5, U+02C8, U+02CA-02D7, U+02DE-02FF
- Arial Unicode MS / Spacing Modifier Letters: U+02DF, U+02EA-02FF
- sans-serif / Combining Diacritical Marks: U+034F
- monospace / Combining Diacritical Marks: U+0300-036F
- Arial Unicode MS / Combining Diacritical Marks: U+0346-035F, U+0362-036F
- serif / Greek and Coptic: U+0370-0373, U+0376-0377, U+037E-037F, U+03CF
- sans-serif / Greek and Coptic: U+0370-0373, U+0376-0377, U+037F, U+03CF-03F1
- monospace / Greek and Coptic: U+0370-0377, U+037A-037F, U+0384-038A, U+038C, U+038E-0392, U+0394-0397, U+0399-03A1, U+03A3-03A5, U+03A7-03A8, U+03AA-03B0, U+03B2-03B3, U+03B6-03BB, U+03BD-03BF, U+03C1-03C2, U+03C5, U+03C7-03D4, U+03D6-03FF
- Arial Unicode MS / Greek and Coptic: U+0370-0373, U+0376-0377, U+037B-037D, U+037F, U+03CF, U+03D7-03D9, U+03DB, U+03DD, U+03DF, U+03E1, U+03F4-03FF
- serif / Cyrillic: U+0487, U+04D8-04D9
- sans-serif / Cyrillic: U+0460-0461, U+046E-046F, U+047A-048F, U+0494-0495, U+049E-049F, U+04A6-04A9, U+04C3-04C6, U+04C9-04CE, U+04FA-04FD
- monospace / Cyrillic: U+0400-04FF
- Arial Unicode MS / Cyrillic: U+0400, U+040D, U+0450, U+045D, U+0487-048F, U+04C5-04C6, U+04C9-04CA, U+04CD-04CF, U+04EC-04ED, U+04F6-04F7, U+04FA-04FF
- serif / Armenian: U+0531-0556, U+0559-058A, U+058D-058F
- sans-serif / Armenian: U+0531-0556, U+0559-058A, U+058D-058F
- monospace / Armenian: U+0531-0556, U+0559-058A, U+058D-058F
- Arial Unicode MS / Armenian: U+0560, U+0588, U+058A, U+058D-058F
- serif / Hebrew: U+05EF
- sans-serif / Hebrew: U+0591-05C7, U+05D0-05EA, U+05EF-05F4
- monospace / Hebrew: U+0591-05C7, U+05D0-05EA, U+05EF-05F4
- Arial Unicode MS / Hebrew: U+05A2, U+05BA, U+05C5-05C7, U+05EF
- serif / Arabic: U+0606-060A, U+0616-061A, U+0620, U+063B-063F, U+065F, U+066C, U+06EC, U+06F0-06F3, U+06F7-06F9
- sans-serif / Arabic: U+0606-061B, U+061E-06DC, U+06DE-06FF
- monospace / Arabic: U+0606-061B, U+061E-06DC, U+06DE-06FF
- Arial Unicode MS / Arabic: U+0606-060B, U+060D-061A, U+061E, U+0620, U+063B-063F, U+0653-065F, U+066E-066F, U+06B8-06B9, U+06BF, U+06CF, U+06EE-06EF, U+06FA-06FF
- serif / Devanagari: U+0900-097F
- sans-serif / Devanagari: U+0900-097F
- monospace / Devanagari: U+0900-097F
- Arial Unicode MS / Devanagari: U+0900, U+0904, U+093A-093B, U+094E-094F, U+0955-0957, U+0971-097F
- serif / Bengali: U+0980-0983, U+0985-098C, U+098F-0990, U+0993-09A8, U+09AA-09B0, U+09B2, U+09B6-09B9, U+09BC-09C4, U+09C7-09C8, U+09CB-09CE, U+09D7, U+09DC-09DD, U+09DF-09E3, U+09E6-09FE
- sans-serif / Bengali: U+0980-0983, U+0985-098C, U+098F-0990, U+0993-09A8, U+09AA-09B0, U+09B2, U+09B6-09B9, U+09BC-09C4, U+09C7-09C8, U+09CB-09CE, U+09D7, U+09DC-09DD, U+09DF-09E3, U+09E6-09FE
- monospace / Bengali: U+0980-0983, U+0985-098C, U+098F-0990, U+0993-09A8, U+09AA-09B0, U+09B2, U+09B6-09B9, U+09BC-09C4, U+09C7-09C8, U+09CB-09CE, U+09D7, U+09DC-09DD, U+09DF-09E3, U+09E6-09FE
- Arial Unicode MS / Bengali: U+0980, U+09BD, U+09CE, U+09FB-09FE
- serif / Tamil: U+0B82-0B83, U+0B85-0B8A, U+0B8E-0B90, U+0B92-0B95, U+0B99-0B9A, U+0B9C, U+0B9E-0B9F, U+0BA3-0BA4, U+0BA8-0BAA, U+0BAE-0BB9, U+0BBE-0BC2, U+0BC6-0BC8, U+0BCA-0BCD, U+0BD0, U+0BD7, U+0BE6-0BFA
- sans-serif / Tamil: U+0B82-0B83, U+0B85-0B8A, U+0B8E-0B90, U+0B92-0B95, U+0B99-0B9A, U+0B9C, U+0B9E-0B9F, U+0BA3-0BA4, U+0BA8-0BAA, U+0BAE-0BB9, U+0BBE-0BC2, U+0BC6-0BC8, U+0BCA-0BCD, U+0BD0, U+0BD7, U+0BE6-0BFA
- monospace / Tamil: U+0B82-0B83, U+0B85-0B8A, U+0B8E-0B90, U+0B92-0B95, U+0B99-0B9A, U+0B9C, U+0B9E-0B9F, U+0BA3-0BA4, U+0BA8-0BAA, U+0BAE-0BB9, U+0BBE-0BC2, U+0BC6-0BC8, U+0BCA-0BCD, U+0BD0, U+0BD7, U+0BE6-0BFA
- Arial Unicode MS / Tamil: U+0BB6, U+0BD0, U+0BE6, U+0BF3-0BFA
- serif / Thai: U+0E01-0E3A, U+0E3F-0E5B
- sans-serif / Thai: U+0E01-0E3A, U+0E3F-0E5B
- monospace / Thai: U+0E01-0E3A, U+0E3F-0E5B
- serif / Georgian: U+10A0-10C5, U+10C7, U+10CD, U+10D0-10FF
- sans-serif / Georgian: U+10A0-10C5, U+10C7, U+10CD, U+10D0-10FF
- monospace / Georgian: U+10A0-10C5, U+10C7, U+10CD, U+10D0-10FF
- Arial Unicode MS / Georgian: U+10C7, U+10CD, U+10F7-10FA, U+10FC-10FF
- serif / Hangul Jamo: U+1100-11FF
- sans-serif / Hangul Jamo: U+1100-11FF
- monospace / Hangul Jamo: U+1100-11FF
- Arial Unicode MS / Hangul Jamo: U+115A-1160, U+11A3-11A7, U+11FA-11FF
- serif / Latin Extended Additional: U+1E9C-1E9F, U+1EFA-1EFF
- sans-serif / Latin Extended Additional: U+1E9C-1E9F, U+1EFA-1EFF
- monospace / Latin Extended Additional: U+1E00-1EFF
- Arial Unicode MS / Latin Extended Additional: U+1E9C-1E9F, U+1EFA-1EFF
- monospace / Greek Extended: U+1F00-1F15, U+1F18-1F1D, U+1F20-1F45, U+1F48-1F4D, U+1F50-1F57, U+1F59, U+1F5B, U+1F5D, U+1F5F-1F7D, U+1F80-1FB4, U+1FB6-1FC4, U+1FC6-1FD3, U+1FD6-1FDB, U+1FDD-1FEF, U+1FF2-1FF4, U+1FF6-1FFE
- serif / General Punctuation: U+2010-2011, U+2016, U+2023-2025, U+2027, U+2031, U+2035-2038, U+203B, U+203D, U+203F-2043, U+2045-205D
- monospace / General Punctuation: U+2010-2012, U+2015-2016, U+201F, U+2023-2025, U+2027, U+2031-2038, U+203B, U+203D, U+203F-2043, U+2045-205E
- Arial Unicode MS / General Punctuation: U+2047-205E
- serif / Superscripts and Subscripts: U+2070-2071, U+2074-207E, U+2080-208E, U+2095-209C
- sans-serif / Superscripts and Subscripts: U+2095-209C
- monospace / Superscripts and Subscripts: U+2070-2071, U+2074-207E, U+2080-208E, U+2090-209C
- Arial Unicode MS / Superscripts and Subscripts: U+2071, U+2090-209C
- serif / Currency Symbols: U+20B6-20BF
- sans-serif / Currency Symbols: U+20AA, U+20AF-20B0, U+20B4, U+20B6-20BF
- monospace / Currency Symbols: U+20A0-20A2, U+20A4-20A6, U+20A8-20AB, U+20AD-20BF
- Arial Unicode MS / Currency Symbols: U+20AD-20BF
- serif / Letterlike Symbols: U+2100-2104, U+2106-2112, U+2114-2115, U+2117-2121, U+2123-2125, U+2127-212D, U+212F-214C, U+214F
- sans-serif / Letterlike Symbols: U+2107-2108, U+210A-210C, U+210E-2114, U+2118, U+211B-211C, U+211E-211F, U+2123, U+2125, U+2128, U+212C-2131, U+2133, U+2135-2139, U+213C-213F, U+2145-214A, U+214C, U+214F
- monospace / Letterlike Symbols: U+2100-2112, U+2114-2121, U+2123-2125, U+2127-212D, U+212F-214F
- Arial Unicode MS / Letterlike Symbols: U+2139-214F
- serif / Number Forms: U+2150-2152, U+2155-215A, U+215F-2183, U+2185-218B
- sans-serif / Number Forms: U+2150-215E, U+2180-2182, U+2185-218B
- monospace / Number Forms: U+2150-215A, U+215F-218B
- Arial Unicode MS / Number Forms: U+2150-2152, U+2183-218B
- serif / Arrows: U+2196-21A7, U+21A9-21FF
- sans-serif / Arrows: U+2190-21FF
- monospace / Arrows: U+2196-21A7, U+21A9-21FF
- Arial Unicode MS / Arrows: U+21EB-21FF
- serif / Mathematical Operators: U+2200-2201, U+2203-2205, U+2207-220E, U+2210, U+2213-2218, U+221B-221D, U+2220-2228, U+222A, U+222C-2247, U+2249-225F, U+2262-2263, U+2266-22FF
- sans-serif / Mathematical Operators: U+2200-2201, U+2203-2205, U+2208-220E, U+2213-2219, U+221B-221D, U+221F-222A, U+222C-2247, U+2249-225F, U+2261-2263, U+2266-22FF
- monospace / Mathematical Operators: U+2200-2201, U+2203-2205, U+2207-220E, U+2210, U+2213-2214, U+2216-2218, U+221B-221D, U+221F-2228, U+222A, U+222C-2247, U+2249-225F, U+2262-2263, U+2266-22C4, U+22C6-22FF
- Arial Unicode MS / Mathematical Operators: U+22F2-22FF
- serif / Miscellaneous Technical: U+2300-2301, U+2303-230F, U+2311-231F, U+2322-23FF
- sans-serif / Miscellaneous Technical: U+2300-23FF
- monospace / Miscellaneous Technical: U+2300-2301, U+2303, U+2305-230F, U+2311-2318, U+231A-231F, U+2322-23FF
- Arial Unicode MS / Miscellaneous Technical: U+2301, U+237B-2394, U+2396-23FF
- serif / Enclosed Alphanumerics: U+2460-24FF
- sans-serif / Enclosed Alphanumerics: U+2460-24FF
- monospace / Enclosed Alphanumerics: U+2460-24FF
- Arial Unicode MS / Enclosed Alphanumerics: U+24EB-24FF
- serif / Box Drawing: U+2501, U+2503-250B, U+250D-250F, U+2511-2513, U+2515-2517, U+2519-251B, U+251D-2523, U+2525-252B, U+252D-2533, U+2535-253B, U+253D-254F, U+256D-257F
- sans-serif / Box Drawing: U+2504-250B, U+250D-250E, U+2511-2512, U+2515-2516, U+2519-251A, U+251C-257F
- monospace / Box Drawing: U+2501, U+2503-250B, U+250D-250F, U+2511-2513, U+2515-2517, U+2519-251B, U+251D-2523, U+2525-252B, U+252D-2533, U+2535-253B, U+253D-254F, U+256D-257F
- serif / Block Elements: U+2581-2583, U+2585-2587, U+2589-258B, U+258D-258F, U+2594-259F
- sans-serif / Block Elements: U+2580-2587, U+2589-259F
- monospace / Block Elements: U+2581-2583, U+2585-2587, U+2589-258B, U+258D-258F, U+2594-259F
- Arial Unicode MS / Block Elements: U+2596-259F
- serif / Geometric Shapes: U+25A2-25A9, U+25AD-25B1, U+25B3-25B9, U+25BB, U+25BD-25C3, U+25C5-25C9, U+25CD-25CE, U+25D0-25D7, U+25DA-25E5, U+25E7-25FF
- sans-serif / Geometric Shapes: U+25A0-25C9, U+25CB-25FF
- monospace / Geometric Shapes: U+25A1-25B1, U+25B3-25B5, U+25B7-25BB, U+25BD-25BF, U+25C1-25C9, U+25CC-25D7, U+25DA-25FF
- Arial Unicode MS / Geometric Shapes: U+25F0-25FF
- serif / Miscellaneous Symbols: U+2600-2639, U+263D-263F, U+2641, U+2643-265F, U+2661-2662, U+2664, U+2667-2669, U+266C-266E, U+2670-26FF
- sans-serif / Miscellaneous Symbols: U+2600-2638, U+263C-2669, U+266B-26FF
- monospace / Miscellaneous Symbols: U+2600-2639, U+263D-263F, U+2641, U+2643-265F, U+2661, U+2664, U+2667-2669, U+266B, U+266D-26FF
- Arial Unicode MS / Miscellaneous Symbols: U+2614-2619, U+2670-26FF
- serif / Dingbats: U+2700-27BF
- sans-serif / Dingbats: U+2700-27BF
- monospace / Dingbats: U+2700-27BF
- Arial Unicode MS / Dingbats: U+2700, U+2705, U+270A-270B, U+2728, U+274C, U+274E, U+2753-2755, U+2757, U+275F-2760, U+2768-2775, U+2795-2797, U+27B0, U+27BF
- serif / CJK Symbols and Punctuation: U+3001-303F
- sans-serif / CJK Symbols and Punctuation: U+3001-303F
- monospace / CJK Symbols and Punctuation: U+3001-303F
- Arial Unicode MS / CJK Symbols and Punctuation: U+3038-303E
- serif / Hiragana: U+3041-3096, U+3099-309F
- sans-serif / Hiragana: U+3041-3096, U+3099-309F
- monospace / Hiragana: U+3041-3096, U+3099-309F
- Arial Unicode MS / Hiragana: U+3095-3096, U+309F
- serif / Katakana: U+30A0-30FF
- sans-serif / Katakana: U+30A0-30FF
- monospace / Katakana: U+30A0-30FF
- Arial Unicode MS / Katakana: U+30A0, U+30FF
- serif / Bopomofo: U+3105-312F
- sans-serif / Bopomofo: U+3105-312F
- monospace / Bopomofo: U+3105-312F
- Arial Unicode MS / Bopomofo: U+312D-312F
- serif / CJK Unified Ideographs: U+4E00-9FFC
- sans-serif / CJK Unified Ideographs: U+4E00-9FFC
- monospace / CJK Unified Ideographs: U+4E00-9FFC
- Arial Unicode MS / CJK Unified Ideographs: U+9FA6-9FFC
- serif / Hangul Syllables: U+AC00-D7A3
- sans-serif / Hangul Syllables: U+AC00-D7A3
- monospace / Hangul Syllables: U+AC00-D7A3
- serif / Alphabetic Presentation Forms: U+FB00, U+FB03-FB06, U+FB13-FB17
- sans-serif / Alphabetic Presentation Forms: U+FB00, U+FB03-FB06, U+FB13-FB17, U+FB1D-FB36, U+FB38-FB3C, U+FB3E, U+FB40-FB41, U+FB43-FB44, U+FB46-FB4F
- monospace / Alphabetic Presentation Forms: U+FB00, U+FB03-FB06, U+FB13-FB17, U+FB1D-FB36, U+FB38-FB3C, U+FB3E, U+FB40-FB41, U+FB43-FB44, U+FB46-FB4F
- Arial Unicode MS / Alphabetic Presentation Forms: U+FB1D
- serif / Arabic Presentation Forms-A: U+FB50, U+FB52, U+FB56, U+FB5A, U+FB5E, U+FB62, U+FB66, U+FB6A, U+FB6E, U+FB72, U+FB76, U+FB7A, U+FB7E, U+FB82, U+FB84, U+FB86, U+FB88, U+FB8A, U+FB8C, U+FB8E, U+FB92, U+FB96, U+FB9A, U+FB9E, U+FBA0, U+FBA2-FBA4, U+FBA7, U+FBAA, U+FBAC, U+FBAE, U+FBB0, U+FBB2-FBC1, U+FBD3, U+FBD7, U+FBD9, U+FBDB, U+FBDD-FBDE, U+FBE0, U+FBE2, U+FBE4, U+FBE8-FBFC, U+FC00-FC5D, U+FC63-FD3D, U+FD50-FD8F, U+FD92-FDC7, U+FDF0-FDF1, U+FDF3-FDFB, U+FDFD
- sans-serif / Arabic Presentation Forms-A: U+FB50-FBC1, U+FBD3-FD3F, U+FD50-FD8F, U+FD92-FDC7, U+FDF0-FDFD
- monospace / Arabic Presentation Forms-A: U+FB50-FBC1, U+FBD3-FD3F, U+FD50-FD8F, U+FD92-FDC7, U+FDF0-FDFD
- Arial Unicode MS / Arabic Presentation Forms-A: U+FBB2-FBC1, U+FDFC-FDFD
- serif / Halfwidth and Fullwidth Forms: U+FF01-FFBE, U+FFC2-FFC7, U+FFCA-FFCF, U+FFD2-FFD7, U+FFDA-FFDC, U+FFE0-FFE6, U+FFE8-FFEE
- sans-serif / Halfwidth and Fullwidth Forms: U+FF01-FFBE, U+FFC2-FFC7, U+FFCA-FFCF, U+FFD2-FFD7, U+FFDA-FFDC, U+FFE0-FFE6, U+FFE8-FFEE
- monospace / Halfwidth and Fullwidth Forms: U+FF01-FFBE, U+FFC2-FFC7, U+FFCA-FFCF, U+FFD2-FFD7, U+FFDA-FFDC, U+FFE0-FFE6, U+FFE8-FFEE
- Arial Unicode MS / Halfwidth and Fullwidth Forms: U+FF5F-FF60, U+FFA0
- serif / Mathematical Alphanumeric Symbols: U+1D400-1D454, U+1D456-1D49C, U+1D49E-1D49F, U+1D4A2, U+1D4A5-1D4A6, U+1D4A9-1D4AC, U+1D4AE-1D4B9, U+1D4BB, U+1D4BD-1D4C3, U+1D4C5-1D505, U+1D507-1D50A, U+1D50D-1D514, U+1D516-1D51C, U+1D51E-1D539, U+1D53B-1D53E, U+1D540-1D544, U+1D546, U+1D54A-1D550, U+1D552-1D6A5, U+1D6A8-1D7CB, U+1D7CE-1D7FF
- sans-serif / Mathematical Alphanumeric Symbols: U+1D400-1D454, U+1D456-1D49C, U+1D49E-1D49F, U+1D4A2, U+1D4A5-1D4A6, U+1D4A9-1D4AC, U+1D4AE-1D4B9, U+1D4BB, U+1D4BD-1D4C3, U+1D4C5-1D505, U+1D507-1D50A, U+1D50D-1D514, U+1D516-1D51C, U+1D51E-1D539, U+1D53B-1D53E, U+1D540-1D544, U+1D546, U+1D54A-1D550, U+1D552-1D6A5, U+1D6A8-1D7CB, U+1D7CE-1D7FF
- monospace / Mathematical Alphanumeric Symbols: U+1D400-1D454, U+1D456-1D49C, U+1D49E-1D49F, U+1D4A2, U+1D4A5-1D4A6, U+1D4A9-1D4AC, U+1D4AE-1D4B9, U+1D4BB, U+1D4BD-1D4C3, U+1D4C5-1D505, U+1D507-1D50A, U+1D50D-1D514, U+1D516-1D51C, U+1D51E-1D539, U+1D53B-1D53E, U+1D540-1D544, U+1D546, U+1D54A-1D550, U+1D552-1D6A5, U+1D6A8-1D7CB, U+1D7CE-1D7FF
- Arial Unicode MS / Mathematical Alphanumeric Symbols: U+1D400-1D454, U+1D456-1D49C, U+1D49E-1D49F, U+1D4A2, U+1D4A5-1D4A6, U+1D4A9-1D4AC, U+1D4AE-1D4B9, U+1D4BB, U+1D4BD-1D4C3, U+1D4C5-1D505, U+1D507-1D50A, U+1D50D-1D514, U+1D516-1D51C, U+1D51E-1D539, U+1D53B-1D53E, U+1D540-1D544, U+1D546, U+1D54A-1D550, U+1D552-1D6A5, U+1D6A8-1D7CB, U+1D7CE-1D7FF
- serif / Miscellaneous Symbols and Pictographs: U+1F300-1F5FF
- sans-serif / Miscellaneous Symbols and Pictographs: U+1F300-1F5FF
- monospace / Miscellaneous Symbols and Pictographs: U+1F300-1F5FF
- Arial Unicode MS / Miscellaneous Symbols and Pictographs: U+1F300-1F5FF
- serif / Emoticons: U+1F600-1F64F
- sans-serif / Emoticons: U+1F600-1F64F
- monospace / Emoticons: U+1F600-1F64F
- Arial Unicode MS / Emoticons: U+1F600-1F64F
- serif / Supplemental Symbols and Pictographs: U+1F900-1F978, U+1F97A-1F9CB, U+1F9CD-1F9FF
- sans-serif / Supplemental Symbols and Pictographs: U+1F900-1F978, U+1F97A-1F9CB, U+1F9CD-1F9FF
- monospace / Supplemental Symbols and Pictographs: U+1F900-1F978, U+1F97A-1F9CB, U+1F9CD-1F9FF
- Arial Unicode MS / Supplemental Symbols and Pictographs: U+1F900-1F978, U+1F97A-1F9CB, U+1F9CD-1F9FF

</details>

<details><summary><b>flying-saucer</b></summary>

- serif / Latin Extended-A: U+0100-0151, U+0154-015F, U+0162-0177, U+0179-017C, U+017F
- sans-serif / Latin Extended-A: U+0100-0151, U+0154-015F, U+0162-0177, U+0179-017C, U+017F
- monospace / Latin Extended-A: U+0100-0151, U+0154-015F, U+0162-0177, U+0179-017C, U+017F
- serif / Latin Extended-B: U+0180-0191, U+0193-024F
- sans-serif / Latin Extended-B: U+0180-0191, U+0193-024F
- monospace / Latin Extended-B: U+0180-0191, U+0193-024F
- Arial Unicode MS / Latin Extended-B: U+01F6-01F9, U+0218-024F
- serif / IPA Extensions: U+0250-02AF
- sans-serif / IPA Extensions: U+0250-02AF
- monospace / IPA Extensions: U+0250-02AF
- Arial Unicode MS / IPA Extensions: U+02A9-02AF
- serif / Spacing Modifier Letters: U+02B0-02C5, U+02C7-02DB, U+02DD-02FF
- sans-serif / Spacing Modifier Letters: U+02B0-02C5, U+02C7-02DB, U+02DD-02FF
- monospace / Spacing Modifier Letters: U+02B0-02C5, U+02C7-02DB, U+02DD-02FF
- Arial Unicode MS / Spacing Modifier Letters: U+02DF, U+02EA-02FF
- serif / Combining Diacritical Marks: U+0300-036F
- sans-serif / Combining Diacritical Marks: U+0300-036F
- monospace / Combining Diacritical Marks: U+0300-036F
- Arial Unicode MS / Combining Diacritical Marks: U+0346-035F, U+0362-036F
- serif / Greek and Coptic: U+0370-0377, U+037A-037F, U+0384-038A, U+038C, U+038E-03A1, U+03A3-03FF
- sans-serif / Greek and Coptic: U+0370-0377, U+037A-037F, U+0384-038A, U+038C, U+038E-03A1, U+03A3-03FF
- monospace / Greek and Coptic: U+0370-0377, U+037A-037F, U+0384-038A, U+038C, U+038E-03A1, U+03A3-03FF
- Arial Unicode MS / Greek and Coptic: U+0370-0373, U+0376-0377, U+037B-037D, U+037F, U+03CF, U+03D7-03D9, U+03DB, U+03DD, U+03DF, U+03E1, U+03F4-03FF
- serif / Cyrillic: U+0400-04FF
- sans-serif / Cyrillic: U+0400-04FF
- monospace / Cyrillic: U+0400-04FF
- Arial Unicode MS / Cyrillic: U+0400, U+040D, U+0450, U+045D, U+0487-048F, U+04C5-04C6, U+04C9-04CA, U+04CD-04CF, U+04EC-04ED, U+04F6-04F7, U+04FA-04FF
- serif / Armenian: U+0531-0556, U+0559-058A, U+058D-058F
- sans-serif / Armenian: U+0531-0556, U+0559-058A, U+058D-058F
- monospace / Armenian: U+0531-0556, U+0559-058A, U+058D-058F
- Arial Unicode MS / Armenian: U+0560, U+0588, U+058A, U+058D-058F
- serif / Hebrew: U+0591-05C7, U+05D0-05EA, U+05EF-05F4
- sans-serif / Hebrew: U+0591-05C7, U+05D0-05EA, U+05EF-05F4
- monospace / Hebrew: U+0591-05C7, U+05D0-05EA, U+05EF-05F4
- Arial Unicode MS / Hebrew: U+05A2, U+05BA, U+05C5-05C7, U+05EF
- serif / Arabic: U+0606-061B, U+061E-06DC, U+06DE-06FF
- sans-serif / Arabic: U+0606-061B, U+061E-06DC, U+06DE-06FF
- monospace / Arabic: U+0606-061B, U+061E-06DC, U+06DE-06FF
- Arial Unicode MS / Arabic: U+0606-060B, U+060D-061A, U+061E, U+0620, U+063B-063F, U+0653-065F, U+066E-066F, U+06B8-06B9, U+06BF, U+06CF, U+06EE-06EF, U+06FA-06FF
- serif / Devanagari: U+0900-097F
- sans-serif / Devanagari: U+0900-097F
- monospace / Devanagari: U+0900-097F
- Arial Unicode MS / Devanagari: U+0900, U+0904, U+093A-093B, U+094E-094F, U+0955-0957, U+0971-097F
- serif / Bengali: U+0980-0983, U+0985-098C, U+098F-0990, U+0993-09A8, U+09AA-09B0, U+09B2, U+09B6-09B9, U+09BC-09C4, U+09C7-09C8, U+09CB-09CE, U+09D7, U+09DC-09DD, U+09DF-09E3, U+09E6-09FE
- sans-serif / Bengali: U+0980-0983, U+0985-098C, U+098F-0990, U+0993-09A8, U+09AA-09B0, U+09B2, U+09B6-09B9, U+09BC-09C4, U+09C7-09C8, U+09CB-09CE, U+09D7, U+09DC-09DD, U+09DF-09E3, U+09E6-09FE
- monospace / Bengali: U+0980-0983, U+0985-098C, U+098F-0990, U+0993-09A8, U+09AA-09B0, U+09B2, U+09B6-09B9, U+09BC-09C4, U+09C7-09C8, U+09CB-09CE, U+09D7, U+09DC-09DD, U+09DF-09E3, U+09E6-09FE
- Arial Unicode MS / Bengali: U+0980, U+09BD, U+09CE, U+09FB-09FE
- serif / Tamil: U+0B82-0B83, U+0B85-0B8A, U+0B8E-0B90, U+0B92-0B95, U+0B99-0B9A, U+0B9C, U+0B9E-0B9F, U+0BA3-0BA4, U+0BA8-0BAA, U+0BAE-0BB9, U+0BBE-0BC2, U+0BC6-0BC8, U+0BCA-0BCD, U+0BD0, U+0BD7, U+0BE6-0BFA
- sans-serif / Tamil: U+0B82-0B83, U+0B85-0B8A, U+0B8E-0B90, U+0B92-0B95, U+0B99-0B9A, U+0B9C, U+0B9E-0B9F, U+0BA3-0BA4, U+0BA8-0BAA, U+0BAE-0BB9, U+0BBE-0BC2, U+0BC6-0BC8, U+0BCA-0BCD, U+0BD0, U+0BD7, U+0BE6-0BFA
- monospace / Tamil: U+0B82-0B83, U+0B85-0B8A, U+0B8E-0B90, U+0B92-0B95, U+0B99-0B9A, U+0B9C, U+0B9E-0B9F, U+0BA3-0BA4, U+0BA8-0BAA, U+0BAE-0BB9, U+0BBE-0BC2, U+0BC6-0BC8, U+0BCA-0BCD, U+0BD0, U+0BD7, U+0BE6-0BFA
- Arial Unicode MS / Tamil: U+0BB6, U+0BD0, U+0BE6, U+0BF3-0BFA
- serif / Thai: U+0E01-0E3A, U+0E3F-0E5B
- sans-serif / Thai: U+0E01-0E3A, U+0E3F-0E5B
- monospace / Thai: U+0E01-0E3A, U+0E3F-0E5B
- serif / Georgian: U+10A0-10C5, U+10C7, U+10CD, U+10D0-10FF
- sans-serif / Georgian: U+10A0-10C5, U+10C7, U+10CD, U+10D0-10FF
- monospace / Georgian: U+10A0-10C5, U+10C7, U+10CD, U+10D0-10FF
- Arial Unicode MS / Georgian: U+10C7, U+10CD, U+10F7-10FA, U+10FC-10FF
- serif / Hangul Jamo: U+1100-11FF
- sans-serif / Hangul Jamo: U+1100-11FF
- monospace / Hangul Jamo: U+1100-11FF
- Arial Unicode MS / Hangul Jamo: U+115A-1160, U+11A3-11A7, U+11FA-11FF
- serif / Latin Extended Additional: U+1E00-1EFF
- sans-serif / Latin Extended Additional: U+1E00-1EFF
- monospace / Latin Extended Additional: U+1E00-1EFF
- Arial Unicode MS / Latin Extended Additional: U+1E9C-1E9F, U+1EFA-1EFF
- serif / Greek Extended: U+1F00-1F15, U+1F18-1F1D, U+1F20-1F45, U+1F48-1F4D, U+1F50-1F57, U+1F59, U+1F5B, U+1F5D, U+1F5F-1F7D, U+1F80-1FB4, U+1FB6-1FC4, U+1FC6-1FD3, U+1FD6-1FDB, U+1FDD-1FEF, U+1FF2-1FF4, U+1FF6-1FFE
- sans-serif / Greek Extended: U+1F00-1F15, U+1F18-1F1D, U+1F20-1F45, U+1F48-1F4D, U+1F50-1F57, U+1F59, U+1F5B, U+1F5D, U+1F5F-1F7D, U+1F80-1FB4, U+1FB6-1FC4, U+1FC6-1FD3, U+1FD6-1FDB, U+1FDD-1FEF, U+1FF2-1FF4, U+1FF6-1FFE
- monospace / Greek Extended: U+1F00-1F15, U+1F18-1F1D, U+1F20-1F45, U+1F48-1F4D, U+1F50-1F57, U+1F59, U+1F5B, U+1F5D, U+1F5F-1F7D, U+1F80-1FB4, U+1FB6-1FC4, U+1FC6-1FD3, U+1FD6-1FDB, U+1FDD-1FEF, U+1FF2-1FF4, U+1FF6-1FFE
- serif / General Punctuation: U+2010-2012, U+2015-2017, U+201B, U+201F, U+2023-2025, U+2027, U+2031-2038, U+203B-205E
- sans-serif / General Punctuation: U+2010-2012, U+2015-2017, U+201B, U+201F, U+2023-2025, U+2027, U+2031-2038, U+203B-205E
- monospace / General Punctuation: U+2010-2012, U+2015-2017, U+201B, U+201F, U+2023-2025, U+2027, U+2031-2038, U+203B-205E
- Arial Unicode MS / General Punctuation: U+2047-205E
- serif / Superscripts and Subscripts: U+2070-2071, U+2074-208E, U+2090-209C
- sans-serif / Superscripts and Subscripts: U+2070-2071, U+2074-208E, U+2090-209C
- monospace / Superscripts and Subscripts: U+2070-2071, U+2074-208E, U+2090-209C
- Arial Unicode MS / Superscripts and Subscripts: U+2071, U+2090-209C
- serif / Currency Symbols: U+20A0-20AB, U+20AD-20BF
- sans-serif / Currency Symbols: U+20A0-20AB, U+20AD-20BF
- monospace / Currency Symbols: U+20A0-20AB, U+20AD-20BF
- Arial Unicode MS / Currency Symbols: U+20AD-20BF
- serif / Letterlike Symbols: U+2100-2121, U+2123-214F
- sans-serif / Letterlike Symbols: U+2100-2121, U+2123-214F
- monospace / Letterlike Symbols: U+2100-2121, U+2123-214F
- Arial Unicode MS / Letterlike Symbols: U+2139-214F
- serif / Number Forms: U+2150-218B
- sans-serif / Number Forms: U+2150-218B
- monospace / Number Forms: U+2150-218B
- Arial Unicode MS / Number Forms: U+2150-2152, U+2183-218B
- serif / Arrows: U+2190-21FF
- sans-serif / Arrows: U+2190-21FF
- monospace / Arrows: U+2190-21FF
- Arial Unicode MS / Arrows: U+21EB-21FF
- serif / Mathematical Operators: U+2200-22FF
- sans-serif / Mathematical Operators: U+2200-22FF
- monospace / Mathematical Operators: U+2200-22FF
- Arial Unicode MS / Mathematical Operators: U+22F2-22FF
- serif / Miscellaneous Technical: U+2300-23FF
- sans-serif / Miscellaneous Technical: U+2300-23FF
- monospace / Miscellaneous Technical: U+2300-23FF
- Arial Unicode MS / Miscellaneous Technical: U+2301, U+237B-2394, U+2396-23FF
- serif / Enclosed Alphanumerics: U+2460-24FF
- sans-serif / Enclosed Alphanumerics: U+2460-24FF
- monospace / Enclosed Alphanumerics: U+2460-24FF
- Arial Unicode MS / Enclosed Alphanumerics: U+24EB-24FF
- serif / Box Drawing: U+2500-257F
- sans-serif / Box Drawing: U+2500-257F
- monospace / Box Drawing: U+2500-257F
- serif / Block Elements: U+2580-259F
- sans-serif / Block Elements: U+2580-259F
- monospace / Block Elements: U+2580-259F
- Arial Unicode MS / Block Elements: U+2596-259F
- serif / Geometric Shapes: U+25A0-25FF
- sans-serif / Geometric Shapes: U+25A0-25FF
- monospace / Geometric Shapes: U+25A0-25FF
- Arial Unicode MS / Geometric Shapes: U+25F0-25FF
- serif / Miscellaneous Symbols: U+2600-26FF
- sans-serif / Miscellaneous Symbols: U+2600-26FF
- monospace / Miscellaneous Symbols: U+2600-26FF
- Arial Unicode MS / Miscellaneous Symbols: U+2614-2619, U+2670-26FF
- serif / Dingbats: U+2700-27BF
- sans-serif / Dingbats: U+2700-27BF
- monospace / Dingbats: U+2700-27BF
- Arial Unicode MS / Dingbats: U+2700, U+2705, U+270A-270B, U+2728, U+274C, U+274E, U+2753-2755, U+2757, U+275F-2760, U+2768-2775, U+2795-2797, U+27B0, U+27BF
- serif / CJK Symbols and Punctuation: U+3001-303F
- sans-serif / CJK Symbols and Punctuation: U+3001-303F
- monospace / CJK Symbols and Punctuation: U+3001-303F
- Arial Unicode MS / CJK Symbols and Punctuation: U+3038-303E
- serif / Hiragana: U+3041-3096, U+3099-309F
- sans-serif / Hiragana: U+3041-3096, U+3099-309F
- monospace / Hiragana: U+3041-3096, U+3099-309F
- Arial Unicode MS / Hiragana: U+3095-3096, U+309F
- serif / Katakana: U+30A0-30FF
- sans-serif / Katakana: U+30A0-30FF
- monospace / Katakana: U+30A0-30FF
- Arial Unicode MS / Katakana: U+30A0, U+30FF
- serif / Bopomofo: U+3105-312F
- sans-serif / Bopomofo: U+3105-312F
- monospace / Bopomofo: U+3105-312F
- Arial Unicode MS / Bopomofo: U+312D-312F
- serif / CJK Unified Ideographs: U+4E00-9FFC
- sans-serif / CJK Unified Ideographs: U+4E00-9FFC
- monospace / CJK Unified Ideographs: U+4E00-9FFC
- Arial Unicode MS / CJK Unified Ideographs: U+9FA6-9FFC
- serif / Hangul Syllables: U+AC00-D7A3
- sans-serif / Hangul Syllables: U+AC00-D7A3
- monospace / Hangul Syllables: U+AC00-D7A3
- serif / Alphabetic Presentation Forms: U+FB00-FB06, U+FB13-FB17, U+FB1D-FB36, U+FB38-FB3C, U+FB3E, U+FB40-FB41, U+FB43-FB44, U+FB46-FB4F
- sans-serif / Alphabetic Presentation Forms: U+FB00-FB06, U+FB13-FB17, U+FB1D-FB36, U+FB38-FB3C, U+FB3E, U+FB40-FB41, U+FB43-FB44, U+FB46-FB4F
- monospace / Alphabetic Presentation Forms: U+FB00-FB06, U+FB13-FB17, U+FB1D-FB36, U+FB38-FB3C, U+FB3E, U+FB40-FB41, U+FB43-FB44, U+FB46-FB4F
- Arial Unicode MS / Alphabetic Presentation Forms: U+FB1D
- serif / Arabic Presentation Forms-A: U+FB50-FBC1, U+FBD3-FD3F, U+FD50-FD8F, U+FD92-FDC7, U+FDF0-FDFD
- sans-serif / Arabic Presentation Forms-A: U+FB50-FBC1, U+FBD3-FD3F, U+FD50-FD8F, U+FD92-FDC7, U+FDF0-FDFD
- monospace / Arabic Presentation Forms-A: U+FB50-FBC1, U+FBD3-FD3F, U+FD50-FD8F, U+FD92-FDC7, U+FDF0-FDFD
- Arial Unicode MS / Arabic Presentation Forms-A: U+FBB2-FBC1, U+FDFC-FDFD
- serif / Halfwidth and Fullwidth Forms: U+FF01-FFBE, U+FFC2-FFC7, U+FFCA-FFCF, U+FFD2-FFD7, U+FFDA-FFDC, U+FFE0-FFE6, U+FFE8-FFEE
- sans-serif / Halfwidth and Fullwidth Forms: U+FF01-FFBE, U+FFC2-FFC7, U+FFCA-FFCF, U+FFD2-FFD7, U+FFDA-FFDC, U+FFE0-FFE6, U+FFE8-FFEE
- monospace / Halfwidth and Fullwidth Forms: U+FF01-FFBE, U+FFC2-FFC7, U+FFCA-FFCF, U+FFD2-FFD7, U+FFDA-FFDC, U+FFE0-FFE6, U+FFE8-FFEE
- Arial Unicode MS / Halfwidth and Fullwidth Forms: U+FF5F-FF60, U+FFA0
- serif / Mathematical Alphanumeric Symbols: U+1D400-1D454, U+1D456-1D49C, U+1D49E-1D49F, U+1D4A2, U+1D4A5-1D4A6, U+1D4A9-1D4AC, U+1D4AE-1D4B9, U+1D4BB, U+1D4BD-1D4C3, U+1D4C5-1D505, U+1D507-1D50A, U+1D50D-1D514, U+1D516-1D51C, U+1D51E-1D539, U+1D53B-1D53E, U+1D540-1D544, U+1D546, U+1D54A-1D550, U+1D552-1D6A5, U+1D6A8-1D7CB, U+1D7CE-1D7FF
- sans-serif / Mathematical Alphanumeric Symbols: U+1D400-1D454, U+1D456-1D49C, U+1D49E-1D49F, U+1D4A2, U+1D4A5-1D4A6, U+1D4A9-1D4AC, U+1D4AE-1D4B9, U+1D4BB, U+1D4BD-1D4C3, U+1D4C5-1D505, U+1D507-1D50A, U+1D50D-1D514, U+1D516-1D51C, U+1D51E-1D539, U+1D53B-1D53E, U+1D540-1D544, U+1D546, U+1D54A-1D550, U+1D552-1D6A5, U+1D6A8-1D7CB, U+1D7CE-1D7FF
- monospace / Mathematical Alphanumeric Symbols: U+1D400-1D454, U+1D456-1D49C, U+1D49E-1D49F, U+1D4A2, U+1D4A5-1D4A6, U+1D4A9-1D4AC, U+1D4AE-1D4B9, U+1D4BB, U+1D4BD-1D4C3, U+1D4C5-1D505, U+1D507-1D50A, U+1D50D-1D514, U+1D516-1D51C, U+1D51E-1D539, U+1D53B-1D53E, U+1D540-1D544, U+1D546, U+1D54A-1D550, U+1D552-1D6A5, U+1D6A8-1D7CB, U+1D7CE-1D7FF
- Arial Unicode MS / Mathematical Alphanumeric Symbols: U+1D400-1D454, U+1D456-1D49C, U+1D49E-1D49F, U+1D4A2, U+1D4A5-1D4A6, U+1D4A9-1D4AC, U+1D4AE-1D4B9, U+1D4BB, U+1D4BD-1D4C3, U+1D4C5-1D505, U+1D507-1D50A, U+1D50D-1D514, U+1D516-1D51C, U+1D51E-1D539, U+1D53B-1D53E, U+1D540-1D544, U+1D546, U+1D54A-1D550, U+1D552-1D6A5, U+1D6A8-1D7CB, U+1D7CE-1D7FF
- serif / Miscellaneous Symbols and Pictographs: U+1F300-1F5FF
- sans-serif / Miscellaneous Symbols and Pictographs: U+1F300-1F5FF
- monospace / Miscellaneous Symbols and Pictographs: U+1F300-1F5FF
- Arial Unicode MS / Miscellaneous Symbols and Pictographs: U+1F300-1F5FF
- serif / Emoticons: U+1F600-1F64F
- sans-serif / Emoticons: U+1F600-1F64F
- monospace / Emoticons: U+1F600-1F64F
- Arial Unicode MS / Emoticons: U+1F600-1F64F
- serif / Supplemental Symbols and Pictographs: U+1F900-1F978, U+1F97A-1F9CB, U+1F9CD-1F9FF
- sans-serif / Supplemental Symbols and Pictographs: U+1F900-1F978, U+1F97A-1F9CB, U+1F9CD-1F9FF
- monospace / Supplemental Symbols and Pictographs: U+1F900-1F978, U+1F97A-1F9CB, U+1F9CD-1F9FF
- Arial Unicode MS / Supplemental Symbols and Pictographs: U+1F900-1F978, U+1F97A-1F9CB, U+1F9CD-1F9FF

</details>
