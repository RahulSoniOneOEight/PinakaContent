# Slide map

| # | id | Skill | Layout | `slide_data.py` | Sheet source | Main component |
|---|---|---|---|---|---|---|
| 1 | cover | cd-s1-cover | cover | `cover` | Scorecard A, Scorecard C, Landscape | hero + trio |
| 2 | glance | cd-s2-glance | main | `glance` | Scorecard A, C; Fogg | StatCard × 5 + band |
| 3 | ad | cd-s3-annotated-ad | main | `annotated-ad` | Fix list, Evidence, Scorecard C | AnnotatedAd + Note × 5 |
| 4 | choices | cd-s4-strategic-choices | main | `choices` | Landscape, CEP map, Persuasion, Brand assets, Brand vs sales mix, Actionables | ChoiceCard × 6 |
| 5 | grid | cd-s5-action-grid | main | `grid` | Actionables, ERRC, Scorecard B, C | Quad × 4 |
| 6 | roadmap | cd-s6-roadmap | main | `roadmap` | Actionables (70/20/10, KPI) | Gantt + band |
| 7 | offer | cd-s7-offer | main | `offer` | counts only; fixed copy | OfferCol × 2 + ContactBand |
| 8 | facts | cd-a1-facts | annex | `facts` | Scorecard A, Fix list, Creatives | AdCard × n focal |
| 9 | a-scorecard | cd-a1a-scorecard | annex | `scorecard` | Scorecard A, B | table.t.roomy |
| 10 | a-fogg | cd-a1b-fogg | annex | `fogg` | Fogg - why no action | table.t.roomy.tall + band |
| 11 | a-flags | cd-a1c-red-flags | annex | `flags` | Scorecard C | table.t + band |
| 12 | rivals | cd-a2-rivals | annex | `rivals` | Scorecard C, Landscape, Persuasion, Matrix | RivalCard × 4 + PatChip × 5 |
| 13–16 | ad-… | cd-a3-ad-profile | annex | `profile-picks`, `ad-profile --creative` | Matrix, Fix list, Evidence, Scorecard A | ProfileRow × 8 + StageStrip + Trio |

Links: slide 2 → 9, 10, 11 (`{{slide:a-scorecard}}` etc.); annexes 9–11 → back to 2; slide 1 footer → roadmap; slide 8 footer → 9–11.
Page numbers: main slides only, `N / 7`, set by assemble.py.
