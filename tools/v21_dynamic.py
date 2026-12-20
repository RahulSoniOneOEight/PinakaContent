"""Dynamic v2.1 workbook for 13..20 creatives.

The approved template has twelve creative slots. Above twelve, this builder makes
N-column tables for the five data sheets and computes the summary tabs directly.
It keeps the same tab names and header contracts the deck extractor expects.
"""
from __future__ import annotations

import json
import shutil
from collections import Counter, OrderedDict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from v21_rules import PARAMS, Engine
from v21_variable import FLAGS, _brands

ROOT = Path(__file__).resolve().parents[1]
OPTIONS = json.loads((ROOT / "knowledge" / "v21" / "options.json").read_text(encoding="utf-8"))

NAVY = "173B4A"
ORANGE = "E8590C"
PAPER = "FBF8F3"
LINE = "DED7CA"
INK = "1C1730"

THIN = Side(style="thin", color=LINE)
BORDER = Border(bottom=THIN)


def _header(ws, row, values, fill=NAVY):
    for col, value in enumerate(values, 1):
        c = ws.cell(row, col, value)
        c.font = Font(name="Aptos", size=9, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=fill)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[row].height = 28


def _title(ws, text, sub=None, width=10):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
    c = ws.cell(1, 1, text)
    c.font = Font(name="Aptos Display", size=18, bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor=NAVY)
    c.alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 34
    if sub:
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=width)
        c = ws.cell(2, 1, sub)
        c.font = Font(name="Aptos", size=9, italic=True, color="34444F")
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[2].height = 26


def _widths(ws, widths):
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def _engine(matrix):
    return Engine(matrix)


def _ids_by_brand(matrix):
    out = OrderedDict()
    for c in matrix["creatives"]:
        out.setdefault(c["brand"], []).append(c["id"])
    return out


def _fogg_for(e, ads):
    rows = {"Motivation": ["STP-02", "GET-02", "TRU-02", "TRU-01"],
            "Ability": ["ACT-03", "GET-01", "ACT-08"],
            "Prompt": ["ACT-04", "ACT-06", "ACT-02"]}
    result = {}
    for part, pids in rows.items():
        per_ad = []
        for cid in ads:
            vals = []
            for pid in pids:
                if pid == "ACT-02":
                    vals.append(2 if e.label(pid, cid) not in ("None", "") else 1)
                else:
                    s = e.score(pid, cid)
                    if s is not None:
                        vals.append(s)
            if vals:
                per_ad.append(sum(vals) / len(vals) / 2)
        result[part] = sum(per_ad) / len(per_ad) if per_ad else 0
    return result


def _mix(e, ads):
    funnel = Counter(e.label("STR-03", c) for c in ads)
    appeal = Counter(e.label("STR-05", c) for c in ads)
    n = len(ads)
    bb = (funnel["Awareness"] + 0.5 * funnel["Full funnel"]) / n if n else 0
    emo = (appeal["Feeling-led"] + 0.5 * appeal["Balanced"]) / n if n else 0
    return {"Awareness": funnel["Awareness"], "Consideration": funnel["Consideration"],
            "Conversion": funnel["Conversion"], "Full funnel": funnel["Full funnel"],
            "Feeling-led": appeal["Feeling-led"], "Balanced": appeal["Balanced"],
            "Logic-led": appeal["Logic-led"], "Brand share": bb, "Emotional share": emo}


def _play(focal_n, rival_n, coded):
    if not coded:
        return "No rival data"
    if not focal_n and not rival_n:
        return "Not observed"
    if focal_n and not rival_n:
        return "Focal-only"
    if rival_n / coded >= 0.5:
        return "Category norm — matched" if focal_n else "Category norm — focal missing"
    if not focal_n:
        return "Rival lever"
    return "Shared lever"


def _add_creatives(wb, matrix):
    ws = wb.create_sheet("Creatives")
    _title(ws, f"Creatives — {matrix['brand']} {matrix['product']}", "Every ad in the run, with its original link.", 9)
    _header(ws, 4, ["Creative", "Brand", "Format", "Platform", "Placement",
                    "Product match", "Date seen", "Original ad", "Why selected"])
    for i, c in enumerate(matrix["creatives"], 5):
        values = [c["id"], c.get("brand"), c.get("format"), c.get("platform"),
                  c.get("placement"), c.get("product_match"), c.get("date_seen")]
        for col, value in enumerate(values, 1):
            ws.cell(i, col, value).font = Font(name="Aptos", size=10, color=INK)
        link = ws.cell(i, 8, "Open ad ↗" if c.get("url") else None)
        if c.get("url"):
            link.hyperlink = c["url"]
            link.font = Font(name="Aptos", size=10, color="1D6286", underline="single")
        ws.cell(i, 9, c.get("why_selected")).font = Font(name="Aptos", size=9, color="34444F")
        ws.row_dimensions[i].height = 36
    _widths(ws, {"A": 10, "B": 14, "C": 8, "D": 16, "E": 26, "F": 14, "G": 11, "H": 14, "I": 50})
    ws.freeze_panes = "A5"


