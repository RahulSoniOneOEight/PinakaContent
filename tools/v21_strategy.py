"""Evidence-aware strategy tabs shared by template and dynamic workbooks."""
from __future__ import annotations

import json
from pathlib import Path

from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


def load_assets(path, matrix):
    """Validate a *client-specific*, ad-sourced candidate inventory before building."""
    if not path:
        return None
    items = json.loads(Path(path).read_text(encoding="utf-8"))["assets"]
    if not isinstance(items, list) or not 1 <= len(items) <= 7:
        raise ValueError("brand_assets: expected 1–7 candidate assets")
    creatives = {c["id"]: c for c in matrix["creatives"]}
    names = set()
    for item in items:
        name = item.get("name")
        observed = item.get("observed_creatives")
        checked = item.get("checked_creatives")
        source = item.get("source_creative")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("brand_assets: names must be nonempty and unique")
        names.add(name)
        if not item.get("how") or not item.get("evidence"):
            raise ValueError(f"brand_assets: {name} needs how and evidence")
        if not isinstance(observed, list) or not observed or not isinstance(checked, list):
            raise ValueError(f"brand_assets: {name} needs observed_creatives and checked_creatives")
        if (len(set(observed)) != len(observed) or len(set(checked)) != len(checked)
                or not set(observed) <= set(checked) <= set(creatives)):
            raise ValueError(f"brand_assets: {name} has invalid creative IDs")
        if source not in observed or not creatives[source].get("url"):
            raise ValueError(f"brand_assets: {name} needs a linked observed source_creative")
    return items


def apply_cep(wb, matrix):
    """Counts stay live; absence/one-off usage never implies ownership or demand."""
    if "CEP map" not in wb:
        return
    ws = wb["CEP map"]
    ws["A1"] = "Category Entry Points — observations in this sample, not market ownership"
    headers = {str(c.value or "").strip(): c.column for c in ws[5]}
    owner = next((v for k, v in headers.items() if k in ("Current owner", "Most observed in sample")), None)
    status = next((v for k, v in headers.items() if k.endswith(" status") or k == "Focal observation"), None)
    priority = headers.get("Priority")
    size = headers.get("Size of moment") or headers.get("Size")
    fit = headers.get("Fit with need") or headers.get("Fit") or headers.get("Fit with mask")
    note = headers.get("Note")
    if not all((owner, status, priority, size, fit, note)):
        raise ValueError("CEP map: expected owner/status/size/fit/priority/note columns")
    ws.cell(5, owner, "Most observed in sample")
    ws.cell(5, status, "Focal observation")
    if str(ws.cell(5, fit).value or "").strip() == "Fit with mask":
        ws.cell(5, fit, "Fit with need")  # template wording
    brands = list(dict.fromkeys(c["brand"] for c in matrix["creatives"]))
    last = get_column_letter(2 + len(brands))
    repeated = (sum(c["brand"] == matrix["brand"] for c in matrix["creatives"]) >= 3
                and len(matrix["creatives"]) - sum(c["brand"] == matrix["brand"] for c in matrix["creatives"]) >= 3)
    for row in range(6, 14):
        moment = ws.cell(row, 1).value
        if not moment or moment == "Buying moment":
            continue
        c = f"C{row}"
        rivals = f"D{row}:{last}{row}"
        counts = f"C{row}:{last}{row}"
        ws.cell(row, owner, (
            f'=IF(SUM({counts})=0,"Not observed in sample",'
            f'IF(COUNTIF({counts},MAX({counts}))>1,"Shared in sample",'
            f'INDEX($C$5:${last}$5,MATCH(MAX({counts}),{counts},0))))'
        ))
        ws.cell(row, status, (
            f'=IF({c}=0,IF(SUM({rivals})=0,"Not observed","Rival observed"),'
            f'IF({c}>MAX({rivals}),"Focal observed most",'
            f'IF({c}=MAX({rivals}),"Shared in sample","Rival observed more")))'
        ))
        ws.cell(row, size, "Not assessed" if moment != "Not clear" else "n/a")
        ws.cell(row, fit, "Not assessed" if moment != "Not clear" else "n/a")
        if moment == "Not clear":
            ws.cell(row, priority, "Avoid")
        else:
            focal = (f'IF({c}>=2,"Repeated focal use — test",'
                     f'"Focal observed — validate")') if repeated else '"Focal observed — validate"'
            ws.cell(row, priority, (
                f'=IF(SUM({counts})=0,"Not observed — test relevance",'
                f'IF({c}=0,"Rival observed — validate",{focal}))'
            ))
        ws.cell(row, note, "Ad frequency ≠ moment size, brand fit or ownership.")


