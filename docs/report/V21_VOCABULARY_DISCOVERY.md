# V2.1 Vocabulary Discovery — Design & Implementation Plan

**Status:** Phase 0–5 implemented (2026-12-20) — two-pass research + auto-authoring.
**Scope:** teach the v2.1 pipeline to *learn* category/business-specific parameters
from already-fetched competitors and creatives, while preserving the governed,
comparable codebook spine.
**Lane (per change-delivery SOP):** C — new inputs + schema/dependency (local tooling; no deployment).

> **First new-category run (2026-12-21):** Heads Up For Tails (pet food) against
> Royal Canin and Supertails, 3 creatives — research → reconcile → human-approved
> auto-author → v2.1 workbooks + 16-slide deck passed QC. See
> `docs/report/QC_HEADS_UP_FOR_TAILS_2026-12-21.md`.
>
> **As-built summary (2026-12-20).** Search + short LLM research (Pass 1) is
> supplied as `category_research.json`; the deterministic tooling validates it and
> reconciles it with observed labels + measures (Pass 2 -> `proposal.json`).
> `v21_pack_author.py --auto` then applies mechanical validation and writes the
> pack + client codebook **only after the human approval checkbox**; there is no
> independent model in this path. Research-only options are **off by default** and
> enter only with the approval checkbox (shipped `provisional`). See §6.5.

---

## 1. Problem

When a **new category or business** arrives, the current pipeline requires the
category vocabulary to be **authored before the run**:

- a **vertical pack** (`knowledge/v21/verticals/<category>.json`) — the six
  category-bound option sets (`BOUND = {"STR-11": 8, "STR-14": 10, "TRU-01": 12,
  "TRU-04": 9, "STR-04": 9, "FIT-07": 7}`) plus `fits` and `job_fit`;
- a **client codebook** (`knowledge/v21/clients/<brand>.json`) — `STR-11` CEP
  (8 unique options) + `brief_hash`/`derived_from`;
- an optional **brand-asset inventory** (`runs/<run>/brand_assets.json`).

None of these are **induced from the fetched creatives**. They are injected. A
novel category therefore hits three failure modes:

1. **Induction gap** — a buying moment, promise, messenger, proof or objection
   that exists in the ads but not in the pre-authored draft is lost, force-fitted
   to `n/a (not in pack)`, or mislabelled.
2. **Rigid counts** — `BOUND` enforces exact option counts (STR-11 = 8, TRU-01 = 12,
   etc.). A category that genuinely needs 9 moments or 11 messengers must drop or
   merge real distinctions.
3. **No learning loop** — there is no "Other (specify)" capture, so a run never
   surfaces a proposed new option for the next pack revision.

**Goal:** let the agent **propose** the category/business vocabulary **from the
fetched data**, then pass it through the existing fail-closed approval, then code
against it. Keep the 69-param spine and Quality scoring fixed (comparability), and
never let a run silently override reviewed vocabulary.

---

## 2. Non-negotiables (preserve these)

1. **Fixed spine.** 69 parameter IDs, gates, types, pick rules and 2/1/0 Quality
   scoring never fork per client/category.
2. **Fail-closed vocabulary.** No option ships without an approval trail
   (human + independent model, or an explicit "discovered, unapproved → `n/a`").
3. **Comparability.** Core → vertical → client resolution order stays; client wins
   last; a run pins its pack and records provenance in Sheet 1 Read me.
4. **Evidence-grounded.** Every proposed option cites the creative IDs (and frame /
   text / transcript) it came from. Small samples stay Directional; a proposal from
   3 ads is a hypothesis, not a rule.
5. **Reproducible.** Discovery is deterministic from saved inputs (creatives.json,
   media/, analysis/, brief.json); no live browsing or nondeterministic calls in the
   build path.

---

## 3. Target architecture (as built)