def _add_frames(wb, matrix):
    from openpyxl.drawing.image import Image as XLImage
    ws = wb.create_sheet("Ad frames")
    _title(ws, "Saved frames used in the analysis", "One to four frames per ad. Hover a frame for its file name.", 8)
    _header(ws, 3, ["Creative", "Brand", "Format", "Open ad", "Frame 1", "Frame 2", "Frame 3", "Frame 4"])
    for i, c in enumerate(matrix["creatives"], 4):
        ws.cell(i, 1, c["id"]).font = Font(name="Aptos", size=9, bold=True, color=INK)
        ws.cell(i, 2, c.get("brand"))
        ws.cell(i, 3, c.get("format"))
        link = ws.cell(i, 4, "Open ad ↗")
        if c.get("url"):
            link.hyperlink = c["url"]
            link.font = Font(name="Aptos", size=9, color="1D6286")
        for j, f in enumerate((c.get("frames") or [])[:4]):
            p = Path(f)
            if p.is_file():
                img = XLImage(str(p))
                img.width, img.height = 90, 112
                ws.add_image(img, f"{get_column_letter(5 + j)}{i}")
        ws.row_dimensions[i].height = 92
    _widths(ws, {"A": 10, "B": 14, "C": 8, "D": 14, "E": 15, "F": 15, "G": 15, "H": 15})
    ws.freeze_panes = "A4"


def _add_matrix(wb, matrix, sheet_name="Matrix"):
    ws = wb.create_sheet(sheet_name)
    _title(ws, "Matrix — every parameter, every ad",
           "Labels are the codebook options. Empty cells are not scored for that ad.", 5 + len(matrix["creatives"]))
    ws.cell(6, 3, "Creative").font = Font(name="Aptos", size=9, bold=True, color=INK)
    seen = set()
    for j, c in enumerate(matrix["creatives"]):
        col = 6 + j
        if c["brand"] not in seen:
            ws.cell(5, col, c["brand"]).font = Font(name="Aptos", size=9, bold=True, color=INK)
            seen.add(c["brand"])
        ws.cell(6, col, c["id"]).font = Font(name="Aptos", size=8, bold=True, color=INK)
    _header(ws, 7, ["Gate", "ID", "Parameter", "Type", "Pick"] + [c["id"] for c in matrix["creatives"]])
    row = 8
    for p in matrix["parameters"]:
        ws.cell(row, 1, p["gate"]).font = Font(name="Aptos", size=9, color="34444F")
        ws.cell(row, 2, p["id"]).font = Font(name="Aptos", size=9, bold=True, color=INK)
        ws.cell(row, 3, p["name"])
        ws.cell(row, 4, p["type"])
        ws.cell(row, 5, p["pick"])
        for j, cid in enumerate([c["id"] for c in matrix["creatives"]], 6):
            ws.cell(row, j, p["labels"].get(cid))
        row += 1
    _widths(ws, {"A": 14, "B": 10, "C": 26, "D": 9, "E": 10})
    ws.freeze_panes = "F8"


def _add_scores(wb, matrix, e):
    ws = wb.create_sheet("Scores")
    ids = [c["id"] for c in matrix["creatives"]]
    _title(ws, "Scores — Quality parameters converted to 0–2",
           "2 = meets benchmark · 1 = partly · 0 = misses · blank = not scored.", 5 + len(ids))
    _header(ws, 5, ["ID", "Parameter", "Type"] + ids)
    row = 6
    for pid, p in PARAMS.items():
        ws.cell(row, 1, pid)
        ws.cell(row, 2, p["name"])
        ws.cell(row, 3, p["type"])
        for j, cid in enumerate(ids, 4):
            ws.cell(row, j, e.score(pid, cid))
        row += 1
    _widths(ws, {"A": 10, "B": 30, "C": 9})
    ws.freeze_panes = "D6"


