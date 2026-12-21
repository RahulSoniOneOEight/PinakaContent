# Creative deck — new-run template

**Status:** standard for every new v2.1 run, 3–20 creatives.
**Canvas:** 1280 × 720, Slidev.
**Template:** `tools/creative_deck/template/`.
**Builder:** `tools/deck_flow_variable.py` for every run (3–20 creatives,
including 12); `tools/deck_flow.py` holds the shared annex writers and the
reference worked example.

The slide count is fixed at **16**. The content scales with the sample; the
sequence and focus do not.

## Sequence

| # | Slide | Layout | Job | Content source |
|---|---|---|---|---|
| 1 | Cover | cover | Answer, ask, confidence, three proof numbers | Scorecard A, flags, Fogg |
| 2 | At a glance | main | Four gaps + one strength, each linked to its annex | Flags, Scorecard A, Fogg |
| 3 | One ad, the whole pattern | main | One focal ad with 4 gaps + 1 strength | Fix list, Evidence, Scorecard C |
| 4 | Strategic choices | main | 5 moves + 1 deliberate not-now | Landscape, CEP, Persuasion, assets, mix |
| 5 | What we do | main | Double down / Fix / Test / Stop, 3 each | Actionables, ERRC, flags, Scorecard B |
| 6 | 12-week roadmap | main | Prove W1–4, Scale W5–8, Compound W9–12 | Actionables 70/20/10 + KPI |
| 7 | What you get | main | Pack contents, call, contact | Fixed copy + counts |
| 8 | Annex 1 · Facts | annex | Focal ad profile in the Annex 3 layout (single focal ad); one card per focal ad, up to 3 (multi-focal runs) | Creatives, Matrix, Scorecard A, Fix list |
| 9 | Annex 1a · Scorecard | annex | Stage scores by brand, gap, behind/ahead | Scorecard A, B |
| 10 | Annex 1b · Fogg | annex | Motivation, Ability, Prompt, fix-first | Fogg tab |
| 11 | Annex 1c · Red flags | annex | Flags per focal ad + rival counts | Scorecard C |
| 12 | Annex 2 · Rivals | annex | Four rival frames + five pattern chips | Scorecard C, Landscape, Persuasion, mix |
| 13 | Annex 3 · Profile A | annex | Focal ad, second-best Stop | Matrix, Fix list, Evidence |
| 14 | Annex 4 · Profile B | annex | Focal ad with most Fix checks, or best rival | Matrix, Fix list, Evidence |
| 15 | Annex 5 · Profile C | annex | Exact-match rival, video preferred, best Overall | Matrix, Fix list, Evidence |
| 16 | Annex 6 · Profile D | annex | Rival sharing our hook tactic, best Act | Matrix, Fix list, Evidence |

## Small-sample exception — exactly 3 ads

Only two ads remain after slide 3, so slots 15–16 become:

| # | Slide | Job |
|---|---|---|
| 15 | Set comparison | All three ads × six stage scores |
| 16 | Method & sample | 3 ads, brands, confidence, what the pilot can and cannot say |

The slide count stays 16.

## Profile selection

1. **Slide 3:** focal ad with the most High-impact Fix/Improve checks; tie →
   lowest Overall.
2. **Profile A:** focal ad with the best Stop score, not already on slide 3.
3. **Profile B:** focal ad with the most Fix-status checks, not already used;
   if none, best-scoring rival.
4. **Profile C:** exact-match rival, video preferred, best Overall.
5. **Profile D:** rival sharing the focal hook tactic, best Act.
6. No ad appears twice. If a slot cannot be filled, use the next eligible ad;
   never repeat.

## Voice

Every slide and speaker note is client-facing: use **your** or the brand name.
Never use first person ("our", "we", "us"). The deck QC fails on those words.

## Template rules

- **Look:** same house style; dark cover, light main slides, darker paper
  annexes. Orange = gap/fix, slate blue = strength, violet = test, navy = band.
- **Fonts:** Space Grotesk titles, Inter body.
- **Components:** `StatCard`, `AnnotatedAd` + `Note`, `ChoiceCard`, `Quad`,
  `Gantt`, `AdCard`, `RivalCard`, `ProfileRow`, `StageStrip`, `Trio`,
  `OfferCol`, `ContactBand`.
- **Ads:** one frame per creative in `public/ads/<ID>.jpg`; four frames in the
  workbook Ad frames sheet.
- **Brand:** `public/brand/focal-mark.png`.
- **Links:** every ad card and profile carries the original ad link.
- **Titles:** ≤ 55 characters; card titles ≤ 6 words; body ≤ 2 lines.
- **Numbers:** only from the sheets; counts read `N of M`; stage scores are
  `% of benchmark met`; gaps use `+` / `−`.

## Files

```text
deck/
  plan.yaml
  slides/
    cover.md
    glance.md
    ad.md
    choices.md
    grid.md
    roadmap.md
    offer.md
    facts.md
    a-scorecard.md
    a-fogg.md
    a-flags.md
    rivals.md
    ad-1.md … ad-4.md
  public/ads/
  public/brand/
  slides.md
  out/deck.pdf
```

## QC gates

- 16 planned slides: 7 main + 9 annex.
- Every slide file exists, has frontmatter, a non-empty body, title ≤ 55.
- No `<<` placeholder; no unresolved `{{slide:...}}`.
- 7 page numbers, `1 / 7` … `7 / 7`.
- 3–20 creatives; 12 ad frames minimum for the 12-ad run; all ads for smaller
  and larger runs.
- 16 PNGs, 16-page PDF.
- `check.py`: 0 layout/contrast/image errors; only named whitespace warnings.
- Sheet QC: 0 issues; Sheet 2 insights/actions match the rule engine.

## New-run command

```powershell
python tools/pipeline.py <run> v21
```

This builds the two sheets, the 16-slide deck, the PDF and both QC manifests.

## Pitch video

The 30-second pitch is a separate flow on the rendered deck, not a second deck
build. It uses the same slide PNGs and a fixed timeline; see
[`PITCH_VIDEO.md`](PITCH_VIDEO.md). Run `python tools/pipeline.py <run> pitch`
after the deck stage. Script do/don'ts and failure modes:
[`PITCH_SCRIPT_RULES.md`](PITCH_SCRIPT_RULES.md).
