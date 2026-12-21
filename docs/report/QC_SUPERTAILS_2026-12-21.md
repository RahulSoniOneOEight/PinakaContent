# QC — pipeline pass + Supertails-client deck (2026-12-21)

**Scope:** (1) end-to-end QC of the v2.1 pipeline (research → pack preflight →
workbooks → deck → QC) and the guidelines; (2) re-use the last run's sample
(`runs/heads-up-for-tails-2026-12-21/`, 3 pet-food creatives) with **Supertails
as the client** (focal brand), in `runs/supertails-2026-12-21/`.

**Lane (change-delivery SOP):** C — tooling + new run inputs; local only.

**Outcome:** full test suite **402 passed**; both runs rebuild with
**0 workbook issues / 0 warnings** and **0 deck issues** (16 slides, 16 PNGs,
16-page PDF on each). 12 pipeline gaps found on the Supertails re-run and fixed.

---

## 1. Run executed

| Step | Command | Result |
|---|---|---|
| Unit/regression suite | `python -m pytest -q` | 402 passed (was 391; +11 tests) |
| HUFT deck regression | `python tools/pipeline.py runs/heads-up-for-tails-2026-12-21 deck` | 16 slides · 16 PNGs · pdf=True · **0 issues** |
| Supertails research reconcile | `python tools/pipeline.py runs/supertails-2026-12-21 research` | 45 candidate options; proposal rewritten |
| Supertails preflight | `v21_pack_author.py --brief … --run … --preflight` | pack OK, client codebook `supertails-cep-1.0` OK, 2 sourced assets |
| Supertails build + deck | `python tools/pipeline.py runs/supertails-2026-12-21 v21` | `{'creatives': 3, 'formula_cells': 3513, 'insights': 21, 'actions': 4}` · **0 issues · 0 warnings**; deck **0 issues** |

Supertails run (`runs/supertails-2026-12-21/`):
`Supertails - Sheet 1.xlsx`, `Supertails - Sheet 2.xlsx`,
`deck_v21/out/deck.pdf` + 16 PNGs, `v21_qc.json`, `deck_qc.json`,
`proposal.json`, `auto_author_audit.json`.

Workbook spot-checks: Read me B5 `3 live paid ads: 1 Supertails, 2 rival ads from
Heads Up For Tails, Royal Canin…`; codebook line
`core-2.1 · pack pet-food-1.0+supertails-cep-1.0 · client supertails-cep-1.0`;
Scorecard header `Supertails | Heads Up For Tails | Royal Canin | Rivals (2) |
Supertails vs rivals`; template brand residue = **0 cells**.

## 2. Supertails-client inputs (same sample, new focal)

Creative slot rotation (template slot groups: `C0-*` = focal brand, then rivals):

| Old id / brand | New id / brand |
|---|---|
| C2-1 · Supertails | **C0-12 · Supertails (focal)** |
| C0-12 · Heads Up For Tails | C1-1 · Heads Up For Tails |
| C1-1 · Royal Canin | C2-1 · Royal Canin |

Rewritten inputs: `v21_matrix.json` (`brand: Supertails`, labels re-keyed, frames
→ new media), `creatives.json`, `v21_evidence.json` (keys re-keyed),
`brand_assets.json` (Supertails ad candidates: Drools wordmark, Drools pack),
`brief.json` (Supertails), `v21_localize.json` (`brand_map` +
Supertails-specific overrides for read-me counts, Creatives caveat, ERRC,
Framework next-brief), `v21_config.json` (out files + `client_pack`).
New repo artifact: `knowledge/v21/clients/supertails-cep-1.0.json` (same
pet-food CEP vocabulary, brief hash `70392df2e87b3f34` pinned to the Supertails
brief). Logo: Supertails dark-theme mark saved as `media/logos/C0.png` (`C0` =
focal brand slot).

Supertails focal results (directional): Stop 0% vs 75% (−75), Get 86% vs 92%
(−6), Trust 0% vs 75% (−75), Remember 100% vs 94% (+6), Act 67% vs 100% (−33),
Fit 100% vs 100% (0); Overall 76% vs 92% (−16). Flags on the Supertails ad:
Opener is generic, No hard trust signal. 4 actions (fix hard proof; retargeting
offer test; cold-audience problem-aware ad; keep what works).

## 3. Gaps found and fixed

