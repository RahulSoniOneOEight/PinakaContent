---
name: cd-a3-ad-profile
description: "Write one ad-level annex (Annexes 3–6) of the creative-benchmark deck in Slidev: the ad frame, eight rows (hook, promise, proof, pack, ask, buy route, sound-off, brand) with Strong/Partial/Gap tags, six stage scores, and works / fix / lesson boxes. Used four times per deck: two focal ads and two rival ads."
---

# Annexes 3–6 · Ad-level profile

**Job:** one ad, read end to end, in the same eight rows every time, so ads can be compared slide to slide.
**Layout:** `annex`. **Files:** `slides/ad-1.md` … `slides/ad-4.md` (ids from `plan.yaml`). **Hero:** frame(s) left, `ProfileRow` × 8 + `StageStrip` + `Trio` right.

## Which four ads (set in `plan.yaml`)

Run `python scripts/slide_data.py deck-data.json profile-picks --ads-dir public/ads` and use its four IDs. The rules it applies:
1. **Annex 3 · focal A:** the focal ad with the best Stop score (our best opening); tie → the one with more red flags (most to learn).
2. **Annex 4 · focal B:** of the other focal ads, not the slide-3 ad, the one with the most Fix-status checks.
3. **Annex 5 · rival A:** the exact-match rival ad, video preferred, with the best Overall score.
4. **Annex 6 · rival B:** a rival ad that shares a focal hook tactic, with the best Act score (else any rival).
Only ads with a frame in `public/ads/` are eligible. Write the IDs into `plan.yaml` (`creative:`) and run the helper with `--creative` for each.

## Data

```
python scripts/slide_data.py deck-data.json ad-profile --creative <ID> --ads-dir public/ads
```
Returns `rows` (eight, each with `label` from the Matrix, `s` = Strong/Partial/Gap from the score, `tone` g/m/b, and Evidence text), `scores`, `duration`, `audience`, `match`, `flags`, `only_in_set`, `link`, `image`.

## Fill rules

| Element | Rule |
|---|---|
| eyebrow | `Annex <n> · Ad-level · <Brand> <ID> · <placement>, <duration>[, men / exact <product>]` |
| title | The ad in one contrast, ≤ 55 chars: "Sharpest hook, weakest last five seconds" |
| Each row | `s` and `tone` exactly as the helper gives. Text ≤ 1 line: the Matrix label in plain words; quote a hook line if the label is a quote; add a measured number only if Evidence states it |
| `StageStrip` | `scores` rounded to 2 decimals |
| Works | 1–2 lines: the Strong rows plus anything in `only_in_set` |
| Fix or gap | 1–2 lines: the Gap rows, as fixes |
| Lesson | ≤ 12 words: what the focal brand should take from this ad |
| Images | One frame, or two (`<ID>.jpg` + `<ID>-b.jpg`) if a second exists |

## Template

```markdown
---
layout: annex
eyebrow: Annex <<n>> · Ad-level · <<Brand>> <<ID>> · <<placement>>, <<duration>>
title: <<one contrast>>
foot: "Labels and scores from Sheet 1 › Matrix, Fix list, Evidence (<<ID>>)."
---

<div class="prof">
<div class="pcol"><div class="imgs"><img src="<<image>>" alt="<<what the frame shows>>" /></div><a href="<<link>>" target="_blank">Open the original ad ↗</a></div>
<div class="pr">
<div>
<ProfileRow k="Hook" s="<<s>>" tone="<<g|m|b>>"><<text>></ProfileRow>
<!-- Promise, Proof, Pack, Ask, Buy route, Sound-off, Brand -->
</div>
<StageStrip :scores="{Stop:..,Get:..,Trust:..,Rem:..,Act:..,Fit:..}" />
<Trio works="<<works>>" fix="<<fix>>" lesson="<<lesson>>" />
</div>
</div>

<!--
<<Why this ad is in the deck and the one thing to take from it.>>
-->
```

Image ads have `n/a` for Sound-off and Brand timing; write "Not applicable (image)" with `s="n/a"` and `tone="m"`.

See `example-ad-c014.md`, `example-ad-c013.md` (focal) and `example-ad-c32.md`, `example-ad-c11.md` (rivals).