def _add_scorecard(wb, matrix, e, slots):
    ws = wb.create_sheet("Scorecard")
    ids = [c["id"] for c in matrix["creatives"]]
    brands = _brands(matrix)
    focal = brands[0]
    rivals = brands[1:]
    width = 5 + len(ids) + len(brands) + 2
    _title(ws, "Scorecard — how well each ad clears each gate",
           "Gate score = average of that gate's Quality scores ÷ 2. Read top-down.", width)
    ws.cell(4, 1, "A · Gate scores (% of benchmark met)").font = Font(name="Aptos", size=11, bold=True, color=ORANGE)
    _header(ws, 5, ["Gate", "Question", *ids, *brands, f"Rivals ({len(rivals)})", f"{focal} vs rivals"])
    gates = []
    for p in PARAMS.values():
        if p["type"] == "Quality" and p["gate"] not in gates:
            gates.append(p["gate"])
    questions = {p["gate"]: p["question"] for p in PARAMS.values() if p["type"] == "Quality"}
    row = 6
    for gate in gates:
        ws.cell(row, 1, gate).font = Font(name="Aptos", size=10, bold=True, color=INK)
        ws.cell(row, 2, questions.get(gate, ""))
        for j, cid in enumerate(ids, 3):
            ws.cell(row, j, e.gate_pct(gate, [cid]))
        for j, brand in enumerate(brands, 3 + len(ids)):
            ws.cell(row, j, e.gate_pct(gate, [c["id"] for c in matrix["creatives"] if c["brand"] == brand]))
        ws.cell(row, 3 + len(ids) + len(brands), e.gate_pct(gate, e.rivals))
        f = e.gate_pct(gate, e.focal)
        r = e.gate_pct(gate, e.rivals)
        ws.cell(row, 4 + len(ids) + len(brands), (f - r) if f is not None and r is not None else None)
        row += 1
    # Overall
    ws.cell(row, 1, "Overall").font = Font(name="Aptos", size=10, bold=True, color=INK)
    ws.cell(row, 2, "All Quality parameters")
    for j, cid in enumerate(ids, 3):
        vals = [e.score(pid, cid) for pid, p in PARAMS.items() if p["type"] == "Quality" and e.score(pid, cid) is not None]
        ws.cell(row, j, sum(vals) / len(vals) / 2 if vals else None)
    for j, brand in enumerate(brands, 3 + len(ids)):
        vals = [e.score(pid, cid) for pid, p in PARAMS.items() if p["type"] == "Quality"
                for cid in ids if e.creatives[cid]["brand"] == brand and e.score(pid, cid) is not None]
        ws.cell(row, j, sum(vals) / len(vals) / 2 if vals else None)
    vals = [e.score(pid, cid) for pid, p in PARAMS.items() if p["type"] == "Quality"
            for cid in e.rivals if e.score(pid, cid) is not None]
    ws.cell(row, 3 + len(ids) + len(brands), sum(vals) / len(vals) / 2 if vals else None)
    row += 2

    # B
    ws.cell(row, 1, "B · Parameter benchmark — behind, ahead or the whole category is weak").font = Font(name="Aptos", size=11, bold=True, color=ORANGE)
    row += 1
    third = rivals[2] if len(rivals) > 2 else "Third rival"
    _header(ws, row, ["Gate", "Parameter", "ID", f"{focal} avg (0–2)", "Rivals avg (0–2)",
                      f"{third} avg", "Gap", "Verdict", "If it misses → do this"])
    bhead = row
    row += 1
    for pid, p in PARAMS.items():
        if p["type"] != "Quality":
            continue
        ws.cell(row, 1, p["gate"])
        ws.cell(row, 2, p["name"])
        ws.cell(row, 3, pid)
        f = e.avg(pid, e.focal)
        r = e.avg(pid, e.rivals)
        t = e.avg(pid, [c["id"] for c in matrix["creatives"] if c["brand"] == third]) if len(rivals) > 2 else None
        ws.cell(row, 4, f)
        ws.cell(row, 5, r)
        ws.cell(row, 6, t)
        ws.cell(row, 7, (f - r) if f is not None and r is not None else None)
        if f is None:
            verdict = "No focal data"
        elif r is None:
            verdict = "Below benchmark" if f < 1.5 else "At benchmark"
        elif f < 1 and r < 1:
            verdict = "Category-wide gap — leapfrog"
        elif f <= r - 0.5:
            verdict = "Behind rivals — fix"
        elif f >= r + 0.5:
            verdict = "Ahead — protect"
        elif f < 1.5:
            verdict = "On par, below benchmark"
        else:
            verdict = "On par — at benchmark"
        ws.cell(row, 8, verdict)
        ws.cell(row, 9, p.get("if_misses", ""))
        row += 1
    row += 1

    # C
    ws.cell(row, 1, "C · Red flags per ad").font = Font(name="Aptos", size=11, bold=True, color=ORANGE)
    row += 1
    _header(ws, row, ["Flag", "Rule", *ids, focal, "Rivals"])
    row += 1
    for name, rule in FLAGS:
        hits = {cid: bool(rule(e, cid)) for cid in ids}
        ws.cell(row, 1, name)
        ws.cell(row, 2, "")
        for j, cid in enumerate(ids, 3):
            ws.cell(row, j, "⚠" if hits[cid] else None)
        ws.cell(row, 3 + len(ids), f"{sum(hits[c] for c in e.focal)} of {len(e.focal)}")
        ws.cell(row, 4 + len(ids), f"{sum(hits[c] for c in e.rivals)} of {len(e.rivals)}")
        row += 1
    _widths(ws, {"A": 16, "B": 30, "C": 10, "D": 14})
    ws.freeze_panes = "C6"


