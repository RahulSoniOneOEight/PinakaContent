# v2.1 sheets + deck pipeline

**Status:** key-output flow, updated 2026-12-20.
**Command:** `python tools/pipeline.py <run> v21`
**Deck-only command:** `python tools/pipeline.py <run> deck`
**Pitch-video command:** `python tools/pipeline.py <run> pitch`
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
6. Runs `tools/v21_rules.py` and writes the insights/actions supported by the
    actual sample (the Blue Tokai three-ad pilot has 28 insights and 5 actions).
7. Preserves formulas and data validation in the score/fix/strategy layers.
8. Runs structural QC and writes `v21_qc.json`.
9. Calculates a values-only copy of both workbooks (the delivered workbooks keep
   their formulas).
10. Extracts `deck-data.json` from the calculated copies.
11. Builds the fixed 16-slide deck from `tools/creative_deck/`.
12. Renders all 16 slides as 16:9 PNGs (2560 × 1440), runs the
    layout/contrast/image checks, and exports `deck/out/deck.pdf`.
13. Writes `deck_qc.json`.
14. Optionally builds the separate 30-second pitch video from the rendered deck
    (`pitch` stage; not part of the default `v21` run).

The v1 report pipeline is unchanged.

## Variable runs: 3–20 creatives

`schemas/v21_matrix.schema.json` accepts **3–20 creatives** and **3–20 labels
per parameter**. Two builders cover the range:

- **3–12:** `tools/v21_variable.py` keeps each selected creative in its approved
  slot and clears the rest. A full 12-slot template run uses all twelve slots
  through the same builder and QC as a 3-ad pilot (no separate legacy workbook
  path).
- **13–20 (or non-template creative IDs):** `tools/v21_dynamic.py` builds
  N-column tables from scratch, because the approved template only has twelve
  slots.

- The selected creatives stay in their original workbook slots; unselected slots
  are cleared, not filled with fake ads.
- **Brand/slot rule (3–12 builder):** the template's Scorecard brand columns
  read fixed column groups, so brand #1 (the focal `matrix["brand"]`) must sit
  in the `C0-*` slots, brand #2 in `C1-*`, brand #3 in `C2-*` and so on. The
  build fails closed with a message naming the offending creative when the
  order does not match (`v21_variable._check_brand_slots`) instead of writing
  another brand's numbers under the wrong label.
- Scorecard gate scores are recomputed for the selected ads.
- Flag denominators are recomputed (`of 1`, `of 2`, …), not left at `of 3` /
  `of 9`.
- Sheet 2 runs the same rule engine on the smaller matrix. Actions are filtered
  to ads that exist in the run.
- The variable deck keeps the 7 main slides and five comparison annexes. It uses
  up to four ad profiles; when fewer than four are available it fills the
  remaining annex slots with a set comparison and a method slide, so every run
  stays at 16 slides.
- The deck extractor is told the focal brand (`--focal matrix["brand"]`), so the
  deck follows the matrix brand even if worksheet order changes.

For 13–20, the dynamic builder supports four brands and recomputes the
Landscape, CEP, assets, Fogg, persuasion, mix, ERRC and stage-score tabs. It does
not invent creative rows: every row comes from the input Matrix.

### Re-using a run's data with another client as the focal brand

To show the same sample with a rival as the client (e.g. the 2026-12-21
pet-food run re-used with **Supertails** as client, in
`runs/supertails-2026-12-21/`):

1. Copy the run folder and rotate creative IDs so the new focal brand occupies
   the `C0-*` slot, the next rival `C1-*`, the next `C2-*` (single-pass remap
   across `v21_matrix.json`, `creatives.json`, `v21_evidence.json`,
   `brand_assets.json`, `v21_localize.json`; copy each `media/<id>/ad.jpg` to
   its new slot).
2. Set `matrix["brand"]` to the new focal brand and list the creative whose
   `brand` matches it in the `C0-*` slot (the slot guard above enforces this).
