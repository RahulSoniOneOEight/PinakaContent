---
name: creative-deck
description: "Build the 16-slide creative-benchmark leadership deck in Slidev from Sheet 1 (Parameters and Scores) and Sheet 2 (Insights and Strategy). Use when an agent has both sheets for a brand and must produce the deck in the house format; it runs the per-slide skills (cd-s1 … cd-a3) in order."
---

# Creative benchmark deck (Slidev)

This skill turns the two analysis workbooks into the 7 + 9 slide leadership deck: 7 numbered main slides, then annexes. The look, the slide order and the selection rules are fixed. The agent fills slides from data and writes a few short lines; it does not redesign.

## Inputs

| Input | What it is |
|---|---|
| Sheet 1 `.xlsx` | Parameters and Scores: Creatives (with ad links), Matrix, Scorecard (A gate scores, B parameter verdicts, C red flags), Fix list, Evidence |
| Sheet 2 `.xlsx` | Insights and Strategy: Actionables, All insights, Landscape, CEP map, Brand assets, Fogg, Persuasion levers, Concept diversity, Brand vs sales mix, ERRC grid |
| `ads/` folder | One frame per ad, named by creative ID: `C0-12.jpg`, `C3-2.jpg`, optional second frame `C3-2-b.jpg`. jpg, png or webp |
| Brand images | `focal-mark.png` (client logo, square). Studio logos and the LinkedIn QR ship in `template/public/brand/` |
| Meeting facts | Month and year, test budget if known. Unknown values stay as `[₹__]`-style placeholders |

If an ad image is missing, the slide that needs it uses another ad that has one (rules in each slide skill). Never draw or invent an ad.

## Workflow

1. **Set up the project.** Copy `template/` to a new folder (e.g. `deck/`). Put ad frames in `deck/public/ads/`, the client logo in `deck/public/brand/focal-mark.png`. Run `npm install` there (about a minute).
2. **Extract.** `python scripts/extract.py SHEET1 SHEET2 --out deck/deck-data.json`. Read its `warnings`. The focal brand is the first brand in Sheet 1 › Creatives unless you pass `--focal`.
3. **Plan.** Edit `deck/plan.yaml`: the order is fixed; only the four ad-profile annexes change. Pick their creatives with `cd-a3-ad-profile` (rules there).
4. **Write each slide.** For every entry in `plan.yaml`, in order, read that slide's skill (`cd-s1-cover` … `cd-a3-ad-profile`), run `python scripts/slide_data.py deck/deck-data.json <slide> --ads-dir deck/public/ads [--creative ID]`, and write `deck/slides/<id>.md` from the skill's template. Each skill has a worked Foxtale example (`example.md`).
5. **Assemble.** `python scripts/assemble.py deck`. It writes `slides.md`, numbers the main slides `N / 7`, leaves annexes unnumbered, and resolves `{{slide:ID}}` links. Fix any `ERROR` it prints.
6. **Render and check.** `check.py` needs Python Playwright (`pip install playwright` if missing). Start `npx slidev --port 3030` in `deck/` (background), then `python scripts/check.py http://localhost:3030 16 --out deck/out`. Fix every `ERROR`; fix a `WARN` empty band unless the slide skill says it is expected. Then open every `out/slide-N.png` and look: hierarchy clear in 3 seconds, nothing cramped, pins on the right spot.
7. **Export.** `npx slidev export --format pdf --output out/deck.pdf --timeout 60000` (and `--format png` if asked). If it says the Playwright browser is missing, either run `npx playwright install chromium` or pass an installed Chrome with `--executable-path <path-to-chrome>`. Stop the dev server.
8. **Report** the deck, the PDF, and any placeholder left (budget, owners) or any number the sheets could not give.

## Rules for every slide

**Numbers come from the sheets only.** Every number on a slide comes from `slide_data.py` output or `deck-data.json`. Do not compute new statistics, round differently, or take numbers from memory, a report or an earlier deck. If a detailed report disagrees with the sheet, the sheet wins; mention the difference in your final message.

**Measured facts** (contrast ratios, % of frame, seconds) may appear only when the Evidence text for that ad and parameter states them. Quote the number as written.

**Counts read the same way everywhere:** `N of M` (e.g. `0 of 3`, `8 of 9`). Stage scores are `% of benchmark met`. Gaps are `+10 pts` / `−32 pts` (true minus sign). Rival counts use the number of rival ads coded for that parameter (the denominator can be 8, not 9).

**Plain English first, framework second.** Card titles and headlines use everyday words ("we never say where to buy"). Framework names (Fogg, Cialdini, CEP, Romaniuk, Binet & Field, ERRC) appear only in source tags, eyebrows of annex slides, and footers.