def apply_brand_assets(wb, matrix, assets):
    """Replace template cue types with sourced candidate assets; no invented zeros."""
    if "Brand assets" not in wb:
        return
    ws = wb["Brand assets"]
    brands = list(dict.fromkeys(c["brand"] for c in matrix["creatives"]))
    headers = {str(c.value or "").strip(): c.column for c in ws[5]}
    quadrant = next((v for k, v in headers.items() if "quadrant" in k.lower()), None)
    note = headers.get("Note")
    if not quadrant or not note:
        raise ValueError("Brand assets: expected quadrant and Note columns")
    for row in range(6, 13):
        for col in range(1, max(11, ws.max_column + 1)):
            cell = ws.cell(row, col)
            cell.value = None
            cell.hyperlink = None
        ws.row_dimensions[row].hidden = not (assets and row - 6 < len(assets))
    ws["A14"] = ("Candidate assets observed in the cited ads; recognition and uniqueness need a separate survey."
                 if assets else "No sourced client asset inventory. Generic REM-01 cue types are not distinctive assets.")
    if not assets:
        return
    creatives = {c["id"]: c for c in matrix["creatives"]}
    for row, item in enumerate(assets, 6):
        ws.cell(row, 1, item["name"])
        ws.cell(row, 2, item["how"])
        observed = set(item["observed_creatives"])
        checked = set(item["checked_creatives"])
        for col, brand in enumerate(brands, 3):
            ids = {c["id"] for c in matrix["creatives"] if c["brand"] == brand}
            ws.cell(row, col, len(ids & observed) if ids <= checked else None)
        # The template has four brand slots C:F. Keep G/H unfilled: no recall survey.
        ws.cell(row, quadrant, "Survey needed")
        source = item["source_creative"]
        cell = ws.cell(row, note, f"{source}: {item['evidence']} (candidate; recall untested)")
        cell.hyperlink = creatives[source]["url"]
        cell.font = Font(name="Aptos", size=9, color="1D6286", underline="single")
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(note)].width = max(
            ws.column_dimensions[get_column_letter(note)].width or 0, 64)
        ws.row_dimensions[row].height = 54


def apply_job_fit(wb, pack):
    """Stage guardrails come from the resolved vertical/client codebook, not a template."""
    if "Framework" not in wb or pack is None:  # preserve a legacy unpinned workbook
        return
    ws = wb["Framework"]
    stages = ("Awareness", "Consideration", "Conversion", "Full funnel")
    rules = pack.data.get("job_fit") if pack else None

    def _text(value, default):
        # Research may supply a list; Excel cells need a string.
        if isinstance(value, (list, tuple)):
            value = "; ".join(str(v).strip() for v in value if str(v).strip())
        return value or default

    for row, stage in enumerate(stages, 27):
        rule = (rules or {}).get(stage) or {}
        ws.cell(row, 1, stage)
        ws.cell(row, 2, _text(rule.get("audience"), "Not specified for this pack"))
        ws.cell(row, 3, _text(rule.get("readiness"), "Not specified for this pack"))
        ws.cell(row, 4, _text(rule.get("must_haves"), "Not specified — author stage guardrails"))
        ws.cell(row, 5, _text(rule.get("red_flags"), "Not specified — author stage guardrails"))
        for col in (4, 5):
            ws.cell(row, col).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[row].height = 68
    ws.column_dimensions["D"].width = max(ws.column_dimensions["D"].width or 0, 36)
    ws.column_dimensions["E"].width = max(ws.column_dimensions["E"].width or 0, 36)
    ws["A25"] = ("Compare ads within the same Funnel job. Must-haves are pack-specific "
                  "briefing guardrails, not performance claims or proof of impact.")
    ws["A25"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[25].height = 44


def apply_persuasion(wb, pack):
    """Do not infer repeat commitment from a client's unrelated CEP options."""
    if "Persuasion levers" not in wb or not pack or pack.id.startswith("beauty-"):
        return
    ws = wb["Persuasion levers"]
    for row in range(6, ws.max_row + 1):
        if ws.cell(row, 1).value != "Commitment":
            continue
        ws.cell(row, 2, "Not assessed: no coded repeat-commitment signal in this pack")
        for col in range(3, ws.max_column + 1):
            ws.cell(row, col).value = None
        break