3. Write the new run's launch inputs from that client's own ad:
   - `brief.json` (brand, links, competitor list) and a client codebook
     `knowledge/v21/clients/<brand>-cep-1.0.json` whose `brief_hash` is the
     sha256 (first 16 hex) of that brief — a non-default pack requires it;
   - `v21_localize.json` with `brand_map` in slot order (`Foxtale`→focal,
     `Dot & Key`→rival 1, `The Derma Co`→rival 2) and `overrides` rewritten
     for the new focal ad (read-me counts, Creatives caveat, ERRC, Framework
     next-brief rows);
   - `brand_assets.json` candidates observed in the new focal ad;
   - the focal logo at `media/logos/C0.png` (`C0` = focal brand slot).
4. Set `out1` / `out2` / `client_pack` in `v21_config.json`, then run
   `python tools/pipeline.py runs/<run> research` (reconcile),
   `v21_pack_author.py ... --preflight` and `python tools/pipeline.py runs/<run> v21`.
5. Expect the deck to stay at 16 slides with 0 QC issues. When the new focal ad
   has more gaps than the old one, slide 3 still shows 5 notes (the notes
   column uses a 6px gap) and slide 2 always pads to five cards.

## Deck copy is data-driven

The deck never repeats a claim that only held for the Foxtale worked example:
cover/glance titles use `opens strong` only when the opening stage leads; the
“So what” and “What it means” sentences come from the run's own stages and gaps;
slide 5's title comes from the quadrants; annex titles come from the actual
flags, rival chips and stage list; ad-profile titles and lessons come from the
row data. See `DECK_GUIDELINES.md` for the per-slide rules and the
`deck_guidelines_qc` gate.

## Localising the template for a new client

The two workbooks are supplied as a format template, so they carry the first
client's brands, analyst notes and a few headline sentences. A run that belongs
to a different client must rewrite those layers. `v21_config.json` names a
localisation file:

```json
{ "localize": "v21_localize.json" }
```

```json
{
  "brand_map": {"Old Brand": "New Brand", "Old Rival": "New Rival"},
  "evidence": "v21_evidence.json",
  "overrides": {"Sheet 2": {"Actionables!A1": "Actionables — New Brand"}}
}
```

- `brand_map` rewrites brand names in cell text and in formula string literals.
  Longest key first, so `The Derma Co` is not damaged by a shorter key.
- `evidence` fills the Evidence tab from the run's own analyses, keyed by v1
  parameter ID per creative. Without it the template's notes would print under
  the new client's name.
- `overrides` sets or clears any cell the template wrote by hand (headline
  sentences, the Creatives caveat, strategy-tab examples). A `null` clears it.
- The Fix list's Brand column is rebuilt from the matrix, and rows for creatives
  the run does not use are removed; brand headers of unused template slots are
  cleared.

`tools/v21_localize.py` records what it changed, and the step runs after the
build and before QC.

A cell that no option can describe — a video-only check on a still, or a text
check on an ad with no copy — is written as `n/a (<reason>)`, for example
`n/a (image)`, `n/a (no ad text)` or `n/a (no CTA)`. `v21_rules.not_applicable()`
drops these from scores, averages and counts instead of scoring them as misses.

## Vertical packs: one spine, many categories

The 69 parameter definitions live in `knowledge/v21/core-2.1.json` and never
fork. Six parameters carry category-bound option vocabulary, and a **vertical
pack** supplies that vocabulary:

```text
knowledge/v21/verticals/beauty-1.0.json   # the original skincare wording (frozen)
knowledge/v21/verticals/coffee-1.0.json   # coffee buying moments, roaster authority
```

- A run pins its pack in `v21_config.json`: `"pack": "coffee-1.0"`. Legacy runs
  without a pack keep the beauty vocabulary. A new non-default pack requires
  a client CEP codebook; it cannot silently fall back to category moments.
- `tools/v21_pack.py` loads the pack, merges its option sets over the core
  options, rewrites the codebook tabs and the counting tabs (Landscape, CEP
  map), and exposes `select()` — a deterministic match of `brief.json`
  `product_type` against each pack's `fits` block. No match means the run needs
  a new vertical, never the closest pack.