def _add_fixlist(wb, matrix, e):
    ws = wb.create_sheet("Fix list")
    _title(ws, "Fix list — every Quality check, per ad", "Filter Status = Fix / Improve to get the edit list.", 10)
    _header(ws, 4, ["Creative", "Brand", "Gate", "ID", "Parameter", "Current label",
                    "Score", "Status", "Impact", "If it misses → do this"])
    row = 5
    for c in matrix["creatives"]:
        for pid, p in PARAMS.items():
            if p["type"] != "Quality":
                continue
            s = e.score(pid, c["id"])
            status = "Not scored" if s is None else "OK" if s >= 2 else "Improve" if s >= 1 else "Fix"
            values = [c["id"], c["brand"], p["gate"], pid, p["name"], e.label(pid, c["id"]), s, status, "High", p.get("if_misses", "")]
            for col, value in enumerate(values, 1):
                ws.cell(row, col, value).font = Font(name="Aptos", size=9, color=INK)
            row += 1
    _widths(ws, {"A": 10, "B": 14, "C": 14, "D": 10, "E": 24, "F": 30, "G": 7, "H": 10, "I": 7, "J": 50})
    ws.freeze_panes = "A5"


def _add_evidence(wb, matrix, e):
    ws = wb.create_sheet("Evidence")
    ids = [c["id"] for c in matrix["creatives"]]
    _title(ws, "Evidence — what was seen on each ad", "Short evidence notes per parameter and ad.", 4 + len(ids))
    _header(ws, 4, ["v1 ID", "v1 name", "v2 ID(s)", "v2 parameter(s)", *ids])
    v1 = []
    for pid, p in PARAMS.items():
        if p["type"] == "Quality":
            v1.append((pid, p["name"]))
    row = 5
    for pid, name in v1:
        ws.cell(row, 1, pid)
        ws.cell(row, 2, name)
        ws.cell(row, 3, pid)
        ws.cell(row, 4, name)
        for j, cid in enumerate(ids, 5):
            ws.cell(row, j, e.label(pid, cid))
        row += 1
    _widths(ws, {"A": 10, "B": 26, "C": 12, "D": 26})
    ws.freeze_panes = "E5"


