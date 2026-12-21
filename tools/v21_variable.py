"""Variable-creative subset build for the v2.1 workbooks.

The approved workbook has twelve creative slots: three focal, then three rival
blocks of three. A run can use any 3..12 of those slots. This module keeps each
selected creative in its original slot, clears the rest, trims the scorecard and
regenerates Sheet 2 from the smaller matrix.

It is deliberately conservative: it does not invent slots or relabel brands. The
selected IDs must already exist in the template.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Font
from openpyxl.cell.cell import MergedCell

from v21_flow import _fill_matrix, _matrix_layout
from v21_rules import Engine, PARAMS, sample_confidence

SCORECARD_CREATIVE_FIRST = 3   # column C
MATRIX_FIRST = 6               # column F
EVIDENCE_FIRST = 5             # column E
CREATIVE_FIRST_ROW = 5
FIX_FIRST_ROW = 5
FIX_PER_AD = 33
FRAME_FIRST_ROW = 4

FLAGS = [
    ("Opener is generic", lambda e, cid: (e.score("STP-02", cid) or 0) < 2),
    ("Promise needs sound on", lambda e, cid: e.score("GET-06", cid) is not None and e.score("GET-06", cid) < 2),
    ("Low text legibility", lambda e, cid: e.label("GET-07", cid) == "Low"),
    ("Key element under platform UI", lambda e, cid: e.label("FIT-03", cid) == "Key element covered"),
    ("Brand appears after 2 s", lambda e, cid: e.score("REM-02", cid) is not None and e.score("REM-02", cid) < 2),
    ("No hard trust signal", lambda e, cid: (e.score("TRU-01", cid) or 0) < 2),
    ("No place to buy shown", lambda e, cid: e.label("ACT-03", cid) == "Not shown"),
    ("CTA is not a direct action", lambda e, cid: (e.score("ACT-04", cid) or 0) < 2),
    ("Conversion ad with no incentive",
     lambda e, cid: e.label("STR-03", cid) == "Conversion" and e.label("ACT-01", cid) == "No offer"),
    ("Ready-to-buy pitch with no offer",
     lambda e, cid: e.label("STR-02", cid) == "Ready to buy" and e.label("ACT-01", cid) == "No offer"),
]


def _is_cell(ws, row, col):
    return not isinstance(ws.cell(row, col), MergedCell)


def _clear(ws, row, col):
    cell = ws.cell(row, col)
    if not isinstance(cell, MergedCell):
        cell.value = None


def _brands(matrix):
    focal = matrix["brand"]
    out = [focal]
    for c in matrix["creatives"]:
        if c["brand"] != focal and c["brand"] not in out:
            out.append(c["brand"])
    return out


def _check_brand_slots(matrix):
    """The Scorecard brand columns are bound to template slot groups (C0, C1, ...).

    Brand #1 (the focal brand) must sit in the C0-* slots, brand #2 in C1-* and so
    on. If it does not, the brand labels would sit over another brand's score
    formulas, so fail closed and name the slot remap instead of writing a wrong file.
    """
    brands = _brands(matrix)
    bad = []
    for c in matrix["creatives"]:
        m = re.match(r"^C(\d+)-\d+$", str(c.get("id", "")))
        if not m or c.get("brand") not in brands:
            continue
        group = int(m.group(1))
        want = brands.index(c["brand"])
        if group != want:
            bad.append(f"{c['id']} ({c['brand']}) sits in slot group C{group}, "
                       f"but brand #{want + 1} ({c['brand']}) needs a C{want}-* slot")
    if bad:
        raise ValueError(
            "brand/creative slot order does not match the template Scorecard: "
            + "; ".join(bad)
            + ". Put the focal brand in the C0-* slots, the next rival in C1-* and so on.")


def _slot_map(matrix, template_ws):
    """Map selected creative IDs to the template's existing matrix columns."""
    ids = {}
    for col in range(MATRIX_FIRST, MATRIX_FIRST + 12):
        cid = template_ws.cell(6, col).value
        if cid:
            ids[str(cid).strip()] = col
    missing = [c["id"] for c in matrix["creatives"] if c["id"] not in ids]
    if missing:
        raise ValueError(
            "creatives not in the approved template: " + ", ".join(missing)
            + ". Variable mode keeps approved slots; it does not invent new columns."
        )
    return {c["id"]: ids[c["id"]] for c in matrix["creatives"]}


