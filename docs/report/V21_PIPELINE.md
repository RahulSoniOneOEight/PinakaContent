# v2.1 sheets + deck pipeline

**Status:** key-output flow, updated 2026-12-12.
**Command:** `python tools/pipeline.py <run> v21`
**Deck-only command:** `python tools/pipeline.py <run> deck`
**Config:** `<run>/v21_config.json`

The **two Excel workbooks and the creative deck are the key output**:

- Sheet 1 — Parameters and Scores
- Sheet 2 — Insights and Strategy
- Creative deck — 7 numbered slides + 9 annexes (PDF and Slidev source)

No separate HTML build is part of this flow. The v1 HTML report is a legacy
output and is not required for v2.1 delivery.

## What it does

1. Reads the 69-parameter v2.1 Matrix and creative metadata.
2. Copies the approved Sheet 1 / Sheet 2 workbooks as format templates.
3. Fills both Matrices and the Creatives tab.
4. Adds a source link to every creative ID in the Matrix headers.
5. Adds Sheet 1's **Ad frames** sheet with every ad's source link and the saved
   screenshots used in the analysis.
6. Runs `tools/v21_rules.py` and writes 45 insights + 16 ranked actions into Sheet 2.
7. Preserves formulas and data validation in the score/fix/strategy layers.
8. Runs structural QC and writes `v21_qc.json`.
9. Calculates a values-only copy of both workbooks (the delivered workbooks keep
   their formulas).
10. Extracts `deck-data.json` from the calculated copies.
11. Builds the fixed 16-slide deck from `tools/creative_deck/`.
12. Renders all 16 slides at 1280 × 720, runs the layout/contrast/image checks,
    and exports `deck/out/deck.pdf`.
13. Writes `deck_qc.json`.

The v1 report pipeline is unchanged.

## Variable runs: 3?20 creatives

`schemas/v21_matrix.schema.json` accepts **3?20 creatives** and **3?20 labels
per parameter**. Two builders cover the range:

- **3?12:** `tools/v21_variable.py` keeps each selected creative in its approved
  slot and clears the rest.
- **13?20:** `tools/v21_dynamic.py` builds N-column tables from scratch, because
  the approved template only has twelve slots.

- The selected creatives stay in their original workbook slots; unselected slots
  are cleared, not filled with fake ads.
- Scorecard gate scores are recomputed for the selected ads.
- Flag denominators are recomputed (`of 1`, `of 2`, ?), not left at `of 3` /
  `of 9`.
- Sheet 2 runs the same rule engine on the smaller matrix. Actions are filtered
  to ads that exist in the run.
- The variable deck keeps the 7 main slides, the five comparison annexes, one
  profile per remaining ad (up to two), and a set-comparison slide.

For 13?20, the dynamic builder supports four brands and recomputes the
Landscape, CEP, assets, Fogg, persuasion, mix, ERRC and stage-score tabs. It does
not invent creative rows: every row comes from the input Matrix.

## Deck stage

The deck is the supplied `creative-deck` skill, vendored under
`tools/creative_deck/`:

- **7 main slides:** cover · at a glance · one ad · strategic choices · action
  grid · 12-week roadmap · offer.
- **9 annexes:** facts · scorecard · Fogg · red flags · rivals · four ad profiles.

The slide order, selection rules and look are fixed. The writer fills every
slide from `deck-data.json`; it does not copy the example deck.

Card rule: a findings slide always has five cards in a 3 + 2 `stat-grid`, each
with an icon and a one-line read; never four cards or a dead lower half. An
annotated-ad slide uses 2–3 bullet points and an icon per note, never a paragraph.
The v2.1 deck carries five comparison annexes plus up to four ad profiles. The
separate Blue Tokai pilot has its own 14-slide annex layout.

`tools/deck_flow.py`:

- `build` — recalculates the two workbooks, extracts deck data, copies the ad
  frames, writes `plan.yaml` and all 16 `slides/<id>.md` files, and assembles
  `slides.md`.
- `render` — installs the Slidev project if needed, starts Slidev, runs
  `check.py` over 16 slides, and exports the PDF.