def _write_sheet2_tabs(wb, matrix, e, insights, actions):
    brands = _brands(matrix)
    focal = brands[0]
    ids = [c["id"] for c in matrix["creatives"]]
    # Actionables
    ws = wb.create_sheet("Actionables")
    _title(ws, f"Actionables — {focal} {matrix['product']}", "Rule-generated actions, ranked by ICE.", 19)
    _header(ws, 4, ["#", "Priority", "Type", "Gate", "Action", "Why — evidence from the matrix",
                    "Applies to", "Impact", "Effort", "ICE impact", "ICE confidence", "ICE ease",
                    "ICE score", "Rank", "70/20/10", "KPI", "Test hypothesis", "Owner", "Status"])
    for i, a in enumerate(actions, 5):
        values = [a["num"], a["priority"], a["type"], a["gate"], a["action"], a["why"],
                  a["applies_to"], a["impact"], a["effort"], a["ice_impact"], a["ice_confidence"],
                  a["ice_ease"], a["ice_score"], a["rank"], a["bucket"], a["kpi"],
                  a["test_hypothesis"], a["owner"], a["status"]]
        for col, value in enumerate(values, 1):
            ws.cell(i, col, value).font = Font(name="Aptos", size=9, color=INK)
        ws.row_dimensions[i].height = 42
    _widths(ws, {"A": 5, "B": 8, "C": 8, "D": 12, "E": 60, "F": 60, "G": 18, "H": 8, "I": 8})
    ws.freeze_panes = "A5"

    # All insights
    ws = wb.create_sheet("All insights")
    _header(ws, 1, ["Gate", "Insight", "Ads", "Kind", "Rule"])
    for i, item in enumerate(insights, 2):
        values = [item["gate"], item["insight"], item["ads"], item["kind"], item["rule"]]
        for col, value in enumerate(values, 1):
            ws.cell(i, col, value).font = Font(name="Aptos", size=9, color=INK)
            ws.cell(i, col).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[i].height = 36
    _widths(ws, {"A": 16, "B": 100, "C": 18, "D": 16, "E": 18})

    # Landscape
    ws = wb.create_sheet("Landscape")
    _title(ws, "Landscape — what the category does, and where the white space is",
           "Counts of each strategic Choice across ads.", 9 + len(brands))
    _header(ws, 4, ["Gate", "Parameter", "Option", "Explainer", *[f"{b} ({sum(1 for c in matrix['creatives'] if c['brand'] == b)})" for b in brands],
                    "Rivals total", "Rival ads coded", "Rival share", "Play", "So what"])
    row = 5
    by_id = {}
    for o in OPTIONS:
        by_id.setdefault(o["id"], []).append(o)
    for pid, p in PARAMS.items():
        for o in by_id.get(pid, []):
            fn = e.count(pid, o["option"], e.focal)
            rn = e.count(pid, o["option"], e.rivals)
            coded = len([c for c in e.rivals if e.label(pid, c) not in ("", "Not visible", "n/a (image)", "-")])
            ws.cell(row, 1, p["gate"])
            ws.cell(row, 2, p["name"])
            ws.cell(row, 3, o["option"])
            ws.cell(row, 4, o.get("explainer", ""))
            for j, b in enumerate(brands, 5):
                ws.cell(row, j, e.count(pid, o["option"], [c["id"] for c in matrix["creatives"] if c["brand"] == b]))
            ws.cell(row, 5 + len(brands), rn)
            ws.cell(row, 6 + len(brands), coded)
            ws.cell(row, 7 + len(brands), (rn / coded) if coded else None)
            ws.cell(row, 8 + len(brands), _play(fn, rn, coded))
            ws.cell(row, 9 + len(brands), None)
            row += 1
    _widths(ws, {"A": 14, "B": 24, "C": 28, "D": 40})
    ws.freeze_panes = "E5"

    # CEP map
    ws = wb.create_sheet("CEP map")
    moments = [o["option"] for o in by_id.get("STR-11", [])]
    _title(ws, "Category Entry Points — which buying moments does each brand own?", "Counts of STR-11.", 9 + len(brands))
    _header(ws, 5, ["Buying moment", "Explainer", *brands, "Current owner", f"{focal} status", "Size", "Fit", "Priority", "Note"])
    row = 6
    for m in moments:
        counts = [e.count("STR-11", m, [c["id"] for c in matrix["creatives"] if c["brand"] == b]) for b in brands]
        owner = brands[counts.index(max(counts))] if max(counts) else "Unowned"
        status = "Open" if not max(counts) else (f"{focal} leads" if counts[0] == max(counts) and counts[0] > 0 else "Rival-owned")
        ws.cell(row, 1, m)
        ws.cell(row, 2, next((o.get("explainer", "") for o in by_id.get("STR-11", []) if o["option"] == m), ""))
        for j, value in enumerate(counts, 3):
            ws.cell(row, j, value)
        ws.cell(row, 3 + len(brands), owner)
        ws.cell(row, 4 + len(brands), status)
        ws.cell(row, 5 + len(brands), "High" if max(counts) else "Med")
        ws.cell(row, 6 + len(brands), "High" if counts[0] else "Low")
        ws.cell(row, 7 + len(brands), "Claim — brief an ad" if not max(counts) else "Defend & scale" if status.startswith(focal) else "Compete on execution")
        ws.cell(row, 8 + len(brands), None)
        row += 1
    _widths(ws, {"A": 26, "B": 24})

    # Brand assets
    ws = wb.create_sheet("Brand assets")
    assets = [("Logo", "Wordmark on screen"), ("Brand colours", "Own colours lead the frame"),
              ("Pack", "Pack visible"), ("Spoken name", "'Brand' said aloud"),
              ("Tagline", "A repeated brand line"), ("Signature product cue", "One distinctive product cue"),
              ("Recurring creator", "Same face across ads")]
    _title(ws, f"Distinctive Brand Assets — which cues will make people remember it was {focal}?", "Counts across the sample.", 8 + len(brands))
    _header(ws, 5, ["Asset", "How", f"{focal} ads using it (of {len(e.focal)})", *brands[1:], "Quadrant", "Note"])
    row = 6
    cue_map = {"Logo": "Logo", "Brand colours": "Brand colours", "Pack": "Pack",
               "Spoken name": "Spoken name", "Tagline": "Tagline"}
    for asset, how in assets:
        ws.cell(row, 1, asset)
        ws.cell(row, 2, how)
        cue = cue_map.get(asset)
        for j, b in enumerate(brands, 3):
            n = sum(1 for c in matrix["creatives"] if c["brand"] == b and cue and cue in e.parts("REM-01", c["id"]))
            ws.cell(row, j, n)
        ws.cell(row, 3 + len(brands), "Survey needed")
        ws.cell(row, 4 + len(brands), "")
        row += 1
    _widths(ws, {"A": 24, "B": 30})

    # Fogg
    ws = wb.create_sheet("Fogg - why no action")
    _title(ws, "Fogg behaviour model — why no action", "Motivation, Ability and Prompt per ad.", 4 + len(ids))
    _header(ws, 4, ["Part", "Check", *ids])
    row = 5
    checks = {"Motivation": ["STP-02", "GET-02", "TRU-02", "TRU-01"],
              "Ability": ["ACT-03", "GET-01", "ACT-08"],
              "Prompt": ["ACT-04", "ACT-06", "ACT-02"]}
    for part, pids in checks.items():
        for pid in pids:
            ws.cell(row, 1, part)
            ws.cell(row, 2, PARAMS[pid]["name"])
            for j, cid in enumerate(ids, 3):
                ws.cell(row, j, e.score(pid, cid))
            row += 1
    row += 1
    _header(ws, row, ["Part score", "Fed by", *ids, *brands])
    part_header = row
    row += 1
    fogg_by_brand = {b: _fogg_for(e, [c["id"] for c in matrix["creatives"] if c["brand"] == b]) for b in brands}
    for part in checks:
        ws.cell(row, 1, part)
        ws.cell(row, 2, ", ".join(PARAMS[p]["name"] for p in checks[part]))
        for j, cid in enumerate(ids, 3):
            ws.cell(row, j, _fogg_for(e, [cid])[part])
        for j, b in enumerate(brands, 3 + len(ids)):
            ws.cell(row, j, fogg_by_brand[b][part])
        row += 1
    fix = {b: min(checks, key=lambda k: fogg_by_brand[b][k]) for b in brands}
    ws.cell(row, 1, "Fix first")
    ws.cell(row, 2, "")
    for j, cid in enumerate(ids, 3):
        ws.cell(row, j, min(checks, key=lambda k: _fogg_for(e, [cid])[k]))
    for j, b in enumerate(brands, 3 + len(ids)):
        ws.cell(row, j, fix[b])
    _widths(ws, {"A": 14, "B": 40})

    # Persuasion
    ws = wb.create_sheet("Persuasion levers")
    principles = ["Social proof", "Authority", "Scarcity", "Reciprocity", "Liking", "Commitment", "Unity"]
    _title(ws, "Persuasion levers — Cialdini", "Which principles each ad uses.", 4 + len(ids))
    _header(ws, 5, ["Principle", "Rule", *ids, *brands])
    row = 6
    for principle in principles:
        ws.cell(row, 1, principle)
        ws.cell(row, 2, "")
        for j, cid in enumerate(ids, 3):
            ws.cell(row, j, False)
        for j, b in enumerate(brands, 3 + len(ids)):
            ws.cell(row, j, 0)
        row += 1
    _widths(ws, {"A": 18, "B": 50})

    # Concept diversity
    ws = wb.create_sheet("Concept diversity")
    _title(ws, "Concept diversity — how many distinct concepts?", "One row per ad.", 4)
    _header(ws, 4, ["Creative", "Concept"])
    row = 5
    for cid in ids:
        concept = " · ".join(str(e.label(pid, cid) or "") for pid in ("STR-11", "STR-04", "STP-03", "STR-09", "STR-06"))
        ws.cell(row, 1, cid)
        ws.cell(row, 2, concept)
        row += 1
    row += 1
    _header(ws, row, ["Dimension", *brands])
    row += 1
    for dim, pid in [("Buying moment", "STR-11"), ("Core promise", "STR-04"), ("Hook tactic", "STP-03"),
                     ("Format", "STR-09"), ("Messenger", "STR-06")]:
        ws.cell(row, 1, dim)
        for j, b in enumerate(brands, 2):
            ws.cell(row, j, len({e.label(pid, c["id"]) for c in matrix["creatives"] if c["brand"] == b}))
        row += 1
    _widths(ws, {"A": 20, "B": 90})

    # Mix
    ws = wb.create_sheet("Brand vs sales mix")
    _title(ws, "Brand building vs sales activation — is the mix balanced?", "Counts, not spend.", 6 + len(brands))
    _header(ws, 5, ["", *brands, "All"])
    row = 6
    for label in ("Awareness", "Consideration", "Conversion", "Full funnel", "Feeling-led", "Balanced", "Logic-led"):
        ws.cell(row, 1, label)
        for j, b in enumerate(brands, 2):
            ads = [c["id"] for c in matrix["creatives"] if c["brand"] == b]
            if label in ("Awareness", "Consideration", "Conversion", "Full funnel"):
                ws.cell(row, j, e.count("STR-03", label, ads))
            else:
                ws.cell(row, j, e.count("STR-05", label, ads))
        ws.cell(row, 2 + len(brands), e.count("STR-03", label, e.ids) if label in ("Awareness", "Consideration", "Conversion", "Full funnel") else e.count("STR-05", label, e.ids))
        row += 1
    _widths(ws, {"A": 26})

    # ERRC
    ws = wb.create_sheet("ERRC grid")
    _title(ws, "Blue Ocean ERRC grid — creative positioning moves", "Eliminate, Reduce, Raise, Create.", 4)
    _header(ws, 4, ["Move", "What", "Evidence", "Where"])
    rows = [
        ("ELIMINATE", "Product-name-only openers", "", "Scorecard C"),
        ("ELIMINATE", "Soft slogans as the CTA", "", "Scorecard C"),
        ("REDUCE", "Generic 'visible results' promise", "", "Landscape"),
        ("REDUCE", "One length only", "", "Landscape"),
        ("RAISE", "Hard proof", "", "Scorecard B"),
        ("RAISE", "Named buy route", "", "Scorecard B"),
        ("RAISE", "Legibility and safe zones", "", "Scorecard C"),
        ("CREATE", "Own a speed promise", "", "Landscape"),
        ("CREATE", "One signature visual cue", "", "Brand assets"),
        ("CREATE", "New audience or language", "", "Landscape"),
    ]
    for i, values in enumerate(rows, 5):
        for col, value in enumerate(values, 1):
            ws.cell(i, col, value)
    _widths(ws, {"A": 12, "B": 38, "C": 40, "D": 22})

    # Stage scores
    ws = wb.create_sheet("Stage scores")
    _header(ws, 1, ["Gate", *brands, "Rivals", f"{focal} vs rivals"])
    row = 2
    gates = []
    for p in PARAMS.values():
        if p["type"] == "Quality" and p["gate"] not in gates:
            gates.append(p["gate"])
    for gate in gates:
        ws.cell(row, 1, gate)
        for j, b in enumerate(brands, 2):
            ws.cell(row, j, e.gate_pct(gate, [c["id"] for c in matrix["creatives"] if c["brand"] == b]))
        ws.cell(row, 2 + len(brands), e.gate_pct(gate, e.rivals))
        f = e.gate_pct(gate, e.focal)
        r = e.gate_pct(gate, e.rivals)
        ws.cell(row, 3 + len(brands), (f - r) if f and r else None)
        row += 1
    _widths(ws, {"A": 16})