- A pack may mark a parameter `not_applicable`. The engine then writes
  `n/a (not in pack)`, drops it from denominators, coded counts and CEP rows,
  instead of coding it as a miss or an empty opportunity.
- Explicit `relabel` entries in a pack adapt legacy formula-proxy labels;
  option order never determines semantic mappings. Matrix dropdowns follow
  the active resolved options, or the single n/a value.
- `job_fit` in the resolved vertical/client pack supplies four funnel-stage
  briefing guardrails; the Framework tab no longer inherits another client's
  must-haves.

### Authoring a pack without a human gate

`tools/v21_pack_author.py` takes a supplied draft (GPT) plus a supplied QC
verdict per parameter (DeepSeek Pro); **it does not call either model**.
It validates the inputs mechanically (option count, unique
labels, allowed parameters) and applies the fail-closed rule:

- QC says there is no genuine equivalent → the parameter becomes
  `not_applicable_in_pack`.
- QC clears it with a reservation → the parameter ships marked `provisional`.
- QC confidence is low → it does not ship.

Every outcome is written to `pack_qc.json` in the run folder, so the absence of
human review is replaced by a decision trail.

### Client codebook: CEP is per brand, not per category

Category Entry Points are a client framework — two coffee brands do not own the
same buying moments. A run therefore pins a **client codebook** in
`v21_config.json`:

```json
{ "pack": "coffee-1.0",
  "client_pack": "knowledge/v21/clients/blue-tokai-cep-1.0.json" }
```

- The client codebook is authored **from the brief, before the run**. Supply
  a draft and an independent QC verdict to the authoring command:
  `python tools/v21_pack_author.py --brief <brief.json> --draft <draft.json>
  --qc <qc.json> --client-id <brand> --params STR-11
  --client-out knowledge/v21/clients/<brand>.json`. The script does not call
  either model; without `--draft`, it only previews the vertical selection.
- It may override at most five parameters (`CLIENT_CAP`), each with a written
  justification, and it records the brief hash so the vocabulary is traceable
  to the brief it came from.
- Resolution order is core → vertical pack → client codebook, the client
  winning last. Everything the client does not name keeps the vertical wording,
  so comparability survives.
- A non-default vertical must declare a client codebook. A missing file,
  invalid CEP options, absent justification, excess client overrides or a
  stale brief hash blocks the build rather than falling back to a default.

### Brand-asset candidates and CEP evidence limits

`brand_assets.json` is an optional run input, referenced by `brand_assets` in
`v21_config.json`. Each named candidate lists the creative IDs where it was
observed, the IDs checked for it, a linked creative with the supporting
evidence, and its appearance. A brand whose creatives were not all checked
has a blank count, never zero. The Brand assets tab and takeaways explicitly
separate this inventory from generic REM-01 cue types and do not infer
recognition or uniqueness; those require a separate survey.

CEP map columns show observations in the sampled ads, not market ownership.
An unobserved moment reads “Not observed — test relevance,” not “Claim”;
observed moments are flagged to validate, and repeated focal use requires
three focal and three rival ads before that wording is available. Size and
fit are “Not assessed” without independently sourced estimates. The deck
uses test/validate language for these directional choices.

### Vocabulary discovery and research-driven auto-authoring (new categories)

For a **new category/business**, the category vocabulary can be induced from
research + observed creatives instead of hand-authored. See
`docs/report/V21_VOCABULARY_DISCOVERY.md` for the full design.

Two-pass flow:

1. **Pass 1 — research:** the agent runs search + short LLM research and saves
   `runs/<run>/category_research.json` (schema `v21_research`). Run
   `python tools/pipeline.py <run> research`: it validates the supplied file or
   builds a deterministic scaffold from `brief.json` (entry points/jobs only;
   no invented options).
2. **Pass 2 — reconcile:** if `v21_matrix.json` exists, `research` also calls
   `v21_discovery.propose(run, research=...)`, merging research candidates with
   observed labels/measures into `proposal.json` (research+observed,
   research-only, observed-only -> `proposed_new_core_options`).

