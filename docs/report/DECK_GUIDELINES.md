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
- The headline is **data-driven**: `opens strong` is used only when the opening
  stage (Stop) leads the gaps; otherwise it names the actual leading stage
  (`<Best> beats rivals, but <weak> trails rivals`, shortened to
  `Strong <best>, <weak> trails rivals` when over 55 characters).
- Three takeaways: **primary = short plain sentence + big number**; the exact
  score wording (jargon) sits on the **secondary sub-line**.
- Footer: `Scoring framework: 69 checks · core v2.1 · <category> + brand edition · details in Sheet 1`.
- Hero ad image + ad code + `Open the ad ↗` link.
- **Brand logo:** the cover always uses the run's own focal logo
  (`runs/<run>/media/logos/C0.png`, where `C0` is the **focal brand slot**, not a
  creative ID), never the template's shipped mark. If no logo is staged, the
  image is hidden (no placeholder brand).
- Source: `deck_flow_variable.cover` · guideline `DECK_SLIDE1_GUIDELINES.md`.

### Data-driven copy (applies to every run)
No slide may state a conclusion that was true only of the Foxtale / first-run
sample. Every headline, band sentence and list must follow this run's numbers:

- Slide 1 headline: `opens strong` only when Stop leads; otherwise the actual
  leading stage (`Brand recall beats rivals, but …`). See `cover()`.
- Slide 2 title: `The ad opens strong; …` only when Stop leads; otherwise
  `<Best> works; <Worst> trails rivals`. The “So what” sentence keeps its label
  and is built from the data (`keep your <best>; fix your <worst>.`).
- Slide 3 “What it means” keeps its label and is built from the focal ad's own
  first strength and top two gaps (`keep the clear message; fix the opening hook
  and add proof.`).
- Slide 5 title is built from the quadrants (keep · fix · test), never a fixed
  “keep the opening, fix the close”.
- Annex titles: Scorecard joins trailing stages as `A, B and C`; Red flags names
  the **actual** flags that hit every focal ad (plain phrases); Rivals names the
  top pattern rivals avoid (`Rivals avoid generic openers and weak proof; you
  don't`); Ad profiles use the row data (no Foxtale creative-ID titles) and the
  Lesson box is built from the ad's own strong/partial/gap rows.
- QC (`deck_guidelines_qc` + tests in `tests/test_v21_strategy.py`) pins these
  rules for any run.

### Slide 2 — At a glance
- Each card: **main = plain explained point** (title + one sentence); **jargon +
  score** appear **below a red dotted line** as the secondary line.
- Keep the **“So what”** band heading; its sentence is data-driven
  (`keep your <best>; fix your <worst>.`).
- Always ship **five cards** in the 3 + 2 `stat-grid`: strengths first, then the
  worst gap, then the buying-motivation card, then extra gaps/strengths to make
  five. The long fogg card stays in the wide bottom row (never the narrow top
  row, where its sub-line wraps and overlaps).
- Title is data-driven and plain (`The ad opens strong; Brand recall is the gap
  to close`, or `Brand recall works; Attention grab trails rivals`).
- Source: `deck_flow_variable.glance` · component `StatCard` (`sub` prop).

### Slide 3 — Annotated ad
- Each numbered note has **two parts**: a **plain-English title + sentence**
  (main) and a **secondary line** with the jargon + score (`Hook sharpness · Sharp`).
- Keep the **“What it means”** band heading; its sentence is data-driven from the
  ad's own strength + top two gaps.
- **Five notes must fit**: the notes column uses a 6px gap (a 14px gap overflowed
  the body zone when an ad has 4 high-impact gaps + 1 strength). Note evidence
  is clipped to one line (`_clip_note`, ≤ 84 chars + …) so long workbook
  evidence never wraps a note into two lines.
- Source: `deck_flow_variable.ad_slide` · component `Note` (`sub` prop).

### Slide 4 — Strategic choices
- Each card uses an **icon**, has **1 main/hero text**, **2 small bullet points**,
  and a **move** comment; the **source** stays.
- Bullets are passed as plain string props **`b1` / `b2`** (not a JS array):
  an array literal containing an apostrophe broke the Vue expression parser and
  rendered the whole slide blank/black.
- The park card is data-driven from the Brand vs sales mix verdict (all
  activation → `Keep the current ad running` / `Plan a brand-building test next`).
- Source: `deck_flow_variable.choices` · component `ChoiceCard` (`icon`, `b1`,
  `b2`, `move`, `source`).

### Slide 5 — Action grid
- Keep the four-quadrant organisation.
- **Explain scores** (`2.0 vs 0.5 (out of 2)`).
- If a quadrant is **empty, show it as Locked** with a reason
  (“needs more data / a discussion”) instead of a blank box.
- Title is built from the quadrants (`Keep what works, add hard proof, test the
  next bet`).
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
    (“No warning signs triggered on your ad”) — never an empty table. If flags
    do fire, the title names the **actual** flags (plain phrases, e.g.
    `Every Supertails ad: generic openers, weak proof`), not a fixed phrase.
    More than 4 flag rows use the compact table and shrink the watch list
    (`max(0, 6 − rows)` items; 8 rows → no watch block) so the table + band
    always stay inside the body zone.
  - Slide 12 (Rivals): title comes from the top rival-avoid chips
    (`Rivals avoid <a> and <b>; you don't`); chip labels are plain actions
    (`write a specific opener`, `show hard proof`).
  - Slides 13/14 (Profiles): row labels plain (Opening · Main promise · Proof ·
    Product shown · Call to action · Where to buy · Works without sound · Brand shown);
    status chips “Meets / Partly meets / Missing / Not scored (image ad)”.
    Titles and the Lesson box come from the ad's own rows — the Foxtale
    worked-example titles must never be reused for another client's run.
  - Slide 15 (Sample): add the same Stage key line.
  - Slide 16 (Method): disclose codebook (plain framework line), confidence
    (“Indicative (small sample)”), and the sample limits.

---

## Anti-jargon checklist (run before delivery)

- [ ] No `Stop/Get/Trust/Remember/Act/Fit` left un-labelled in main text.
- [ ] No `Directional` (use `Indicative (small sample)`).
- [ ] No raw codebook slugs (`core-2.1 · <pack>+<client>`) in the footer.
- [ ] “So what” (slide 2) and “What it means” (slide 3) band headings present;
      their sentences follow this run's data.
- [ ] Slide 2 has five cards and the fogg card is in the wide bottom row.
- [ ] Slide 3 notes fit (5 notes, 6px gap) and the band is data-driven.
- [ ] Slide 4 cards have icon + main + 2 bullets (`b1`/`b2`) + move + source.
- [ ] Slide 5 has no empty quadrants (Locked + reason instead) and score scale shown.
- [ ] Annexes carry a Stage key and Fogg key where stage/part names appear.
- [ ] No slide reuses a fixed claim that belongs to another client's data
      (`opens strong` only when Stop leads; titles follow the actual flags,
      stages and chips).
