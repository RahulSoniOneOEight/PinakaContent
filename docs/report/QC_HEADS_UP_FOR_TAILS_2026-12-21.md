# QC — Heads Up For Tails new-category run (2026-12-21)

**Scope:** first real new-category run of the two-pass research → reconcile →
auto-author → v2.1 build flow, on **Heads Up For Tails** (pet food) vs **Royal Canin**
and **Supertails**, one creative each (3 total), in
`runs/heads-up-for-tails-2026-12-21/`.

**Lane (change-delivery SOP):** C — new validated inputs (`brand_assets.json`,
`category_research.json`) + schema/dependency fixes; local tooling only.

**Outcome:** flow completed end-to-end and produced Sheet 1, Sheet 2 and a 16-slide
deck (PDF + 16 PNGs) with **0 workbook issues, 0 deck issues**. 20 gaps/defects
were found across the new-category path (build, workbook text, scoring, rules,
deck) and fixed; remaining limitations are listed below.

---

## 1. Sample (all sources read 2026-12-21)

| ID | Brand | Ad (Meta Ad Library, India, active) | Creative | Format | Match |
|---|---|---|---|---|---|
| C0-12 | Heads Up For Tails | `https://www.facebook.com/ads/library/?id=2045064642780382` (started 18 Aug 2026) | NutriMeow cat food: "Before you buy cat food, look for one word: Taurine" + ₹65 bar; cat + red pouch | Image 9:16 (338×600) | Same product type |
| C1-1 | Royal Canin | `https://www.facebook.com/ads/library/?id=1540424464904836` (started 16 Dec 2026) | Royal Canin Adult Shih Tzu dry dog food 1.5 kg pack (Veterinary Recommended seal) | Image 1:1 (600×600) | Same product type |
| C2-1 | Supertails | `https://www.facebook.com/ads/library/?id=3957779394365081` (started 24 Nov 2026) | Supertails retail ad for Drools Optimum Performance Adult dry dog food 1.0 kg | Image 1:1 (600×600) | Same product type |

Notes: the sample is **Directional** (1 focal + 2 rival ads). The two rival ads are
dog dry-food product ads; the focal ad is a cat wet-food education creative, so
rival averages are category context, not a like-for-like norm (recorded in
`Creatives!A18`). Supertails is a retailer running a Drools SKU.

## 2. Flow executed

1. **Preflight (before authoring):**
   `python tools/v21_pack_author.py --brief runs/heads-up-for-tails-2026-12-21/brief.json --run runs/heads-up-for-tails-2026-12-21 --preflight`
   → correctly **blocked**: no vertical pack fits `product_type: "pet food"`; client
   codebook missing. Brand assets OK (2 sourced candidates).
2. **Pass 1 research intake + Pass 2 reconcile:**
   `python tools/pipeline.py runs/heads-up-for-tails-2026-12-21 research`
   → loaded supplied `category_research.json` (web research: 45 candidate options,
   6 sources: NutriMeow/HUFT pages, Business Standard, PulseAI, IndianTelevision
   Supertails report, Inc42), reconciled with observed labels → `proposal.json`.
3. **Auto-author without approval:**
   `python tools/v21_pack_author.py --auto --run runs/heads-up-for-tails-2026-12-21`
   → `awaiting_approval` (rc 2), nothing written, `auto_author_audit.json` written.
4. **Auto-author with human checkbox:**
   `python tools/v21_pack_author.py --auto --run runs/heads-up-for-tails-2026-12-21 --human-approved --pack-id pet-food-1.0 --client-id heads-up-for-tails --out knowledge/v21/verticals/pet-food-1.0.json --client-out knowledge/v21/clients/heads-up-for-tails-cep-1.0.json`
   → `written`: vertical pack `pet-food-1.0` + client codebook
   `heads-up-for-tails-cep-1.0`, all six bound params `provisional`
   (research-only options included by human approval; STR-14 `not_applicable`,
   display name "Persona need"; relabel `Dermat / expert` → `Vet / nutrition expert`).
