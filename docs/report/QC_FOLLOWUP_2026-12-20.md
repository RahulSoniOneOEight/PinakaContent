# v2.1 follow-up QC — Blue Tokai (2026-12-20)

Follow-up to [`QC_PACK_IMPLEMENTATION_2026-12-15.md`](QC_PACK_IMPLEMENTATION_2026-12-15.md).
This fixes its eight open items as far as the available environment permits.
The three-ad sample is **Directional** (one focal and two rival creatives); it
does not establish market ownership, demand, ad performance or asset recall.

| Previously open | Resolution and evidence |
|---|---|
| Deck omitted codebook | Cover and method annex now disclose `core-2.1`, `coffee-1.0` and `blue-tokai-cep-1.0`, derived from Sheet 1's Read me. Rendered slides 1 and 16 visually checked. |
| CEP priorities overclaimed | Zero observations → “Not observed — test relevance”; focal/rival sightings → “observed — validate.” Repeated focal usage needs 3 focal and 3 rival ads before that phrase appears. Neither market size nor fit is inferred from ad frequency. Slide 4 also uses “Test,” not “Own/Defend.” |
| No brand-asset inventory | Optional sourced `brand_assets.json` (Blue Tokai: linked wordmark and illustrated Dhak pouch candidates) validates observed/checked creative IDs and a source. Unchecked brands stay blank, not zero; recall/uniqueness remain unassessed. Without inventory, the tab no longer treats generic REM-01 cue types as distinctive assets. |
| Job-fit must-haves copied | Four funnel-stage rules come from `job_fit` in the resolved vertical/client pack. Coffee guardrails reference brew, roast, blend, named buy route and offer conditions; the Framework tab labels them briefing guardrails, not impact estimates. |
| Formula labels zipped positionally | Removed positional mapping. Only explicit pack `relabel` entries translate legacy formula labels. A reordered pack keeps the same mapping; the unrelated skincare commitment proxy is marked not assessed for coffee. |
| Matrix dropdowns covered template options | Validation lists point to the active resolved Codebook rows. A not-applicable parameter offers only `n/a (not in pack)`; no empty hidden options can be selected. |
| Build gate trusted any present client file | The build now rejects missing non-default client codebooks, invalid/missing CEP options, duplicate labels, >5 overrides, absent justifications and a stale brief hash. Preflight uses the same gate. |
| Excel UI check unavailable | Delivered XLSX files retain formulas **and** cached values and set `calcMode=auto`, `fullCalcOnLoad=true`, `forceFullCalc=true`. Excel/LibreOffice are not installed here; opening, recalculating and visually inspecting inside Excel **remain unverified**. This is an external verification limit, not a passed Excel check. |

## Bundle checks

- Workbook QC: zero issues/warnings; 28 insights, 5 actions (the one-ad
  "same promise" monoculture inference was removed).
- Deck QC: 16 PNGs, 16-page PDF, zero errors, four known whitespace warnings.
- 3,593 retained formulas, cached where meaningful (unused/n/a references
  remain blank); zero cached Excel errors; zero unlinked
  creative-code cells in the output tabs; zero skincare/template-token hits.
- Eight strategy tabs have three takeaways each.
- Landscape and the Framework now call zero counts “Not observed,” not
  “Untapped” or proven white space.
- Product-cue action now says to test recognition and uniqueness of a
  candidate and use it only if validated; the deck card reads “Test
  candidate-cue recall and uniqueness.” The asset insight is worded as an
  observation in this sample.
- Slides 1, 2, 4, 5, 7 and 16 inspected from the final render; slide 1 carries
  the codebook footer, slide 4 uses test/validate language, slide 5 and 7 use
  the revised candidate-cue and “moments to test” copy. All 16 PDF pages have
  no “our/we/us” copy.
- Synthetic 13-creative workbook smoke check completed without overwriting
  the dynamic Concept diversity calculation or merged title. Synthetic
  20-creative smoke check passed workbook QC and assembled a 16-slide deck
  structurally (four ad profiles); deck rendering was not exercised for these
  synthetic samples.
- Full test suite: **358 passed** after narrowing `tests/test_flow.py`’s pilot
  copy fixture to exclude `deck_v21` (its `node_modules` filled the C: temp
  drive and broke four unrelated pipeline-state tests).

Run inputs under `runs/blue-tokai-2026-11-29/` are Git-ignored; the new
`brand_assets.json`, updated `v21_config.json`, workbooks and deck are retained
locally, not in the pushed repository. The refreshed Desktop delivery at
`C:\Users\LENOVO\Desktop\Blue Tokai - Final Output - 2026-12-13` was copied
from the final run and hash-verified (Sheet 1, Sheet 2, Creative Deck PDF).
The 14-slide pilot and pitch remain separate.