Auto-authoring (replaces manual draft + independent-model QC):

```bash
python tools/v21_pack_author.py --auto --run runs/<run>               # awaiting_approval (nothing written)
python tools/v21_pack_author.py --auto --run runs/<run> --human-approved \
    --pack-id <category>-1.0 --out knowledge/v21/verticals/<category>-1.0.json \
    --client-id <brand> --client-out knowledge/v21/clients/<brand>-cep-1.0.json
```

- Mechanical validation + fail-closed run first; the human approval checkbox
  (`--human-approved` or `runs/<run>/approval.json` with `{"approved": true}`)
  is what writes the pack and client codebook. Without it the status is
  `awaiting_approval` and only `auto_author_audit.json` is written.
- **Research-only options are off by default.** They enter only with the human
  approval and ship `provisional`; evidence-derived confidence replaces the
  independent model (observed = medium/high, research-only = low).
- `--pack-id` / `--out` and `--client-id` / `--client-out` default to
  slug-derived names in `knowledge/v21/` when omitted.

## Strategy-tab takeaways and creative links

`tools/v21_sheet_tabs.py` finishes Sheet 2 after the matrix is filled:

- three computed takeaways on every strategy tab (Landscape, CEP map, Brand
  assets, Fogg, Persuasion, Concept diversity, Brand vs sales mix, ERRC),
  worded as a direction when the sample is small;
- a hyperlink from every creative code to its original ad, on every tab;
- Concept diversity ranged over the run's own columns (it used to divide by
  zero on a 3-ad run) and unused template ad columns hidden;
- hand-typed template notes that describe another category cleared, and old
  "of 12" counts corrected to the run's size.
- Sheet 1/2 `Read me` records the resolved codebook. The deck cover names
  that pack and the method annex discloses the core, vertical and client
  versions when the annex is present.

## Confidence label

The sample label has two levels, not three: **Directional** (fewer than 3 rival
ads, or fewer than 6 creatives in all) and **Established** (3+ rivals and 6+
creatives). It describes the sample, never the quality of the finding, and it
appears on the deck cover, the method slide and the workbook Read me.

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

The deck stage uses the **data-driven builder for every run** (3–20 creatives,
including a full 12-slot template run): `tools/deck_flow_variable.build`, then
`tools/deck_flow.render`, then `tools/deck_flow_variable.qc`. There is no
separate "12-ad worked example" deck path in the pipeline any more: the old
Foxtale-copy writers in `deck_flow.py` are kept only as the reference worked
example and are never called for a run.

- `deck_flow_variable.build` — recalculates the two workbooks, extracts deck
  data, copies the ad frames, writes `plan.yaml` and all 16 `slides/<id>.md`
  files, and assembles `slides.md`. Ad profiles follow the documented
  `profile-picks` rules (`slide_data.profile_picks` + `deck_flow.profile_picks`):
  slide 3, best remaining focal, exact rival, hook-sharing rival; when fewer
  than four profile ads exist the free annex slots become the set comparison and
  method slides.
- `deck_flow.render` — installs the Slidev project if needed, starts Slidev,
  runs `check.py` over 16 slides, and exports the PDF.
- `deck_flow_variable.qc` — checks 16 slides, 7 main + 9 annex, titles ≤ 55
  characters, no placeholders, non-empty bodies, stage values, the creative ad
  frames, only the slides in the plan, a matching PNG count and PDF page count,
  and runs `deck_guidelines_qc` on the slide markdown.
- Shared annex writers stay in `deck_flow.py` (`facts`, `scorecard`, `fogg`,
  `flags`, `rivals`, `profile`, `offer`) and are data-driven:
  - Annex 1 (`facts`): a run with one focal ad renders the focal ad through
    `profile(..., kind="Facts about your ads")` — the Annex 3 layout (image
    left; 8 rows, stage strip, Works / Fix or gap / Lesson right); a run with
    several focal ads renders one card per ad, up to 3, across the width;
  - flags uses a compact table when > 4 flag rows and shortens the watch list as
    rows grow (never overflows the footer);
  - notes on slide 3 clip long evidence to one line (`_clip_note`);
  - the cover logo is a dynamic prop: if no `media/logos/C0.png` is staged the
    `<img>` is not rendered (no Vite import error, no placeholder brand).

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

