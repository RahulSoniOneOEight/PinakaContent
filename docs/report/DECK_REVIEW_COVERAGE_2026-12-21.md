# Deck review inputs → production guideline coverage (21 Dec 2026)

**Input:** the CXO review of the Supertails deck (slides 1–16), split into its
per-slide points.
**Guidelines checked:** `DECK_GUIDELINES.md` (global maps, per-slide rules,
data-driven copy, anti-jargon checklist), `DECK_SLIDE1_GUIDELINES.md`,
`DECK_TEMPLATE.md`, `V21_PIPELINE.md`.
**Legend:** ✅ covered · ◐ partly covered · ❌ not covered (gap → now added to
`DECK_GUIDELINES.md` § *Review-derived rules (21 Dec 2026)*).

## Fix pass — implemented 21 Dec 2026

Approved map changes applied in the generator and guidelines: **Attention grab → First 3 seconds**, **Indicative (small sample) → Small sample (N rival ads)**, **Fogg Motivation → Desire to buy**.

Implemented in the deck generator (all three runs rebuilt: Supertails, Heads Up For Tails, 12-ad fresh — 0 deck issues, 412 tests pass):

- Slide 1: semicolon headline (`Brand recall leads; First 3 seconds trails rivals`), plain trio (`First 3 seconds: 0% vs 75% rivals`, `Desire to buy is the weakest driver`), `Small sample (2 rival ads)`, caption `Supertails ad for Drools adult dog dry food · Ad C0-12`.
- Slide 2: `Desire to buy is the weakest driver`; biggest-gap fact + per-stage facts from the focal fixlist (no repeated boilerplate); trails count in the So what band; stage icons vary; plain stage names in sub-lines.
- Slide 3: `plain_note()` sentences; Strong / Needs fixing / Partly meets chip; pins on the creative content and image box matches the ad aspect.
- Slide 4: plain glosses; `Not now — keep running, plan a brand ad next`; one-line titles; asset why-line from the fact; "next round".
- Slide 5: sub-labels Always / Next 30 days / Weeks 5–12 / Starting now; row dots removed; Fix topped up from focal fixlist with evidence (`First 3 seconds 0%`, `Trust 0%`).
- Slide 6: measures expanded (`Clicks (CTR)`, `Purchases (CVR)`, `Scroll-stops`), `Set-up` first bar, `approve the test budget by W1`.
- Slide 7: "How each model works", "supporting insights", QR 104 px.
- Slide 8: **single-ad runs now use the Annex 3 layout for the focal ad** — full-width two-column profile (creative frame + `Open the original ad ↗` left; the 8 plain rows, stage strip and Works / Fix or gap / Lesson right), eyebrow `Annex 1 · Facts about your ads · <Brand> <code> · <placement>`, profile-derived title (`Hook, promise, proof all land`, `Promise lands; hook misses`); trio counts scored checks on still images (`all 5 scored checks meet`). Multi-focal runs (12-ad) keep one card per focal ad across the width with the Stage key line.
- Slide 9: title ranks biggest gaps (`trails by 75 pts at Stop and Trust`), `Rivals avg (N)`, gap definition in footer, gap shading by size, empty groups omitted.
- Slide 10: Buying-behaviour model; Driver / Fed by headers; only focal lowest cell shaded; Fix first focal only.
- Slide 11: `Your ad (C0-12): generic openers, weak proof`; `Supertails · C0-12`; read by row count; sort footnote dropped; watch table (Item / What's wrong / Fix); fix never cut mid-sentence.
- Slide 12: sub-brand captions; full creative frame; plain card lines and chips.
- Slides 13/14: plain row labels; Meets / Partly meets / Missing / Not scored; neutral chip; partial fix hint; fresh Lesson.
- Slide 15: `All 3 ads side by side`; plain headers; under-60% shading; Overall; takeaway.
- Slide 16: compact table; Can say / Cannot say; `exact counts, no rounding`.

Still open / partial: source tags on slide 4 (`Landscape · …`), roadmap owner/budget columns (no owner data in actions), copy example on slide 3, link label "Stage table" still repeats across cards. (Fixed since the first pass: the letterboxed single card on slide 8.)

## Summary by slide

| Slide | ✅ | ◐ | ❌ | Main gap(s) |
|---|---:|---:|---:|---|
| 1 · Cover | 0 | 3 | 4 | ambiguous comma headline; "Indicative" / "Attention grab" conflict with current map; no sub-brand caption; orphan wrap; bare ad code |
| 2 · At a glance | 1 | 1 | 6 | no naming of equal 0% cards; repeated boilerplate/links/icons; "4 of 6 stages" placement; text size not in DECK_GUIDELINES |
| 3 · One ad | 0 | 1 | 4 | raw label wording; no copy example; pins on blank space; sub-tag repeats verdict; empty right side |
| 4 · Strategic choices | 0 | 0 | 5 | no jargon glosses; park card conflict; 2-line title breaks alignment; why-line repeats title; word density |
| 5 · What to do next | 0 | 0 | 5 | no plain-language rule for rows/tags; empty space / 1-item Fix; mixed tag logic; repeated icons |
| 6 · Roadmap | 0 | 1 | 5 | acronyms only partly covered; placeholder wording; missing Owner/Measure/Budget; blank space; bar/label issues |
| 7 · Offer | 0 | 0 | 4 | vague lens wording; no count context; QR size; no email/site |
| 8 · Facts | 0 | 2 | 5 | no stage key on slide 8; double-colon chain; footer wrap; tiny pack; legend buried |
| 9 · Scorecard | 0 | 2 | 4 | Gap / Rivals(avg) unexplained; weak-everywhere: none; jargon param; flat gap shading; title focus |
| 10 · Fogg | 0 | 2 | 1 | header/column jargon; whole-row shading; "Fix first" repetition |
| 11 · Red flags | 0 | 2 | 5 | mid-sentence truncation; "lower rows" missing; "Every … ad" for 1 ad; header lacks brand; sort footnote; watch table format |
| 12 · Rivals | 0 | 1 | 5 | no sub-brand caption; card/chip jargon; partial crops; pill wrap; empty card bottoms |
| 13 · Profile (HUT) | 2 | 0 | 5 | plain labels ARE in guideline (deck not complying); "eight checks"; amber n/a chips; Lesson repeats; wrap |
| 14 · Profile (RC) | 2 | 0 | 4 | same as 13 plus no fix for "partly meets" and frame shown |
| 15 · Set comparison | 0 | 1 | 5 | no takeaway; blank half; no highlighting; no Overall; "(3 of 3)" title |
| 16 · Method | 1 | 1 | 2 | "can and cannot say" not split; "counts are strict"; empty width |
| **Total** | **6** | **17** | **69** | |

---

## Per-slide detail

### Slide 1 · Cover
| Review input | Status | Guideline / gap |
|---|---|---|
| Comma title reads as “both trail rivals” | ❌ | `DECK_GUIDELINES` § Slide 1 defines the comma fallback `Strong <best>, <weak> trails rivals`; no ambiguity check |
| “Attention grab” jargon on a cover | ◐ | Rule says plain English, no stage names; but global map prescribes **Attention grab** as the plain term (conflict — decision needed) |
| “Buying-motivation model: …” model-speak | ◐ | Rule allows score jargon on the secondary sub-line; no rule for plain secondary wording |
| “Indicative” is analyst-speak | ❌ | Global map **requires** “Indicative (small sample)” (conflict — decision needed) |
| Drools pack under Supertails logo — whose ad? | ❌ | No caption rule for a retailer / sub-brand ad |
| Orphan “rivals” wraps to a 3rd line | ❌ | No orphan/wrap rule |
| Bare “C0-12” code unexplained | ◐ | Rule requires ad code + link; no explanatory caption |

### Slide 2 · At a glance
| Review input | Status | Guideline / gap |
|---|---|---|
| “Motivation is the lowest part” (Fogg jargon) | ✅ | Global map Fogg Motivation → Desire; Slide 2 plain main text (deck uses “Motivation” — implementation gap) |
| “Trails rivals in 4 of 6 stages” inside Attention card | ❌ | No rule where the count sentence sits |
| “Buying step”, “Trust”, “Attention grab” not explained | ❌ | Global map labels them plain; no on-slide explain rule |
| Two bare “0%” cards look identical | ❌ | No rule to name the stage on equal-looking cards |
| “Scorecard ↗ slide 9” repeated 4× | ❌ | No rule against repeated link labels |
| “Another gap to close.” repeated verbatim | ❌ | No anti-boilerplate rule |
| 4 of 5 icons are the same bar chart | ❌ | Rule only says “with an icon”; no icon-variety rule |
| Supporting text 10.5–11.2 pt | ◐ | `check.py` enforces ≥14 px (=10.5 pt) at 1280×720; not stated in DECK_GUIDELINES |

### Slide 3 · One ad, the whole pattern
| Review input | Status | Guideline / gap |
|---|---|---|
| “third-party validation”, “Generic premium claim”, “truncated in feed”, “Why this brand · Generic” not plain | ◐ | Plain main-text rule exists; raw workbook labels/evidence are not translated by a rule |
| “Formal, descriptive” has no copy example | ❌ | No rule asking for an example of the copy |
| Markers 1, 2, 5 float on blank white space | ❌ | No pin-placement rule (template pins; noted limitation) |
| Grey sub-tag repeats the verdict | ❌ | No rule against main/sub repetition |
| Right 40% of the slide is empty | ❌ | No layout-fill rule (whitespace only a check.py warning) |

### Slide 4 · Strategic choices
| Review input | Status | Guideline / gap |
|---|---|---|
| Retailer-run, Pain call-out, Drools wordmark, next sprint, Landscape · …, Brand vs sales mix need gloss | ❌ | No plain-gloss rule for card terms/sources |
| “Keep the current ad running” conflicts with Move | ❌ | Rule covers only that the park card is data-driven |
| Card 1 title wraps → Move/Source misaligned | ❌ | No title-wrap / alignment rule |
| Why-line repeats title word-for-word | ❌ | No rule against circular why text |
| Densest main slide (192 words) | ❌ | No word budget per slide |

### Slide 5 · What to do next
| Review input | Status | Guideline / gap |
|---|---|---|
| C0-12, Scorecard B · …, Retargeting cut, Problem-aware ad, guardrails, Brand colour — most jargon-dense slide | ❌ | No plain-language rule for row/tag labels |
| 40–55% blank; Fix has only 1 row / 8 words | ❌ | No density/balance rule |
| Tags mix scope, score, ad code, segment, source | ❌ | No tag taxonomy rule |
| Sub-labels use different logic | ❌ | No standard sub-label rule |
| Per-row icons repeat the header icon | ❌ | No icon rule for quadrants |

### Slide 6 · 12-week roadmap
| Review input | Status | Guideline / gap |
|---|---|---|
| CTR, CVR, Thumb-stop rate, W1–2 unexplained | ◐ | Rule says expand metrics once (conversion rate, stop-scroll rate, brand recall lift); deck shows acronyms; W1–2 not covered |
| “fund the tests (amount to be approved)” reads as placeholder | ❌ | No rule against unfinished placeholder phrasing |
| “name the benchmark owner” | ❌ | Not covered |
| Bottom ~40% blank | ❌ | No fill rule |
| Bars don’t snap to week columns / gridlines faint | ❌ | Not covered (visual) |
| Mixing a date (W1–2) and KPI names as bar labels | ❌ | No label-type rule |

### Slide 7 · What you get
| Review input | Status | Guideline / gap |
|---|---|---|
| “How each lens works” vague | ❌ | Not covered |
| “21 insights” has no context | ❌ | Not covered |
| QR ~0.9 in small for scanning | ❌ | No QR size rule |
| No email/site beside WhatsApp | ❌ | No contact completeness rule |

### Slide 8 · Annex 1 · Facts
| Review input | Status | Guideline / gap |
|---|---|---|
| Stop/Get/Trust/Rem/Act/Fit abbreviations, no key on this slide; “Rem” cryptic | ◐ | Stage key is required on slides 9 & 15 only; slide 8 gap |
| “Keep: Message clarity: Clear & early” double-colon chain | ❌ | No sentence rule for Keep/Fix |
| “Hook sharpness” | ◐ | Global map says Opening hook; deck uses the parameter name |
| Footer wraps to a 3rd line on the bottom edge | ❌ | Not covered |
| Tiny pack in a huge empty white box | ❌ | Not covered |
| Empty space at card bottom | ❌ | Not covered |
| “shaded = under 60%” hidden in footnote | ❌ | No adjacent-legend rule |

### Slide 9 · Annex 1A · Scorecard
| Review input | Status | Guideline / gap |
|---|---|---|
| “GAP −75 pts” unexplained (vs rivals’ average) | ◐ | Footnote defines % of benchmark only; Gap not defined |
| “Rivals (2)” is actually an average | ❌ | Not covered |
| “Weak everywhere: none” confusing | ❌ | Not covered |
| “problem → fix link” is jargon | ❌ | Not covered |
| −6 pts and −75 pts get the same strong shading | ❌ | No gap-size shading rule |
| Title buries the real headline (two 75-pt gaps) | ◐ | Title rule exists (trails at …); no magnitude ranking |

### Slide 10 · Annex 1B · Fogg
| Review input | Status | Guideline / gap |
|---|---|---|
| Fogg Behaviour Model, PART, Fed by these checks, Prompt, CTA wording/timing, not a blocker | ◐ | Foot defines Motivation/Ability/Prompt; column names (“Fed by these checks”, “PART”) not covered |
| Shading covers Motivation row for all three brands | ◐ | Rule says shaded = the part to fix first; implementation ties highlight the same row for all brands |
| “Fix first: Motivation ×3” repeats one word | ❌ | No anti-repetition rule |

### Slide 11 · Annex 1C · Red flags
| Review input | Status | Guideline / gap |
|---|---|---|
| Truncated “…move the product name to line” (missing 2) | ❌ | No no-mid-sentence-truncation rule (fix text is clipped at 110 chars) |
| “Read” talks about “lower rows” that don’t exist | ❌ | Read sentence is data-driven but rule doesn’t adapt wording to row count |
| “Every Supertails ad” overstates one ad | ◐ | Title names actual flags; no singular/plural rule |
| “Problem link (Implied)”, “Text load · No text” | ◐ | Plain-name map partially covers parameters; labels not explained |
| Column header C0-12 doesn’t say Supertails | ❌ | Not covered |
| “Rows sorted by…” footnote pointless for 2 identical rows | ❌ | Not covered |
| Turn watch items into Item / What’s wrong / Fix table | ❌ | Not covered |

### Slide 12 · Annex 2 · Patterns vs rivals
| Review input | Status | Guideline / gap |
|---|---|---|
| Left card says Heads Up For Tails · C1-1 but shows NutriMeow — no explanation | ❌ | No sub-brand caption rule |
| Funnel job, Core promise, Flat price offer, brand-site route, marketplace route | ◐ | Chip plain-action rule exists; rival-card line and landscape chips not covered |
| Both screenshots are odd partial crops | ❌ | No full-frame rule for RivalCard |
| Dark pills wrap badly | ❌ | No wrap rule |
| Empty bottoms of both cards | ❌ | No fill rule |
| Rephrase pills plainly (Rivals 2 of 2 · You 0 of 1 …) | ❌ | Not covered |

### Slide 13 · Annex 3 · Ad profile (Heads Up For Tails C1-1)
| Review input | Status | Guideline / gap |
|---|---|---|
| “n/a (image)” ambiguous | ✅ | Global map: n/a (image) → not scored (image ad); profile chip rule — deck not complying |
| “Pack: Hero” confusing | ❌ | Not covered |
| “Buy route”, “Ask: Direct action”, “Sound-off” | ✅ | Slide 13 rule names plain labels (Where to buy · Call to action · Works without sound) — deck not complying |
| “No gap in the eight checks” (which eight?) | ❌ | Not covered |
| Amber “n/a” chips read like warnings | ❌ | No chip-tone rule |
| LESSON repeats FIX OR GAP | ❌ | No rule against repeating in Lesson |
| WORKS wraps “route” alone | ❌ | No wrap rule |

### Slide 14 · Annex 4 · Ad profile (Royal Canin C2-1)
| Review input | Status | Guideline / gap |
|---|---|---|
| “n/a (image)” ambiguous | ✅ | Same as slide 13 |
| “Buy route”, “Ask: Direct action” | ✅ | Same as slide 13 |
| “Pack: Hero” confusing | ❌ | Not covered |
| FIX OR GAP “Hook (partly meets)” gives no fix | ❌ | Not covered |
| Creative is a cut-out pack, not the actual ad frame | ❌ | No full-frame rule for profile images |
| WORKS wraps “route” alone | ❌ | No wrap rule |

### Slide 15 · Annex · Set comparison
| Review input | Status | Guideline / gap |
|---|---|---|
| “Rem” abbreviation; headers decoded only in key line | ◐ | Slide 15 Stage key rule exists; plain header names not required |
| “(3 of 3)” in title cryptic | ❌ | Not covered |
| No takeaway line | ❌ | Not covered |
| Half the slide blank | ❌ | Not covered |
| No highlighting — 0% and 100% look alike | ❌ | Not covered |
| No Overall score | ❌ | Not covered |

### Slide 16 · Annex · Method and sample
| Review input | Status | Guideline / gap |
|---|---|---|
| Title says “can and cannot say”, table only lists what was done | ◐ | Rule requires codebook, confidence and “sample limits”; no can/cannot split |
| “counts are strict” unexplained | ❌ | Not covered |
| “core v2.1” / “pet-food + brand edition” | ✅ | Framework line is the prescribed plain codebook disclosure |
| Wide table wastes horizontal space | ❌ | Not covered |

---

## Conflicts with the old global map (resolved ? applied above)

- **“Attention grab”** — the global map defines it as the plain term for Stop;
  the reviewer calls it jargon. Proposal: replace with “First 3 seconds” / “opening”.
- **“Indicative (small sample)”** — the map mandates it; the reviewer calls
  “Indicative” analyst-speak. Proposal: “Small sample (2 rival ads)”.

Everything else marked ❌ was added to `DECK_GUIDELINES.md` under
*Review-derived rules (21 Dec 2026)*.
