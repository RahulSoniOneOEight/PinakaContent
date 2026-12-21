# Creative deck — per-slide guidelines (plain-English for CXOs)

**Audience:** CXOs and business users. The **main text is always plain English**;
internal benchmark jargon and raw scores are demoted to a **secondary line**
(footer, sub-line or annex table) and explained wherever they appear.

**Status:** implemented in `tools/deck_flow_variable.py`, `tools/deck_flow.py` and
`tools/creative_deck/template/components/*`; enforced by the deck QC (`check.py`,
`deck_flow_variable.qc`) and `tests/test_v21_strategy.py`.

---

## Global language maps (apply everywhere)

| Internal term | Plain English |
|---|---|
| Stop / Get / Trust / Remember / Act / Fit | Attention grab / Message clarity / Reason to believe / Brand recall / Buying step / Placement fit |
| Hook / Hook sharpness | Opening / Opening hook |
| Directional | Indicative (small sample) |
| Fogg model, Motivation / Ability / Prompt | Buying-behaviour model, Desire / Ease / Trigger |
| benchmark met | best-practice checks passed |
| CTA / CVR / KPIs / test cells | call to action / conversion rate / success measures / test designs |
| n/a (image) | not scored (image ad) |
| Accent / Claimed edge / Hero / Gap / Partial | accent colour only / claimed, not proven / product as main focus / missing / partly meets |
| Codebook `core-2.1 · <pack>+<client>` | Scoring framework: 69 checks · core v2.1 · <category> + brand edition |

---

## Per-slide rules

### Slide 1 — Cover
- Headline, lede and confidence chip in **plain English only** (no stage names).
- Three takeaways: **primary = short plain sentence + big number**; the exact
  score wording (jargon) sits on the **secondary sub-line**.
- Footer: `Scoring framework: 69 checks · core v2.1 · <category> + brand edition · details in Sheet 1`.
- Hero ad image + ad code + `Open the ad ↗` link.
- **Brand logo:** the cover always uses the run's own focal logo
  (`runs/<run>/media/logos/C0.png`), never the template's shipped mark. If no
  logo is staged, the image is hidden (no placeholder brand).
- Source: `deck_flow_variable.cover` · guideline `DECK_SLIDE1_GUIDELINES.md`.

### Slide 2 — At a glance
- Each card: **main = plain explained point** (title + one sentence); **jargon +
  score** appear **below a red dotted line** as the secondary line.
- Keep the **“So what”** band as-is.
- Title is data-driven and plain (`The ad opens strong; Brand recall is the gap to close`).
- Source: `deck_flow_variable.glance` · component `StatCard` (`sub` prop).

### Slide 3 — Annotated ad
- Each numbered note has **two parts**: a **plain-English title + sentence**
  (main) and a **secondary line** with the jargon + score (`Hook sharpness · Sharp`).
- Keep the **“What it means”** band as-is.
- Source: `deck_flow_variable.ad_slide` · component `Note` (`sub` prop).

### Slide 4 — Strategic choices
- Each card uses an **icon**, has **1 main/hero text**, **2 small bullet points**,
  and a **move** comment; the **source** stays.
- Source: `deck_flow_variable.choices` · component `ChoiceCard` (`icon`, `bullets`).

### Slide 5 — Action grid
- Keep the four-quadrant organisation.
- **Explain scores** (`2.0 vs 0.5 (out of 2)`).
- If a quadrant is **empty, show it as Locked** with a reason
  (“needs more data / a discussion”) instead of a blank box.
- Source: `deck_flow_variable.grid` · component `Quad` (`lock` prop).

### Slide 6 — Roadmap
- Phases in plain verbs (Prove · Scale · Grow); metrics expanded once
  (conversion rate, stop-scroll rate, brand recall lift).
- Keep the “Decisions today” band; replace “approve the fixes” with
  “approve the tests” when there are no fixes.

### Slide 7 — Offer
- Plain counts (“4 recommended actions with success measures”), spell out
  “test designs”. Keep the pack/on-request split and contact band.

### Annexes (8–16)
- **Jargon and scores are allowed** but must be explained where unclear:
  - Slide 9 (Scorecard): keep the scoring footnote and add the
    **Stage key** line (Attention grab · Message clarity · Reason to believe ·
    Brand recall · Buying step · Placement fit). Each stage row also carries a
    plain **stage explanation** (e.g. “Stop · grab attention”) and the focal
    value a 2–3 word **implication** (e.g. “100% · full marks”, “88% · trails
    rivals”).
  - Slide 10 (Fogg): foot explains `Motivation = desire · Ability = ease · Prompt = trigger`;
    title reads “Buying is easy; desire to act is the lowest part” (no overclaim).
  - Slide 11 (Flags): if no flag fires, show a clear empty state
    (“No warning signs triggered on your ad”) — never an empty table.
  - Slides 13/14 (Profiles): row labels plain (Opening · Main promise · Proof ·
    Product shown · Call to action · Where to buy · Works without sound · Brand shown);
    status chips “Meets / Partly meets / Missing / Not scored (image ad)”.
  - Slide 15 (Sample): add the same Stage key line.
  - Slide 16 (Method): disclose codebook (plain framework line), confidence
    (“Indicative (small sample)”), and the sample limits.

---

## Anti-jargon checklist (run before delivery)

- [ ] No `Stop/Get/Trust/Remember/Act/Fit` left un-labelled in main text.
- [ ] No `Directional` (use `Indicative (small sample)`).
- [ ] No raw codebook slugs (`core-2.1 · <pack>+<client>`) in the footer.
- [ ] “So what” (slide 2) and “What it means” (slide 3) bands present and unchanged.
- [ ] Slide 4 cards have icon + main + 2 bullets + move + source.
- [ ] Slide 5 has no empty quadrants (Locked + reason instead) and score scale shown.
- [ ] Annexes carry a Stage key and Fogg key where stage/part names appear.
