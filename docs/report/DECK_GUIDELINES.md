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
| Stop / Get / Trust / Remember / Act / Fit | First 3 seconds / Message clarity / Reason to believe / Brand recall / Buying step / Placement fit |
| Hook / Hook sharpness | Opening / Opening hook |
| Directional | Small sample (N rival ads) |
| Fogg model, Motivation / Ability / Prompt | Buying-behaviour model, Desire to buy / Ease / Trigger |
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
  (`<Best> leads; <weak> trails rivals`, e.g. `Brand recall leads; First 3
  seconds trails rivals`; shorter fallbacks when over 55 chars).
- Three takeaways: **primary = short plain sentence + big number**; the exact
  score wording (jargon) sits on the **secondary sub-line**.
- Footer: `Scoring framework: 69 checks · core v2.1 · <category> + brand edition · details in Sheet 1`.
- Hero ad image + **caption** (`<Brand> ad for <product> · Ad <code>`, e.g.
  `Supertails ad for Drools adult dog dry food · Ad C0-12`) + `Open the ad ↗`
  link. Confidence chip: `Small sample (N rival ads)` for a directional run.
- **Brand logo:** the cover always uses the run's own focal logo
  (`runs/<run>/media/logos/C0.png`, where `C0` is the **focal brand slot**, not a
  creative ID), never the template's shipped mark. If no logo is staged, the
  image is hidden (no placeholder brand).
- Source: `deck_flow_variable.cover` · guideline `DECK_SLIDE1_GUIDELINES.md`.

### Data-driven copy (applies to every run)
No slide may state a conclusion that was true only of the Foxtale / first-run
sample. Every headline, band sentence and list must follow this run's numbers:

- Slide 1 headline: `opens strong` only when Stop leads; otherwise the actual
  leading stage (`Brand recall leads; First 3 seconds trails rivals`). See
  `cover()`.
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
  (`keep your <best>; fix your <worst>.` + `Trails rivals in N of 6 stages.`).
- Always ship **five cards** in the 3 + 2 `stat-grid`: strengths first, then the
  worst gap, then the buying-driver card, then extra gaps/strengths to make
  five. The long fogg card stays in the wide bottom row.
- Gap cards carry a **fact, not boilerplate** (from the focal ad's own fix:
  “No proof shown (no reviews or experts).”); the fogg card reads “Desire to buy
  is the weakest driver”.
- Stage icons differ by stage (clock, message, shield, target, cart, focus);
  the fogg card uses a bolt. Cards link to “Stage table ↗ slide 9” / “Buying
  model ↗ slide 10”.
- Title is data-driven and plain (`The ad opens strong; Brand recall is the gap
  to close`, or `Brand recall works; First 3 seconds trails rivals`).
- Source: `deck_flow_variable.glance` · component `StatCard` (`sub` prop).

### Slide 3 — Annotated ad
- Each numbered note has **two parts**: a **plain-English title + sentence**
  (main, from `plain_note(param, label)` — e.g. “The ad gives no reason to stop
  scrolling.”, “No proof shown (no reviews or experts).”, “The copy gets cut off
  in the feed.”) and a **status chip** on the secondary line (`Strong` /
  `Needs fixing` / `Partly meets`).
- Keep the **“What it means”** band heading; its sentence is data-driven from the
  ad's own strength + top two gaps.
- Pin numbers are placed on the ad's **content** (bounding box of non-white
  pixels, along its centre) and the image box matches the creative's aspect
  ratio — never on blank margin.
- **Five notes must fit**: 6px gap; note text clipped to one line (`_clip_note`,
  ≤ 96 chars + …).
- Source: `deck_flow_variable.ad_slide` · component `Note` (`sub` prop).

### Slide 4 — Strategic choices
- Each card uses an **icon**, has **1 main/hero text**, **2 small bullet points**,
  and a **move** comment; the **source** stays.
- Bullets are passed as plain string props **`b1` / `b2`** (not a JS array):
  an array literal containing an apostrophe broke the Vue expression parser and
  rendered the whole slide blank/black.
- The park card is data-driven from the Brand vs sales mix verdict: title
  `Not now — keep running, plan a brand ad next`, move `Plan a brand-building
  test next`.
