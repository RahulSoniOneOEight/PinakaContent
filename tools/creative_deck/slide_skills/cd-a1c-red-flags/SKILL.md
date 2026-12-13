---
name: cd-a1c-red-flags
description: "Write Annex 1c (red flags) of the creative-benchmark deck in Slidev: which red flags hit each focal ad and how many rival ads carry the same flag, from Sheet 1 Scorecard C. Use inside the creative-deck workflow."
---

# Annex 1c · Red flags

**Job:** the table behind "we never say where to buy" and "no hard proof". Linked from slide 2; has a back link.
**Layout:** `annex`, `back: "{{slide:glance}}"`. **File:** `slides/a-flags.md`. **Hero:** `table.t` + read band.

## Data

```
python scripts/slide_data.py deck-data.json flags
```
Returns `columns` (focal ad IDs), `rows` already sorted (most focal ads flagged first, then fewest rival ads flagged) with `Yes` / `–` per ad and `rivals` as `N of M`; `dropped` = flags no focal ad has (leave them out).

## Fill rules

- Use the helper's rows and order exactly. Shade every `Yes` cell (`hi`).
- Title: the flags that hit every focal ad, in plain words, ≤ 55 chars ("Two flags hit every Foxtale ad: no route, no proof"). Quote it in YAML if it has a colon.
- Use plain table rows (`table.t`, not `roomy`) when there are more than 7 rows; `roomy` when 7 or fewer.
- Read band: which rows are the story (all focal ads, few rivals) and which are single-ad fixes.
- Rival counts are the sheet's (strict counting as coded). Do not substitute counts from a report.

## Template

```markdown
---
layout: annex
eyebrow: Annex 1c · Red flags
title: "<<flags that hit every focal ad>>"
back: "{{slide:glance}}"
foot: "Source: Sheet 1 › Scorecard C (red flags). Rows sorted by <<Focal>> ads flagged, then by fewest rival ads flagged."
---

<table class="t"><tbody>
<tr><th>Flag</th><th class="c"><<ID 1>></th><th class="c"><<ID 2>></th><th class="c"><<ID 3>></th><th class="c">Rival ads flagged</th></tr>
<tr><td class="k"><<flag>></td><td class="c hi">Yes</td><td class="c">–</td>…<td class="c"><<N of M>></td></tr>
</tbody></table>

<div class="band"><p><b>Read:</b> <<the story rows vs the single-ad rows>></p></div>

<!--
<<The top rows are the story; the rest are ad-specific fixes.>>
-->
```

See `example.md`.