| # | Symptom (seen on the Supertails run) | Root cause | Fix |
|---|---|---|---|
| 1 | Slide 3 body ran 30px past the body zone; band overlapped footer | 5 notes (4 gaps + 1 strength) no longer fit after the plain-English `sub` line was added; `check.py` failed (1 issue) | `deck_flow_variable.ad_slide`: notes column gap 14px → 6px; verified 5 notes fit |
| 2 | Slide 3 band said “keep the opening; rebuild the close…” although the opening hook is Supertails' top gap | band sentence hard-coded for the HUFT/Foxtale pattern | `_what_it_means(strength, gaps)` built from the ad's own strength + top two gaps (+ plain verb maps) |
| 3 | Cover: “Your ad opens strong, but attention grab trails rivals” (contradiction) | headline hard-coded “opens strong” unless the length fallback hit | `cover()`: “opens strong” only when Stop leads; otherwise `<Best> beats rivals, but <weak> trails rivals` → shortened fallback |
| 4 | Slide 2: “The ad opens strong; Attention grab is the gap to close” + “The one place…” when 4 stages trail + only 3 cards + huge empty cards | glance title text, gap sentence, and card padding were tuned to the HUFT shape | `glance()`: data-driven title, gap sentence (`Trails rivals in 4 of 6 stages.`), 5-card padding from remaining gaps/strengths, data-driven “So what” sentence |
| 5 | After padding to 5 cards, card 3 (fogg) wrapped and overlapped the next row (check.py did not flag it) | fogg card has the longest sub-line and landed in the 3-across top row | fogg card is moved to the wide bottom row when it would be among the first three; verified visually + check.py ok |
| 6 | Slide 5: “Keep the opening, fix the close, test the next bet” and “Keep the opening” item, though the opening is the gap | grid title hard-coded; `_short()` mapped “Keep what works” → “Keep the opening” | grid title built from the quadrants (`Keep what works, add hard proof, test the next bet`); removed the mapping |
| 7 | Slide 9: “Supertails trails at Stop and Get and Trust and Act” | `' and '.join(trail)` | natural list join (`Stop, Get, Trust and Act`), length-safe fallback |
| 8 | Slide 11: “Two flags hit every Supertails ad: no route, no proof” (actual flags: generic opener, no trust signal); “all 1 … ads” | title hard-coded to the Foxtale flags; read text plural bug | `flags()`: title built from the actual all-hit flags via a plain phrase map; singular/plural read text |
| 9 | Slide 12: “Rivals show a route to buy; you do not” (Supertails and HUFT both show a route); chip “avoid opener is generic” | title hard-coded; avoid-chip label map had 3 keys only | `rivals()`: title from the top avoid chips (`Rivals avoid generic openers and weak proof; you don't`); label map extended to all 10 flags |
| 10 | Ad profile titles: Royal Canin C1-1 titled “Your kind of hook, with proof and a route”; Lesson “Keep the opening; rebuild the close.”; Fix “Late close” on rival ads with no gap | `profile()` had a Foxtale-ID title map applied to every client (IDs repeat across runs) and fixed fallbacks | titles only for `focal == "Foxtale"` worked example; generic titles from row data; Fix/Lesson from strong/partial/gap rows (`No gap in the eight checks`) |
| 11 | Slide 4: park card “Keep the conversion ad running” (Supertails has no conversion ad); focal-only card “Test the difference / Only your ad uses this” | park copy fixed to HUFT; `len(op) < 24` cut “Complete & balanced nutrition” | park card from Brand vs sales mix verdict; focal-only/white-space option label allowed to 32 chars |
| 12 | Deck extractor could pick the wrong focal if worksheet order changes; 3–12 workbook builder could silently put brand labels over another brand's Scorecard formulas | extract defaulted focal to first creative row; no slot-group guard | `deck_flow.extract(..., focal=matrix["brand"])` from both builders; `v21_variable._check_brand_slots` fails closed when brand order ≠ slot group (C0/C1/C2) |
| 13 | Watch items on slide 11 repeated internal parameter names (`Hook sharpness (Hook sharpness · No hook)`) | `_param_plain` map covered 4 params only | added Opening hook, Proof, Problem link, Text volume, Copy length |

Tests added (in `tests/test_v21_strategy.py`): data-driven cover headline; glance
5 cards + data-driven title/band + fogg placement; glance padding; ad slide band
+ 6px gap; grid title; scorecard title; flags title; rivals title; profile
titles/lesson not reused; `_check_brand_slots` fail-closed; `extract` passes
`--focal`. Suite: **402 passed**.

## 4. Guidelines updated

- `docs/report/DECK_GUIDELINES.md` — new “Data-driven copy (applies to every
  run)” section; slide 2 five-card + fogg-row rule; slide 3 five-note fit +
  data-driven band; slide 4 `b1`/`b2` string props + park card rule; slide 5
  title rule; annex flags/rivals/profile title rules; logo `C0` = focal brand
  slot; updated anti-jargon checklist.
- `docs/report/DECK_SLIDE1_GUIDELINES.md` — headline rule (opens-strong
  condition + fallbacks) and logo rule (focal brand slot, never template mark).
- `docs/report/V21_PIPELINE.md` — brand/slot rule (3–12 builder) with the
  fail-closed guard; `--focal` deck extract; new “Re-using a run's data with
  another client as the focal brand” checklist; “Deck copy is data-driven”;
  variable-run QC + deck guideline QC listed.

## 5. Remaining limitations (not fixed)

- **Legacy 12-ad exact-template path** (`tools/deck_flow.py` cover/glance/
  choices/grid/ad_slide for the Foxtale 12-ID worked example) still contains its
  worked-example wording; all new runs (3–11, 13–20, or any run with IDs outside
  the Foxtale template) use `deck_flow_variable` and the shared data-driven annex
  writers fixed above.
- **Excel UI check:** re-open/recalc in Excel remains manual (environment has no
  Excel/LibreOffice); cached values and recalc flags verified.
- **Sample:** 1 creative per brand → “Indicative (small sample)”; re-using the
  same 3 ads with Supertails as focal does not change that.
- Static annotation pins on slide 3 are the template positions (not measured per
  image); noted as a visual-polish item, not a QC failure.
- `check.py` did not flag the slide-2 card overlap after padding; caught by
  visual inspection. A layout-level assertion for card overlap is not added.

## 6. Reproduce

```powershell
$env:PYTHONUTF8='1'
cd D:\ContentBenchmark
python -m pytest -q
python tools/pipeline.py runs/heads-up-for-tails-2026-12-21 deck
python tools/pipeline.py runs/supertails-2026-12-21 research
python tools/v21_pack_author.py --brief runs/supertails-2026-12-21/brief.json `
  --run runs/supertails-2026-12-21 --preflight
python tools/pipeline.py runs/supertails-2026-12-21 v21
```