- Known terms get a plain gloss in the why-line (`Pain call-out — names the
  problem first`, `Retailer-run — the store itself runs the ad`); the why-line
  never repeats the title; titles ≤ 22 chars keep cards aligned.
- Source: `deck_flow_variable.choices` · component `ChoiceCard` (`icon`, `b1`,
  `b2`, `move`, `source`).

### Slide 5 — Action grid
- Keep the four-quadrant organisation.
- **Explain scores** (`2.0 vs 0.5 (out of 2)`).
- If a quadrant is **empty, show it as Locked** with a reason
  (“needs more data / a discussion”) instead of a blank box.
- Title is built from the quadrants (`Keep what works, add hard proof, test the
  next bet`).
- Quadrant sub-labels are standard: `Always` / `Next 30 days` / `Weeks 5–12` /
  `Starting now`. Row icons repeat no header icon (no row dots). The Fix
  quadrant is topped up from the focal ad's own Fix checks with evidence tags
  (`Add a specific opening hook · First 3 seconds 0%`).
- Source: `deck_flow_variable.grid` · component `Quad` (`lock` prop).

### Slide 6 — Roadmap
- Phases in plain verbs (Prove · Scale · Grow); metrics expanded once
  (`Clicks (CTR)`, `Purchases (CVR)`, `Scroll-stops`, `Watch-through rate`).
- Keep the “Decisions today” band; no placeholder wording (`approve the test
  budget by W1 · assign a benchmark owner`); the first bar reads `Set-up`.

### Slide 7 — Offer
- Plain counts (“4 recommended actions with success measures”), spell out
  “test designs”. Keep the pack/on-request split and contact band.

### Annexes (8–16)
- **Jargon and scores are allowed** but must be explained where unclear:
  - Slide 9 (Scorecard): keep the scoring footnote (adds `Gap = your score −
    rivals' average`), header `Rivals avg (N)`, and the **Stage key** line.
    Each stage row carries a plain **stage explanation** (“Stop · first 3
    seconds”) and the focal value a 2–3 word **implication**. Gaps are shaded by
    size (strong for ≥40 pts, light for smaller); the title leads with the
    biggest gaps (`… trails by 75 pts at Stop and Trust`); empty verdict groups
    are omitted.
  - Slide 10 (Fogg → Buying-behaviour model): foot explains `Motivation =
    desire · Ability = ease · Prompt = trigger`; headers `Driver` / `Fed by`;
    only the focal brand's lowest cell is shaded and only its Fix-first value is
    shown; title “Desire to buy is the weakest driver”.
  - Slide 11 (Flags): if no flag fires, show a clear empty state — never an
    empty table. If flags fire, the title names the actual flags; for one focal
    ad: `Your ad (C0-12): generic openers, weak proof`, header
    `Supertails · C0-12`, read `both flags hit your Supertails ad (C0-12);
    rivals flagged on 0 of 2.` Watch items are a table Item / What’s wrong /
    Fix; fixes are never cut mid-sentence. More than 4 flag rows use the compact
    table and shrink the watch list (`max(0, 6 − rows)` items).
  - Slide 12 (Rivals): title comes from the top rival-avoid chips; rival-card
    captions name the sub-brand ad (`Heads Up For Tails · C1-1 — NutriMeow cat
    food`); cards show the full creative frame (`object-fit: contain`); chips
    read plainly (`starts with a specific hook · you 0 of 1`, `Goal: get a
    purchase`, `Main promise: Health & wellness`).
  - Slides 13/14 (Profiles, and Annex 1 on single-ad runs — same layout): row
    labels plain (Opening · Main promise · Proof · Product shown · Call to
    action · Where to buy · Works without sound · Brand shown); neutral status
    chips “Meets / Partly meets / Missing / Not scored”; `n/a (image)` reads
    “Not scored — still image”; Hero reads “Product shown big (hero shot)”; a
    partial row carries a short fix hint; when every row is scored with no gap
    the Lesson box reads `Copy this build — all 8 profile checks meet.`, and
    when still-image rows are not scored it reads `Copy this build — all N
    scored checks meet.` (N = scored rows).
  - Slide 15 (Set comparison): title `All 3 ads side by side`; plain stage
    names in the header; cells under 60% shaded; an Overall column and a
    one-line takeaway; the Stage key line stays.
  - Slide 16 (Method): compact sample table, Can say / Cannot say panels,
    confidence `Small sample (N rival ads)`, footer “exact counts, no rounding”.

