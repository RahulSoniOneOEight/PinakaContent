---
name: cd-s2-glance
description: "Write slide 2 (at a glance) of the creative-benchmark deck in Slidev: five plain-English finding cards, each with one number and a link to its annex table (scorecard, Fogg, red flags), plus a one-line so-what. Use inside the creative-deck workflow."
---

# Slide 2 · At a glance — five findings

**Job:** the five things the numbers say, in words a CEO uses, each one linked to the table that proves it.
**Layout:** `main`. **Page:** `2 / 7`. **File:** `slides/glance.md`. **Hero:** a row of 5 `StatCard`s.

## Data

```
python scripts/slide_data.py deck-data.json glance
```
Returns `cards` (up to 4 gaps plus the strength cards needed to make five) and `basis`. Each card has `big`, `fact`, `link` (annex id) and `label`.

Selection (done by the helper, do not override):
1. Red flags that hit **every** focal ad and that at least half the rivals avoid → gap cards (Red flags).
2. The stage with the worst gap vs rivals → gap card (Scorecard).
3. The weakest Fogg part → gap card (Fogg model).
4. The stage with the best gap → the one strength card (Scorecard), always last, `tone="good"`.
Always ship **five cards**. Use four gap cards + one strength where possible. If there are fewer than four gap findings, fill the remaining slots with additional strengths or watch items, so the row is never four cards.

## Card layout

- Wrap the cards in `<div class="stat-grid">`. It renders three cards on the first row and two wider cards on the second.
- Every card needs an `icon` prop. Use a Tabler icon that matches the finding (`route`, `shield-off`, `chart-bar`, `message-2`, `trending-up`) and add the name to `uno.config.ts` safelist if it is new.
- The card is a vertical balance: icon + number at the top, title, evidence, a one-line read, link at the bottom. Do not leave the lower half empty.
- Keep the link at the bottom; it is the only element allowed to use `margin-top: auto`.

## Writing each card

| Field | Rule |
|---|---|
| `big` | Copy from the helper (`0 of 3`, `50%`, `+10 pts`) |
| `title` | ≤ 6 words, plain English, what it means for a buyer: "We never say where to buy", "We lose people at the end", "The ask is weak", "No hard proof", "Our openings are the best" |
| `text` | ≤ 2 lines (~90 characters): the fact with the rival comparison, no framework words |
| `read` | One short implication or fix line, ≤ 8 words; it fills the card's lower half |
| `to` / `label` | `{{slide:<link>}}` and the helper's label ("Red flags", "Scorecard", "Fogg model") |

So-what band: one sentence that the cards add up to, ≤ 12 words ("keep how our ads start; fix how they end").

## Template

```markdown
---
layout: main
eyebrow: At a glance · what the numbers say
title: <<headline that joins strength and gap, ≤ 55 chars>>
foot: "Based on <<basis>>. Full tables in Annex 1, slides {{slide:a-scorecard}}–{{slide:a-flags}}."
---

<div class="stat-grid">
<StatCard icon="<<icon>>" big="<<big>>" title="<<title>>" text="<<text>>" read="<<read>>" to="{{slide:<<link>>}}" label="<<label>>" />
<!-- × 4 gap cards, then: -->
<StatCard icon="<<icon>>" big="<<big>>" title="<<title>>" text="<<text>>" read="<<read>>" to="{{slide:<<link>>}}" label="<<label>>" tone="good" />
</div>

<div class="band"><p><b>So what:</b> <<one line>></p></div>

<!--
<<Walk the five cards; say each links to its table if challenged.>>
-->
```

## Checks
- Every card links to an annex that exists in `plan.yaml`.
- Card titles contain no framework names; the label does ("Fogg model" is fine as a label).
- The headline and so-what agree with the cover `h1`.

See `example.md`.
