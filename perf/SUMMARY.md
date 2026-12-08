# Blob.toPdf() performance

Collected on a workstation with `scripts/topdfcanary.py bench` and summarised with `scripts/topdfcanary.py perf-summary` (see README, *Performance*). The raw samples are kept outside the repository. CPU is the Apex CPU time of the Blob.toPdf() call; wall is its elapsed time inside Apex.

Generated 2026-12-07T19:16:54+00:00.

## Groups

| Engine and patch | Sessions | Renders | From | To | Sum of case median CPU | Median case CPU |
|---|---|---|---|---|---|---|
| accessible · Winter '27 Patch 14.2 (current) | 1 | 2380 | 2026-12-07T10:18 | 2026-12-07T11:16 | 10.86 s | 18.75 ms |

## Change since the previous summary

No previous summary to compare with.

## Warm-up

CPU for one pass over every case: first pass of a session 16.98 s, later passes 10.81 s (medians). Per-case medians absorb this; a session of a few samples reads slower than a long one.

## Time of day (current group, local time of the Mac)

| Part of day | Renders | Median CPU | Median wall |
|---|---|---|---|
| morning | 2293 | 19 ms | 21 ms |

## Slowest cases (current group, by median CPU; 230 timed)

| Case | OK / samples | CPU median | CPU p95 | Wall median | Wall p95 | Round trip | PDF size |
|---|---|---|---|---|---|---|---|
| `stress/large-table-5000` | 10/10 | 2.87 s | 3.35 s | 3.31 s | 4.45 s | 5.89 s | 15268 KB |
| `fonts/font-families` | 10/10 | 493 ms | 619 ms | 560.5 ms | 703 ms | 1.01 s | 225 KB |
| `stress/long-text-2000` | 10/10 | 457 ms | 563 ms | 499 ms | 1.55 s | 1.06 s | 826 KB |
| `i18n/sweep-symbols` | 10/10 | 379.5 ms | 639 ms | 394.5 ms | 1.29 s | 981 ms | 931 KB |
| `i18n/sweep-latin` | 10/10 | 270.5 ms | 480 ms | 303.5 ms | 512 ms | 778 ms | 275 KB |
| `fingerprint/fp14-synthetic-bold-outline` | 10/10 | 233 ms | 282 ms | 255 ms | 390 ms | 530 ms | 34 KB |
| `stress/many-pages-1000` | 10/10 | 221.5 ms | 426 ms | 261.5 ms | 449 ms | 794.5 ms | 1036 KB |
| `matrix/entities-01` | 10/10 | 137 ms | 184 ms | 201.5 ms | 523 ms | 537 ms | 106 KB |
| `i18n/scripts-arial-unicode-ms` | 10/10 | 135.5 ms | 187 ms | 138 ms | 355 ms | 493 ms | 60 KB |
| `matrix/entities-03` | 10/10 | 129.5 ms | 158 ms | 145.5 ms | 239 ms | 511 ms | 42 KB |
| `matrix/entities-02` | 10/10 | 128.5 ms | 169 ms | 137.5 ms | 272 ms | 480 ms | 70 KB |
| `ideas/idea02-cjk-line-wrapping` | 10/10 | 128 ms | 162 ms | 132.5 ms | 264 ms | 492.5 ms | 40 KB |
| `images/formats` | 10/10 | 126.5 ms | 153 ms | 922 ms | 1.68 s | 1.19 s | 28 KB |
| `fonts/aums-01-font-identity` | 10/10 | 123 ms | 142 ms | 156 ms | 244 ms | 441.5 ms | 19 KB |
| `known-issues/ki09-surrogate-pairs` | 10/10 | 122.5 ms | 146 ms | 141 ms | 254 ms | 441 ms | 17 KB |
| `fonts/aums-02-unicode-coverage` | 10/10 | 121.5 ms | 173 ms | 164 ms | 256 ms | 499.5 ms | 23 KB |
| `i18n/dir-rtl` | 10/10 | 120.5 ms | 163 ms | 134 ms | 337 ms | 395.5 ms | 26 KB |
| `ideas/idea03-devanagari-conjuncts` | 10/10 | 119.5 ms | 148 ms | 128.5 ms | 224 ms | 401 ms | 26 KB |
| `future/fut07-lower-greek` | 10/10 | 117 ms | 172 ms | 130.5 ms | 248 ms | 434.5 ms | 23 KB |
| `tables/paginated-header-footer` | 10/10 | 108.5 ms | 193 ms | 142.5 ms | 378 ms | 638 ms | 586 KB |
| `tables/paginated-no-repeat` | 10/10 | 98 ms | 318 ms | 111.5 ms | 341 ms | 560.5 ms | 503 KB |
| `quirks/pw02-same-transaction-file-image` | 10/10 | 82 ms | 97 ms | 792.5 ms | 1.71 s | 1.63 s | 15 KB |
| `i18n/sweep-latin-helvetica` | 10/10 | 66 ms | 157 ms | 69.5 ms | 163 ms | 570 ms | 308 KB |
| `known-issues/ki10-grayscale-png-rgb-iccp` | 10/10 | 50 ms | 63 ms | 137 ms | 371 ms | 326.5 ms | 11 KB |
| `stress/many-pages-100` | 10/10 | 43.5 ms | 127 ms | 49 ms | 257 ms | 430.5 ms | 121 KB |
| `fonts/custom-font-bold-italic` | 10/10 | 42.5 ms | 57 ms | 268.5 ms | 1.26 s | 628 ms | 50 KB |
| `stress/many-images-200` | 10/10 | 41 ms | 229 ms | 131.5 ms | 387 ms | 552 ms | 215 KB |
| `fingerprint/fp02-running-header-paginate` | 10/10 | 39 ms | 310 ms | 48.5 ms | 351 ms | 356.5 ms | 97 KB |
| `known-issues/ki03-page-top-content-kept` | 10/10 | 38.5 ms | 104 ms | 43 ms | 109 ms | 446.5 ms | 204 KB |
| `basics/invalid-markup` | 10/10 | 31.5 ms | 52 ms | 32 ms | 54 ms | 311.5 ms | 46 KB |

## Cases with failed renders (not timed when every render failed)

- `basics/html5-elements`: 10 of 10 failed
- `basics/null-input`: 10 of 10 failed
- `fingerprint/fp19-td-float`: 10 of 10 failed
- `fonts/custom-font-data-uri`: 10 of 10 failed
- `fonts/font-face`: 10 of 10 failed
- `known-issues/ki08-empty-css-url`: 10 of 10 failed
- `matrix/html5-02`: 10 of 10 failed
- `stress/deep-nesting-500`: 7 of 10 failed
- `stress/deep-nesting-tables-1000`: 10 of 10 failed
