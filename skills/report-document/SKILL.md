---
name: report-document
description: Write report_content.json and render the seven-section summary and combined detailed HTML for the track, plus the three-tab Summary / Past Activity Calendar / 90-Day Plan workbook. Step 7.
---

# Report document

## Which report path
Read `brief.json` → `mode`.
- **Tracked** (`benchmark`, `partial`, `launch`): write
  `report_content.json` against `schemas/tracked_report.schema.json` and
  run `python tools/render_tracked.py <run>`. It writes
  `report_summary.html` and `report_detailed.html` with sections 01–07,
  Appendix A (detailed only) and Appendix B.
- **Pre-migration** (no `mode`): markdown only. Use
  `tools/render_report.py` for `report.md` and `creative_notes.md`. The
  legacy ten-section HTML renderer has been removed.

## Tracked report
1. Read `brief.json`, `stats.json`, `decisions.json`, `synthesis.json`,
   `recommendations.json`, `roster.json`, `log.md`, the analyses and
   `docs/report/REPORT_SPEC.md` §§2–3 with `REPORT_TRACKS.md` §7.
2. Use the fixed section numbers/titles for the track:
   01 At a glance · 02 What to do next · 03 What we compared ·
   04 Key findings · 05 ([Brand] vs the market for A/B;
   "The market and your plan" for C) · 06 Competitor profiles ·
   07 Content ideas. Detailed adds A Creative-by-creative notes and
   B Method and glossary.
   `report_detailed.html` is the combined report (executive summary first,
   then sections and appendices); `report_summary.html` is the short version.
3. Build `report_content.json`: `hero` title/subtitle/badge (track and
   confidence), 3–6 `glance` items, `actions` boxes and test cards,
   `brief` paragraphs/comparability and plan card (B/C), brand material
   (B), pack check (B/C when supplied), annotations/swatches for the
   annotated creative, 3–7 `findings`, scorecard (A/B) or market
   standards (C), message-house context, positioning map, competitor
   notes, 4–6 `ideas` with the 13-week plan (C), gallery, hooks/story,
   appendix method/coverage. For A/B add a `scorecard`; for C add
   `market_standards`. Box keys are `double_down/fix/test/stop` for A/B,
   plus `before_you_advertise` for B, and
   `must_have/ownable/launch_test/avoid` for C. Each action item names
   its `parameter`, its `evidence` creative ids, and (for Ownable/ideas)
   the brief `proof` or "Proof needed: …".
4. Every count carries `stats` copied from `stats.json`; every
   creative id must exist and be a scored kind. A/B use statuses
   ahead/parity/different/behind/not_covered; missing brand material
   is **not_covered**, never behind. C uses plan-fit
   planned/not_decided/conflicts and has no brand score.
5. Label drafts "Draft, not yet live" wherever they appear. A pack
   shot or site page is material, not an ad, and never enters the
   gallery as a scored creative.
6. Build the tracked workbook: after the boss merges and reviews the
   roster, run `python tools/workbook_build.py <run>` (add `--overwrite`
   when replacing an earlier build). It writes `activity_calendar.xlsx`
   with exactly three tabs:
   **Summary**, **Past Activity Calendar**, **90-Day Plan**. Legacy
   runs without `mode` keep using `tools/calendar_build.py`
   (Guide / Calendar / Activity log). If the full roster was not
   collected, say so in `appendix.coverage`; do not invent weeks.
7. Render `python tools/render_tracked.py <run>` until it prints
   `0 problems`. If you use `python tools/pipeline.py <run> render`, it
   runs `render_tracked.py` and `workbook_build.py` together; do not
   rebuild the workbook separately after that, or the run-state hash will
   change. If you render manually, run
   `python tools/workbook_build.py <run> --overwrite` after the final
   `report_content.json` change so the workbook matches the report.
   Open both HTML files at 1280 px and 390 px; check the hero, one
   finding, both tables, the 13-week plan and one appendix note. Open
   the workbook and check the three tabs. The palette is in
   `VISUAL_GUIDE.md`; the report uses the kit tokens.