def _fill_selected_matrix(path, matrix, slots):
    wb = load_workbook(path)
    ws = wb["Matrix"]
    # Clear every creative header/data column, then restore the selected slots.
    for col in range(MATRIX_FIRST, MATRIX_FIRST + 12):
        cell = ws.cell(6, col)
        if not isinstance(cell, MergedCell):
            cell.value = None
            cell.hyperlink = None
        for row in range(12, 96):
            _clear(ws, row, col)
    by_id = {c["id"]: c for c in matrix["creatives"]}
    for cid, col in slots.items():
        ws.cell(6, col).value = cid
        if by_id[cid].get("url"):
            ws.cell(6, col).hyperlink = by_id[cid]["url"]
    rows_by_pid = {pid: row for row, pid in _matrix_layout(ws)[1]}
    for p in matrix["parameters"]:
        row = rows_by_pid.get(p["id"])
        if not row:
            raise ValueError(f"matrix parameter missing from template: {p['id']}")
        for cid, col in slots.items():
            ws.cell(row, col).value = p["labels"].get(cid)
    wb.save(path)


def _trim_creatives(path, matrix):
    wb = load_workbook(path)
    ws = wb["Creatives"]
    original = {}
    for row in range(CREATIVE_FIRST_ROW, CREATIVE_FIRST_ROW + 12):
        cid = str(ws.cell(row, 1).value or "").strip()
        if cid:
            original[cid] = row
    for row in range(CREATIVE_FIRST_ROW, CREATIVE_FIRST_ROW + 12):
        for col in range(1, 10):
            cell = ws.cell(row, col)
            if not isinstance(cell, MergedCell):
                cell.value = None
                if col == 8:
                    cell.hyperlink = None
    ordered = sorted(matrix["creatives"], key=lambda c: original.get(c["id"], 99))
    for i, c in enumerate(ordered):
        row = CREATIVE_FIRST_ROW + i
        for col, value in ((1, c["id"]), (2, c.get("brand")), (3, c.get("format")),
                           (4, c.get("platform")), (5, c.get("placement")),
                           (6, c.get("product_match")), (7, c.get("date_seen")),
                           (9, c.get("why_selected"))):
            ws.cell(row, col).value = value
        link = ws.cell(row, 8)
        if c.get("url"):
            link.value = "Open ad ?"
            link.hyperlink = c["url"]
    wb.save(path)


def _trim_evidence(path, matrix, slots):
    wb = load_workbook(path)
    ws = wb["Evidence"]
    old = {}
    for col in range(EVIDENCE_FIRST, EVIDENCE_FIRST + 12):
        cid = str(ws.cell(4, col).value or "").strip()
        if cid:
            old[cid] = [ws.cell(r, col).value for r in range(5, 60)]
    for col in range(EVIDENCE_FIRST, EVIDENCE_FIRST + 12):
        cell = ws.cell(4, col)
        if not isinstance(cell, MergedCell):
            cell.value = None
            cell.hyperlink = None
        for r in range(5, 60):
            _clear(ws, r, col)
    for c in matrix["creatives"]:
        col = slots[c["id"]]
        ws.cell(4, col).value = c["id"]
        if c.get("url"):
            cell = ws.cell(4, col)
            cell.hyperlink = c["url"]
            cell.font = Font(name="Aptos", size=8, bold=True, color="1D6286", underline="single")
        for i, value in enumerate(old.get(c["id"], [])):
            ws.cell(5 + i, col).value = value
    wb.save(path)