5. **Build + QC:**
   `python tools/pipeline.py runs/heads-up-for-tails-2026-12-21 v21`
   → `v2.1 sheets: {'creatives': 3, 'formula_cells': 3513, 'insights': 24, 'actions': 4} · 0 issues · 0 warnings`
   → `v2.1 deck: 16 slides · 16 PNGs · pdf=True · 0 issues` (4 expected whitespace warnings).

## 3. Outputs

Run folder `runs/heads-up-for-tails-2026-12-21/` (Git-ignored):

| File | Size |
|---|---|
| `Heads Up For Tails - Sheet 1.xlsx` | 239,188 bytes |
| `Heads Up For Tails - Sheet 2.xlsx` | 120,639 bytes |
| `deck_v21/out/deck.pdf` (16 pages) | 476,323 bytes |
| `deck_v21/out/slide-*.png` (16) | — |
| `category_research.json`, `proposal.json`, `auto_author_audit.json`, `v21_qc.json`, `deck_qc.json` | — |

Desktop copies (hash-verified): `C:\Users\LENOVO\Desktop\Heads Up For Tails - Benchmark Output - 2026-12-21\`
(Sheet 1, Sheet 2, Creative Deck PDF).

New category artifacts in the repo:
`knowledge/v21/verticals/pet-food-1.0.json`,
`knowledge/v21/clients/heads-up-for-tails-cep-1.0.json` (both `provisional`,
human-approved from research + observed evidence).

## 4. QC checks (final build)

| Check | Result |
|---|---|
| Full test suite | **388 passed** |
| Workbook QC (`v21_qc.json`) | 0 issues, 0 warnings; 3 creatives, 3,513 formula cells, 24 insights, 4 actions |
| Deck QC (`deck_qc.json`) | 0 issues, 16 slides, 16 PNGs, 16-page PDF, 4 known whitespace warnings |
| Cached Excel errors | 0 |
| Unlinked creative codes (output tabs) | 0 (ERRC grid takeaway `C0-12` now linked) |
| Skincare / template residue scan (broad token list) | 0 cells (after fixes; see §5) |
| Strategy tabs × 3 takeaways | 8 of 8 present |
| Read me codebook provenance | `core-2.1 · pack pet-food-1.0+heads-up-for-tails-cep-1.0 · client heads-up-for-tails-cep-1.0 · not applicable in this pack: STR-14` |
| CEP map (cached) | `Health & ingredient concern` Focal observed — validate; `Breed-specific need` Rival observed — validate; `Daily mealtime routine` Rival observed — validate; others Not observed — test relevance; `Not clear` Avoid |
| Landscape (cached) | zero-count options read "Not observed"; STR-14 ("Persona need") rows cleared and hidden (10 rows) |
| Persuasion levers authority proxy (cached) | ✓ on focal and Supertails (relabel `Dermat` → `Vet` works) |
| Brand assets tab | 2 sourced candidate assets (NutriMeow wordmark, NutriMeow red pouch), observed C0-12, checked all 3, "Survey needed", recall untested |
| Deck copy | No "our / we / us" on any of the 16 PDF pages; no beauty/coffee tokens in `slides.md` |
| Visual inspection | Slides 1, 2, 3, 4, 5, 6, 7, 8, 11, 13, 15, 16 rendered and checked |
| Excel recalculation flags | Both workbooks `calcMode=auto`, `fullCalcOnLoad=True`, `forceFullCalc=True` |

Key run findings (directional): cover "Your ad opens strong, but Remember trails
rivals"; Stop 100% vs 25% (rivals), Remember 88% vs 100% (−12 pts), Trust 75% vs
38%; no red flag hits the focal ad; 4 actions: retargeting offer test,
cold-audience problem-aware ad test, keep what works (protect), test candidate-cue
recall and uniqueness.

## 5. Gaps found and fixed during this run

| # | Symptom | Root cause | Fix |
|---|---|---|---|
| 1 | Build crashed: `Cannot convert [list] to Excel` | `apply_job_fit` wrote research `job_fit` list values straight into cells | `tools/v21_strategy.py`: coerce list/tuple to `"; "` text; test in `test_v21_strategy.py` |
| 2 | Pack lost `job_fit` (Framework guardrails empty) | `build_pack` did not copy `job_fit` from draft | `tools/v21_pack_author.py`: `build_pack` includes `job_fit`; test |
| 3 | Persuasion authority proxy would miss "Vet / nutrition expert" | research `relabel` never reached the pack (`reconcile`/`map_to_draft`/`validate` dropped it) | `tools/v21_research.py` validates relabel; `tools/v21_discovery.py` copies relabel + `map_to_draft` carries it; `tools/v21_pack_author.validate` preserves relabel; tests |
| 4 | STR-14 displayed "Not applicable in this pack" instead of "Persona need" | `reconcile` dropped research `display_name` / `reason` | `tools/v21_discovery.reconcile` copies both; test |
| 5 | Parameters tab for n/a param kept beauty question/assessment and `?` separators | `apply_to_workbook` only rewrote two cells; option list used literal `?` | `tools/v21_pack.py`: rewrite question / how-to-assess / benchmark / if-misses for n/a; use `—` separators; core-explainers fallback in `map_to_draft`; tests |
| 6 | Template beauty wording remained in non-beauty workbooks ("mature skin, parents", "names the skin problem", "applied on skin", "SPF", "tan line / blackheads") | template advice/explainers hard-coded beauty examples | `tools/v21_pack.apply_to_workbook`: expanded neutral wording map for non-beauty packs, applied to Parameters/Options/How to assess/Codebook/Scorecard/Fix list/Persuasion/Framework/Landscape; tests |
| 7 | Landscape kept STR-14 option rows after rename | `apply_to_lookup_tabs` looked up the old name ("Skin concern") after rename to "Persona need" | `tools/v21_pack.apply_to_lookup_tabs`: match old name and display name; clear + hide rows; test |
| 8 | Framework `A32` said "Heads Up For Tails ads (3)" for a 1-ad focal | template hard-codes focal ad count | `tools/v21_sheet_tabs.fix_framework_count` uses matrix focal count; test |
| 9 | ERRC grid takeaway quoting `C0-12` was not hyperlinked | `link_creatives` ran before `write_takeaways` | `tools/v21_sheet_tabs.finish`: takeaways written first, then links; verify 0 unlinked |
| 10 | Insight "Persona need 'Sensitivity' not observed in 0 coded ads" | WS/FOCAL_ONLY rules used merged core options for a `not_applicable` param | `tools/v21_rules.generate` skips `na_params` in both loops; test |
| 11 | Glance card titled "The numbers" for "Promise needs sound on" | variable deck had only 3 flag-title mappings | `tools/deck_flow_variable.glance`: title mappings for all common flags |
| 12 | Slide 5 card "Make a cold-audience Problem-aware ad naming" (dangling verb) | `_short` cut at 7 words, "naming" not a tail word | `tools/deck_flow_variable.TAIL_WORDS` + "naming" |
| 13 | Roadmap KPI chips cut mid-word ("Thumb-stop r", "Ad recall li") | 12-char hard slice | `tools/deck_flow_variable.roadmap`: split on `,;` and word-boundary clip at 16 chars ("Thumb-stop rate", "Ad recall lift", "CVR") |
| 14 | Slide 3 title grammar "Sound-off ready do not" | plural verb chosen when >1 gap but only first gap named | `tools/deck_flow_variable.ad_slide`: always "does not" |
| 15 | Facts-slide footer showed literal `?` separators | template string had `?` instead of `›` | `tools/deck_flow.facts`: `›` |
| 16 | Cover said "loses trust" while slide 2 showed "Trust is the strength" | cover picked lowest absolute stage even when it led rivals | `tools/deck_flow_variable.cover`: when a stage trails rivals, name it ("but Remember trails rivals"); test |
| 17 | Coding convention: static image had `Sound-off ready = Key supers`, firing "Promise needs sound on" | static images should be `n/a (image)` for GET-06 | run data fix (`v21_matrix.json`); recoded |
| 18 | Foxtale-specific hand-typed cells in Parameters/Framework/ERRC | template text needs per-run overrides (as in Blue Tokai) | `runs/heads-up-for-tails-2026-12-21/v21_localize.json`: overrides for Parameters I5/K27/K40/K46/I11, ERRC B8–B15, Framework D17/D18/D22/D50/B81–B91 |
| 19 | Scorecard per-ad Trust (Royal Canin 25%) disagreed with brand column (75%) and Stage scores; deck said rivals 38% while Stage scores said 12.5% | Engine `TRU-01` used a hard-coded AUTHORITY set that lacked the pack's category authority ("Vet / nutrition expert"), while the workbook Scores formula scores any hard signal 2 | `tools/v21_rules.py`: TRU-01 mirrors the Scores rule (0 None / 1 lone Creator-as-user / 2 any hard signal); `Engine.authority` extended with the pack relabel target of "Dermat / expert" (+ "Guarantee"); `pipeline.py` passes `_pack_relabel`. Now per-ad = brand = Stage scores = deck (Royal Canin Trust 75%, rivals 37.5%); tests |
| 20 | Scores tab showed `?` for `n/a (no ad text)` cells (GET-07/09/10/11 on packshots) | template Scores guard only treats `n/a (image)` as unscored | `tools/v21_sheet_tabs.fix_scores_na`: rewrite the guard to `LEFT(cell,3)="n/a"` so every n/a variant is blank; test |

## 6. Remaining limitations (not fixed)

- **Template count leftovers:** Sheet 1 `Read me!B12/B13/B21` and `Creatives!A2`
  still say "12 ads"; `Concept diversity!B19` says "each brand's 3 ads";
  `Brand vs sales mix!A17` says "no ad in the 12 … only one is feeling-led".
  `fix_readme`/`neutralise_template_notes` only replace some count phrases.
  Suggested fix: generalise the count rewrite to "The 12 ads", "× 12 ads",
  "each of the 12 ads", "each brand's 3 ads" and the mix read-line, or add
  per-run overrides.
- **Core explainer wording:** universal (non-bound) parameter explainers in
  `knowledge/v21/options.json` still carry some skincare examples (e.g., STR-13
  "mature skin, parents", STP-03 "names the skin problem", GET-04 "applied on
  skin", TRU-03 "%, hours, SPF"). Labels, coding and scores are unaffected; the
  workbooks neutralise them at build time for non-beauty packs, but the core JSON
  itself still reads beauty-first. This is the frozen core; a neutral rewrite
  should be a deliberate core-version change.
- **Evidence notes are label-derived:** `v21_evidence.json` in this local run was
  generated from the coded labels (matching the v1 Evidence rows), so annotated-ad
  notes on slide 3 read like "Text legibility: Medium". A full run should carry
  per-parameter evidence narratives (as in the Blue Tokai pilot).
- **Template Codebook capacity:** `apply_to_workbook` / dropdown alignment require
  a pack parameter's count to fit the template rows (core counts 8/9/12/9/7). The
  relaxed `BOUND` ranges allow fewer options, but counts above core cannot fit
  without inserting template rows. `pet-food-1.0` uses core counts, so unaffected.
- **Sample:** 1 creative per brand, Directional; mixed dog/cat and brand/retailer
  ads (see §1); not a market claim.
- **Excel UI check:** Excel/LibreOffice are not installed here. Cached values and
  recalc-on-open flags were verified; opening/recalculating/visually checking in
  Excel remains unverified.

## 7. Reproduce

```powershell
$env:PYTHONUTF8='1'
cd D:\ContentBenchmark
# research intake + reconcile (category_research.json already in run folder)
python tools/pipeline.py runs/heads-up-for-tails-2026-12-21 research
# human-approved auto-author (pack + client codebook are already written in knowledge/)
python tools/v21_pack_author.py --auto --run runs/heads-up-for-tails-2026-12-21 --human-approved `
  --pack-id pet-food-1.0 --client-id heads-up-for-tails `
  --out knowledge/v21/verticals/pet-food-1.0.json `
  --client-out knowledge/v21/clients/heads-up-for-tails-cep-1.0.json
# workbooks + deck + QC
python tools/pipeline.py runs/heads-up-for-tails-2026-12-21 v21
# tests
python -m pytest -q
```