8. Continue to `report-review`.

## Tracked workbook (required for `mode` runs)

`tools/workbook_build.py` reads `brief.json`, `competitors.json`,
`roster.json`, `report_content.json`, `recommendations.json`,
`stats.json`, `synthesis.json` and `creatives.json`. It must be built
after the roster is reviewed and after the final `report_content.json`.

The three tabs are fixed:

1. **Summary** — title, executive summary, brand snapshot, category
   benchmark, tab guide and data caveat. The insights and benchmark
   points come from `report_content.findings`; the brand snapshot comes
   from `roster.json` and `competitor_notes`.
2. **Past Activity Calendar** — weekly and monthly matrices with 2–3
   observations plus tags in each brand cell; a creative-focus table
   with every roster record and a source link.
3. **90-Day Plan** — three phase cards, a weekly operating cadence, a
   13-week sprint, a creative module library, a measurement scorecard,
   trigger watch and guardrails.

Author the plan in `report_content.json` → `ideas.weeks` as 13 entries
(W1–W13). Each entry needs `label` and `text`; use these optional keys
so the workbook can fill the sprint and module library without guessing:

```json
{"label": "W3", "text": "Shoot M1 creator UGC; face and product in frame 0.",
 "phase": "PROVE", "module": "M1", "format": "9:16 Reels",
 "kpi": "3-sec hold", "gate": "First frame strong",
 "owner": "Creator + content", "status": "Proposed"}
```

Also add `cta` to every `recommendations.json` item, and optionally
`phase`, `kpi`, `guardrail` and `owner`. The builder uses the
recommendation title, hook, proof, CTA, stage, format and `based_on`
as the module library. Use module IDs that exist in the recommendations
(M1–M6); never reference a module with no recommendation. If
`ideas.weeks` is missing, the builder creates a default sprint from the
recommendations, but the authored plan is the preferred output.

Do not invent a week, source or metric. If the roster is thin, say so
in the workbook caveat and in `appendix.coverage`.

## Nothing is fixed to one category
The report's structure (sections, the 54 parameters, funnel stages, match levels, idea types) comes from the framework files, so reports stay comparable. Everything inside it comes from this run: which findings matter and how many, which parameters lead the tables, the map's axes, the gaps and strengths, the words, the currency, the platforms and the languages quoted. Write for this brand's category and market; never carry over wording, numbers or examples from another run or from the examples in this skill.

## Writing rules
- Facts only from the run files. If a count is not in `stats.json` or the analyses, do not write it.
- Hindi or Hinglish quotes stay in their own script, with the English meaning right after (in `translation` for hooks, in brackets elsewhere).
- No filler, no hype words (powerful, seamless, game-changer, leverage, unlock), no "In conclusion", no instructions to the reader about the report itself.
- Name the brand and competitors exactly as in `competitors.json`.
- Ideas stay hypotheses to test; do not promise results.
- In text about ratings, origin, discounts, product details or destinations, separate observed evidence from proposed creative and mark any unverified factual claim for first-party checking. A creative's landing page cannot be proven from `creatives.json` alone.

## Steps
1. Read the tracked inputs (`brief.json`, `stats.json`, `decisions.json`, `synthesis.json`, `recommendations.json`, `roster.json`, `log.md`, analyses) and write `report_content.json`.
2. Validate it: `python tools/validate.py <run folder> report_content.json`.
3. Render: `python tools/render_tracked.py <run folder>`; run `python tools/workbook_build.py <run folder> --overwrite` after the final content change. `python tools/pipeline.py <run folder> render` does both.
4. Open both HTML files at 1280 px and 390 px; check the hero, one finding, the tables, the 13-week plan and one appendix note. Open the workbook and check the three tabs.
5. Continue to step 8 (`report-review`) and run `python tools/review_tracked.py <run folder>`.

Pre-migration briefs without `mode` use `tools/render_report.py` for `report.md` and `creative_notes.md` only; the legacy HTML path is removed.