**Focal brand voice.** Main slides speak as the client ("our ads", "we"). Annexes may name the brand.

**Length limits.** Slide title ≤ 55 characters, one line at 40 px. Card titles ≤ 6 words. Body lines ≤ 2 lines in their box. If text does not fit, cut words; never shrink type below the component's size.

**Card rows.** A slide that is a set of findings or choices uses five cards when the data supports it. Use `stat-grid` for five findings: three cards on the first row, two wider cards on the second. Every card has an icon in the top-left, a big number, a short title, two lines of evidence, a one-line read/implication and a bottom link. Icons and balanced vertical alignment must fill the card; never leave the lower half empty. If fewer than four gap findings exist, fill the remaining slots with strengths or watch items so there are still five cards. Never ship a four-card row. Annotated-ad notes use a short bullet list (2–3 bullets) and an icon, not a paragraph.

**Annexes.** Every deck includes an annex section after the main slides: business parameters, style parameters, one ad profile per ad, and method/sources. Annex slides use `layout: annex`, a `back` link to the main slide they support, and no page number. Never ship a deck with only main slides.

**Links.** Ad links come from `creatives[].link` (Sheet 1 › Creatives "Open ad ↗"). Cross-slide links use `{{slide:ID}}`, never hard-coded numbers.

**Tables** in slide HTML wrap their rows in `<tbody>`; without it Vue warns and hydration can break.

**Speaker notes.** Every slide ends with an HTML comment of 2–4 sentences: what to say, and what to say if challenged.

## Look and components

Canvas 1280 × 720. Fonts Space Grotesk (titles) and Inter (body), self-hosted. Colour tokens live in `template/styles/index.css`; never hard-code a hex in a slide. Orange = gap or fix, slate blue = strength, violet = test, navy = dark bands.

Layouts: `cover` (dark, client + studio brand bar), `main` (eyebrow, title, footer line, page number, studio logo), `annex` (darker paper, optional `back:` link, no page number).

Components (in `template/components/`): `StatCard`, `AnnotatedAd` + `Note`, `ChoiceCard`, `Quad`, `Gantt`, `OfferCol`, `ContactBand`, `StageStrip`, `AdCard`, `RivalCard`, `PatChip`, `ProfileRow`, `Trio`. Utility classes: `row`, `grow`, `band`, `lead`, `note2`, `table.t` (+ `roomy`, `tall`), `td.hi` (gap), `td.ok` (strength), `td.c` (centred).

Icons are Tabler classes (`i-tabler-<name>`). A name used through a prop must be in `uno.config.ts` safelist; add it there before using it.

Component props take JavaScript in `:prop="..."`. Inside those strings use typographic apostrophes (’) and quotes (“ ”) in copy, never a straight `'`, or the expression breaks.

## Files

| Path | Purpose |
|---|---|
| `scripts/extract.py` | Sheets → `deck-data.json` (headers found by name, any brand set) |
| `scripts/slide_data.py` | Per-slide facts, chosen and formatted; holds the selection rules |
| `scripts/assemble.py` | `slides/*.md` + `plan.yaml` → `slides.md`, page numbers, links |
| `scripts/check.py` | Renders each slide at 1280 × 720, saves PNGs, fails on small text, overflow, overlap, contrast, broken images |
| `template/` | Slidev project: layouts, components, styles, brand images, `plan.yaml` |
| `example/` | The finished Foxtale run: `plan.yaml`, `slides/*.md`, `deck-data.json`, `foxtale-deck.pdf` (what done looks like) |
| `references/slide-map.md` | One table: slide → skill → data → component |

## Slide skills

| # | Slide id | Skill |
|---|---|---|
| 1 | cover | cd-s1-cover |
| 2 | glance | cd-s2-glance |
| 3 | ad | cd-s3-annotated-ad |
| 4 | choices | cd-s4-strategic-choices |
| 5 | grid | cd-s5-action-grid |
| 6 | roadmap | cd-s6-roadmap |
| 7 | offer | cd-s7-offer |
| A1 | facts | cd-a1-facts |
| A1a | a-scorecard | cd-a1a-scorecard |
| A1b | a-fogg | cd-a1b-fogg |
| A1c | a-flags | cd-a1c-red-flags |
| A2 | rivals | cd-a2-rivals |
| A3–A6 | ad-… (×4) | cd-a3-ad-profile |

Write slide 2 after the annexes it links to are planned (ids only; order is fixed). Write the cover last: its three numbers repeat findings from slides 2–5, and it must agree with them.
