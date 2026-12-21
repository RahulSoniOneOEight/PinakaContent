# Deck Slide 1 (Cover) — plain-English guidelines

**Status:** active, applied to every run via `tools/deck_flow_variable.cover`.
**Audience:** CXOs / business users — no internal benchmark jargon in the headline,
lede or primary takeaways; the exact scoring wording is demoted to the secondary
line and the framework line to the footer.

## Rules

1. **Headline — plain English, no stage names.**
   - `Your ad opens strong, but <plain gap> trails rivals` (when a stage trails)
   - `Your ad opens strong, then loses <plain weakest>` (when nothing trails)
   - `Strong <plain best>, <plain gap> trails rivals` if > 55 chars.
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
