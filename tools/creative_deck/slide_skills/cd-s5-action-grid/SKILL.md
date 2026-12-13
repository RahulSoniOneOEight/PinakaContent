---
name: cd-s5-action-grid
description: "Write slide 5 (what we do) of the creative-benchmark deck in Slidev: a 2×2 of Double down, Fix, Test and Stop, three items each with a short evidence tag, from Sheet 2 Actionables, ERRC and the red flags. Use inside the creative-deck workflow."
---

# Slide 5 · What we do — double down, fix, test, stop

**Job:** twelve concrete moves, sorted by what kind of decision they need.
**Layout:** `main`. **Page:** `5 / 7`. **File:** `slides/grid.md`. **Hero:** four `Quad`s in a 2 × 2.

## Data

```
python scripts/slide_data.py deck-data.json grid
```
Returns `double_down` (Actionables type Protect/Scale), `fix` (type Fix), `test` (type Test), each sorted by ICE; `stop` (ERRC Eliminate rows, then red flags on some but not all focal ads); `strengths_ahead` (Scorecard B "Ahead" parameters).

## Choosing three per box

| Box | Source | Rule |
|---|---|---|
| Double down | `double_down` + `strengths_ahead` | Things we already do better than rivals. Split a broad "keep what works" action into its parts (hook, early product, clear message) |
| Fix | `fix` | Top 3 by ICE that apply to **all** focal ads first; table stakes most rivals have |
| Test | `test` | Top 3 by ICE; one must be the strategic bet from slide 4 |
| Stop | `stop` | Risks in our own ads: ERRC Eliminate first, then single-ad flags. Name the ads |

No item may appear in two boxes.

## Writing each item

`w` (what) ≤ 5 words, imperative or noun phrase: "Name where to buy". `e` (evidence) ≤ 4 words, a count or the ads: "0 of 3 vs 8 of 9", "C0-12, C0-13", "After legal clears it".

Box subtitles are fixed: Double down — "Keep in every brief"; Fix — "Next 30 days"; Test — "Weeks 5–12, with guardrails"; Stop — "Now".

## Template

```markdown
---
layout: main
eyebrow: What we do
title: <<keep X, fix Y, test Z — ≤ 55 chars>>
foot: "From Sheet 2 › Actionables (type, impact, effort) and Scorecard B verdicts."
---

<div class="grow" style="display:grid; grid-template-columns:1fr 1fr; grid-template-rows:1fr 1fr; gap:14px">
<Quad tone="dd" title="Double down" sub="Keep in every brief" :items="[{w:'…', e:'…'},{w:'…', e:'…'},{w:'…', e:'…'}]" />
<Quad tone="fx" title="Fix" sub="Next 30 days" :items="[…]" />
<Quad tone="ts" title="Test" sub="Weeks 5–12, with guardrails" :items="[…]" />
<Quad tone="st" title="Stop" sub="Now" :items="[…]" />
</div>

<!--
<<Explain the four decision rules in one sentence each.>>
-->
```

Inside `:items` strings use ’ for apostrophes; a straight `'` ends the string.

See `example.md`.
