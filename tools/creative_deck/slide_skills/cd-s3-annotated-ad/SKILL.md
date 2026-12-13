---
name: cd-s3-annotated-ad
description: "Write slide 3 (one ad, the whole pattern) of the creative-benchmark deck in Slidev: one focal ad with numbered pins and five annotations taken from the Fix list and Evidence, plus a what-it-means band. Use inside the creative-deck workflow."
---

# Slide 3 · One ad, the whole pattern

**Job:** show the pattern on a real ad, so the room sees the problem instead of reading about it.
**Layout:** `main`. **Page:** `3 / 7`. **File:** `slides/ad.md`. **Hero:** `AnnotatedAd` (left) + five `Note`s (right).

## Data

```
python scripts/slide_data.py deck-data.json annotated-ad --ads-dir public/ads [--creative ID]
```
Without `--creative`, the helper picks the focal ad (with an image) that has the most High-impact Fix/Improve checks, then the lowest Overall score. Returns `gaps` (sorted Fix before Improve, High impact first, with Evidence text), `strengths` (OK + High impact), `rival_compare` (flags on this ad with rival counts), `link`, `image`.

## Choosing the five notes

1. Four gaps: take them in the helper's order, skipping any gap that duplicates another (e.g. two legibility checks). Prefer gaps that also appear on the glance slide.
2. One strength (`good`): the first item in `strengths`, so the slide says what to keep.
3. Number the notes in reading order of the ad (top to bottom), not by importance.

Each note:
| Field | Rule |
|---|---|
| `title` | ≤ 6 words, what a viewer experiences: "Pack is the hero, but tiny", "“Open” is not a buy step" |
| `icon` | One Tabler icon for the idea: `focus-2` hook, `text-size` legibility, `clock` timing, `shield` proof, `route` buy path |
| body | A short `<ul>` with 2–3 bullets; each bullet is one fact or one measured number. Never a paragraph. |

Numbers appear in a bullet only when the Evidence text states them; add the rival count from `rival_compare` where one exists.

## Placing pins

Open the ad image (Read tool) and place each pin **beside** the element it refers to, never on top of text. `x`, `y` are % of the image box. Keep pins ≥ 8% apart. Strength pins use `good:true`.

Size the image box to the frame's aspect ratio: tall 1:2 → `:w="250" :h="500"`; 9:16 → `:w="270" :h="480"`; square → `:w="420" :h="420"`.

## Template

```markdown
---
layout: main
eyebrow: One ad, the whole pattern · <<ID>>, <<placement lower-case>>
title: <<what works; what doesn’t, ≤ 55 chars>>
foot: "<b>Deep dive ↗</b> Sheet 1 › Evidence, Fix list (<<ID>>) · <a href='<<link>>' target='_blank'>Open the ad ↗</a>"
---

<div class="row grow" style="gap: 32px; align-items: flex-start">
<AnnotatedAd src="<<image>>" alt="<<what the ad shows>>" :w="<<w>>" :h="<<h>>" :pins="[{n:1,x:..,y:..},{n:2,x:..,y:..,good:true},...]" />
<div class="grow" style="display:flex; flex-direction:column; gap:14px">
<Note n="1" title="<<title>>" icon="<<icon>>"><ul><li><<fact>></li><li><<fact>></li></ul></Note>
<Note n="2" title="<<title>>" icon="<<icon>>" good><ul><li><<fact>></li></ul></Note>
<!-- … 5 notes, each with a bullet list and an icon -->
<div class="band"><p><b>What it means:</b> <<the one change this ad teaches, ≤ 20 words>></p></div>
</div>
</div>

<!--
<<Walk the pins in order. Name the other focal ads that share the pattern.>>
-->
```

## Checks
- Check the PNG: every pin sits next to the right element and covers no words.
- Each note has 2–3 bullets and a visible icon; no note is a paragraph.
- No number appears that is not in the Fix list, Evidence or flags for this ad.

See `example.md` (C0-12).
