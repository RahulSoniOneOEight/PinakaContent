---
name: cd-a1b-fogg
description: "Write Annex 1b (Fogg behaviour model) of the creative-benchmark deck in Slidev: motivation, ability and prompt scores per brand with the checks that feed them and the part to fix first, from Sheet 2's Fogg tab. Use inside the creative-deck workflow."
---

# Annex 1b · Fogg behaviour model

**Job:** explain why the fix is the ask, not new creative. Linked from slide 2; has a back link.
**Layout:** `annex`, `back: "{{slide:glance}}"`. **File:** `slides/a-fogg.md`. **Hero:** `table.t.roomy.tall` + a read band.

## Data

```
python scripts/slide_data.py deck-data.json fogg
```
Returns `brands`, `rows` (Motivation, Ability, Prompt with `fed_by` and a % per brand), `fix_first` per brand.

## Fill rules

- Columns: Part · Fed by these checks · one column per brand (short names).
- Shade (`hi`) each brand's lowest part, and every cell of the Fix first row.
- Title: what the focal brand's weakest part means in plain words, ≤ 55 chars. Prompt weakest → "People want it and could buy it; nobody asks them". Ability weakest → "People want it but buying is hard". Motivation weakest → "The ask is clear but the reason to want it isn't".
- Read band: one sentence defining the model (behaviour = motivation + ability + prompt at the same moment), one on the focal brand's weakest part and what to fix first.

## Template

```markdown
---
layout: annex
eyebrow: Annex 1b · Fogg behaviour model
title: <<plain-English reading of the weakest part>>
back: "{{slide:glance}}"
foot: "Source: Sheet 2 › Fogg - why no action (BJ Fogg, Stanford Behavior Design Lab). Shaded = the part to fix first."
---

<table class="t roomy tall"><tbody>
<tr><th style="width:170px">Part</th><th>Fed by these checks</th><th class="c"><<Brand>></th>…</tr>
<tr><td class="k">Motivation</td><td><<fed_by>></td><td class="c <<hi?>>"><<%>></td>…</tr>
<tr><td class="k">Ability</td>…</tr>
<tr><td class="k">Prompt</td>…</tr>
<tr><td class="k">Fix first</td><td></td><td class="c hi"><<part>></td>…</tr>
</tbody></table>

<div class="band"><p><b>Read:</b> <<model in one clause; our weakest part and what to fix first>></p></div>

<!--
<<Use if someone asks why we lead with call-to-action fixes. Name the rival with the opposite problem.>>
-->
```

An empty band of up to ~60 px under the read band is expected on this slide (only four rows); leave it.

See `example.md`.