```
① brief + competitors approved
      │
      ▼
② PASS 1 — RESEARCH (search + short LLM, agent-supplied)
      runs/<run>/category_research.json
      pipeline.py <run> research
      │
      ▼
③ COLLECTION (ads + frames + measures + transcripts)          [existing]
      │
      ▼
④ PASS 2 — RECONCILE (research ∩ observed ads + measures)
      v21_discovery.propose(run, research=...) -> proposal.json
      │        research + observed -> evidence-backed option
      │        research only       -> research_only (off by default)
      │        observed only       -> proposed_new_core_options
      ▼
⑤ AUTO-AUTHOR (mechanical validate -> human checkbox)
      v21_pack_author.py --auto [--human-approved]
      approved  -> vertical pack + client codebook (provisional)
      pending   -> awaiting_approval (nothing written)
      │
      ▼
⑥ CODE -> SYNTHESIS -> WORKBOOKS -> DECK                      [unchanged]
```

The research/discovery stages **produce inputs**; they never mutate the codebook.
`v21_pack_author.py` remains the only writer of packs/client codebooks, and the
fail-closed checks remain in force. In this project the independent-model QC
verdict is replaced by **evidence-derived confidence** (observed = medium/high,
research-only = low/excluded) plus the human approval checkbox.

---

## 4. Framework → signal → proposal mapping

Which framework learns from what signal, and what artifact it feeds:

| # | Framework | Signal source (already collected) | Proposed artifact | Gate |
|---|---|---|---|---|
| 2 | CEP | ad context + transcript + brief `entry_points`/`jobs` | client codebook `STR-11` options | client approval |
| 3 | Distinctive Brand Assets | `measure.py` `Pack` sightings, on-creative text, colours, safe-zone position | `brand_assets.json` candidates | client approval (recall untested) |
| 4/5 | Fogg + Cialdini authority | coded `TRU-01`/`TRU-04` labels + on-ad text | vertical `TRU-01`/`TRU-04` option sets + `relabel` | pack approval |
| 8 | Play map | counts of any Choice option (adaptive already) | nothing — auto | — |
| 9 | Job-fit guardrails | coded `STR-03` funnel per stage + CTA/offer text | vertical `job_fit` must-haves/red-flags | pack approval |
| 11 | Concept diversity | CEP + `STR-04` promise labels | vertical `STR-04` option set | pack approval |
| 1,6,10,12,13 | Universal | — | none | — |

Signal sources already exist: `tools/measure.py` (`Faces`, `Pack`, OCR text,
colours, contrast, safe zones), `analysis/<id>.json` (`finding`, `option`,
`visible`), `checks/<id>.json`, and `brief.json` (`entry_points`, `jobs`,
`positioning`). The design wires them to *proposal*, not *final answer*.

---

## 5. New artifacts

### 5.1 `proposal.json` (new, written to `runs/<run>/`)

One file produced by the discovery stage. Schema intent:

```json
{
  "version": 1,
  "run": "blue-tokai-2026-11-29",
  "product_type": "roasted and ground coffee",
  "sample": {"focal": 1, "rivals": 2, "confidence": "Directional"},
  "vertical": {
    "pack_id": "coffee-1.0",
    "category": "coffee",
    "fits": {
      "product_types": ["coffee", "roasted and ground coffee"],
      "keywords": ["roast", "bean", "brew", "espresso"],
      "excludes": ["ready to drink", "coffee equipment"]
    },
    "parameters": {
      "STR-04": {
        "proposed_options": [
          {"option": "Specialty / origin story", "explainer": "...",
           "evidence": ["C0-12", "C2-1"], "confidence": "medium"}
        ],
        "kept_from_core": [],
        "not_applicable": false
      }
    },
    "job_fit": {
      "Conversion": {
        "must_haves": ["Named buy route"],
        "red_flags": ["Offer with unreadable terms"],
        "evidence": ["C0-12", "C1-1"]
      }
    }
  },
  "client": {
    "STR-11": {
      "proposed_options": [
        {"option": "Morning first cup", "explainer": "...",
         "evidence": ["C0-12"], "confidence": "medium"}
      ],
      "count": 8
    }
  },
  "assets": [
    {"name": "Blue Tokai wordmark", "how": "...", "observed_creatives": ["C0-12"],
     "checked_creatives": ["C0-12", "C1-1", "C2-1"], "source_creative": "C0-12",
     "evidence": "measure.py pack/text", "confidence": "high"}
  ],
  "unapproved_fallback": true,
  "proposed_new_core_options": []
}
```