def _trim_fixlist(path, matrix):
    wb = load_workbook(path)
    ws = wb["Fix list"]
    keep = {c["id"] for c in matrix["creatives"]}
    for row in range(FIX_FIRST_ROW, ws.max_row + 1):
        cid = str(ws.cell(row, 1).value or "").strip()
        if cid and cid not in keep:
            for col in range(1, 11):
                _clear(ws, row, col)
    wb.save(path)


def _trim_frames(path, matrix):
    wb = load_workbook(path)
    if "Ad frames" not in wb.sheetnames:
        wb.close()
        return
    ws = wb["Ad frames"]
    keep = {c["id"] for c in matrix["creatives"]}
    for row in range(FRAME_FIRST_ROW, FRAME_FIRST_ROW + 12):
        cid = str(ws.cell(row, 1).value or "").strip()
        if cid and cid not in keep:
            for col in range(1, 5):
                _clear(ws, row, col)
    wb.save(path)


def _engine(matrix):
    return Engine(matrix)


def _scorecard(path, matrix, slots):
    wb = load_workbook(path)
    ws = wb["Scorecard"]
    e = _engine(matrix)
    brands = _brands(matrix)
    focal = brands[0]
    rivals = brands[1:]

    # A · gate scores: selected creative headers only.
    for i, col in enumerate(range(SCORECARD_CREATIVE_FIRST, SCORECARD_CREATIVE_FIRST + 12)):
        _clear(ws, 5, col)
        for row in range(6, 13):
            _clear(ws, row, col)
    gates = []
    for _p in PARAMS.values():
        if _p["type"] == "Quality" and _p["gate"] not in gates:
            gates.append(_p["gate"])
    for cid, mcol in slots.items():
        col = SCORECARD_CREATIVE_FIRST + (mcol - MATRIX_FIRST)
        ws.cell(5, col).value = cid
        for row, gate in enumerate(gates, 6):
            ws.cell(row, col).value = e.gate_pct(gate, [cid])
        vals = [e.score(pid, cid) for pid, p in PARAMS.items()
                if p["type"] == "Quality" and e.score(pid, cid) is not None]
        ws.cell(12, col).value = (sum(vals) / len(vals) / 2) if vals else None

    # Brand summary columns O:R and the rival/gap headers.
    for col, brand in zip(range(15, 19), brands + [None] * 4):
        _clear(ws, 5, col)
        if brand:
            ws.cell(5, col).value = brand
    ws.cell(5, 19).value = f"Rivals ({len(rivals)})"
    ws.cell(5, 20).value = f"{focal} vs rivals"

    # B · parameter benchmark headers.
    ws.cell(16, 4).value = f"{focal} avg (0–2)"
    ws.cell(16, 5).value = "Rivals avg (0–2)"
    ws.cell(16, 6).value = f"{rivals[2]} avg" if len(rivals) > 2 else ""

    # C · red flags: one column per selected focal ad, computed values.
    for col in range(SCORECARD_CREATIVE_FIRST, SCORECARD_CREATIVE_FIRST + 12):
        _clear(ws, 52, col)
        for row in range(53, 63):
            _clear(ws, row, col)
    focal_ids = [c["id"] for c in matrix["creatives"] if c["brand"] == focal]
    for cid in focal_ids:
        col = SCORECARD_CREATIVE_FIRST + (slots[cid] - MATRIX_FIRST)
        ws.cell(52, col).value = cid
    for row, (name, rule) in enumerate(FLAGS, 53):
        hits = {cid: bool(rule(e, cid)) for cid in focal_ids}
        for cid in focal_ids:
            col = SCORECARD_CREATIVE_FIRST + (slots[cid] - MATRIX_FIRST)
            ws.cell(row, col).value = "⚠" if hits[cid] else None
        rival_hits = [cid for cid in e.rivals if rule(e, cid)]
        ws.cell(row, 15).value = f"{sum(1 for v in hits.values() if v)} of {len(focal_ids)}"
        ws.cell(row, 16).value = f"{len(rival_hits)} of {len(e.rivals)}"

    # Notes that mention the old sample size.
    ws.cell(13, 1).value = (
        f"'–' = no scored parameter for that ad in that stage. {len(focal_ids)} {focal} ad(s), "
        f"{len(e.rivals)} rival ad(s)."
    )
    wb.save(path)


