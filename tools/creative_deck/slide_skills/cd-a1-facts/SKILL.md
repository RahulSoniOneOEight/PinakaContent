---
name: cd-a1-facts
description: "Write Annex 1 (facts about our ads) of the creative-benchmark deck in Slidev: one card per focal ad with its frame, link, six stage scores and top keep and fix lines from the Sheet 1 Fix list. Use inside the creative-deck workflow."
---

# Annex 1 · Facts about our ads

**Job:** "This is how our ads are built" — no debate needed. One card per focal ad.
**Layout:** `annex` (no page number). **File:** `slides/facts.md`. **Hero:** a row of `AdCard`s (3 focal ads; 4 fit if the brand has 4).

## Data

```
python scripts/slide_data.py deck-data.json facts --ads-dir public/ads
```
Per focal ad: `title`, `link`, `image`, `scores` (Stop, Get, Trust, Rem, Act, Fit as 0–1), `keep_candidates` (OK + High impact), `fix_candidates` (Fix before Improve, High impact first).

## Fill rules

| Field | Rule |
|---|---|
| `title` | `<ID> · <placement>` from the helper |
| `scores` | Copy the dict; round to 2 decimals. `StageStrip` shades anything under 60% |
| `keep` | 1 line: the first keep candidate, rewritten in plain words ≤ 5 words ("Clear one-line message") |
| `fix` | 2 lines: the first two fix candidates in plain words; add a measured number only if Evidence states it |

If an ad has no image, keep its card and use `src=""`; the check will flag it — then ask for the frame rather than leave the card empty.

## Template

```markdown
---
layout: annex
eyebrow: Annex 1 · Facts about our ads
title: How our <<n_focal>> <<product>> ads are built
foot: "% of benchmark met per stage (shaded = under 60%). Source: Sheet 1 › Scorecard A, Fix list. Tables: <a href='/{{slide:a-scorecard}}'>scorecard</a> · <a href='/{{slide:a-fogg}}'>Fogg</a> · <a href='/{{slide:a-flags}}'>red flags</a>"
---

<div class="row grow">
<AdCard src="<<image>>" alt="<<what the frame shows>>" title="<<title>>" link="<<link>>" :scores="{Stop:..,Get:..,Trust:..,Rem:..,Act:..,Fit:..}" :keep="['<<keep>>']" :fix="['<<fix 1>>','<<fix 2>>']" />
<!-- one per focal ad -->
</div>

<!--
<<The pattern across the cards in one sentence.>>
-->
```

See `example.md`.