`confidence` is per-proposal (`high|medium|low`), mirroring `fail_closed`: low or
flagged → `not_applicable`; medium → `provisional`.

### 5.2 Flexible option counts (change to `v21_pack_author.py`)

Replace exact equality in `BOUND` with a range and a rationale field:

```python
CORE_COUNTS = {"STR-11": 8, "STR-14": 10, "TRU-01": 12, "TRU-04": 9,
               "STR-04": 9, "FIT-07": 7}
# upper bound = the template Codebook's row capacity for that parameter
BOUND = {pid: (lo, CORE_COUNTS[pid]) for pid, lo in
         {"STR-11": 6, "STR-14": 6, "TRU-01": 8, "TRU-04": 6,
          "STR-04": 6, "FIT-07": 5}.items()}
```

`validate()` accepts a count in-range; a count outside the range, or a change to a
count that differs from core, **requires** a non-empty `count_rationale` per
parameter. `client_problems()` for `STR-11` relaxes "expected 8" to
"expected 6–8, and a deviation from 8 needs a justification". The **upper** bound
is the template Codebook's row capacity: a pack cannot carry more options than the
template can display without a template change (inserting Codebook/Options rows
and extending the `$…$370` formula ranges). Fewer options are allowed. This
preserves the fail-closed property while removing the false "exactly 8"
constraint and never promising an unfittable count.

### 5.3 `Other (specify)` escape hatch in the Matrix

- Add a per-bound-parameter free-text cell capture during coding: when an analyst
  picks "Other", the specific phrase is stored (not silently discarded).
- After the run, `tools/v21_discovery.py --aggregate` collects these into
  `proposal.json.proposed_new_core_options`, ranked by frequency, for the next
  pack revision. This makes every run a learning signal even before full discovery
  is wired.

### 5.4 Asset discovery (wire `measure.py`)

- `measure.py` already returns `Pack` sightings, colours and on-creative text.
- The discovery producer turns repeated pack sightings / high-contrast colour
  blocks / recurring text into **candidate assets** with `observed_creatives` and a
  `source_creative`, exactly the shape `load_assets()` already validates. They ship
  as "candidates; recognition untested".

---

## 6. Component design

### 6.1 `tools/v21_discovery.py` (new; deterministic, read-only)

Responsibilities:

1. `propose(run)` — read `creatives.json`, `media/` measures + transcripts,
   `analysis/<id>.json`, `brief.json`; emit `proposal.json`.
2. `map_to_draft(proposal)` — emit `pack_draft.json` + `pack_qc_input.json` in the
   shape `v21_pack_author.py --draft/--qc` already consumes.
3. `aggregate(run)` — read `Other (specify)` captures → proposed new options.

It performs **no model calls** and no browsing; the agent (the boss) may use a
model to *draft* the proposal, but the tool only transforms collected evidence into
a deterministic proposal file. This matches the existing convention that pipeline
tools are deterministic handoffs.

### 6.2 Approval gate (reuse `v21_pack_author.py`)

- `proposal.json` → `pack_draft.json` + `pack_qc_input.json` (deterministic).
- A human and an independent model sign off (the independent model is the QC
  verdict; the human approves shipping the pack).
- `v21_pack_author.py --draft pack_draft.json --qc qc.json --pack-id <id> --out
  knowledge/v21/verticals/<id>.json --audit runs/<run>/pack_qc.json` — unchanged.
- Client codebook: `--client-out` unchanged, still writes `brief_hash`.

### 6.3 Preflight change

`v21_pack_author.py --preflight` gains a branch: if no vertical matches
(`new_vertical_required`) but `proposal.json` exists, report
`BLOCK: author the proposed vertical first` with the exact `--draft/--qc/--out`
command pre-filled. If a pack exists but the client codebook is missing, the
existing block already points at `--client-out`.

### 6.4 Pipeline integration (`tools/pipeline.py v21`)

Insert one step between `attach_frames` and `require_client`:

