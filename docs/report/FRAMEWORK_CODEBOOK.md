# Frameworks, their parameters, and what must be set before a run

The 69-parameter codebook is the spine. Some parameters carry wording or values
that are **not universal**: they belong to a category (vertical pack) or to one
client (client codebook). This page lists, per framework, which parameters it
reads and what has to be authored before a run starts.

Three layers, in resolution order:

1. **core** — `knowledge/v21/core-2.1.json`. 69 definitions, never forked.
2. **vertical pack** — `knowledge/v21/verticals/<category>.json`. Category
   vocabulary for the six category-bound parameters.
3. **client codebook** — `knowledge/v21/clients/<brand>.json`. Narrow, capped
   (max 5 parameters), justified, traceable to the brief.

## Framework → parameters → update layer

| # | Framework | Parameters it reads | Layer that must be set before a run |
|---|---|---|---|
| 1 | Creative gate ladder | All Quality scores (STP, GET, TRU, REM, ACT, FIT) | **None** — universal scoring |
| 2 | Category Entry Points (CEP) | `STR-11 Buying moment` | **Client codebook — required.** Moments are brand strategy, not category. |
| 3 | Distinctive Brand Assets | `REM-01 Brand cues` + sourced `brand_assets.json` | **Client inventory** — candidate wordmarks/packs etc., with observed/checked creative IDs and a source link. Generic cue *types* are not distinctive assets; recognition needs a survey. |
| 4 | Fogg B=MAP | `STP-02`, `GET-02`, `TRU-02`, `TRU-01` · `ACT-03`, `GET-01`, `ACT-08` · `ACT-04`, `ACT-06`, `ACT-02` | **Vertical** for the authority label inside `TRU-01`; everything else universal |
| 5 | Cialdini's principles | `TRU-01`, `TRU-04`, `ACT-02`, `GET-03` | **Vertical** — who counts as an authority (`Dermat / expert` → `Roaster / coffee expert`) |
| 6 | Brand vs sales mix (Binet & Field) | `STR-02 Buyer readiness`, `STR-03 Funnel job` | **None** |
| 7 | Blue Ocean ERRC | Reads CEP output + Landscape | **Inherits CEP** — no parameters of its own |
| 8 | Play map | Counts of any Choice option | **None** — counts whatever vocabulary exists |
| 9 | Job-fit guardrails | `STR-03 Funnel job` + must-haves per stage | **Vertical** `job_fit` (four funnel stages); optional justified client override |
| 10 | Impact × Effort | Actionables' impact/effort | **None** |
| 11 | Concept diversity | `STR-11`, `STR-04`, `STP-03`, `STR-09`, `TRU-04` | **Inherits CEP** (`STR-11`) and the vertical `STR-04` promise labels |
| 12 | 70/20/10 test split | Test-card `class` | **None** |
| 13 | Monthly operating loop | None (process) | **None** |

## The six category-bound parameters

Only these carry category vocabulary. Everything else is universal.

| Parameter | Gate | What a pack supplies | Client override allowed? |
|---|---|---|---|
| `STR-14` Skin concern | Strategy | Category "need" set, or `not_applicable` | No |
| `STR-11` Buying moment | Strategy | Category moments (fallback only) | **Yes — required** (CEP) |
| `TRU-01` Trust signals | Trust | Authority label for the category | No |
| `TRU-04` Messenger | Trust | Authority label for the category | No |
| `STR-04` Core promise | Strategy | Promise set for the category | No |
| `FIT-07` Product shot | Fit | Shot types for the category | No |

## Pre-run checklist

Run this before the first build of a brief:

```bash
python tools/v21_pack_author.py --preflight --brief runs/<run>/brief.json --run runs/<run>
```

It reports, as blockers or warnings:

1. **Vertical pack fit** — does any pack match `product_type`? No match = author a
   new vertical; never take the closest.
2. **Client CEP codebook** — declared in `v21_config.json`? Present? Contains
   `STR-11` with 8 unique options, a justification and the current brief hash?
   Missing/invalid = blocked on non-default packs, both at preflight and build.
3. **Brand-asset inventory** — optional `brand_assets` path in `v21_config.json`.
   Each candidate needs `name`, `how`, `evidence`, `observed_creatives`,
   `checked_creatives`, and a linked `source_creative`. An absent inventory
   leaves the Brand assets tab explicitly unassessed (not zero/unique). An
   invalid declared inventory blocks the build. No recall quadrant is inferred.
4. **Brief inputs** — positioning, jobs, entry points, proof. These are brief
   fields, not codebook, but a run without them produces a thinner ERRC and
   decision set.

## What is deliberately *not* per client

- Parameter ids, gates, types and pick rules — splitting these would end
  comparability.
- Quality scoring — the 2/1/0 rules are the benchmark.
- Option vocabularies for parameters outside the six above — a client asking for
  those is asking for a new vertical, not an override.