---

## Anti-jargon checklist (run before delivery)

- [ ] No `Stop/Get/Trust/Remember/Act/Fit` left un-labelled in main text.
- [ ] No `Directional` or `Indicative` (use `Small sample (N rival ads)`).
- [ ] No `First 3 seconds` (use `First 3 seconds`).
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

---

## Review-derived rules (21 Dec 2026)

Added after the CXO review of the Supertails deck; coverage audit in
`DECK_REVIEW_COVERAGE_2026-12-21.md`.

### Global
- Never cut a sentence or fix mid-word/mid-clause (truncate at sentence or
  word boundary; ≤ 110 chars with an ellipsis is still not allowed to drop a
  required word like “line 2”).
- Every code, abbreviation or acronym gets a plain gloss where it appears
  (ad code → caption; CTR → Clicks (CTR); no bare “Rem”).
- One idea per card: no repeated boilerplate (“Another gap to close.”) or
  repeated link labels (“Scorecard ↗ slide 9” ×4).
- Icons must differ when findings differ; do not repeat the header icon on
  every row.
- Card titles stay single-line so Move / Source lines align; a why-line must not
  repeat the title.
- Use full words in plain labels; avoid model-speak on the secondary line
  (“Desire to buy: 12% — the weak link”, not “Motivation 12%, Ease 67%…”).
- Applied (21 Dec 2026): “Attention grab” → **First 3 seconds** and “Indicative
  (small sample)” → **Small sample (N rival ads)**. The global map above is updated.

### Slide 1 — Cover
- Headline must read unambiguously (no comma form that can be read as two
  clauses: avoid `Strong X, Y trails` if X/Y can be reversed).
- Caption the hero image: brand + product + ad code (`Supertails ad for Drools ·
  Ad C0-12`) whenever the ad is for a sub-brand or a retailer.
- Keep the sub-line short enough that the last word does not orphan onto a
  third line.

### Slide 2 — At a glance
- Equal-looking zeros are named (`0% Stop`, `0% Trust`).
- Put “trails rivals in N of 6 stages” in the “So what” band, not inside one
  card's sentence.
- Supporting text ≥ 14 px at 1280×720 (= 10.5 pt).
- Replace repeated “Another gap to close.” with a fact from the card's check.

### Slide 3 — Annotated ad
- Pin numbers sit on visible ad elements, never blank white space (crop the
  frame or use a frame where the element is visible).
- Main sentence must translate the label, not quote it: “No proof shown (no
  reviews, ratings or expert backing)”; “Copy gets cut off in the feed”;
  “The claim could be any premium brand”.
- The secondary line adds the score; it must not just repeat the verdict
  (replace `Hook sharpness · No hook` with a Strong / Weak chip).
- Use the right-hand space for those chips; give one example of the copy where
  the evidence says “formal / descriptive”.

### Slide 4 — Strategic choices
- Gloss every term in the card: “Pain call-out — the ad names the problem
  first”, “Wordmark — do people remember the name/logo?”, “Retailer-run — the
  ad is run by the store itself”.
- Park card title and Move must agree (e.g. “Not now — keep running, plan a
  brand ad next”).
- Main-slide word budget ≤ ~120 words; shorten titles to one line.

### Slide 5 — What to do next
- Plain words for every row and tag: “Offer a discount to people who already
  visited (retargeting)”, “An ad that starts with the problem”, “with
  checkpoints”.
- Standard sub-labels: Always / Next 30 days / Weeks 5–12 / Starting now.
- Fill the Fix quadrant with 2–3 proof moves (“Show a named nutrition claim”,
  “Add vet/rating proof”, “Re-test in 30 days”) and tag each with its evidence
  (“Trust 0%”, “Stop 0%”).
- Drop the repeated row icons and enlarge row text.

### Slide 6 — Roadmap
- Spell out every measure at first use: “Clicks (CTR)”, “Purchases (CVR)”,
  “Scroll-stops”.
