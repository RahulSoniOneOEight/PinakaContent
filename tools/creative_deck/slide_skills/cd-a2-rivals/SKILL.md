---
name: cd-a2-rivals
description: "Write Annex 2 (patterns vs rivals) of the creative-benchmark deck in Slidev: four rival ad frames with one line each and five pattern chips (what the category does that the focal brand does not), with a confidence note. Use inside the creative-deck workflow."
---

# Annex 2 · Patterns vs rivals

**Job:** "The category does X and we don't." Moderate confidence, said on the slide.
**Layout:** `annex`. **File:** `slides/rivals.md`. **Hero:** four `RivalCard`s, then a row of five `PatChip`s.

## Data

```
python scripts/slide_data.py deck-data.json rivals --ads-dir public/ads
```
Returns `rival_cards` (best-scoring ad with an image per rival brand, then exact-match ads; each with `buy_path`, `trust`, `hook`, `offer` labels), `chips` (flags most rivals avoid, persuasion levers rivals use and the focal brand doesn't, category norms the focal brand misses), `nobody_does`, `confidence_note`.

## Fill rules

- **Cards (4):** the helper's `rival_cards` in order. One line each, ≤ 2 lines (~90 characters), built only from that ad's labels: its hook, its buy route, its proof. Brand · ID as the label.
- **Chips (5):** four from `chips`, phrased positively for rivals with the focal count in brackets: "8 of 9 name a buy route (us 0)". The fifth names something nobody in the set does, from `nobody_does` (e.g. "0 of 12 build the brand or use urgency").
- Title: the category's pattern in ≤ 8 words ("The category closes the sale; we don't").
- Footer: the confidence note, then sources.

## Template

```markdown
---
layout: annex
eyebrow: Annex 2 · Patterns vs rivals
title: <<pattern, ≤ 55 chars>>
foot: "Moderate confidence: <<confidence_note>>. Source: Sheet 1 › Scorecard C; Sheet 2 › Landscape, Persuasion levers, Brand vs sales mix."
---

<div class="row grow">
<RivalCard src="<<image>>" alt="<<what the frame shows>>" label="<<Brand>> · <<ID>>" link="<<link>>"><<one line>></RivalCard>
<!-- × 4 -->
</div>

<div class="row">
<PatChip n="<<N of M>>"><<what rivals do (us X)>></PatChip>
<!-- × 5 -->
</div>

<!--
<<Present it as a pattern, not a rule; say how many rival ads are exact matches.>>
-->
```

See `example.md`.
