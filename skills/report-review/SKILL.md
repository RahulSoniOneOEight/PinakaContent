---
name: report-review
description: Run tracked review checks, manual 1280/390 visual checks and three-tab workbook inspection, fix failures and record review.json before handover. Step 8.
---

# Report review

## Which reviewer
Read `brief.json` → `mode`.
- **Tracked:** run `python tools/review_tracked.py <run>` (add
  `--write` only after it prints 0 issues). It checks schemas, counts,
  links, track rules, drafts, the calendar and render freshness.
- **Pre-migration:** briefs without `mode` use `tools/review.py` for
  markdown only; the legacy HTML report path is removed.

## Tracked manual checks
1. Open `report_summary.html` and `report_detailed.html` at 1280 px and
   390 px. Check the hero, a finding, both tables, the ideas and one
   appendix note. Confirm all three palettes if the palette switch is
   present; never pass an unreadable table on a phone.
2. Re-open 3 cited creatives and confirm their finding quotes are in
   the original or saved measures. Confirm every count in a finding
   matches `stats.json`; the automatic check covers declared `stats`.
3. **B:** every draft says "Draft, not yet live"; pack/site pages are
   material, not ads; "Before you advertise" names what to make.
4. **C:** no Ahead/Behind/Parity/"your ad"/brand score; every Ownable
   space and idea names a proof or a proof need; launch plan has 4–6
   items in make-order and the 13-week sprint.
5. Workbook: open `activity_calendar.xlsx` in a spreadsheet application.
   It must have exactly **Summary**, **Past Activity Calendar** and
   **90-Day Plan**. Check the executive read and brand snapshot; the
   weekly and monthly cells with 2–3 observations plus tags; the
   creative-focus source links; all 13 sprint weeks; the module library
   against `recommendations.json`; the scorecard and trigger watch.
   Counts must match `stats.json`/`roster.json`; no placeholder text.
   If the workbook is stale, rebuild it with
   `python tools/workbook_build.py <run> --overwrite` and re-check.
   Missing activity is "not recorded", not proof of inactivity.
6. Coverage: every `SKIPPED:`/`GAP:` line is in the report appendix.
   If the full roster was not collected, the calendar limitation is
   stated, never hidden.

Only then write `review_manual.json` (the checks above, each with
`check`, `result` and `note`) and run
`python tools/review_tracked.py <run> --write`. It refuses to write
`review.json` while a manual check is `open` or the file is missing.
The user hears "done" only after this.

## Pre-migration
Briefs without `mode` use `tools/review.py` for markdown only; the legacy HTML
report path is removed.