- No unfinished placeholder phrasing: “Budget: TBD — approve by W1”.
- Add Owner / Measure / Budget columns; bars snap to week columns; use one
  label type per bar.

### Slide 7 — Offer
- “How each model works” (not “lens”); give the insight count a context;
  QR ≥ ~1.2 in; add email or site beside WhatsApp.

### Slide 8 — Annex 1 · Facts
- **Single-focal-ad runs (3-ad pilot): Annex 1 is the focal ad's own profile in
  the same full-width layout as Annex 3** (`<div class="prof">`):
  - left: full creative frame + `Open the original ad ↗` link;
  - right: the 8 plain rows (Opening · Main promise · Proof · Product shown ·
    Call to action · Where to buy · Works without sound · Brand shown) with
    status pills (Meets / Partly meets / Missing / Not scored), then the stage
    strip (shaded under 60%) and the Works / Fix or gap / Lesson trio.
  - Eyebrow: `Annex 1 · Facts about your ads · <Brand> <code> · <placement>`;
    title from the profile rows (`Hook, promise, proof all land`, `Promise
    lands; hook misses`); foot `Labels and scores from Sheet 1 › Matrix, Fix
    list, Evidence (<code>).`
  - Still-image ads have not-scored rows, so the trio says
    `None — all N scored checks meet` / `Copy this build — all N scored checks
    meet.` (never “all 8” when only 5 are scored).
  - The old half-width single card (letterboxed pack, blank right half, Stage
    key line) is retired.
- **Multi-focal runs (e.g. 12-ad):** one ad card per focal ad (up to 3) across
  the full width, with the Stage key line under the cards and Keep / Fix as
  plain sentences — a profile per ad does not fit on one slide. Title `How your
  N ads are built` (`N of M` when more than 3).
- Source: `deck_flow.profile(..., kind="Facts about your ads")` (single focal)
  · `deck_flow.facts` (multi focal).

### Slide 9 — Annex 1A · Scorecard
- Explain Gap: “Gap = your score − rivals' average”; header “Rivals (avg of 2)”.
- Explain or hide “Weak everywhere: none”; plain “hook and problem → fix”.
- Shade by gap size (−40 pts and worse strong; smaller gaps light).
- Title ranks the biggest gaps: “Supertails trails by 75 pts at Stop and Trust”.

### Slide 10 — Annex 1B · Fogg
- Plain column names (Part · Fed by · brand columns); shade only the cell(s)
  that drive fix-first for each brand (not a whole row across all brands).
- No repeated “Fix first: Motivation ×3”.

### Slide 11 — Annex 1C · Red flags
- Never truncate a fix mid-sentence (keep the complete fix; e.g. “…move the
  product name to line 2”).
- Singular title when there is one focal ad: “Your ad (C0-12): generic opener,
  no hard proof”; header “Supertails · C0-12”.
- “Read” must match the table (no “lower rows” if there are none).
- Explain “Implied” / “No text”; drop the “Rows sorted by…” footnote when rows
  are identical; watch items as Item / What's wrong / Fix.

### Slide 12 — Annex 2 · Rivals
- Caption sub-brand ads: “Heads Up For Tails ad for NutriMeow”.
- Show the full creative frame; plain pills: `Rivals 2 of 2 · You 0 of 1 —
  starts with a specific hook`; no partial crops, no orphan pill wraps.

### Slides 13/14 — Ad profiles
- Use the prescribed plain row labels: Product shown big (hero shot), Where to
  buy, Call to action, Works without sound, Not scored — still image (no
  audio); neutral chip tone for not-scored.
- Lesson is a fresh takeaway, not a repeat; name the eight checks if quoted;
  Fix/Gap states the fix; show the full ad frame.

### Slide 15 — Set comparison
- Title “All three ads side by side”; plain stage names in the header; shade
  cells under 60%; add an Overall row and a takeaway line; no “Rem”.

### Slide 16 — Method and sample
- Split into “Can say” (early read on 3 ads; specific fixes) and “Cannot say”
  (market norms, statistical proof, sales impact) panels.
- Replace “counts are strict” with “exact counts, no rounding”; use the
  horizontal space.