```
proposal = v21_discovery.propose(run)          # idempotent, skips if present
if config.get("discover", True) and no pack/client: write proposal + clear BLOCK
```

The build itself stays unchanged. Discovery is a *producer* stage; `proposal.json`
is authored/approved outside the build loop.

### 6.5 Research stage + auto-authoring (Phase 4–5, as built)

- **`tools/v21_research.py`** — Pass 1 intake. Validates a supplied
  `category_research.json` (schema `v21_research`, bound params only, non-empty
  labels, ≤8 words, no duplicates). If no research file exists it builds a
  deterministic *scaffold* from `brief.json` (entry points/jobs → STR-11
  candidates; no invented options). `pipeline.py <run> research` runs Pass 1 and,
  if `v21_matrix.json` exists, Pass 2 (`v21_discovery.propose(run, research=...)`)
  and writes `proposal.json`.
- **`tools/v21_discovery.py`** — Pass 2. `reconcile(research, proposal)` merges
  research candidates with observed labels/measures into three buckets
  (research+observed, research-only, observed-only → `proposed_new_core_options`).
  `map_to_draft(proposal, include_research_only=False)` excludes research-only
  options by default; with `include_research_only=True` (the human checkbox)
  they enter and the parameter is `provisional`.
- **`tools/v21_pack_author.py --auto`** — mechanical `validate` + `fail_closed`
  using evidence-derived verdicts (observed = medium/high; research-only = low).
  Writes the pack and client codebook **only when `--human-approved`** (or
  `runs/<run>/approval.json` with `{"approved": true}`); otherwise returns
  `awaiting_approval` and writes only `auto_author_audit.json`. `--out` /
  `--client-out` override output paths; by default they go to `knowledge/v21/`.
- **`pipeline.py <run> research`** — new explicit stage (Pass 1 + reconcile);
  `v21` build path unchanged.

---

## 7. Implementation plan (phased, as built)

| Phase | Deliverable | Files touched | Lane | Status |
|---|---|---|---|---|
| **0. Foundations** | JSON schemas for `pack`, `client`, `proposal`, `research`; relax `BOUND` to ranges with `count_rationale`; `STR-11` count relaxation in `client_problems` | `schemas/v21_*.schema.json`, `tools/v21_pack_author.py`, `tools/v21_pack.py` | C | **Done** — 4 schemas; shipped coffee/beauty/client pass |
| **1. `Other (specify)`** | `v21_discovery.aggregate()` → proposed-new-options list from labels outside the vocabulary | `tools/v21_discovery.py` | B/C | **Done** — aggregates observed non-vocab labels with evidence |
| **2. Proposal producer** | `proposal.json` schema + `v21_discovery.propose()` + `map_to_draft()` + `client_codebook()` | `tools/v21_discovery.py`, `schemas/v21_proposal.schema.json` | C | **Done** — deterministic; round-trips through `v21_pack_author.validate()` |
| **3. Asset discovery** | `measure.py` outputs (`frames_with_pack`) → candidate assets in proposal | `tools/v21_discovery.py` | B | **Done** — real Blue Tokai run yields pack/logo candidate |
| **4. Research + auto-author** | `v21_research.py` (Pass 1 intake/scaffold), `v21_discovery.reconcile` (Pass 2), `v21_pack_author.auto_author` (mechanical gate + human checkbox), `pipeline.py research` stage | `tools/v21_research.py`, `tools/v21_discovery.py`, `tools/v21_pack_author.py`, `tools/pipeline.py`, `schemas/v21_research.schema.json` | C | **Done** — two-pass flow; research-only off by default; approved run writes pack + client codebook |
| **5. Docs** | Update this doc, `V21_PIPELINE.md` | `docs/report/*` | — | **Done** |

**Verification run (2026-12-20):** `pytest` full suite green; new tests cover
schema validation, scaffold/validate intake, three-bucket reconcile, research-only
default exclusion, approval gating, pack + client codebook writing, and the
`pipeline.py research` stage. End-to-end CLI smoke on a synthetic new category:
`research` → `auto` (no approval → `awaiting_approval`, rc 2) → `auto --human-approved`
→ `written`, pack + client codebook created (STR-11 provisional).

