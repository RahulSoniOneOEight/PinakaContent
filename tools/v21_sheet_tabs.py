"""Finish the strategy tabs of a packaged v2.1 workbook pair.

Three jobs, all deterministic and run after the matrix has been filled:

1. Link every creative code to its original ad, on every tab that prints one.
2. Repair Concept diversity for a run that does not use all twelve template
   slots (its COUNTIF ranges used to divide by zero).
3. Write three key takeaways on each strategy tab, computed from the matrix —
   never invented, and worded as a direction when the sample is small.
"""
from __future__ import annotations

import re
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.styles import Alignment, Font

from v21_rules import Engine, PARAMS

TAKEAWAY_SHEETS = ["Landscape", "CEP map", "Brand assets", "Fogg - why no action",
                   "Persuasion levers", "Concept diversity", "Brand vs sales mix", "ERRC grid"]

CONCEPT_DIMS = [("STR-11", 25), ("STR-04", 18), ("STP-03", 29),
                ("STR-09", 23), ("TRU-04", 53)]

HEAD_FONT = Font(name="Aptos", size=10, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Aptos", size=9, color="1F2A31")


# ----------------------------------------------------------------- creative links

def _creative_urls(matrix):
    return {c["id"]: c.get("url") for c in matrix["creatives"] if c.get("url")}


def link_creatives(wb, matrix):
    """Give every creative code a link to its ad, on every tab of the workbook."""
    urls = _creative_urls(matrix)
    if not urls:
        return 0
    linked = 0
    for ws in wb.worksheets:
        if ws.title in ("Matrix", "Scores", "Codebook", "Evidence", "Creatives", "Ad frames"):
            continue  # already linked by the builder
        for row in ws.iter_rows():
            for cell in row:
                value = cell.value
                if not isinstance(value, str) or value.startswith("="):
                    continue
                found = re.search(r"\bC\d+-\d+\b", value)
                if not found:
                    continue
                cid = found.group(0)
                if cid in urls and not cell.hyperlink:
                    cell.hyperlink = urls[cid]
                    cell.font = Font(name="Aptos", size=cell.font.size or 9,
                                     color="1D6286", underline="single")
                    linked += 1
    return linked


# ------------------------------------------------------------- concept diversity

def _brand_columns(matrix, ws_matrix):
    """creative id -> matrix column, in matrix order."""
    cols = {}
    used = [c["id"] for c in matrix["creatives"]]
    for col in range(6, 18):
        cid = ws_matrix.cell(6, col).value
        if cid and str(cid).strip() in used:
            cols[str(cid).strip()] = col
    return cols


def fix_concept_diversity(wb, matrix):
    """Range the formulas over the run's own columns and drop unused brand slots."""
    ws = wb["Concept diversity"]
    if len(matrix["creatives"]) > 12:
        # The dynamic builder already computes this tab for all N creatives.
        # Template row/column offsets below belong only to its twelve-slot file.
        return {"brands": list(dict.fromkeys(c["brand"] for c in matrix["creatives"])),
                "creatives": len(matrix["creatives"]), "dynamic": True}
    cols = _brand_columns(matrix, wb["Matrix"])
    brands, by_brand = [], {}
    for c in matrix["creatives"]:
        if c["brand"] not in by_brand:
            brands.append(c["brand"])
            by_brand[c["brand"]] = []
        by_brand[c["brand"]].append(c["id"])

    # Row 19 headers, one column per brand from D. Extras are cleared.
    for i in range(8):
        cell = ws.cell(19, 4 + i)
        if isinstance(cell, MergedCell):
            continue
        cell.value = brands[i] if i < len(brands) else None

    def block(cids, row):
        c1, c2 = _col(cids[0]), _col(cids[-1])
        if len(cids) == 1:
            ref = f"Matrix!${c1}${row}"
            return f"=IFERROR(1/COUNTIF({ref},{ref}),0)"
        # One sheet prefix per range: Matrix!$F$25:$H$25 (not Matrix!$F$25:Matrix!$H$25).
        rng = f"Matrix!${c1}${row}:${c2}${row}"
        return f"=IFERROR(SUMPRODUCT(1/COUNTIF({rng},{rng})),0)"

    def _col(cid):
        from openpyxl.utils import get_column_letter
        return get_column_letter(cols[cid])

    for row, (_, matrix_row) in zip(ws.iter_rows(min_row=20, max_row=24, min_col=4, max_col=4), CONCEPT_DIMS):
        ws_row = row[0].row
        for i, brand in enumerate(brands):
            ws.cell(ws_row, 4 + i).value = block(by_brand[brand], matrix_row)
        for j in range(len(brands), 8):
            cell = ws.cell(ws_row, 4 + j)
            if not isinstance(cell, MergedCell):
                cell.value = None

    # Distinct full concepts: B rows 6.. per creative, grouped by brand.
    order = [c["id"] for c in matrix["creatives"]]
    start = 6
    for i, brand in enumerate(brands):
        first = start
        last = start + len(by_brand[brand]) - 1
        ws.cell(25, 4 + i).value = f"=IFERROR(SUMPRODUCT(1/COUNTIF($B${first}:$B${last},$B${first}:$B${last})),0)"
        start = last + 1
    for j in range(len(brands), 8):
        cell = ws.cell(25, 4 + j)
        if not isinstance(cell, MergedCell):
            cell.value = None

    for i in range(len(brands)):
        ws.cell(26, 4 + i).value = f"=IFERROR((AVERAGE({_col_letter(4 + i)}20:{_col_letter(4 + i)}24)-1)/2,0)"
    for j in range(len(brands), 8):
        cell = ws.cell(26, 4 + j)
        if not isinstance(cell, MergedCell):
            cell.value = None

    # Per-creative rows follow the run's own creatives, in matrix order.
    for i, c in enumerate(matrix["creatives"]):
        row = 6 + i
        letter = _col(c["id"])
        ws.cell(row, 1).value = c["id"]
        ws.cell(row, 2).value = (
            f'=Matrix!{letter}25&" ? "&Matrix!{letter}18&" ? "&Matrix!{letter}29'
            f'&" ? "&Matrix!{letter}23&" ? "&Matrix!{letter}53'
        )
        ws.cell(row, 3).value = c["brand"]
    for row in range(6 + len(order), 18):
        for col in range(1, 4):
            cell = ws.cell(row, col)
            if not isinstance(cell, MergedCell):
                cell.value = None
                if col == 1:
                    cell.hyperlink = None
    return {"brands": brands, "creatives": len(order)}


def _col_letter(n):
    from openpyxl.utils import get_column_letter
    return get_column_letter(n)


# ------------------------------------------------------- template leftovers

CATEGORY_WORDS = ("mask", "purple", "tan ", "skin", "serum", "acne", "pore", "clay")
# Tabs that hold this run's own data must never be swept by a category-word rule.
NEUTRALISE_SKIP = {"Matrix", "Scores", "Codebook", "Creatives", "Ad frames", "Evidence",
                   "All insights", "Actionables", "Stage scores", "Read me"}


def neutralise_template_notes(wb, matrix):
    """Drop hand-typed template notes that describe another client's category.

    Only note rows (row 7 and below) are cleared: header labels carry the column
    positions the deck extractor reads, so they are renamed, never blanked.
    Run-data tabs (Matrix, insights, actions ...) are skipped so a legitimate
    label that happens to contain a category word is never blanked.
    """
    n = len(matrix["creatives"])
    changed = 0
    for ws in wb.worksheets:
        if ws.title in NEUTRALISE_SKIP:
            continue
        for row in ws.iter_rows():
            for cell in row:
                value = cell.value
                if not isinstance(value, str):
                    continue
                text = value
                if text.strip() == "Fit with mask":
                    text = "Fit with need"
                if "All 12 ads" in text:
                    text = text.replace("All 12 ads", f"All {n} ads")
                elif text.strip() == "All 12":
                    text = f"All {n}"
                elif "the 12 ads" in text:
                    text = text.replace("the 12 ads", f"the {n} ads")
                if cell.row > 6:
                    low = text.lower()
                    if any(w in low for w in CATEGORY_WORDS):
                        text = ""
                    elif "of 12" in text:
                        text = ""
                if text != value:
                    cell.value = text or None
                    changed += 1
    return changed


def hide_unused_creatives(wb, matrix):
    """Hide template ad columns the run does not use, instead of showing phantom ads."""
    used = {c["id"] for c in matrix["creatives"]}
    hidden = 0
    for ws in wb.worksheets:
        if ws.title in ("Matrix", "Scores", "Codebook", "Creatives", "Ad frames", "Evidence"):
            continue
        for row in (4, 5):
            for cell in ws[row]:
                value = cell.value
                if not isinstance(value, str):
                    continue
                cid = value.strip()
                if len(cid) <= 8 and cid[:1] == "C" and "-" in cid and cid not in used:
                    letter = cell.column_letter
                    if not ws.column_dimensions[letter].hidden:
                        ws.column_dimensions[letter].hidden = True
                        hidden += 1
    return hidden


def fix_framework_count(wb, matrix):
    """Template hard-codes the focal ad count in Framework; keep it live."""
    if "Framework" not in wb:
        return 0
    ws = wb["Framework"]
    focal = sum(1 for c in matrix["creatives"] if c["brand"] == matrix["brand"])
    changed = 0
    for row in range(1, 80):
        cell = ws.cell(row, 1)
        if isinstance(cell.value, str) and re.search(r"ads \(\d+\)\s*$", cell.value):
            new = re.sub(r"ads \(\d+\)\s*$", f"ads ({focal})", cell.value)
            if new != cell.value:
                cell.value = new
                changed += 1
    return changed


def fix_template_counts(wb, matrix):
    """Replace template hard-coded ad counts and the mix read-line with live values."""
    n = len(matrix["creatives"])
    focal = [c["id"] for c in matrix["creatives"] if c["brand"] == matrix["brand"]]
    labels = {p["id"]: p.get("labels", {}) for p in matrix["parameters"]}
    bb = sum(1 for c in matrix["creatives"]
             if labels.get("STR-03", {}).get(c["id"]) in ("Awareness", "Full funnel"))
    fl = sum(1 for c in matrix["creatives"]
             if labels.get("STR-05", {}).get(c["id"]) == "Feeling-led")
    changed = 0
    repl = {
        "The 12 ads": f"The {n} ads",
        "× 12 ads": f"× {n} ads",
        "each of the 12 ads": f"each of the {n} ads",
        "each brand's 3 ads": "each brand's ads",
    }
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                value = cell.value
                if not isinstance(value, str):
                    continue
                new = value
                for a, b in repl.items():
                    new = new.replace(a, b)
                if ws.title == "Brand vs sales mix" and cell.coordinate == "A17":
                    new = (f"Read: {bb} of {n} ads has a brand-building job, and {fl} "
                           f"{'is' if fl == 1 else 'are'} feeling-led. Ad libraries can "
                           "under-show brand campaigns, so confirm with spend before shifting budget.")
                if new != value:
                    cell.value = new
                    changed += 1
    return changed


def score_consistency_issues(out1, matrix):
    """Cross-check cached Scorecard brand gate scores against the rule engine."""
    from openpyxl import load_workbook
    from v21_rules import Engine, PARAMS
    wb = load_workbook(out1, read_only=True, data_only=True)
    if "Scorecard" not in wb.sheetnames:
        wb.close()
        return []
    ws = wb["Scorecard"]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    header = None
    for i, r in enumerate(rows):
        if r and r[0] == "Gate" and any(isinstance(x, str) and x.startswith("C") for x in r[2:6]):
            header = i
            break
    if header is None:
        return []
    h = rows[header]
    brand_cols = {}
    for j, name in enumerate(h):
        if isinstance(name, str) and name in {c["brand"] for c in matrix["creatives"]}:
            brand_cols[name] = j
    engine = Engine(matrix)
    issues = []
    for r in rows[header + 1:]:
        gate = r[0]
        if not isinstance(gate, str) or gate not in {p["gate"] for p in PARAMS.values()}:
            continue
        for brand, j in brand_cols.items():
            ads = [c["id"] for c in matrix["creatives"] if c["brand"] == brand]
            expected = engine.gate_pct(gate, ads)
            actual = r[j] if j < len(r) else None
            if expected is None or actual is None:
                continue
            if abs(float(actual) - expected) > 1e-6:
                issues.append(f"Scorecard {gate} / {brand}: workbook {actual:.3f} != engine {expected:.3f}")
    return issues


def fix_scores_na(wb):
    """Template Scores guards only 'n/a (image)'; treat every n/a variant as unscored."""
    if "Scores" not in wb:
        return 0
    ws = wb["Scores"]
    changed = 0
    for row in ws.iter_rows():
        for cell in row:
            value = cell.value
            if isinstance(value, str) and value.startswith("=") and '="n/a (image)"' in value:
                new = re.sub(r'(Matrix!\$?[A-Z]+\$?\d+)="n/a \(image\)"',
                             r'LEFT(\1,3)="n/a"', value)
                if new != value:
                    cell.value = new
                    changed += 1
    return changed


def hedge_landscape(wb):
    """Zero occurrences in a sample are not evidence of market white space."""
    if "Landscape" in wb:
        ws = wb["Landscape"]
        play = next((c.column for c in ws[4] if c.value == "Play"), None)
        if play:
            for row in range(5, ws.max_row + 1):
                cell = ws.cell(row, play)
                if cell.data_type == "f" and '"Untapped"' in cell.value:
                    cell.value = cell.value.replace('"Untapped"', '"Not observed"')
                elif cell.value == "Untapped":
                    cell.value = "Not observed"
    if "Framework" in wb:
        ws = wb["Framework"]
        if ws["A22"].value == "Untapped":
            ws["A22"] = "Not observed"
            ws["B22"] = "No ad in this sample uses it; this does not establish demand."
            ws["C22"] = "TEST RELEVANCE. Check the client brief before any creative test."


# ------------------------------------------------------------------ takeaways

def _uses(engine, pid, option, ads):
    return [cid for cid in ads if option in engine.parts(pid, cid)]


def _takeaways(matrix, assets=None):
    """Three computed lines per strategy tab. Wording follows the sample size."""
    engine = Engine(matrix)
    ads = engine.ids
    focal, rivals = engine.focal, engine.rivals
    brand = matrix["brand"]
    out = {}

    # Landscape: shared / brand-only / untapped strategic options.
    shared = focal_only = untapped = considered = 0
    top = ("", 0)
    for pid, p in PARAMS.items():
        if p["type"] != "Choice" or pid in engine.na_params:
            continue
        for o in engine.options.get(pid, []):
            considered += 1
            n_f = sum(1 for c in focal if o["option"] in engine.parts(pid, c))
            n_r = sum(1 for c in rivals if o["option"] in engine.parts(pid, c))
            if n_f and n_r:
                shared += 1
            elif n_f:
                focal_only += 1
            elif n_r:
                pass
            elif engine.coded(pid):
                untapped += 1
            if n_f + n_r > top[1]:
                top = (f"{p['name']}: {o['option']}", n_f + n_r)
    out["Landscape"] = [
        f"{len(ads)} ads, {len(rivals)} rival ads — every option below is counted from the Matrix.",
        f"{brand}-only options: {focal_only}. Options both sides use: {shared}.",
        f"Not observed in this sample: {untapped} of {considered} options; absence does not prove white space. Largest pattern: {top[0]} ({top[1]} of {len(ads)} ads).",
    ]

    # CEP: who owns which buying moment.
    moments = [o["option"] for o in engine.options.get("STR-11", [])]
    coded = [m for m in moments if any(m in engine.parts("STR-11", c) for c in ads)]
    own_f = [m for m in coded if any(m in engine.parts("STR-11", c) for c in focal)]
    own_r = [m for m in coded if any(m in engine.parts("STR-11", c) for c in rivals)]
    free = [m for m in moments if m not in coded]
    out["CEP map"] = [
        f"{brand} signals {len(own_f)} of {len(moments)} buying moments; rivals signal {len(own_r)}.",
        f"Shared with rivals: {', '.join(m for m in own_f if m in own_r) or 'none'}.",
        f"Not observed here: {', '.join(free[:3]) or 'none'} — test relevance, not ownership.",
    ]

    # Brand-specific candidate assets are a separate, cited inventory from REM-01 types.
    if assets:
        own = [a for a in assets if set(a["observed_creatives"]) & set(focal)]
        out["Brand assets"] = [
            f"{len(assets)} sourced candidate assets from the reviewed ads; these are not approved brand assets.",
            f"Observed on {brand} ads: {', '.join(a['name'] for a in own) or 'none'}.",
            "Recognition and uniqueness are untested; run an unbranded recall check before scaling.",
        ]
    else:
        out["Brand assets"] = [
            "No sourced client asset inventory was supplied.",
            "REM-01 counts generic cue types, not distinctive assets.",
            "Do not infer recognition or uniqueness from creative counts.",
        ]

    # Fogg: weakest and strongest part.
    feeds = {"Motivation": ["STP-02", "GET-02", "TRU-02", "TRU-01"],
             "Ability": ["ACT-03", "GET-01", "ACT-08"],
             "Prompt": ["ACT-04", "ACT-06", "ACT-02"]}
    scores = {}
    for part, pids in feeds.items():
        vals = [engine.avg(pid, focal) for pid in pids]
        vals = [v / 2 for v in vals if v is not None]
        scores[part] = sum(vals) / len(vals) if vals else 0.0
    weakest = min(scores, key=scores.get)
    strongest = max(scores, key=scores.get)
    out["Fogg - why no action"] = [
        f"Weakest part: {weakest} at {round(scores[weakest] * 100)}% of benchmark.",
        f"Strongest part: {strongest} at {round(scores[strongest] * 100)}%.",
        f"Fix {weakest.lower()} before sharpening the ask.",
    ]

    # Persuasion: which levers actually appear.
    def count(pred):
        return sum(1 for c in ads if pred(c))
    social = {"Star rating", "Review count", "Customer quote", "User count"}
    authority = {"Dermat / expert", "Award / ranking", "Press / TV", "Tested / certified"}
    out["Persuasion levers"] = [
        f"Social proof in {count(lambda c: bool(set(engine.parts('TRU-01', c)) & social))} of {len(ads)} ads.",
        f"Authority in {count(lambda c: bool(set(engine.parts('TRU-01', c)) & authority))} of {len(ads)} ads.",
        f"Urgency in {count(lambda c: engine.label('ACT-02', c) not in ('None', '', 'n/a (image)'))} of {len(ads)} ads.",
    ]

    # Concept diversity: distinct concept DNA per brand.
    def dna(cid):
        return tuple(engine.label(pid, cid) for pid, _ in CONCEPT_DIMS)
    distinct = {b: len({dna(c) for c in [x["id"] for x in matrix["creatives"] if x["brand"] == b]})
                for b in {c["brand"] for c in matrix["creatives"]}}
    own = distinct.get(brand, 0)
    if len(focal) < 2:
        out["Concept diversity"] = [
            f"{brand} has {len(focal)} ad in this sample, so brand-level diversity cannot be measured yet.",
            f"Distinct concepts across the set: {len({dna(c) for c in ads})} of {len(ads)} ads.",
            "Re-read this tab once the brand has three or more live ads.",
        ]
    else:
        out["Concept diversity"] = [
            f"{brand}: {own} distinct concepts across {len(focal)} ads.",
            f"Whole set: {len({dna(c) for c in ads})} of {len(ads)} ads are distinct.",
            f"Rivals: {', '.join(f'{b} {n}' for b, n in distinct.items() if b != brand)}.",
        ]

    # Brand vs sales mix.
    def building(cid):
        return engine.label("STR-03", cid) in ("Awareness", "Full funnel")
    n_build = sum(1 for c in ads if building(c))
    out["Brand vs sales mix"] = [
        f"Brand-building ads: {n_build} of {len(ads)}; activation: {len(ads) - n_build}.",
        f"{brand}: {sum(1 for c in focal if building(c))} of {len(focal)} build the brand.",
        "All activation" if n_build == 0 else ("Balanced set" if n_build < len(ads) else "All brand-building"),
    ]

    # ERRC: what is already strong enough to protect, and the first move.
    protected = [pid for pid, p in PARAMS.items()
                 if p["type"] == "Quality" and focal and all(engine.score(pid, c) == 2 for c in focal)]
    acts = engine.actions(engine.generate())
    first = acts[0]["action"] if acts else "no action ranks above the threshold"
    out["ERRC grid"] = [
        f"{len(protected)} parameters already meet the benchmark on every {brand} ad: {', '.join(PARAMS[p]['name'] for p in protected[:3]) or 'none'}.",
        f"{len(acts)} ranked actions; the first is: {first[:90]}.",
        f"Eliminate or reduce only what the fix list flags — {len(protected)} checks are already safe.",
    ]
    return out


def write_takeaways(wb, matrix, assets=None):
    texts = _takeaways(matrix, assets)
    widths = {"Landscape": "O", "CEP map": "N", "Brand assets": "L",
              "Fogg - why no action": "T", "Persuasion levers": "T",
              "Concept diversity": "I", "Brand vs sales mix": "H", "ERRC grid": "F"}
    written = 0
    for sheet, lines in texts.items():
        if sheet not in wb.sheetnames:
            continue
        ws = wb[sheet]
        col = ws[widths[sheet] + "1"].column
        if isinstance(ws.cell(1, col), MergedCell):
            col = max(col, ws.max_column + 2)
        head = ws.cell(1, col, "Key takeaways")
        head.font = HEAD_FONT
        from openpyxl.styles import PatternFill
        head.fill = PatternFill("solid", fgColor="173B4A")
        head.alignment = Alignment(horizontal="left", vertical="center")
        for i, line in enumerate(lines, start=2):
            cell = ws.cell(i, col, line)
            cell.font = BODY_FONT
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            ws.merge_cells(start_row=i, start_column=col, end_row=i, end_column=col + 4)
            ws.row_dimensions[i].height = 42
            written += 1
    return written


def fix_readme(wb, matrix, provenance=None):
    """Refresh the counts the template hard-codes and record the codebook used."""
    engine = Engine(matrix)
    actions = engine.actions(engine.generate())
    insights = engine.generate()
    changed = 0
    for ws in [wb["Read me"]] if "Read me" in wb.sheetnames else []:
        for row in ws.iter_rows():
            for cell in row:
                if not isinstance(cell.value, str):
                    continue
                text = cell.value
                text = text.replace("16 prioritised actions", f"{len(actions)} prioritised actions")
                text = text.replace("All 45 insights", f"All {len(insights)} insights")
                if text != cell.value:
                    cell.value = text
                    changed += 1
        if provenance:
            ws["A7"] = "Codebook"
            ws["B7"] = provenance
            changed += 1
    return changed


def finish(out1, out2, matrix, provenance=None, pack=None, assets=None):
    """Run all three passes over the packaged pair and save."""
    wb1, wb2 = load_workbook(out1), load_workbook(out2)
    concept = fix_concept_diversity(wb2, matrix)
    # Only a non-default vertical pack can make the template's beauty words
    # "another category": with the default vocabulary those option rows are the
    # run's own vocabulary and must stay intact.
    notes = neutralise_template_notes(wb2, matrix) if pack is not None else 0
    hidden = hide_unused_creatives(wb2, matrix)
    hedge_landscape(wb2)
    fix_framework_count(wb2, matrix)
    fix_scores_na(wb1)
    fix_scores_na(wb2)
    fix_template_counts(wb1, matrix)
    fix_template_counts(wb2, matrix)
    from v21_strategy import apply_brand_assets, apply_cep, apply_job_fit, apply_persuasion
    apply_cep(wb2, matrix)
    apply_brand_assets(wb2, matrix, assets)
    apply_job_fit(wb2, pack)
    apply_persuasion(wb2, pack)
    takes = write_takeaways(wb2, matrix, assets)
    # Takeaways can quote a creative code; link after writing them so it is clickable.
    links = link_creatives(wb1, matrix) + link_creatives(wb2, matrix)
    readme = fix_readme(wb1, matrix, provenance) + fix_readme(wb2, matrix, provenance)
    for wb in (wb1, wb2):
        wb.calculation.calcMode = "auto"
        wb.calculation.fullCalcOnLoad = True
        wb.calculation.forceFullCalc = True
    wb1.save(out1)
    wb2.save(out2)
    return {"creative_links": links, "concept_diversity": concept,
            "template_notes": notes, "hidden_columns": hidden, "takeaways": takes,
            "readme": readme}


if __name__ == "__main__":
    import json
    import sys
    run = Path(sys.argv[1])
    matrix = json.loads((run / "v21_matrix.json").read_text(encoding="utf-8"))
    cfg = json.loads((run / "v21_config.json").read_text(encoding="utf-8"))
    print(finish(run / cfg["out1"], run / cfg["out2"], matrix))
