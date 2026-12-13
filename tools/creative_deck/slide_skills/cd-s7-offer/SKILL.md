---
name: cd-s7-offer
description: "Write slide 7 (what you get) of the creative-benchmark deck in Slidev: column A, what is in the pack (deck + Sheet 1), column B, what is available on request on a free call (Sheet 2 and a production plan), and the Pinaka contact band with WhatsApp, Calendly and LinkedIn QR. Use inside the creative-deck workflow."
---

# Slide 7 · What you get — in the pack, and on request

**Job:** close the meeting: what they already have, what they get on a call, and how to book it.
**Layout:** `main`. **Page:** `7 / 7`. **File:** `slides/offer.md`. **Hero:** two `OfferCol`s + `ContactBand`.

## Data

```
python scripts/slide_data.py deck-data.json offer
```
Returns `n_params`, `n_ads`, `n_brands`, `n_actions`, `n_insights`. Use them in the item lines; everything else on this slide is fixed.

## Fixed content (do not change without the user asking)

- **A · Available in the pack** — "This deck + Sheet 1: Parameters and Scores". Items: Parameter definitions; Ad-by-ad analysis; Scorecard and fix list; Evidence and links.
- **B · Available on request** — "Sheet 2: Insights and Strategy, on a free call". Items: Strategy and decision grids; Ranked actions and insights; Frameworks explained; Creative production plan.
- **Contact band** — Rahul Soni · Founder, Pinaka Intelligence · WhatsApp +91 96643 69464 (`https://wa.me/919664369464`) · "Book a 30-min call ↗" (`https://calendly.com/rs-pinakaintelligence/30min`) · QR `/brand/qr.png` → linkedin.com/in/rsoni001.
- No label above the contact band; no footer line.

Icons (Tabler, all in the safelist): database, book, chart-bar, tool, link / bulb, search, bolt, key, send.

## Template

```markdown
---
layout: main
eyebrow: What you get · in the pack, and on request
title: The evidence is in the pack; the strategy is a call away
---

<div class="row grow">
<OfferCol tone="a" icon="database" title="A · Available in the pack" sub="This deck + Sheet 1: Parameters and Scores" :items="[{icon:'book',w:'Parameter definitions',e:'<<n_params>> parameters, options, how to assess'},{icon:'chart-bar',w:'Ad-by-ad analysis',e:'<<n_ads>> ads × <<n_brands>> brands, coded and scored'},{icon:'tool',w:'Scorecard and fix list',e:'Every stage, every check, the exact fix'},{icon:'link',w:'Evidence and links',e:'Notes per ad and links to the originals'}]" />
<OfferCol tone="b" icon="bulb" title="B · Available on request" sub="Sheet 2: Insights and Strategy, on a free call" :items="[{icon:'search',w:'Strategy and decision grids',e:'Where to compete, moments to own, brand cues'},{icon:'bolt',w:'Ranked actions and insights',e:'<<n_actions>> actions with owners and tests; <<n_insights>> insights'},{icon:'key',w:'Frameworks explained',e:'How each lens works; a brief template'},{icon:'send',w:'Creative production plan',e:'Briefs, test cells and a 12-week schedule'}]" />
</div>

<ContactBand name="Rahul Soni" role="Founder, Pinaka Intelligence" phone="+91 96643 69464" wa="https://wa.me/919664369464" call="https://calendly.com/rs-pinakaintelligence/30min" linkedin="linkedin.com/in/rsoni001" />

<!--
A is in the pack now. B is walked through on a free 30-minute call; book with the button or scan for LinkedIn.
-->
```

See `example.md`.