Delivered workbooks retain formulas with cached headless results and request
automatic full recalculation when Excel opens them. The deck uses its own
headless values. If Excel is unavailable, cached/error checks can pass but the
last interactive Excel UI/recalculation check remains unverified.

## Pitch stage: 30-second video

The pitch video is a **separate flow on the same deck**, not part of the Excel
build. It uses the 16 rendered slide PNGs and the approved 30-second template.
For the exact script do/don'ts, approved line shapes and failure modes, see
[`PITCH_SCRIPT_RULES.md`](PITCH_SCRIPT_RULES.md).

- logo intro + temple bell, then the deck cover;
- at-a-glance, annotated ad, choices, fix/test grid, roadmap;
- four annex flicks (scorecard, red flags, ad profile, rivals);
- offer, then the Calendly QR end card.

The script is derived from `deck-data.json`: the strongest stage becomes b2, the
weakest stage plus the two most common focal red flags becomes b3 (fitted to its
13-word limit), and the codebook count becomes b5. `b1a`, `b1b`, `b4` and `b6`
are fixed. If `pitch/script.json` exists it is reused only when
`pitch/script_meta.json` matches the current deck fingerprint (stages, rivals,
flags, focal IDs and parameter count), so human edits are not overwritten but
stale b2/b3 claims are not silently approved. `--rederive` or `"rederive": true`
replaces it with a fresh derived script, and `--script path` uses an explicit
approved file. A changed deck stops the run and asks for one of those two. A
client-approved script can make b2–b5 conversational (one colleague talking to
another); keep one voice, the fixed opening and close, and the same line limits.

```bash
python tools/pipeline.py <run> pitch
```

Default outputs, one per voice:

```text
pitch/Pinaka Studio pitch 30s - Indian male voice.mp4
pitch/Pinaka Studio pitch 30s - Indian female voice.mp4
pitch/thumbnail-1920.jpg
pitch/thumbnail-1280.jpg
pitch/pitch_qc.json
pitch/pitch_status.json
pitch/script_meta.json
```

The default voices are Kokoro `hm_omega:0.7+hm_psi:0.3` (Indian male blend) and
`hf_alpha` (Indian female). The spoken pitch uses the approved meeting voice
(“we” and “you”); audio may say “you”, “your”, “your creative” or “your ad”, but
it never speaks the client's name. The written deck remains second-person and
never says “our”, “we” or “us”.

Pitch QC checks the 55–72-word script, per-line limits, b3's word budget, four b4
phrases, exactly two “Pinaka Studio” mentions, no client name (case-insensitive,
with a narrow exception for generic stage words), b5's complete
“`<count>`-parameter analysis per creative” or “on `<count>` parameters” phrase
against the codebook size, no digits, no filler before slide
4, each line inside its slot, voice ending by 29.0 s, exactly 30.0 s of video,
H.264 1920 × 1080 at 30/1 fps, AAC 48 kHz stereo, a 1920 × 1080 attached cover,
both thumbnails, QR decoded from the final MP4 at 29.5 s against the exact
Calendly URL, and no page errors.

A full rerun starts by moving prior MP4s and thumbnails to `pitch/stale/`,
removing the old QC and writing `pitch_status.json`; a missing slide, malformed
script or changed-deck preflight failure marks the run `failed`, so it cannot
leave a clean report beside partial new files. `--plan-only` and `--no-film`
mark the project `planning`, keep the prior delivery QC, and `--no-film` writes
`pitch_plan.json` instead of a QC. `pitch_qc.json` records the deck fingerprint.
The picture uses the deck's finished slides; the camera moves to the annotated
notes at the `pins` cue, rather than inventing new pins.

Config (optional; `enabled` only controls whether a `v21` run also runs the
pitch stage):