### Ordering rationale

- Phase 0 and 1 are **lowest risk** and unblock learning signal immediately
  (`Other (specify)` needs no approval gate to be useful).
- Phase 2–4 are the actual induction; they are additive and read-only with respect
  to the codebook.
- `auto_author` is the only writer of packs/client codebooks and only after the
  human approval checkbox.

---

## 8. Acceptance criteria

1. Given a **held-out** category fixture (competitors + creatives fetched, no pack
   exists), `v21_discovery.propose()` produces a `proposal.json` whose proposed
   options all carry `evidence` creative IDs, and `map_to_draft()` round-trips into
   `v21_pack_author.py` to write a valid pack + client codebook.
   *Verified on the synthetic new-category fixture and tests.*
2. After approval, `pipeline.py <run> v21` builds with the discovered vocabulary and
   passes workbook + deck QC with 0 issues. *Vocabulary side verified; a full new-
   category workbook/deck build uses the unchanged `v21` path and the Blue Tokai
   run remains at 0 issues / 0 warnings.*
3. A run with **no approval** does not silently invent options: research-only
   options are excluded by default and the run records observed-only finds in
   `proposed_new_core_options`. *Verified in tests + CLI smoke (`awaiting_approval`,
   nothing written).*
4. `Other (specify)` phrases are never dropped; they appear in the aggregate list.
   *Verified in tests.*
5. Count deviations outside `BOUND` ranges require `count_rationale`; exact
   equality no longer blocks legitimate new vocabulary. *Verified in tests.*
6. Full test suite passes plus new tests; no regression to existing coffee/beauty
   packs or the Blue Tokai run. *Verified — full suite green.*

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Overfitting vocabulary to a 3-ad sample | Proposals inherit Directional wording; min sample per proposal; human approval gate |
| Comparability drift across clients | Spine stays fixed; only the six bound params + CEP/`job_fit` vary; provenance recorded |
| Vocabulary bloat (too many options) | Range caps + `count_rationale` + aggregate threshold |
| Discovery reads stale/partial media | Reuse `creatives.json`/`analysis/` (already reviewed), not raw downloads |
| Extra model cost | Discovery is a single draft+QC pass, same budget shape as today's authoring job |

## 10. Decisions (2026-12-20) and remaining opens

**Resolved and implemented:**

1. **Flow is two-pass:** Pass 1 research (search + short LLM, supplied as
   `category_research.json`) runs after the brief/competitors are approved;
   Pass 2 reconciles with observed ads/measures into `proposal.json`. Research is
   the prior; the observed ads decide what is real.
2. **Research seeds a lighter authoring gate (replaces manual two-model
   authoring):** mechanical validation + evidence-derived confidence feed the
   existing fail-closed rule; a single **human approval checkbox**
   (`--human-approved` / `approval.json`) writes the pack + client codebook.
   No independent model is called.
3. **Research-only options are off by default:** they enter only with the human
   approval checkbox and ship `provisional`. An unapproved proposal writes
   nothing (`awaiting_approval`).
4. **Search scope (agent-supplied):** Pass 1 research may use the brand site,
   competitor sites and category web search (reviews, how-to content, category
   glossaries), restricted to public pages; every candidate carries a `source`
   URL in `category_research.json`.
5. **Stage is explicit:** `pipeline.py <run> research` (Pass 1 + reconcile) and
   `v21_pack_author.py --auto [--human-approved]`. The `v21` build loop stays
   deterministic and unchanged.

**Still open:**

- Minimum focal count before proposing *client* CEP moments from ads (today the
  proposal marks Directional and the human approval checkbox is the gate).
- Whether `count_rationale` should be human-reviewed for every deviation or only
  for deviations beyond the range (today: one line is required for any deviation
  from the core count).

---

*See also:* `docs/report/FRAMEWORK_CODEBOOK.md` (layer map),
`docs/report/V21_PIPELINE.md` (pipeline), `docs/report/QC_FOLLOWUP_2026-12-20.md`
(current state).