def _readme(path, matrix, sheet=1):
    wb = load_workbook(path)
    ws = wb["Read me"]
    brands = _brands(matrix)
    focal = brands[0]
    n = len(matrix["creatives"])
    nf = sum(1 for c in matrix["creatives"] if c["brand"] == focal)
    nr = n - nf
    # Scope line follows this run's own dates and platforms, never a fixed month.
    seen = max((str(c.get("date_seen") or "") for c in matrix["creatives"]), default="")
    when = ""
    if len(seen) >= 7 and seen[5:7].isdigit():
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        m = int(seen[5:7])
        if 1 <= m <= 12:
            when = f"{months[m - 1]} {seen[:4]}"
    platforms = []
    for c in matrix["creatives"]:
        for part in re.split(r"\s*[/,]\s*|\s+and\s+", str(c.get("platform") or "")):
            part = part.strip()
            if part and part not in platforms:
                platforms.append(part)
    tail = ", ".join(x for x in (matrix.get("market"), ", ".join(platforms), when) if x)
    ws.cell(1, 1).value = (f"Sheet {sheet} · {'Parameters and Scores' if sheet == 1 else 'Insights and Strategy'}"
                           f" — {focal} {matrix.get('product', '')}")
    ws.cell(5, 2).value = (
        f"{n} live paid ads: {nf} {focal}, {nr} rival ads from "
        f"{', '.join(brands[1:]) or 'no rival brand'}." + (f" {tail}" if tail else "")
    )
    ws.cell(6, 2).value = (
        f"Confidence: {sample_confidence(n, nr)} — {nr} rival ads from {len(brands) - 1} brands. "
        "Scores describe how ads are built, not sales."
    )
    wb.save(path)


def build(sheet1_template, sheet2_template, matrix, out1, out2):
    out1, out2 = Path(out1), Path(out2)
    _check_brand_slots(matrix)
    shutil.copy2(sheet1_template, out1)
    shutil.copy2(sheet2_template, out2)
    template = load_workbook(sheet1_template)
    slots = _slot_map(matrix, template["Matrix"])
    template.close()

    _fill_selected_matrix(out1, matrix, slots)
    _trim_creatives(out1, matrix)
    _trim_evidence(out1, matrix, slots)
    _trim_fixlist(out1, matrix)
    from v21_flow import add_frames_sheet
    add_frames_sheet(out1, matrix)
    _scorecard(out1, matrix, slots)
    _readme(out1, matrix)

    _fill_selected_matrix(out2, matrix, slots)
    _readme(out2, matrix, sheet=2)
    _stage_scores(out2, matrix)
    _summary_headers(out2, matrix)
    # Reuse the rule engine on the smaller matrix.
    e = _engine(matrix)
    insights = e.generate()
    actions = e.actions(insights)
    from v21_flow import fill_sheet2
    fill_sheet2(out2, insights, actions)
    return {"out1": str(out1), "out2": str(out2), "creatives": len(matrix["creatives"]),
            "focal": sum(1 for c in matrix["creatives"] if c["brand"] == matrix["brand"]),
            "rivals": sum(1 for c in matrix["creatives"] if c["brand"] != matrix["brand"]),
            "insights": len(insights), "actions": len(actions)}


