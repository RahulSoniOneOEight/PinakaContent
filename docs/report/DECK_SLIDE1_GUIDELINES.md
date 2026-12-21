# Deck Slide 1 (Cover) — plain-English guidelines

**Status:** active, applied to every run via `tools/deck_flow_variable.cover`.
**Audience:** CXOs / business users — no internal benchmark jargon in the headline,
lede or primary takeaways; the exact scoring wording is demoted to the secondary
line and the framework line to the footer.

## Rules

1. **Headline — plain English, no stage names, data-driven.**
   - `Your ad opens strong, but <plain gap> trails rivals` — only when the
     opening stage (Stop) leads the gaps.
   - Otherwise: `Your <plain best> beats rivals, but <plain gap> trails rivals`
     → shortened to `<Plain best> beats rivals, but <plain gap> trails rivals`,
     then to `Strong <plain best>, <plain gap> trails rivals` when over 55 chars.
   - When nothing trails: `Your ad opens strong, then loses <plain weakest>`
     (Stop leads) or `<Plain best> leads, then loses <plain weakest>`.
   - Use the plain stage map, never `Stop / Get / Trust / Remember / Act / Fit`.

2. **Lede — plain instruction.**
   `Fix <plain gap> first with edits to live ads. Then test the next idea once
   claims and rights are cleared.` (no “once claims clear”, no “fix remember”).

3. **Confidence chip — plain.**
   `Confidence: Indicative (small sample) · N rival ads` (only `Established` is
   kept as-is).

4. **Three takeaways (trio) — primary plain, secondary jargon.**
   Each tile has three lines:
   - `<big number>` (e.g. `+75 pts`, `88%`)
   - `<plain sentence>` (primary — what a CXO reads)
   - `<secondary>` (the exact score wording, in the muted sub-line)
   Takeaway 1 = biggest strength; takeaway 2 = the gap; takeaway 3 = lowest
   buying-motivation part (Motivation / Ease / Trigger).

5. **Footer — framework, no slugs.**
   `Scoring framework: 69 checks · core v2.1 · <pack> + brand edition · details in Sheet 1`
   (derived from the codebook label; never `core-2.1 · pet-food-1.0+<brand>-cep-1.0`).

6. **Ad — image + code + link.**
   Hero image with the ad code and an `Open the ad ↗` link (uses the creative's
   `url`/`link`), styled at ≥14px with sufficient contrast.

7. **Ad caption — name the ad.** When the hero ad is a retailer or sub-brand ad,
   the caption says whose ad it is and what it is for: `Supertails ad for Drools
   · Ad C0-12` (see `DECK_GUIDELINES.md` § Review-derived rules, 21 Dec 2026).

8. **Readability — no ambiguous headline, no orphan line.** Do not use a comma
   headline that can be read as two clauses; keep the sub-line short enough
   that its last word does not orphan onto a third line.

9. **Logo — the run's own focal brand, never the template's.**
   The cover copies `runs/<run>/media/logos/C0.png` over the template mark
   (`public/brand/focal-mark.png`) and hides the image if none is staged.
   `C0` is the **focal brand slot** (brand index 0), not a creative ID — the
   same slot convention as the workbook: `C0-*` creatives belong to the focal
   brand, `C1-*` to the next brand, and so on. `tools/fetch_logo.py` saves by
   brand slot (`C0` for the client). Do not leave the template's Foxtale mark
   on a non-Foxtale run.

## Plain-language maps (used by the generator)

| Internal | Plain |
|---|---|
| Stop | attention grab |
| Get | message clarity |
| Trust | trust |
| Remember | brand recall |
| Act | buying step |
| Fit | placement fit |
| Motivation / Ability / Prompt | Motivation / Ease / Trigger |
| Directional | Indicative (small sample) |

## Implementation

- `tools/deck_flow_variable.py` — `cover()`, `_PLAIN`, `_FOGG_PLAIN`, `_framework()`.
- `tools/creative_deck/template/styles/index.css` — `.hero .trio .sub` (secondary
  line) and `.hero .shot a` (ad link), both ≥14px.
- Test: `tests/test_v21_strategy.py::test_cover_names_the_stage_that_trails_rivals`
  pins the plain headline, lede, chip, trio, framework footer and ad link.

## Example (Heads Up For Tails run)

- Headline: `Your ad opens strong, but brand recall trails rivals`
- Lede: `Fix brand recall first with edits to live ads. Then test the next idea once claims and rights are cleared.`
- Chip: `Confidence: Indicative (small sample) · 2 rival ads`
- Trio: `+75 pts · Your attention grab beats rivals · Stop stage: 100% vs 25% for rivals`
  `88% · Your brand recall is the gap to close · Remember stage: 88% vs 100% for rivals`
  `88% · Motivation is your weakest buying driver · Buying-motivation model: Motivation 88%, Ease 100%, Trigger 88%`
- Footer: `Scoring framework: 69 checks · core v2.1 · pet-food + brand edition · details in Sheet 1`
- Ad: `C0-12` + `Open the ad ↗` (links to the Meta Ad Library ad).