- `qc` — checks 16 slides, 7 main + 9 annex, titles ≤ 55 characters, no
  placeholders, non-empty bodies, stage values, 12 ad frames, 16 rendered PNGs
  and a 16-page PDF.

### Deck config

```json
{
  "deck": true,
  "deck_dir": "deck",
  "render_deck": true,
  "deck_qc": "deck_qc.json",
  "creatives": "creatives.json"
}
```

Set `render_deck` to `false` to build the slides without launching Slidev.

Open the workbooks in Excel once to recalculate the formula layers. The deck
stage does its own headless calculation for extraction, so it does not depend on
Excel having cached values.

## Config

```json
{
  "sheet1_template": "C:/path/Foxtale - Sheet 1 - Parameters and Scores.xlsx",
  "sheet2_template": "C:/path/Foxtale - Sheet 2 - Insights and Strategy.xlsx",
  "matrix": "v21_matrix.json",
  "template_matrix": "v21_template_matrix.json",
  "out1": "v21_out1.xlsx",
  "out2": "v21_out2.xlsx",
  "memo": "C:/path/Foxtale - Insight memo.md",
  "qc": "v21_qc.json",
  "creatives": "creatives.json"
}
```

Relative paths are resolved against the run folder. If `matrix` is missing, it is extracted from the Sheet 1 template. If `template_matrix` is missing, it is extracted too.

## Input contract

`schemas/v21_matrix.schema.json`:

- 12 creatives, each with `id`, `brand`, `format`, and optional platform/placement/product match/date/url/why/frames.
- 69 parameters, each with `gate`, `id`, `name`, `type` (Choice/Quality/Note), `pick` (One/Many/Free text), and `labels` for all 12 creatives.

## QC

`tools/v21_flow.py qc` checks:

- exact Sheet 1 and Sheet 2 tab lists;
- 69 parameters and 12 creatives;
- 828 Matrix labels, no blanks;
- 12 Matrix source links, 12 Evidence source links and 12 Ad frames source links;
- at least 12 Ad frames images (36 in the Foxtale run);
- Sheet 1 and Sheet 2 Matrices agree;
- enough formula cells in the score layers;
- no `#REF!` / `#VALUE!` / `#NAME?` / `#DIV/0!` / `#N/A` / `#NUM!`;
- 45 insight rows and 16 action rows, with rule IDs matching `v21_rules.py`;
- memo exists.

`tools/deck_flow.py qc` checks:

- exactly 16 planned slides, 7 main + 9 annex, in the fixed order;
- each slide file has valid frontmatter, a non-empty body, and a title ≤ 55 characters;
- no `<<` placeholder remains;
- `slides.md` has 16 layouts;
- `deck-data.json` has 12 creatives, 7 stage rows with values, 45 insights and 16 actions;
- all 12 ad frames exist;
- with `render_deck`: 16 PNGs at 1280 × 720, 16 PDF pages, and `check.py` reports 0 layout/contrast/image errors.

## Boundary

`tools/v21_rules.py` regenerates Sheet 2's **All insights** and **Actionables**
from the Matrix. The strategy tabs (Landscape, CEP map, Brand assets, Fogg,
Persuasion, Concept diversity, Brand vs sales mix, ERRC, Framework) remain
formula/static template layers; their formulas recalculate from the Matrix and
Scores. The v1 HTML report is a separate legacy output; do not render it as part
of the v2.1 delivery unless the client asks for it.

## Tests

- `tests/test_v21_flow.py` — input schema, parameter code pattern, Matrix fingerprint.
- `tests/test_v21_rules.py` — rule engine runs, structured rows, blank Quality scores.
- `tests/test_deck_flow.py` — fixed slide order, formatting, title limit, missing-deck QC.

## Files

- `tools/v21_flow.py` — extract/build/fill/qc CLI.
- `tools/v21_rules.py` — 45-insight / 16-action engine.
- `tools/xlsx_calc.py` — headless formula calculation for the deck extractor.
- `tools/deck_flow.py` — deck build/render/qc CLI.
- `tools/creative_deck/` — vendored deck skill (scripts, template, references).
- `tools/pipeline.py` — `v21` and `deck` stages.
- `schemas/v21_matrix.schema.json` — input contract.