def _stage_scores(path, matrix):
    wb = load_workbook(path)
    ws = wb["Stage scores"]
    e = _engine(matrix)
    brands = _brands(matrix)
    focal = brands[0]
    for col in range(2, 8):
        ws.cell(1, col).value = None
    for col, brand in enumerate(brands, 2):
        ws.cell(1, col).value = brand
    for col in range(2 + len(brands), 6):
        for row in range(1, 8):
            _clear(ws, row, col)
    ws.cell(1, 6).value = "Rivals"
    ws.cell(1, 7).value = f"{focal} vs rivals"
    gates = []
    for _p in PARAMS.values():
        if _p["type"] == "Quality" and _p["gate"] not in gates:
            gates.append(_p["gate"])
    for row, gate in enumerate(gates, 2):
        for col, brand in enumerate(brands, 2):
            ws.cell(row, col).value = e.gate_pct(gate, [c["id"] for c in matrix["creatives"] if c["brand"] == brand])
        ws.cell(row, 6).value = e.gate_pct(gate, e.rivals)
        f = ws.cell(row, 2).value
        r = ws.cell(row, 6).value
        ws.cell(row, 7).value = (f - r) if f is not None and r is not None else None
    wb.save(path)


def _summary_headers(path, matrix):
    wb = load_workbook(path)
    brands = _brands(matrix)
    focal = brands[0]
    nf = sum(1 for c in matrix["creatives"] if c["brand"] == focal)
    # Landscape
    ws = wb["Landscape"]
    for col in range(5, 9):
        ws.cell(4, col).value = None
    ws.cell(4, 5).value = f"{focal} ({nf})"
    for col, brand in enumerate(brands[1:], 6):
        ws.cell(4, col).value = brand
    # CEP map
    ws = wb["CEP map"]
    for col in range(3, 7):
        ws.cell(5, col).value = None
    for col, brand in enumerate(brands, 3):
        ws.cell(5, col).value = brand
    ws.cell(5, 8).value = f"{focal} status"
    for row in range(6, 14):
        _clear(ws, row, 12)  # brand-specific notes
    # Fogg
    ws = wb["Fogg - why no action"]
    for row in (5, 17):
        for col in range(15, 19):
            ws.cell(row, col).value = None
        for col, brand in enumerate(brands, 15):
            ws.cell(row, col).value = brand
    # Persuasion
    ws = wb["Persuasion levers"]
    for col in range(15, 19):
        ws.cell(5, col).value = None
    for col, brand in enumerate(brands, 15):
        ws.cell(5, col).value = brand
    # Brand assets
    ws = wb["Brand assets"]
    ws.cell(1, 1).value = f"Distinctive Brand Assets ? which cues will make people remember it was {focal}?"
    ws.cell(5, 3).value = f"{focal} ads using it (of {nf})"
    for col in range(4, 7):
        ws.cell(5, col).value = None
    for col, brand in enumerate(brands[1:], 4):
        ws.cell(5, col).value = brand
    for row in (7, 9):
        _clear(ws, row, 10)
    e = _engine(matrix)
    cues = [("Logo", "Logo"), ("Brand colours", "Brand colours"), ("Pack", "Pack"),
            ("Spoken name", "Spoken name"), ("Tagline", "Tagline"),
            ("Purple clay on skin", None), ("Recurring creator", None)]
    for row, (asset, cue) in enumerate(cues, 6):
        ws.cell(row, 1).value = asset
        for col, brand in enumerate(brands, 3):
            if cue:
                n = sum(1 for c in matrix["creatives"] if c["brand"] == brand and cue in e.parts("REM-01", c["id"]))
            else:
                n = 0
            ws.cell(row, col).value = n
    # Brand vs sales mix
    ws = wb["Brand vs sales mix"]
    for col in range(2, 6):
        ws.cell(5, col).value = None
    for col, brand in enumerate(brands, 2):
        ws.cell(5, col).value = brand
    # Concept diversity brand rows
    ws = wb["Concept diversity"]
    for row in range(6, 18):
        _clear(ws, row, 3)
    for row, c in enumerate(matrix["creatives"], 6):
        ws.cell(row, 3).value = c["brand"]
    # ERRC brand-specific evidence
    ws = wb["ERRC grid"]
    for row in range(6, 16):
        _clear(ws, row, 3)
    wb.save(path)


