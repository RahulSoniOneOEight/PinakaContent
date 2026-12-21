"""Localise a packaged v2.1 workbook pair to the run's own brands and evidence.

The Sheet 1 / Sheet 2 templates carry the first client's brand names, analyst
notes and a few headline sentences. `v21_variable.build` keeps template slots,
which is right for the layout but leaves that client's words in a new client's
file. This step rewrites exactly those layers:

- brand names in cell text and in formula string literals;
- the Evidence tab's per-ad notes, from the current run's own analyses;
- the Fix list's Brand column, from the matrix;
- brand headers of template slots the run does not use;
- any headline sentence the caller supplies in ``overrides``.

Nothing here touches the Matrix labels, the Scores or the formulas' logic.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell

MATRIX_FIRST_COL = 6
MATRIX_LAST_COL = 17
MATRIX_BRAND_ROW = 5
EVIDENCE_ID_COL = 1
EVIDENCE_FIRST_COL = 6
EVIDENCE_FIRST_ROW = 5
EVIDENCE_LAST_ROW = 59
FIX_BRAND_COL = 2
FIX_CREATIVE_COL = 1
CREATIVE_ID = re.compile(r"^C\d+-\d+$")


def _ordered(mapping):
    """Longest first, so 'The Derma Co' is replaced before any shorter key."""
    return sorted(mapping.items(), key=lambda kv: len(kv[0]), reverse=True)


def replace_brands(wb, mapping):
    """Replace brand names in every text cell, including formula literals.

    Case-insensitive so mid-sentence spellings ('foxtale wordmark') are caught too.
    """
    hits = 0
    pairs = [(re.compile(re.escape(old), re.I), target) for old, target in _ordered(mapping)]
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                value = cell.value
                if not isinstance(value, str):
                    continue
                new = value
                for pattern, target in pairs:
                    new = pattern.sub(lambda _m, t=target: t, new)
                if new != value:
                    cell.value = new
                    hits += 1
    return hits


def clear_unused_slot_brands(wb, matrix):
    """Blank the brand header of every template column the run does not use."""
    used = {c["id"] for c in matrix["creatives"]}
    cleared = 0
    for name in ("Matrix", "Scores", "Codebook"):
        if name not in wb.sheetnames:
            continue
        ws = wb[name]
        for col in range(MATRIX_FIRST_COL, MATRIX_LAST_COL + 1):
            cid = ws.cell(6, col).value
            if cid and str(cid).strip() in used:
                continue
            cell = ws.cell(MATRIX_BRAND_ROW, col)
            if isinstance(cell, MergedCell):
                continue
            if cell.value is not None:
                cell.value = None
                cleared += 1
    return cleared


def fix_brand_column(wb, matrix):
    """Write each Fix list row's Brand from the matrix, and drop unused ads."""
    by_id = {c["id"]: c.get("brand", "") for c in matrix["creatives"]}
    ws = wb["Fix list"]
    seen = 0
    for row in range(1, ws.max_row + 1):
        cid = str(ws.cell(row, FIX_CREATIVE_COL).value or "").strip()
        if not CREATIVE_ID.match(cid):
            continue
        brand = by_id.get(cid)
        if brand is None:
            for col in range(1, 11):
                cell = ws.cell(row, col)
                if not isinstance(cell, MergedCell):
                    cell.value = None
            continue
        ws.cell(row, FIX_BRAND_COL).value = brand
        seen += 1
    return seen


def write_evidence(wb, evidence, matrix):
    """Fill the Evidence tab from the run's own notes, keyed v1 id -> creative."""
    if not evidence:
        return 0
    slots = {str(ws_id): col for ws_id, col in slots_of(wb, matrix).items()}
    ws = wb["Evidence"]
    written = 0
    for row in range(EVIDENCE_FIRST_ROW, EVIDENCE_LAST_ROW + 1):
        v1 = str(ws.cell(row, EVIDENCE_ID_COL).value or "").strip()
        if not v1:
            continue
        for cid, col in slots.items():
            text = (evidence.get(cid) or {}).get(v1)
            cell = ws.cell(row, col)
            if isinstance(cell, MergedCell):
                continue
            cell.value = text or None
            if text:
                written += 1
    return written


def slots_of(wb, matrix):
    """Map creative id -> Evidence column, using the Matrix header row."""
    used = [c["id"] for c in matrix["creatives"]]
    ws = wb["Matrix"]
    columns = {}
    for col in range(MATRIX_FIRST_COL, MATRIX_LAST_COL + 1):
        cid = ws.cell(6, col).value
        if cid and str(cid).strip() in used:
            columns[str(cid).strip()] = col + (EVIDENCE_FIRST_COL - MATRIX_FIRST_COL)
    return columns


def apply_overrides(wb1, wb2, overrides):
    """Apply caller-supplied text per sheet and cell (None clears a cell)."""
    books = {"Sheet 1": wb1, "Sheet 2": wb2}
    applied = 0
    for book, cells in (overrides or {}).items():
        wb = books.get(book)
        if wb is None:
            continue
        for ref, value in cells.items():
            sheet, coord = ref.split("!", 1)
            if sheet not in wb.sheetnames:
                continue
            target = wb[sheet][coord]
            if isinstance(target, MergedCell):
                continue
            target.value = value
            applied += 1
    return applied


def localize(out1, out2, matrix, *, brand_map, evidence=None, overrides=None):
    """Localise both workbooks in place and return what changed."""
    wb1, wb2 = load_workbook(out1), load_workbook(out2)
    report = {"brand_cells": 0, "cleared_slot_brands": 0, "fix_rows": 0,
              "evidence_notes": 0, "overrides": 0}
    if brand_map:
        report["brand_cells"] += replace_brands(wb1, brand_map)
        report["brand_cells"] += replace_brands(wb2, brand_map)
    report["cleared_slot_brands"] = clear_unused_slot_brands(wb1, matrix)
    report["fix_rows"] = fix_brand_column(wb1, matrix)
    report["evidence_notes"] = write_evidence(wb1, evidence, matrix)
    report["overrides"] = apply_overrides(wb1, wb2, overrides)
    wb1.save(out1)
    wb2.save(out2)
    return report


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out1")
    parser.add_argument("out2")
    parser.add_argument("matrix")
    parser.add_argument("--config", required=True,
                        help="JSON with brand_map, evidence (path) and overrides")
    args = parser.parse_args(argv)

    matrix = json.loads(Path(args.matrix).read_text(encoding="utf-8"))
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    evidence = None
    if config.get("evidence"):
        evidence = json.loads(Path(config["evidence"]).read_text(encoding="utf-8"))
    report = localize(args.out1, args.out2, matrix,
                      brand_map=config.get("brand_map") or {},
                      evidence=evidence, overrides=config.get("overrides") or {})
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
