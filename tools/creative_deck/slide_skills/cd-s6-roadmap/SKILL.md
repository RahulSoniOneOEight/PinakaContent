---
name: cd-s6-roadmap
description: "Write slide 6 (12-week roadmap) of the creative-benchmark deck in Slidev: a Gantt of Prove, Scale and Compound phases built from Sheet 2 Actionables (70/20/10 bucket, KPI), plus the decisions-today strip. Use inside the creative-deck workflow."
---

# Slide 6 · 12-week roadmap

**Job:** when each move happens, what it is measured on, and the decisions needed today.
**Layout:** `main`. **Page:** `6 / 7`. **File:** `slides/roadmap.md`. **Hero:** `Gantt`.

## Data

```
python scripts/slide_data.py deck-data.json roadmap
```
Returns fixed `phases` and `actions` sorted by bucket (Core 70% → Iterate 20% → Explore 10%) then ICE, each with `kpi`, `type`, `effort`, `owner`.

## Building the rows (max 9)

1. Row 1 is always `Check claims, rights and buy link`, W1–2, tone `p`, text `W1–2`.
2. Core 70% actions → Prove (W1–4), tone `p`. Low effort ends by W4; start W2 or W3.
3. Iterate 20% → Scale (W5–8), tone `s`. Prefix tests with `Test · `.
4. Explore 10% → Compound (W9–12), tone `c`.
5. Merge actions that touch the same asset into one row. Drop `Protect` actions (they are not work).
6. Bar text = the first KPI from the action (`Link CTR`, `Hold rate`), ≤ 3 words.
7. Row label ≤ 6 words.

## Decisions strip

Always four: approve the fixes · clear claims (Legal, by W2) · fund the tests `[₹__]` (or the amount if given) · name the benchmark owner. Then "Read-outs W8 and W12."

## Template

```markdown
---
layout: main
eyebrow: 12-week roadmap
title: Prove by week 4, scale by 8, compound by 12
foot: "Workstreams from Sheet 2 › Actionables: Core 70% in Prove, Iterate 20% in Scale, Explore 10% in Compound."
---

<Gantt :phases="[{label:'Prove · W1–4',from:1,to:4,tone:'p'},{label:'Scale · W5–8',from:5,to:8,tone:'s'},{label:'Compound · W9–12',from:9,to:12,tone:'c'}]" :rows="[
{label:'Check claims, rights and buy link',from:1,to:2,tone:'p',text:'W1–2'},
{label:'<<row>>',from:<<w>>,to:<<w>>,tone:'<<p|s|c>>',text:'<<KPI>>'}]" />

<div class="band"><p><b>Decisions today:</b> approve the fixes · clear claims (Legal, by W2) · fund the tests [₹__] · name the benchmark owner. Read-outs W8 and W12.</p></div>

<!--
<<Every test changes one thing; name the guardrail. Close by asking for the four decisions.>>
-->
```

## Checks
- Bars sit inside their phase. No more than 9 rows (the Gantt fills the body at 9).
- Leave `[₹__]` if no budget was given and list it in your final report.

See `example.md`.