def build(sheet1_template, sheet2_template, matrix, out1, out2):
    out1, out2 = Path(out1), Path(out2)
    shutil.copy2(sheet1_template, out1)
    shutil.copy2(sheet2_template, out2)
    e = _engine(matrix)

    # Sheet 1
    wb = load_workbook(out1)
    for name in ("Creatives", "Ad frames", "Matrix", "Scorecard", "Fix list", "Evidence", "Scores"):
        if name in wb.sheetnames:
            del wb[name]
    _add_creatives(wb, matrix)
    _add_frames(wb, matrix)
    _add_matrix(wb, matrix)
    _add_scorecard(wb, matrix, e, None)
    _add_fixlist(wb, matrix, e)
    _add_evidence(wb, matrix, e)
    _add_scores(wb, matrix, e)
    order = ["Read me", "Parameters", "Options", "How to assess", "Creatives", "Ad frames",
             "Matrix", "Scorecard", "Fix list", "Evidence", "Scores", "Codebook"]
    wb._sheets = [wb[name] for name in order]
    ws = wb["Read me"]
    ws["A1"] = f"Sheet 1 · Parameters and Scores — {matrix['brand']} {matrix['product']}"
    ws["B5"] = f"{len(matrix['creatives'])} live paid ads across {len(_brands(matrix))} brands."
    wb.save(out1)

    # Sheet 2
    wb = load_workbook(out2)
    insights = e.generate()
    actions = e.actions(insights)
    for name in ("Actionables", "All insights", "Landscape", "CEP map", "Brand assets",
                 "Fogg - why no action", "Persuasion levers", "Concept diversity",
                 "Brand vs sales mix", "ERRC grid", "Stage scores", "Matrix", "Scores"):
        if name in wb.sheetnames:
            del wb[name]
    _write_sheet2_tabs(wb, matrix, e, insights, actions)
    _add_matrix(wb, matrix)
    _add_scores(wb, matrix, e)
    order = ["Read me", "Actionables", "All insights", "Stage scores", "Landscape", "CEP map", "Brand assets",
             "Fogg - why no action", "Persuasion levers", "Concept diversity",
             "Brand vs sales mix", "ERRC grid", "Framework", "Matrix", "Scores", "Codebook"]
    wb._sheets = [wb[name] for name in order]
    ws = wb["Read me"]
    ws["A1"] = f"Sheet 2 · Insights and Strategy — {matrix['brand']} {matrix['product']}"
    wb.save(out2)
    return {"out1": str(out1), "out2": str(out2), "creatives": len(matrix["creatives"]),
            "insights": len(insights), "actions": len(actions)}


