# Arial Unicode MS: glyphs and characters

Arial Unicode MS 1.01 has **50,377 glyphs** but maps only **38,917 characters**. Both numbers are right.
About 11,460 glyphs have no character of their own. Shaping picks them: Arabic positional forms, Indic
conjuncts and half forms, and the like.

On 2026-12-08 (Winter '27 patch 14.3, accessible engine) `tools/bmp-sweep.py` rendered every code point of
the Basic Multilingual Plane in Arial Unicode MS. That is 63,421 code points in 32 renders, excluding
surrogates and control characters and including unassigned and private-use code points. Blob.toPdf()'s
embedded subset has no character map, so a sweep is the only way to read the coverage.

| | Characters |
|---|---:|
| Mapped to a glyph | **38,917** (the font's full character count) |
| Drawn with an outline | 38,895 |
| Mapped to a blank glyph (spaces) | 22: U+00A0, U+115F-1160, U+2000-200D, U+2028-2029, U+3000, U+3164, U+FFA0 |
| Not mapped | 24,504: unassigned code points, most of the private-use area, characters added after the font |

[FONT-COVERAGE.md](FONT-COVERAGE.md) shows 37,019 because its 47 blocks leave out these 1,876 drawn characters:

| Range | Drawn | Blocks |
|---|---:|---|
| U+0A00-0DFF | 470 | Gurmukhi, Gujarati, Oriya, Telugu, Kannada, Malayalam |
| U+0E80-0FFF | 233 | Lao, Tibetan |
| U+2400-24FF | 48 | Control Pictures, OCR |
| U+3100-31FF | 109 | Hangul Compatibility Jamo, Kanbun |
| U+3200-33FF | 451 | Enclosed CJK Letters and Months, CJK Compatibility |
| U+E000-F8FF | 43 | Private Use Area |
| U+F900-FAFF | 302 | CJK Compatibility Ideographs |
| U+FE00-FEFF | 197 | CJK Compatibility Forms, Small Form Variants, Arabic Presentation Forms-B |
| elsewhere | 23 | odd characters next to the swept blocks |

Nothing outside the BMP is drawn: no emoji, no mathematical alphanumerics.
