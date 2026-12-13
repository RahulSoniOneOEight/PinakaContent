---
name: cd-a1a-scorecard
description: "Write Annex 1a (scorecard table) of the creative-benchmark deck in Slidev: % of benchmark met per stage for the focal brand, each rival brand and the rival average, with the gap, plus the behind / weak everywhere / ahead line from Scorecard B. Use inside the creative-deck workflow."
---

# Annex 1a · Scorecard

**Job:** the table behind "we lose people at the end". Linked from slide 2; has a back link.
**Layout:** `annex`, `back: "{{slide:glance}}"`. **File:** `slides/a-scorecard.md`. **Hero:** `table.t.roomy`.

## Data

```
python scripts/slide_data.py deck-data.json scorecard
```
Returns `brands`, `rows` (one per stage plus Overall; values already formatted; `gap_class` = `hi` for −5 pts or worse, `ok` for +5 pts or better), `verdict_groups` (Scorecard B parameters by verdict), `n_checks`.

## Fill rules

- Columns: Stage · focal · each rival (short names: drop "The") · Rivals (n) · Gap. Focal column bold (`td class="c k"`).
- Put `gap_class` on the Gap cell. No other shading.
- Title: the stages where the focal brand trails, ≤ 55 chars ("Foxtale trails at Trust and Act").
- Lead line: `Behind:` the "Behind rivals" group · `Weak everywhere:` the "Category-wide gap" group · `Ahead:` the "Ahead" group. Lower-case parameter names, comma-separated, max 3 each.

## Template

```markdown
---
layout: annex
eyebrow: Annex 1a · Scorecard
title: <<Focal>> trails at <<stages>>
back: "{{slide:glance}}"
foot: "% of benchmark met = average of each stage’s scored checks (2 meets, 1 partly, 0 misses). Source: Sheet 1 › Scorecard A, B."
---

<table class="t roomy"><tbody>
<tr><th>Stage of the ad</th><th class="c"><<Focal>></th><th class="c"><<Rival 1>></th>…<th class="c">Rivals (<<n>>)</th><th class="c">Gap</th></tr>
<tr><td class="k"><<stage>></td><td class="c k"><<focal %>></td>…<td class="c <<gap_class>>"><<gap>></td></tr>
</tbody></table>

<p class="lead"><b>Behind:</b> … · <b>Weak everywhere:</b> … · <b>Ahead:</b> …</p>

<!--
<<Read across the worst row; name the best rival on it.>>
-->
```

See `example.md`.
