"""v2.1 workbook packaging and QC flow.

The two supplied workbooks are the format templates:
  Sheet 1 — Parameters and Scores
  Sheet 2 — Insights and Strategy

This module fills the v2.1 Matrix and Creatives data from a JSON input,
regenerates Sheet 2's insights/actions through `v21_rules.py`, and runs
structural QC. The two workbooks are the key output; no HTML build is part of
this flow.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}

S1_TABS = ["Read me", "Parameters", "Options", "How to assess", "Creatives",
           "Ad frames", "Matrix", "Scorecard", "Fix list", "Evidence", "Scores", "Codebook"]
S2_TABS = ["Read me", "Actionables", "All insights", "Stage scores", "Landscape",
           "CEP map", "Brand assets", "Fogg - why no action", "Persuasion levers",
           "Concept diversity", "Brand vs sales mix", "ERRC grid", "Framework",
           "Matrix", "Scores", "Codebook"]
MATRIX_FIRST_ROW = 12
MATRIX_LAST_ROW = 95
MATRIX_FIRST_COL = 6
MATRIX_LAST_COL = 17
CREATIVE_FIRST_ROW = 5
CREATIVE_LAST_ROW = 16
PARAM_RE = re.compile(r"^[A-Z]{2,3}-\d{2}$")


def _label(value) -> str:
    return " ".join(str(value or "").replace("\r", " ").split())


def _matrix_layout(ws):
    ids = [_label(ws.cell(6, c).value) for c in range(MATRIX_FIRST_COL, MATRIX_LAST_COL + 1)]
    rows = []
    for r in range(MATRIX_FIRST_ROW, MATRIX_LAST_ROW + 1):
        pid = _label(ws.cell(r, 2).value)
        if PARAM_RE.match(pid):
            rows.append((r, pid))
    return ids, rows


def extract(sheet1: Path, out: Path) -> dict:
    wb = load_workbook(sheet1, data_only=True)
    ws = wb["Matrix"]
    ids, rows = _matrix_layout(ws)
    params = []
    for r, pid in rows:
        params.append({
            "gate": _label(ws.cell(r, 1).value),
            "id": pid,
            "name": _label(ws.cell(r, 3).value),
            "type": _label(ws.cell(r, 4).value),
            "pick": _label(ws.cell(r, 5).value),
            "labels": {ids[i]: _label(ws.cell(r, MATRIX_FIRST_COL + i).value)
                       for i in range(len(ids))},
        })
    creatives = []
    cws = wb["Creatives"]
    for r in range(CREATIVE_FIRST_ROW, CREATIVE_LAST_ROW + 1):
        cid = _label(cws.cell(r, 1).value)
        if not cid:
            continue
        creatives.append({
            "id": cid,
            "brand": _label(cws.cell(r, 2).value),
            "format": _label(cws.cell(r, 3).value),
            "platform": _label(cws.cell(r, 4).value),
            "placement": _label(cws.cell(r, 5).value),
            "product_match": _label(cws.cell(r, 6).value),
            "date_seen": _label(cws.cell(r, 7).value),
            "url": cws.cell(r, 8).hyperlink.target if cws.cell(r, 8).hyperlink else "",
            "why_selected": _label(cws.cell(r, 9).value),
        })
    data = {
        "version": 1,
        "brand": "Foxtale",
        "product": "face masks",
        "creatives": creatives,
        "parameters": params,
    }
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out} · {len(params)} parameters × {len(creatives)} creatives")
    return data


def _fingerprint(matrix: dict) -> str:
    blob = json.dumps({
        "creatives": [c["id"] for c in matrix["creatives"]],
        "parameters": [{"id": p["id"], "labels": p["labels"]} for p in matrix["parameters"]],
    }, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def attach_frames(matrix: dict, creatives_path: Path, run_dir: Path) -> None:
    """Copy saved frame paths from creatives.json into the matrix input."""
    if not creatives_path.is_file():
        return
    source = {c["id"]: c for c in json.loads(creatives_path.read_text(encoding="utf-8"))["creatives"]}
    for c in matrix["creatives"]:
        # Frames named in the matrix are the author's choice; keep them.
        if any(Path(f).is_file() for f in (c.get("frames") or [])):
            continue
        rec = source.get(c["id"])
        if not rec:
            continue
        files = [f["file"] for f in rec.get("frames", [])] or rec.get("media", [])
        files = [f for f in files if Path(str(f)).suffix.lower() in IMAGE_EXT]
        # Foxtale worked-example data only: C2-3's first saved frame is mislabelled.
        if c["id"] == "C2-3" and str(matrix.get("brand", "")).lower() == "foxtale":
            files = files[1:5]
        resolved = []
        for f in files[:4]:
            for base in (run_dir, creatives_path.parent):
                candidate = base / f
                if candidate.is_file():
                    resolved.append(str(candidate.resolve()))
                    break
        c["frames"] = resolved


def _fill_matrix(path: Path, matrix: dict) -> None:
    wb = load_workbook(path)
    ws = wb["Matrix"]
    ids, rows = _matrix_layout(ws)
    by_id = {p["id"]: p for p in matrix["parameters"]}
    for r, pid in rows:
        p = by_id.get(pid)
        if not p:
            raise ValueError(f"matrix missing parameter {pid}")
        for i, cid in enumerate(ids):
            value = p["labels"].get(cid)
            if not value:
                raise ValueError(f"matrix missing {pid}/{cid}")
            ws.cell(r, MATRIX_FIRST_COL + i, value)
    wb.save(path)


def _fill_creatives(path: Path, matrix: dict) -> None:
    wb = load_workbook(path)
    ws = wb["Creatives"]
    by_id = {c["id"]: c for c in matrix["creatives"]}
    for r in range(CREATIVE_FIRST_ROW, CREATIVE_LAST_ROW + 1):
        cid = _label(ws.cell(r, 1).value)
        c = by_id.get(cid)
        if not c:
            continue
        ws.cell(r, 2, c.get("brand", ""))
        ws.cell(r, 3, c.get("format", ""))
        ws.cell(r, 4, c.get("platform", ""))
        ws.cell(r, 5, c.get("placement", ""))
        ws.cell(r, 6, c.get("product_match", ""))
        ws.cell(r, 7, c.get("date_seen", ""))
        ws.cell(r, 9, c.get("why_selected", ""))
        if c.get("url"):
            cell = ws.cell(r, 8)
            cell.value = "Open ad ↗"
            cell.hyperlink = c["url"]
    wb.save(path)


def fill_sheet2(path: Path, insights: list[dict], actions: list[dict]) -> None:
    """Replace the rule-generated insight and action rows."""
    wb = load_workbook(path)
    ws = wb["All insights"]
    for r in range(2, max(ws.max_row, 60) + 1):
        for c in range(1, 6):
            ws.cell(r, c, None)
    for i, item in enumerate(insights, 2):
        for c, key in enumerate(("gate", "insight", "ads", "kind", "rule"), 1):
            ws.cell(i, c, item.get(key) or "")
    a = wb["Actionables"]
    for r in range(5, max(a.max_row, 25) + 1):
        for c in range(1, 20):
            a.cell(r, c, None)
    for i, item in enumerate(actions, 5):
        values = [item["num"], item["priority"], item["type"], item["gate"],
                  item["action"], item["why"], item["applies_to"], item["impact"],
                  item["effort"], item["ice_impact"], item["ice_confidence"],
                  item["ice_ease"], item["ice_score"], item["rank"], item["bucket"],
                  item["kpi"], item["test_hypothesis"], item["owner"], item["status"]]
        for c, value in enumerate(values, 1):
            a.cell(i, c, value)
    if a.max_row > 4 + len(actions):
        a.delete_rows(5 + len(actions), a.max_row - (4 + len(actions)))
    if ws.max_row > 1 + len(insights):
        ws.delete_rows(2 + len(insights), ws.max_row - (1 + len(insights)))
    wb.save(path)


def add_matrix_links(path: Path, matrix: dict) -> None:
    """Make each creative ID in the Matrix header clickable."""
    wb = load_workbook(path)
    ws = wb["Matrix"]
    by_id = {c["id"]: c for c in matrix["creatives"]}
    for i in range(len(matrix["creatives"])):
        cell = ws.cell(6, MATRIX_FIRST_COL + i)
        cid = str(cell.value or "").split("\n")[0].strip()
        c = by_id.get(cid)
        if c and c.get("url"):
            cell.hyperlink = c["url"]
            cell.font = Font(name="Aptos", size=8, bold=True, color="1D6286", underline="single")
            cell.comment = Comment("Open the original ad", "PinCon")
    if "Evidence" in wb.sheetnames:
        ews = wb["Evidence"]
        for i, c in enumerate(matrix["creatives"]):
            cell = ews.cell(4, 5 + i)
            if c.get("url"):
                cell.hyperlink = c["url"]
                cell.font = Font(name="Aptos", size=8, bold=True, color="1D6286", underline="single")
                cell.comment = Comment("Open the original ad", "PinCon")
    wb.save(path)


def add_frames_sheet(path: Path, matrix: dict) -> None:
    """Add the saved analysis frames beside each ad's source link."""
    wb = load_workbook(path)
    if "Ad frames" in wb.sheetnames:
        del wb["Ad frames"]
    ws = wb.create_sheet("Ad frames", 5)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "0E6B73"
    headers = ["Creative", "Brand", "Format", "Open ad", "Frame 1", "Frame 2", "Frame 3", "Frame 4"]
    ws.merge_cells("A1:H1")
    ws["A1"] = "Saved frames used in the ad-level analysis"
    ws["A1"].font = Font(name="Aptos Display", size=16, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="173B4A")
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 30
    ws.merge_cells("A2:H2")
    ws["A2"] = "Each frame is a saved screenshot from the run. Hover a frame for its file name. Not a performance ranking."
    ws["A2"].font = Font(name="Aptos", size=9, italic=True, color="34444F")
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 26
    for c, h in enumerate(headers, 1):
        cell = ws.cell(3, c, h)
        cell.font = Font(name="Aptos", size=9, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="173B4A")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[3].height = 28
    for i, c in enumerate(matrix["creatives"], 4):
        ws.cell(i, 1, c["id"]).font = Font(name="Aptos", size=9, bold=True, color="173B4A")
        ws.cell(i, 2, c.get("brand", ""))
        ws.cell(i, 3, c.get("format", ""))
        link = ws.cell(i, 4, "Open ad ↗")
        if c.get("url"):
            link.hyperlink = c["url"]
            link.font = Font(name="Aptos", size=9, color="1D6286", underline="single")
        for j, f in enumerate((c.get("frames") or [])[:4]):
            p = Path(f)
            if not p.is_file():
                continue
            img = XLImage(str(p))
            img.width, img.height = 96, 120
            ws.add_image(img, f"{chr(69 + j)}{i}")
            ws.cell(i, 5 + j).comment = Comment(p.name, "PinCon")
        ws.row_dimensions[i].height = 96
    for col, width in {"A": 10, "B": 14, "C": 8, "D": 14,
                       "E": 15, "F": 15, "G": 15, "H": 15}.items():
        ws.column_dimensions[col].width = width
    ws.freeze_panes = "A4"
    wb.save(path)


