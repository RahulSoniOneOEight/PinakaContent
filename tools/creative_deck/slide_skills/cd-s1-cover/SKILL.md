---
name: cd-s1-cover
description: "Write slide 1 (cover) of the creative-benchmark deck in Slidev: the one-line answer, the ask, a confidence chip and three proof numbers, with client and Pinaka Studio branding. Use inside the creative-deck workflow; write it last so it agrees with slides 2–5."
---

# Slide 1 · Cover — the answer

**Job:** a leader who reads only this slide knows the verdict, what we want from them, and how sure we are.
**Layout:** `cover` (dark). **Page number:** `1 / 7` (added by assemble.py). **File:** `slides/cover.md`.

## Data

```
python scripts/slide_data.py deck-data.json cover --ads-dir public/ads
```
Gives `client`, `n_focal`, `n_rival`, `rival_exact`, `confidence`, `trio` (1 strength + 2 gaps, already chosen) and `hero_image_candidates`.

## Fill rules

| Element | Rule |
|---|---|
| `client` / `subtitle` | Focal brand; subtitle = `<category> · creative benchmark · <Mon YYYY>` (category from the brief, e.g. "Face masks") |
| `h1` | The verdict in ≤ 9 words, strength first then problem: "Our ads win attention, then make buying hard". Must match the glance slide's so-what |
| `lede` | ≤ 2 lines: what to do first (from the top Fix action) and what to test next (from the top Test action) |
| `chip` | `<confidence> confidence · <n_rival> rival ads, <rival_exact> of them exact <product>` |
| `trio` | The three items from `trio`, in order: strength, gap, gap. Big number = the focal count (`2 of 3`, `0 of 3`) or the stage gap. Label ≤ 8 words with the rival figure in brackets |
| Hero image | The focal ad with the strongest hook (highest Stop score in `scorecard`); caption `<ID> · <placement>` |
| `foot` | `<b>Today:</b> four decisions, slide {{slide:roadmap}} · Pack: this deck + Sheet 1 · more on request` |

Confidence comes from the helper (High ≥ 6 exact-match rival ads, Medium ≥ 3, Low < 3). Do not raise it.

## Template

```markdown
---
layout: cover
client: <<focal>>
subtitle: <<category>> · creative benchmark · <<Mon YYYY>>
foot: "<b>Today:</b> four decisions, slide {{slide:roadmap}} · Pack: this deck + Sheet 1 · more on request"
---

<div class="hero">
<div class="txt">
<h1><<verdict, ≤ 9 words>></h1>
<p class="lede"><<fix first; then test, ≤ 2 lines>></p>
<p class="chip"><<Confidence>> confidence · <<n_rival>> rival ads, <<rival_exact>> of them exact <<product>></p>
<div class="trio">
<div><p class="n"><<big 1>></p><p class="l"><<label 1 (rivals: x of y)>></p></div>
<div><p class="n"><<big 2>></p><p class="l"><<label 2 (rivals: x of y)>></p></div>
<div><p class="n"><<big 3>></p><p class="l"><<label 3 (rivals: x of y)>></p></div>
</div>
</div>
<div class="shot"><img src="/ads/<<ID>>.jpg" alt="<<what the frame shows>>" /><p><<ID>> · <<placement>></p></div>
</div>

<!--
<<Open with the answer and the ask. Good news first. State confidence and why.>>
-->
```

## Checks
- The three numbers appear, with the same values, on slides 2–5 or the annexes.
- No framework names on this slide.
- `h1` fits in two lines at 56 px (≈ 45 characters per line).

See `example.md` for the Foxtale cover.