```json
{
  "pitch": {
    "enabled": false,
    "deck_dir": "deck",
    "out_dir": "pitch",
    "rederive": false,
    "slide_map": {},
    "page_options": {},
    "intro_video": "",
    "intro_seconds": 2.1,
    "intro_fade": 0.3,
    "voices": [
      {"voice": "hm_omega:0.7+hm_psi:0.3", "name": "male_blend", "label": "Indian male voice"},
      {"voice": "hf_alpha", "name": "female", "label": "Indian female voice"}
    ]
  }
}
```

The opening defaults to the fixed
`tools/pitch_video/template/assets/pinaka-intro-2.5s.mp4`: 2.1 s of the actual
logo build, a 0.3 s fade, then the client cover. The reference's old cover is
never used.

A deck with a different order supplies `slide_map`. `page_options` cover a
three-ad comparison (`adMode: "wide"`), a full-width table glance
(`glanceMode: "wide"`) or a three-card test slide (`gridRings: false`). The Blue
Tokai 14-slide pilot uses `glance: 4`, `scorecard: 2`, `choices: 5`, `grid: 6`,
`roadmap: 7`, `offer: 8`, `profile: 11`, `rivals: 12`, with all three page
options above.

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
- with `render_deck`: 16 PNGs, 16 PDF pages, and `check.py` reports 0
  layout/contrast/image errors.

For **variable runs (3–12 creatives)** `tools/v21_variable.qc` checks the same
tab lists, the actual creative count and per-creative Matrix labels, the
Scorecard brand gate scores against the rule engine
(`v21_sheet_tabs.score_consistency_issues`), formula presence, cached values and
the `#REF!` family. `pipeline.py v21` runs it and reports
`v2.1 sheets: {'creatives': N, 'formula_cells': N, 'insights': N, 'actions': N} · 0 issues`.

`tools/deck_flow_variable.qc` additionally runs `deck_guidelines_qc` on the
generated slide markdown for any run:

- cover: framework footer, ad link, secondary `sub` line, no `Directional`;
- glance: “So what” band and card `sub` lines;
- ad: “What it means” band and note `sub` lines;
- choices: cards carry `icon`, `b1`, `b2`, `move`, `source`;
- grid: score scale `(out of 2)`;
- scorecard / sample: Stage key line;
- Fogg: `Motivation = desire · Ability = ease · Prompt = trigger`;
- flags: never blank (warning table, empty state + watch items);
- method: `Small sample (N rival ads)`, framework line, no `Directional`.

The pitch stage checks:

- the script is 55–72 words and each line is inside its limit;
- b4 has four comma phrases in the order decisions, fix, test, when;
- “Pinaka Studio” is spoken exactly twice; the client name is never spoken;
- no digits and no banned filler before slide 4;
- every voice line fits its timeline slot and b6 ends by 29.0 s;
- each MP4 is exactly 30.0 s at 1920 × 1080 / 30 fps, with a cover image
  attached as `attached_pic`;
- the QR in the 29.5 s still decodes to the Calendly booking link;
- the film page logged no errors.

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
- `tests/test_pitch_flow.py` — derived pitch script, script QC, project/page build, QR decode.

## Files

- `tools/v21_flow.py` — extract/build/fill/qc CLI.
- `tools/v21_rules.py` — 45-insight / 16-action engine.
- `tools/v21_localize.py` — rewrite the template's client names, evidence notes and hand-written cells for the run's own brands.
- `tools/xlsx_calc.py` — headless formula calculation for the deck extractor.
- `tools/deck_flow.py` — deck build/render/qc CLI.
- `tools/creative_deck/` — vendored deck skill (scripts, template, references).
- `tools/pitch_flow.py` — 30-second pitch script, page, voice, film and QC.
- `tools/pitch_video/` — vendored pitch toolkit (Kokoro voice, cues, film, mix, assets).
- `tools/pipeline.py` — `v21`, `deck` and `pitch` stages.
- `schemas/v21_matrix.schema.json` — input contract.