def update_stage_scores(path: Path, matrix: dict) -> None:
    """Refresh Sheet 2 Stage scores from the same engine used for insights."""
    from v21_rules import Engine, PARAMS
    e = Engine(matrix)
    brands = [matrix["brand"]] + [b for b in dict.fromkeys(c["brand"] for c in matrix["creatives"])
                                  if b != matrix["brand"]]
    wb = load_workbook(path)
    ws = wb["Stage scores"]
    for col in range(2, 9):
        ws.cell(1, col).value = None
    for col, brand in enumerate(brands, 2):
        ws.cell(1, col).value = brand
    ws.cell(1, 6).value = "Rivals"
    ws.cell(1, 7).value = f"{matrix['brand']} vs rivals"
    gates = []
    for p in PARAMS.values():
        if p["type"] == "Quality" and p["gate"] not in gates:
            gates.append(p["gate"])
    for row, gate in enumerate(gates, 2):
        for col, brand in enumerate(brands, 2):
            ws.cell(row, col).value = e.gate_pct(gate, [c["id"] for c in matrix["creatives"] if c["brand"] == brand])
        ws.cell(row, 6).value = e.gate_pct(gate, e.rivals)
        f, r = e.gate_pct(gate, e.focal), e.gate_pct(gate, e.rivals)
        ws.cell(row, 7).value = (f - r) if f is not None and r is not None else None
        for col in range(2 + len(brands), 6):
            ws.cell(row, col).value = None
    wb.save(path)