def qc(out1, out2, matrix, *, memo=None, expected_insights=None, expected_actions=None):
    from v21_flow import S1_TABS, S2_TABS
    issues, warnings = [], []
    wb1, wb2 = load_workbook(out1), load_workbook(out2)
    wb1v, wb2v = load_workbook(out1, data_only=True), load_workbook(out2, data_only=True)
    for wb, name, cells in ((wb1v, "Sheet 1", [("Scorecard", "O6"), ("Scorecard", "T6")]),
                            (wb2v, "Sheet 2", [("Stage scores", "B2")])):
        for sheet, cell in cells:
            if sheet in wb.sheetnames and wb[sheet][cell].value is None:
                issues.append(f"{name} {sheet}!{cell} has no cached value")
    if wb1.sheetnames != S1_TABS:
        issues.append(f"Sheet 1 tabs: {wb1.sheetnames}")
    if wb2.sheetnames != S2_TABS:
        issues.append(f"Sheet 2 tabs: {wb2.sheetnames}")
    ids = [c["id"] for c in matrix["creatives"]]
    if not (3 <= len(ids) <= 12):
        issues.append(f"creative count {len(ids)}, expected 3..12")
    for wb, name in ((wb1, "Sheet 1"), (wb2, "Sheet 2")):
        ws = wb["Matrix"]
        got = [ws.cell(6, c).value for c in range(MATRIX_FIRST, MATRIX_FIRST + 12)]
        got = [str(x).strip() for x in got if x]
        if got != ids:
            issues.append(f"{name} Matrix headers {got} != {ids}")
        for p in matrix["parameters"]:
            row = next((r for r, pid in _matrix_layout(ws)[1] if pid == p["id"]), None)
            if not row:
                issues.append(f"{name} missing parameter {p['id']}")
                continue
            for cid in ids:
                col = slots_for(wb, cid)
                if col is None:
                    issues.append(f"{name} missing slot for {cid}")
                    continue
                if ws.cell(row, col).value != p["labels"].get(cid):
                    issues.append(f"{name} {p['id']}/{cid} mismatch")
    formulas = sum(1 for wb in (wb1, wb2) for ws in wb for row in ws.iter_rows()
                   for c in row if c.data_type == "f")
    if formulas < 100:
        issues.append(f"only {formulas} formula cells")
    bad = []
    for wb, name in ((wb1, "Sheet 1"), (wb2, "Sheet 2")):
        for ws in wb:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("#") and c.value.endswith(("!", "?", "0", "A")):
                        bad.append(f"{name}!{ws.title}!{c.coordinate}={c.value}")
    if bad:
        issues.append(f"error values: {bad[:5]}")
    if expected_insights is not None:
        ws = wb2["All insights"]
        n = ws.max_row - 1
        if n != len(expected_insights):
            issues.append(f"insight rows {n}, expected {len(expected_insights)}")
    if expected_actions is not None:
        ws = wb2["Actionables"]
        n = ws.max_row - 4
        if n != len(expected_actions):
            issues.append(f"action rows {n}, expected {len(expected_actions)}")
    if memo and not Path(memo).is_file():
        issues.append("memo missing")
    return {"passed": not issues, "issues": issues, "warnings": warnings,
            "checked": {"creatives": len(ids), "formula_cells": formulas,
                        "insights": (wb2["All insights"].max_row - 1),
                        "actions": (wb2["Actionables"].max_row - 4)}}


def slots_for(wb, cid):
    ws = wb["Matrix"]
    for col in range(MATRIX_FIRST, MATRIX_FIRST + 12):
        if str(ws.cell(6, col).value or "").strip() == cid:
            return col
    return None
