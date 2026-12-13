---
name: cd-s4-strategic-choices
description: "Write slide 4 (strategic choices) of the creative-benchmark deck in Slidev: six plain-English choice cards (why, the move, source tab) drawn from Landscape, moments map, persuasion levers, brand assets and brand-vs-sales mix. Use inside the creative-deck workflow."
---

# Slide 4 · Strategic choices

**Job:** turn Sheet 2's strategy tabs into a position the room can say back in one line, with the evidence for each part.
**Layout:** `main`. **Page:** `4 / 7`. **File:** `slides/choices.md`. **Hero:** 3 × 2 grid of `ChoiceCard`.

## Data

```
python scripts/slide_data.py deck-data.json choices
```
Returns `candidates`, each with `source`, `kind`, `fact`, `so_what`. Kinds:
- `white_space` — an option no ad in the set uses (Landscape, Untapped)
- `focal_only` — an option only the focal brand uses
- `moment` — a buying moment marked Defend or Claim (CEP map)
- `lever_gap` — a persuasion lever a rival uses in ≥ 2 ads and the focal brand in none
- `own_asset` — a brand asset only the focal brand uses
- `park` — brand vs sales mix verdict

Also read the matching rows of Sheet 2 › Actionables (`deck-data.json › actions`) for the move.

## Choosing the six cards

1. One card per source family: Landscape promise, Moments map, Persuasion levers, Brand assets, Landscape audience or format, Brand vs sales mix. Six cards, six different sources.
2. Within a family, prefer a candidate with a `so_what` written by the analyst, then one that an action in Actionables already turns into a move.
3. Skip cosmetic `focal_only` items (palette, composition, emoji, setting). They are not strategy.
4. The `park` card is always last, `park` flag set: it is a deliberate "not now".
5. Cards 1–4 should read together as one position; say it in the title ("Our position: the fast, proven, purple mask").

## Writing each card

| Field | Rule |
|---|---|
| `title` | ≤ 5 words, a verb or a claim: "Be the fast mask", "Own “before plans”" |
| `why` | ≤ 2 lines, one fact with a count from the candidate |
| `move` | ≤ 12 words, from the matching action; add "once legal clears it" when the move relies on an unproven claim |
| `source` | Tab · parameter, everyday words; framework name in brackets only where it helps: "Moments map (CEP)", "Persuasion levers · Authority" |

## Template

```markdown
---
layout: main
eyebrow: Strategic choices
title: "Our position: <<one-line position>>"
foot: "Each card names the Sheet 2 tab it comes from. Treat moves as bets to test: <<rival_exact>> of <<n_rival>> rival ads are exact <<product>>s."
---

<div class="grow" style="display:grid; grid-template-columns:repeat(3,1fr); grid-template-rows:1fr 1fr; gap:14px">
<ChoiceCard title="<<title>>" why="<<why>>" move="<<move>>" source="<<source>>" />
<!-- × 5 -->
<ChoiceCard title="<<title>>" why="<<why>>" move="<<move>>" source="Brand vs sales mix" park />
</div>

<!--
<<Say the position, then the growth bet, then the deliberate not-now.>>
-->
```

Quote the title in YAML (`title: "…"`) when it contains a colon.

See `example.md`.