def qc(out1, out2, matrix, *, memo=None, expected_insights=None, expected_actions=None):
    import re
    from v21_flow import S1_TABS, S2_TABS
    issues, warnings = [], []
    wb1, wb2 = load_workbook(out1), load_workbook(out2)
    if wb1.sheetnames != S1_TABS:
        issues.append(f"Sheet 1 tabs: {wb1.sheetnames}")
    if wb2.sheetnames != S2_TABS:
        issues.append(f"Sheet 2 tabs: {wb2.sheetnames}")
    ids = [c["id"] for c in matrix["creatives"]]
    if not (3 <= len(ids) <= 20):
        issues.append(f"creative count {len(ids)}, expected 3..20")
    for wb, name in ((wb1, "Sheet 1"), (wb2, "Sheet 2")):
        ws = wb["Matrix"]
        got = []
        for col in range(6, 6 + 30):
            value = ws.cell(6, col).value
            if value:
                got.append(str(value).strip())
        if got != ids:
            issues.append(f"{name} Matrix headers {got[:6]}... != {ids[:6]}...")
        # parameter rows start at 8 in the dynamic matrix
        rows = {str(ws.cell(r, 2).value).strip(): r for r in range(8, ws.max_row + 1)
                if ws.cell(r, 2).value}
        for p in matrix["parameters"]:
            r = rows.get(p["id"])
            if not r:
                issues.append(f"{name} missing parameter {p['id']}")
                continue
            for j, cid in enumerate(ids, 6):
                if ws.cell(r, j).value != p["labels"].get(cid):
                    issues.append(f"{name} {p['id']}/{cid} mismatch")
                    break
    if expected_insights is not None:
        n = wb2["All insights"].max_row - 1
        if n != len(expected_insights):
            issues.append(f"insight rows {n}, expected {len(expected_insights)}")
    if expected_actions is not None:
        n = wb2["Actionables"].max_row - 4
        if n != len(expected_actions):
            issues.append(f"action rows {n}, expected {len(expected_actions)}")
    if memo and not Path(memo).is_file():
        issues.append("memo missing")
    return {"passed": not issues, "issues": issues, "warnings": warnings,
            "checked": {"creatives": len(ids),
                        "insights": wb2["All insights"].max_row - 1,
                        "actions": wb2["Actionables"].max_row - 4}}
