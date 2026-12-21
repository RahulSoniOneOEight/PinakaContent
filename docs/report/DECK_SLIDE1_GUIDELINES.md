# Deck Slide 1 (Cover) — plain-English guidelines

**Status:** active, applied to every run via `tools/deck_flow_variable.cover`.
**Audience:** CXOs / business users — no internal benchmark jargon in the headline,
lede or primary takeaways; the exact scoring wording is demoted to the secondary
line and the framework line to the footer.

## Rules

1. **Headline — plain English, no stage names, data-driven, unambiguous.**
   - `Your ad opens strong, but <plain gap> trails rivals` — only when the
     opening stage (Stop) leads the gaps.
   - Otherwise: `<Plain best> leads; <plain gap> trails rivals` (e.g. `Brand
     recall leads; First 3 seconds trails rivals`) → `<Plain best> leads;
     <plain gap> trails` → `Strong <plain best>; <plain gap> trails rivals`
     when over 55 chars. No comma form that can read as two clauses.
   - When nothing trails: `Your ad opens strong, then loses <plain weakest>`
     (Stop leads) or `<Plain best> leads; <plain weakest> trails`.
   - Use the plain stage map, never `Stop / Get / Trust / Remember / Act / Fit`.

2. **Lede — plain instruction.**
   `Fix <plain gap> first with edits to live ads. Then test the next idea once
   claims and rights are cleared.` For Stop the phrase is `the opening`
   (`Fix the opening first…`).

3. **Confidence chip — plain.**
   `Confidence: Small sample (N rival ads)` for a directional run (only
   `Established` is kept as-is). Never `Indicative`.

4. **Three takeaways (trio) — primary plain, secondary exact score.**
   Each tile has three lines:
   - `<big number>` (e.g. `+75 pts`, `0%`, `12%`)
   - `<plain sentence>` (primary — e.g. `Brand recall beats rivals`,
     `First 3 seconds trails rivals`, `Desire to buy is the weakest driver`)
   - `<secondary>` (`Brand recall: 100% vs 94% rivals`,
     `Desire 12% · Ease 67% · Trigger 88%`)
   Takeaway 1 = biggest strength; takeaway 2 = the gap; takeaway 3 = weakest
   buying driver.

5. **Footer — framework, no slugs.**
   `Scoring framework: 69 checks · core v2.1 · <pack> + brand edition · details in Sheet 1`
   (derived from the codebook label; never `core-2.1 · pet-food-1.0+<brand>-cep-1.0`).

6. **Ad — image + caption + link.**
   Hero image with the caption and an `Open the ad ↗` link (uses the creative's
   `url`/`link`), styled at ≥14px with sufficient contrast.

7. **Ad caption — name the ad.** The caption reads `<Brand> ad for <product> ·
   Ad <code>` (e.g. `Supertails ad for Drools adult dog dry food · Ad C0-12`);
   the product comes from the creative's `why` text. For a plain brand ad it is
   `<Brand> ad · Ad <code>`.

8. **Logo — the run's own focal brand, never the template's.**
   The cover copies `runs/<run>/media/logos/C0.png` over the template mark
   (`public/brand/focal-mark.png`); the cover layout renders the image only
   when a logo is staged (`logo` frontmatter prop is empty otherwise).
   `C0` is the **focal brand slot** (brand index 0), not a creative ID — the
   same slot convention as the workbook: `C0-*` creatives belong to the focal
   brand, `C1-*` to the next brand, and so on. `tools/fetch_logo.py` saves by
   brand slot (`C0` for the client). Do not leave the template's Foxtale mark
   on a non-Foxtale run.

## Plain-language maps (used by the generator)

| Internal | Plain |
|---|---|
| Stop | First 3 seconds |
| Get | message clarity |
| Trust | trust |
| Remember | brand recall |
| Act | buying step |
| Fit | placement fit |
| Motivation / Ability / Prompt | Desire to buy / Ease / Trigger |
| Directional | Small sample (N rival ads) |

## Implementation

- `tools/deck_flow_variable.py` — `cover()`, `_PLAIN`, `_FOGG_PLAIN`, `_fogg_sub()`,
  `_framework()`.
- `tools/creative_deck/template/layouts/cover.vue` — dynamic `logo` prop.
- `tools/creative_deck/template/styles/index.css` — `.hero .trio .sub` (secondary
  line) and `.hero .shot a` (ad link), both ≥14px.
- Test: `tests/test_v21_strategy.py::test_cover_names_the_stage_that_trails_rivals`
  pins the plain headline, lede, chip, trio, framework footer and ad link.

## Example (Heads Up For Tails run)

- Headline: `Your ad opens strong, but brand recall trails rivals`
- Lede: `Fix brand recall first with edits to live ads. Then test the next idea once claims and rights are cleared.`
- Chip: `Confidence: Small sample (2 rival ads)`
- Trio: `+75 pts · First 3 seconds beats rivals · First 3 seconds: 100% vs 25% rivals`
  `88% · Brand recall trails rivals · Brand recall: 88% vs 100% rivals`
  `88% · Motivation is the weakest driver · Desire 88% · Ease 100% · Trigger 88%`
- Caption: `Heads Up For Tails ad for NutriMeow cat food · Ad C0-12`
- Footer: `Scoring framework: 69 checks · core v2.1 · pet-food + brand edition · details in Sheet 1`

## Example (Supertails run)

- Headline: `Brand recall leads; First 3 seconds trails rivals`
- Chip: `Confidence: Small sample (2 rival ads)`
- Caption: `Supertails ad for Drools adult dog dry food · Ad C0-12`
