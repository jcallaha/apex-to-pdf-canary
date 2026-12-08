# Blob.toPdf() fails under parallel load on the accessible (tagged) PDF engine

**Summary.** With the release update *Render Visualforce Pages as Accessible (Tagged) PDFs (Beta)* in a
test run, `Blob.toPdf()` on a trivial, valid page sometimes fails with

    UNKNOWN_EXCEPTION: PDF generation failed.  Check the page markup is valid.

when several renders run at the same time, in separate Apex transactions. A few others get no response
for over a minute. The same page never fails one render at a time, and never fails at any concurrency on
the current (Flying Saucer) engine.

## Environment

* Developer Edition org, instance USA1044, Winter '27 (patches 14.2 and 14.3), API 68.0
* Release update *Render Visualforce Pages as Accessible (Tagged) PDFs (Beta)*: test run on (failing) and
  off (control)
* Apex REST resource `toPdfCanary/v1/render` (class `ToPdfCanaryService`): it calls
  `Blob.toPdf(html)` and returns the PDF. Each HTTP request is its own Apex transaction.

## Steps to reproduce

1. Use this page; every render uses it, differing only in the number:

   ```html
   <html><head><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"/></head><body>
   <p>PARALLEL render 7</p><div style="width:1in;height:1in;border:1px solid #c00"></div></body></html>
   ```

2. Render it 200 times one after another. All succeed.
3. Render it 200 times in 10 bursts of 20 simultaneous requests, with 15 s of quiet between bursts.

In this repository, `python scripts/topdfcanary.py parallel --target-org <alias>` does steps 2 and 3 and writes
`out/parallel.md`.

## Results (2026-12-08)

| Engine | At a time | Renders | Failed | Bursts with a failure | No response within 60 s |
|---|---:|---:|---:|---:|---:|
| Flying Saucer (test run off) | 1, 3, 10, 25 (continuous) | 1,040 | 0 | - | 0 |
| Flying Saucer (patch 14.3) | 1 | 200 | 0 | - | 0 |
| Flying Saucer (patch 14.3) | 10, bursts 15 s apart | 200 | 0 | 0 of 20 | 0 |
| Flying Saucer (patch 14.3) | 20, bursts 15 s apart | 200 | 0 | 0 of 10 | 0 |
| Accessible (test run on) | 1 | 300 | 0 | - | 0 |
| Accessible | 10, bursts 15 s apart | 200 | 19 | 10 of 20 | 1 |
| Accessible | 20, bursts 15 s apart | 200 | 25 | 9 of 10 | 3 |
| Accessible | 20, bursts 15 s apart (patch 14.3) | 200 | 26 | 7 of 10 | 8 |

* Every run of 200 parallel renders on the accessible engine had failures (12-13% of renders at 20 at a time).
  No run on Flying Saucer had any, with the same bursts on the same patch (1,640 renders in all).
* The failures are fast (about 0.2 s, against about 0.4 s for a good render), so the render is rejected
  rather than timing out. They come mostly in the first renders of a burst.
* The renders with no response within 60 s succeeded when the request was sent again 5 s later.
* Earlier, with 3 renders at a time across varied pages, about 3% failed with the same error. The same
  pages one at a time: 0 of 105.

## Expected

Each render succeeds, as it does one at a time and on Flying Saucer. If there is a concurrency limit, a
specific limit error rather than a message blaming the markup.

## Impact

Any org rendering PDFs from several users or jobs at once (batch Apex, Queueables, a busy Experience Cloud
site) would see random "check the page markup" failures on valid markup once the update is enforced
(Summer '27).
