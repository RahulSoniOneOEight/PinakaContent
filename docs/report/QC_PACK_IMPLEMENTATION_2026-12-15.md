# QC — pack implementation and rebuilt Blue Tokai outputs (2026-12-15)

Scope: commits `a6c71ad` → `442d472` (strategy-tab takeaways, creative links,
two-level confidence, vertical packs, pack-author job, client CEP codebook,
framework map and preflight), and the rebuilt run `runs/blue-tokai-2026-11-29`.

## Checks that pass

| Check | Result |
|---|---|
| Test suite | 340 passed |
| Workbook formula errors (`#DIV/0!` etc.) | 0 across both calc copies |
| Deck QC | 0 issues, 16 slides, 16 PNGs, PDF present (4 cosmetic whitespace warnings) |
| Sheets QC | passed, 0 issues, 29 insights, 6 actions |
| Skincare / template residue in both workbooks | 0 cells |
| Takeaways present | 8 of 8 strategy tabs, 3 lines each |
| Creative-code cells linked | 0 unlinked across all tabs |
| Landscape rows for a not-applicable parameter | rows cleared and hidden, no spurious counts |
| Read me provenance | `core-2.1 · pack coffee-1.0+blue-tokai-cep-1.0 · client blue-tokai-cep-1.0 · not applicable: STR-14` |
| Read me counts | "6 prioritised actions", "All 29 insights" match the run |
| Audit trail | `pack_qc.json` (6 parameters) and `client_pack_qc.json` (1) kept separate |

## Defects found in QC and fixed in the same pass

1. **Stale opt-out rules survived the pack.** `All insights` printed
   "Messenger 'Dermat / expert' — white space" because the whitespace list was
   static. Rules now skip options the pack does not contain (29 insights, 6
   actions instead of 33/7).
2. **Blank Landscape rows counted as data.** Clearing only the option text made
   COUNTIF match blanks (3 per brand, 9 rivals). Rows of an n/a parameter are
   now cleared entirely and hidden.
3. **"Skin concern" survived in Matrix, Scores, Evidence and the Options /
   Codebook keys.** Parameter renamed to "Persona need" (pack `display_name`)
   everywhere, codebook key cells rewritten, Codebook tab rows for pack option
   sets now keep `PID|option` keys in sync.
4. **Formula proxies pointed at old labels.** Persuasion Authority searched
   `"Dermat"`. Pack application now translates old option labels inside
   formulas and notes (`Dermat → Roaster`, etc.).
5. **Long insight cells were never linked.** A 40-character guard skipped
   `All insights!B23` ("C0-12: a Conversion ad…"). Removed; id detected inside
   the text.
6. **Untapped denominator counted excluded options.** "156 of 222" → "156 of
   212".
7. **Read me still advertised 16 actions / 45 insights** from the template.
   Now written from the run's own counts, and the codebook provenance line is
   added (row 7).
8. **One audit file overwrote the other.** Category pack and client CEP now
   write `pack_qc.json` and `client_pack_qc.json` separately.
9. **Advice text in Scorecard / Fix list still said "dermatologically tested"
   and "on skin".** Neutralised in pack application.

## Open issues (not fixed)

| # | Issue | Severity |
|---|---|---|
| 1 | Deck does not disclose the pack / client codebook (workbook Read me does). | Medium |
| 2 | CEP priority cells still say "Claim — brief an ad" for unused moments on a 1-brand-ad run — the evidence-threshold rule is not implemented (takeaways hedge, cells do not). | Medium |
| 3 | Brand-asset inventory is not modelled; Brand assets tab uses generic cue types (preflight warns). | Medium |
| 4 | Job-fit must-haves per funnel stage are still template text. | Low |
| 5 | Pack label translation for formula proxies zips options positionally; a pack that reorders options would mistranslate. | Low |
| 6 | Data-validation lists still span the template's option rows; for an n/a parameter the dropdown is empty (by design) but the range was not re-pointed. | Low |
| 7 | `require_client` blocks a missing file but does not re-run `client_problems` at build time; the cap and justification are only enforced by the authoring/preflight step. | Low |
| 8 | Values are from the headless calculation; Excel recalculation on open is still expected. | Info |