def build(sheet1_template: Path, sheet2_template: Path, matrix: dict,
          out1: Path, out2: Path) -> dict:
    out1.parent.mkdir(parents=True, exist_ok=True)
    out2.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sheet1_template, out1)
    shutil.copy2(sheet2_template, out2)
    _fill_matrix(out1, matrix)
    _fill_creatives(out1, matrix)
    add_matrix_links(out1, matrix)
    add_frames_sheet(out1, matrix)
    _fill_matrix(out2, matrix)
    add_matrix_links(out2, matrix)
    return {
        "out1": str(out1), "out2": str(out2),
        "matrix_fingerprint": _fingerprint(matrix),
    }


def _matrix_from_ws(ws) -> dict:
    ids, rows = _matrix_layout(ws)
    return {pid: {ids[i]: _label(ws.cell(r, MATRIX_FIRST_COL + i).value)
                  for i in range(len(ids))} for r, pid in rows}


def qc(out1: Path, out2: Path, matrix: dict, *, memo: Path | None = None,
       template_matrix: dict | None = None, expected_insights: list[dict] | None = None,
       expected_actions: list[dict] | None = None) -> dict:
    issues, warnings = [], []
    wb1 = load_workbook(out1, data_only=False)
    wb2 = load_workbook(out2, data_only=False)
    if wb1.sheetnames != S1_TABS:
        issues.append(f"Sheet 1 tabs: {wb1.sheetnames}")
    if wb2.sheetnames != S2_TABS:
        issues.append(f"Sheet 2 tabs: {wb2.sheetnames}")
    if "Matrix" not in wb1.sheetnames or "Matrix" not in wb2.sheetnames:
        return {"passed": False, "issues": issues, "warnings": warnings}
    # Delivered files must carry cached formula results, not only formulas.
    wb1v, wb2v = load_workbook(out1, data_only=True), load_workbook(out2, data_only=True)
    for wb, name, cells in (
        (wb1v, "Sheet 1", [("Scorecard", "O6"), ("Scorecard", "R6"), ("Scorecard", "T6")]),
        (wb2v, "Sheet 2", [("Stage scores", "B2"), ("Stage scores", "B4")]),
    ):
        for sheet, cell in cells:
            if sheet in wb.sheetnames and wb[sheet][cell].value is None:
                issues.append(f"{name} {sheet}!{cell} has no cached value")
    m1 = _matrix_from_ws(wb1["Matrix"])
    m2 = _matrix_from_ws(wb2["Matrix"])
    ids = [c["id"] for c in matrix["creatives"]]
    pids = [p["id"] for p in matrix["parameters"]]
    if len(pids) != 69:
        issues.append(f"parameter count {len(pids)}, expected 69")
    if len(ids) != 12:
        issues.append(f"creative count {len(ids)}, expected 12")
    for pid in pids:
        for cid in ids:
            want = matrix["parameters"][next(i for i, p in enumerate(matrix["parameters"]) if p["id"] == pid)]["labels"].get(cid, "")
            if not want:
                issues.append(f"input missing {pid}/{cid}")
            for name, sheet in (("Sheet 1", m1), ("Sheet 2", m2)):
                if sheet.get(pid, {}).get(cid) != want:
                    issues.append(f"{name} {pid}/{cid}: {sheet.get(pid, {}).get(cid)!r} != {want!r}")
    for sheet, name in ((m1, "Sheet 1"), (m2, "Sheet 2")):
        blanks = [(pid, cid) for pid in pids for cid in ids if not sheet.get(pid, {}).get(cid)]
        if blanks:
            issues.append(f"{name} matrix blanks: {len(blanks)}")
    if m1 != m2:
        issues.append("Sheet 1 and Sheet 2 Matrix labels differ")
    matrix_formulas = sum(1 for ws in (wb1["Matrix"], wb2["Matrix"]) for row in ws.iter_rows()
                          for c in row if c.data_type == "f")
    if matrix_formulas:
        warnings.append(f"{matrix_formulas} formula cells in Matrix; expected labels, not formulas")
    # Formula presence in the score layers.
    formula_total = 0
    for wb, name in ((wb1, "Sheet 1"), (wb2, "Sheet 2")):
        count = sum(1 for ws in wb for row in ws.iter_rows() for c in row if c.data_type == "f")
        formula_total += count
        if count < 100:
            issues.append(f"{name} has only {count} formula cells; expected formula-driven score layers")
    # Error literals, not text that starts with '#'.
    bad = []
    for wb, name in ((wb1, "Sheet 1"), (wb2, "Sheet 2")):
        for ws in wb:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value in ("#REF!", "#VALUE!", "#NAME?", "#DIV/0!", "#N/A", "#NUM!"):
                        bad.append(f"{name}/{ws.title}!{c.coordinate}")
    if bad:
        issues.append(f"formula errors: {', '.join(bad[:10])}")
    ad_frames = 0
    if "Ad frames" in wb1.sheetnames:
        fws = wb1["Ad frames"]
        ad_frames = len(fws._images)
        frame_links = sum(1 for r in range(4, 16) if fws.cell(r, 4).hyperlink)
        if ad_frames < 12:
            issues.append(f"Ad frames has {ad_frames} images, expected at least 12")
        if frame_links != 12:
            issues.append(f"Ad frames has {frame_links} source links, expected 12")
    header_links = sum(1 for c in range(MATRIX_FIRST_COL, MATRIX_LAST_COL + 1)
                       if wb1["Matrix"].cell(6, c).hyperlink)
    if header_links != 12:
        issues.append(f"Matrix has {header_links} creative links, expected 12")
    evidence_links = 0
    if "Evidence" in wb1.sheetnames:
        evidence_links = sum(1 for c in range(5, 17) if wb1["Evidence"].cell(4, c).hyperlink)
        if evidence_links != 12:
            issues.append(f"Evidence has {evidence_links} creative links, expected 12")
    if "All insights" in wb2.sheetnames:
        n = wb2["All insights"].max_row - 1
        if n < 40:
            issues.append(f"Sheet 2 has {n} insight rows, expected 45")
        if expected_insights is not None:
            if n != len(expected_insights):
                issues.append(f"Sheet 2 insight rows {n}, expected {len(expected_insights)}")
            for i, item in enumerate(expected_insights, 2):
                got = wb2["All insights"].cell(i, 5).value
                if got != item["rule"]:
                    issues.append(f"Sheet 2 insight {i} rule {got!r} != {item['rule']!r}")
    if "Actionables" in wb2.sheetnames:
        n = wb2["Actionables"].max_row - 4
        if n < 15:
            issues.append(f"Sheet 2 has {n} action rows, expected at least 15")
        if expected_actions is not None:
            if n != len(expected_actions):
                issues.append(f"Sheet 2 action rows {n}, expected {len(expected_actions)}")
            for i, item in enumerate(expected_actions, 5):
                if wb2["Actionables"].cell(i, 1).value != item["num"]:
                    issues.append(f"Sheet 2 action {i} number mismatch")
    if memo and not Path(memo).is_file():
        warnings.append(f"memo not found: {memo}")
    if template_matrix is not None and _fingerprint(template_matrix) != _fingerprint(matrix):
        warnings.append("Matrix differs from the template Matrix: Sheet 2 insights/actions may be stale")
    result = {
        "passed": not issues, "issues": issues, "warnings": warnings,
        "checked": {"parameters": len(pids), "creatives": len(ids),
                    "formula_cells": formula_total,
                    "matrix_formula_cells": matrix_formulas,
                    "ad_frame_images": ad_frames,
                    "evidence_links": evidence_links,
                    "insights": (wb2["All insights"].max_row - 1) if "All insights" in wb2.sheetnames else 0,
                    "actions": (wb2["Actionables"].max_row - 4) if "Actionables" in wb2.sheetnames else 0},
        "matrix_fingerprint": _fingerprint(matrix),
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_ext = sub.add_parser("extract")
    p_ext.add_argument("sheet1", type=Path)
    p_ext.add_argument("out", type=Path)
    p_build = sub.add_parser("build")
    p_build.add_argument("sheet1_template", type=Path)
    p_build.add_argument("sheet2_template", type=Path)
    p_build.add_argument("matrix", type=Path)
    p_build.add_argument("out1", type=Path)
    p_build.add_argument("out2", type=Path)
    p_build.add_argument("--creatives", type=Path)
    p_build.add_argument("--run-dir", type=Path, default=Path.cwd())
    p_qc = sub.add_parser("qc")
    p_qc.add_argument("out1", type=Path)
    p_qc.add_argument("out2", type=Path)
    p_qc.add_argument("matrix", type=Path)
    p_qc.add_argument("--memo", type=Path)
    p_qc.add_argument("--template-matrix", type=Path)
    p_qc.add_argument("--write", type=Path)
    args = parser.parse_args()
    if args.cmd == "extract":
        extract(args.sheet1, args.out)
    elif args.cmd == "build":
        matrix = json.loads(args.matrix.read_text(encoding="utf-8"))
        if args.creatives:
            attach_frames(matrix, args.creatives, args.run_dir)
        print(build(args.sheet1_template, args.sheet2_template, matrix, args.out1, args.out2))
    else:
        matrix = json.loads(args.matrix.read_text(encoding="utf-8"))
        template = json.loads(args.template_matrix.read_text(encoding="utf-8")) if args.template_matrix else None
        result = qc(args.out1, args.out2, matrix, memo=args.memo, template_matrix=template)
        if args.write:
            args.write.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for w in result["warnings"]:
            print("WARN", w)
        for i in result["issues"]:
            print("ISSUE", i)
        print(f"{len(result['issues'])} issues; {len(result['warnings'])} warnings")
        sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
