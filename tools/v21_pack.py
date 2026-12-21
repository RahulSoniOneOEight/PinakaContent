"""Vertical packs: the layer that lets one 69-parameter spine serve many categories.

The core codebook (parameter definitions) never changes. A vertical pack supplies
the option vocabulary for the six category-bound parameters, declares which
product types it fits, and can mark a parameter as not applicable to the category.

A run pins its pack in the matrix (``"pack": "coffee-1.0"``) or in
``v21_config.json``. Runs without a pack keep the beauty vocabulary, so old
results stay reproducible.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOW = ROOT / "knowledge" / "v21"
VERTICALS = KNOW / "verticals"
CLIENTS = KNOW / "clients"
CLIENT_CAP = 5

DEFAULT_PACK = "beauty-1.0"


class Pack:
    """One resolved pack: options, applicability and fit metadata."""

    def __init__(self, data, path=None):
        self.data = data
        self.path = path
        self.id = data["pack_id"]
        self.version = data.get("version", "1.0")
        self.fits = data.get("fits", {})
        self.options = {pid: v["options"] for pid, v in (data.get("parameters") or {}).items()
                        if v.get("status") != "not_applicable"}
        self.not_applicable = {pid for pid, v in (data.get("parameters") or {}).items()
                               if v.get("status") == "not_applicable"}
        self.relabel = {}
        for pid, v in (data.get("parameters") or {}).items():
            for old, new in (v.get("relabel") or {}).items():
                if old in self.relabel and self.relabel[old] != new:
                    raise ValueError(f"{pid}: conflicting explicit relabel for {old!r}")
                self.relabel[old] = new

    # -- engine ---------------------------------------------------------
    def engine_options(self, base):
        """Base options (core/beauty) with this pack's option sets on top."""
        merged = dict(base)
        for pid, opts in self.options.items():
            merged[pid] = [{"id": pid, "option": o["option"], "explainer": o.get("explainer", ""),
                            "score": o.get("score", "–")} for o in opts]
        return merged

    # -- reporting ------------------------------------------------------
    def describe(self):
        return {"pack": self.id, "version": self.version,
                "not_applicable": sorted(self.not_applicable),
                "overrides": sorted(set(self.options) | set(self.not_applicable))}


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load(pack_id=DEFAULT_PACK, verticals=VERTICALS):
    path = Path(verticals) / f"{pack_id}.json"
    if not path.is_file():
        raise FileNotFoundError(f"pack not found: {pack_id} ({path})")
    return Pack(_read(path), path)


def available(verticals=VERTICALS):
    return sorted(p.stem for p in Path(verticals).glob("*.json"))


def select(brief, verticals=VERTICALS, threshold=0.5):
    """Deterministic pack choice from brief.json. Returns (pack_id, basis, score).

    Exact product_type wins; a keyword hit is low confidence; an explicit exclude
    blocks the pack. Nothing above the threshold means the run needs a new pack.
    """
    product = str(brief.get("product_type") or brief.get("product") or "").strip().lower()
    scored = []
    for pack_id in available(verticals):
        pack = load(pack_id, verticals)
        fits = pack.fits or {}
        types = [t.lower() for t in fits.get("product_types", [])]
        excludes = [t.lower() for t in fits.get("excludes", [])]
        if any(x and x in product for x in excludes):
            continue
        if product in types:
            scored.append((1.0, pack_id))
        elif any(t in product or product in t for t in types):
            scored.append((0.75, pack_id))
        elif any(w in product for w in fits.get("keywords", [])):
            scored.append((0.5, pack_id))
    if not scored:
        return None, "new_vertical_required", 0.0
    score, pack_id = max(scored)
    if score < threshold:
        return None, "new_vertical_required", score
    basis = "exact_product_type" if score == 1.0 else "approved_exception"
    return pack_id, basis, score


def flags_for_brief(brief, pack):
    """Which parameters the brief itself suggests are a poor fit for this pack."""
    product = str(brief.get("product_type") or brief.get("product") or "").lower()
    out = {}
    for pid, spec in (pack.data.get("parameters") or {}).items():
        app = spec.get("applicability") or {}
        excludes = [x.lower() for x in app.get("excludes_product_types", [])]
        requires = [x.lower() for x in app.get("requires_product_attributes", [])]
        if excludes and any(x in product for x in excludes):
            out[pid] = "LIKELY_INAPPLICABLE"
        elif requires and not any(x in product for x in requires):
            out[pid] = "LIKELY_INAPPLICABLE"
        else:
            out.setdefault(pid, "OK")
    return out


# ------------------------------------------------------------ workbook display

def apply_to_workbook(wb, pack):
    """Rewrite the codebook tabs so they show this pack's vocabulary."""
    changed = 0
    for name in ("Options", "Codebook"):
        if name not in wb.sheetnames:
            continue
        ws = wb[name]
        header = None
        for row in range(1, 12):
            values = [str(ws.cell(row, c).value or "") for c in range(1, 9)]
            if "Option" in values or "ID" in values:
                header = row
                break
        if header is None:
            continue
        cols = {str(ws.cell(header, c).value or "").strip(): c for c in range(1, 9)}
        id_col = cols.get("ID")
        key_col = cols.get("Key")
        opt_col = cols.get("Option")
        exp_col = cols.get("Explainer")
        score_col = cols.get("Score")
        if not (id_col and opt_col):
            continue
        rows_by_pid = {}
        for row in range(header + 1, ws.max_row + 1):
            pid = str(ws.cell(row, id_col).value or "").strip()
            if pid:
                rows_by_pid.setdefault(pid, []).append(row)
        name_col = cols.get("Parameter")
        for pid, rows in rows_by_pid.items():
            if pid in pack.not_applicable:
                display = (pack.data.get("parameters", {}).get(pid, {}) or {}).get("display_name") or "Not applicable in this pack"
                for i, row in enumerate(rows):
                    if name_col:
                        ws.cell(row, name_col).value = display if i == 0 else None
                    if key_col:
                        ws.cell(row, key_col).value = f"{pid}|n/a (not in pack)" if i == 0 else None
                    ws.cell(row, opt_col).value = "n/a (not in pack)" if i == 0 else None
                    if exp_col:
                        ws.cell(row, exp_col).value = "excluded from scores for this category" if i == 0 else None
                    if score_col:
                        ws.cell(row, score_col).value = None
                changed += 1
                continue
            opts = pack.options.get(pid)
            if not opts:
                continue
            for row, opt in zip(rows, opts):
                ws.cell(row, opt_col).value = opt["option"]
                if key_col:
                    ws.cell(row, key_col).value = f"{pid}|{opt['option']}"
                if exp_col:
                    ws.cell(row, exp_col).value = opt.get("explainer")
                if score_col:
                    ws.cell(row, score_col).value = opt.get("score")
            for row in rows[len(opts):]:
                if key_col:
                    ws.cell(row, key_col).value = None
                ws.cell(row, opt_col).value = None
                if exp_col:
                    ws.cell(row, exp_col).value = None
                if score_col:
                    ws.cell(row, score_col).value = None
            changed += 1
    # Only *explicitly authored* mappings may change a quoted template label.
    # Option position is not semantic: reordering a pack must not alter a proxy.
    if pack.relabel:
        ordered = sorted(pack.relabel.items(), key=lambda kv: len(kv[0]), reverse=True)
        for sheet in wb.worksheets:
            if sheet.title in ("Matrix", "Evidence", "Creatives", "Ad frames"):
                continue  # original ad evidence is not template vocabulary
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.data_type != "f" and sheet.title not in ("Persuasion levers", "Framework"):
                        continue
                    if isinstance(cell.value, str) and any(old in cell.value for old, _ in ordered):
                        text = cell.value
                        for old, new in ordered:
                            # Don't replace substrings inside a different word.
                            text = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)",
                                          lambda _: new, text)
                        cell.value = text
                        changed += 1

    # Advice text copied from the template still names the old category words.
    neutral = {
        "'dermatologically tested'": "a certification or test result",
        "on skin within the first 2 s": "in use within the first 2 s",
        "weekly self-care / daily routine": "daily routine",
        "a dermat or celebrity messenger": "a category expert or celebrity messenger",
        "close-up of tan line / blackheads": "close-up of the named problem",
    }
    if pack.id != DEFAULT_PACK:
        # Universal explainers carried beauty examples in the frozen template;
        # neutralise the wording for other categories without touching labels.
        neutral.update({
            "mature skin, parents": "mature adults, parents",
            "names the skin problem": "names the problem or pain",
            "'for oily skin…'": "'for the target user…'",
            "applied on skin": "shown in use",
            "shown on skin": "shown in use",
            "skin looks better": "visible benefit",
            "skin acting up": "the problem acting up",
            "%, hours, SPF": "%, hours, a measured claim",
            "skin concern": "need",
        })
    neutral_sheets = ("Parameters", "Options", "How to assess", "Codebook", "Scorecard",
                      "Fix list", "Persuasion levers", "Framework", "Landscape")
    for sheet in wb.worksheets:
        if sheet.title not in neutral_sheets:
            continue
        for row in sheet.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and any(a in cell.value for a in neutral):
                    text = cell.value
                    for a, b in neutral.items():
                        text = text.replace(a, b)
                    cell.value = text
                    changed += 1

    # Rename the old parameter name wherever the workbook still prints it
    # (Matrix, Scores, Evidence references).
    from v21_rules import PARAMS
    for pid in pack.not_applicable:
        old_name = PARAMS.get(pid, {}).get("name")
        display = (pack.data.get("parameters", {}).get(pid, {}) or {}).get("display_name") or "Not applicable in this pack"
        if not old_name or old_name == display:
            continue
        for sheet in wb.worksheets:
            for row in sheet.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and old_name in cell.value:
                        cell.value = cell.value.replace(old_name, display)
                        changed += 1
    # The Parameters tab carries the option list as one text cell.
    if "Parameters" in wb.sheetnames:
        ws = wb["Parameters"]
        for row in range(4, ws.max_row + 1):
            pid = str(ws.cell(row, 2).value or "").strip()
            if pid in pack.not_applicable:
                display = (pack.data.get("parameters", {}).get(pid, {}) or {}).get("display_name") or "Not applicable in this pack"
                ws.cell(row, 3).value = display
                ws.cell(row, 4).value = "Not applicable in this pack — excluded from coding and scores."
                ws.cell(row, 8).value = "n/a (not in pack) — excluded from scores for this category."
                ws.cell(row, 9).value = "Skip: this parameter is excluded for this category."
                ws.cell(row, 10).value = "–"
                ws.cell(row, 11).value = "–"
                changed += 1
            elif pid in pack.options:
                ws.cell(row, 8).value = "\n".join(
                    f"{o['option']} — {o['explainer']}" if o.get("explainer") else o["option"]
                    for o in pack.options[pid])
                changed += 1
    return changed


def align_matrix_validation(wb, pack):
    """Make each Matrix dropdown span only the resolved options, or the n/a item."""
    if "Matrix" not in wb or "Codebook" not in wb:
        return 0
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.utils.cell import range_boundaries
    ws, codebook = wb["Matrix"], wb["Codebook"]
    rows = {}
    for row in range(5, codebook.max_row + 1):
        pid = codebook.cell(row, 2).value
        if pid:
            rows.setdefault(str(pid), []).append(row)
    edited = 0
    handled = set()
    for dv in list(ws.data_validations.dataValidation):
        ranges = list(dv.sqref.ranges)
        if len(ranges) != 1:
            continue
        first_col, first_row, last_col, last_row = range_boundaries(str(ranges[0]))
        if first_row != last_row:
            continue
        pid = ws.cell(first_row, 2).value
        if pid not in pack.options and pid not in pack.not_applicable:
            continue
        handled.add(pid)
        if pid in pack.not_applicable:
            dv.formula1 = '"n/a (not in pack)"'
            dv.allow_blank = False
        else:
            active = rows.get(pid, [])[:len(pack.options[pid])]
            if len(active) != len(pack.options[pid]) or active != list(range(active[0], active[-1] + 1)):
                raise ValueError(f"{pid}: codebook cannot support its dropdown")
            dv.formula1 = f"=Codebook!$F${active[0]}:$F${active[-1]}"
        edited += 1
    # A dynamically constructed Matrix has no validations to repair.
    for pid in (set(pack.options) | pack.not_applicable) - handled:
        row = next((r for r in range(8, ws.max_row + 1) if ws.cell(r, 2).value == pid), None)
        if row is None:
            continue
        if pid in pack.not_applicable:
            formula = '"n/a (not in pack)"'
        else:
            active = rows.get(pid, [])[:len(pack.options[pid])]
            if len(active) != len(pack.options[pid]):
                raise ValueError(f"{pid}: codebook cannot support its dropdown")
            formula = f"=Codebook!$F${active[0]}:$F${active[-1]}"
        first_col = 6
        last_col = max((c.column for c in ws[6] if c.value), default=5)
        if last_col < first_col:
            continue
        from openpyxl.utils import get_column_letter
        dv = DataValidation(type="list", formula1=formula, allow_blank=False)
        ws.add_data_validation(dv)
        dv.add(f"{get_column_letter(first_col)}{row}:{get_column_letter(last_col)}{row}")
        edited += 1
    return edited


def apply_to_lookup_tabs(wb, pack):
    """Rewrite the option rows the counting tabs read (Landscape, CEP map)."""
    from v21_rules import PARAMS
    changed = 0
    if "Landscape" in wb.sheetnames:
        ws = wb["Landscape"]
        rows_by_name = {}
        for row in range(5, ws.max_row + 1):
            name = str(ws.cell(row, 2).value or "").strip()
            if name:
                rows_by_name.setdefault(name, []).append(row)
        for pid, opts in pack.options.items():
            name = PARAMS.get(pid, {}).get("name")
            rows = rows_by_name.get(name or "", [])
            if not rows:
                continue
            for row, opt in zip(rows, opts):
                ws.cell(row, 3).value = opt["option"]
                ws.cell(row, 4).value = opt.get("explainer")
            for row in rows[len(opts):]:
                ws.cell(row, 3).value = None
                ws.cell(row, 4).value = None
            changed += 1
        for pid in pack.not_applicable:
            name = PARAMS.get(pid, {}).get("name")
            display = (pack.data.get("parameters", {}).get(pid, {}) or {}).get("display_name")
            # The earlier rename may already have replaced the old name in this tab.
            for row in rows_by_name.get(name or "", []) + rows_by_name.get(display or "", []):
                # Clear the whole row: a blank option makes COUNTIF count blanks.
                for col in range(1, ws.max_column + 1):
                    ws.cell(row, col).value = None
                ws.row_dimensions[row].hidden = True
            changed += 1
    if "CEP map" in wb.sheetnames:
        ws = wb["CEP map"]
        opts = pack.options.get("STR-11") or []
        start = 6
        for i, opt in enumerate(opts):
            ws.cell(start + i, 1).value = opt["option"]
            ws.cell(start + i, 2).value = opt.get("explainer")
        for row in range(start + len(opts), start + 12):
            ws.cell(row, 1).value = None
            ws.cell(row, 2).value = None
        changed += 1
    return changed


# ------------------------------------------------------------- client codebook

def load_client(path):
    """A client codebook: the brand's own CEP moments and other narrow overrides."""
    return Pack(_read(path), Path(path))


def client_problems(client):
    """Structural rules a client codebook must satisfy before it can be pinned."""
    problems = []
    params = client.data.get("parameters") or {}
    if len(params) > CLIENT_CAP:
        problems.append(f"{len(params)} overrides, cap is {CLIENT_CAP}")
    for pid, spec in params.items():
        if not spec.get("justification") and spec.get("status") != "not_applicable":
            problems.append(f"{pid}: no justification")
        if spec.get("status") != "not_applicable" and not spec.get("options"):
            problems.append(f"{pid}: no options")
        labels = [o.get("option") for o in spec.get("options") or []]
        if labels and (any(not isinstance(label, str) or not label.strip() for label in labels)
                       or len(set(labels)) != len(labels)):
            problems.append(f"{pid}: empty or duplicate option label")
        if pid == "STR-11" and spec.get("status") != "not_applicable":
            if not (6 <= len(labels) <= 10):
                problems.append(f"STR-11: expected 6-10 CEP options, got {len(labels)}")
            elif len(labels) != 8 and not (spec.get("count_rationale") or "").strip():
                problems.append(
                    f"STR-11: {len(labels)} options differs from 8; a count_rationale is required")
    if "STR-11" not in params:
        problems.append("client codebook has no STR-11 (CEP) entry")
    for stage, rule in (client.data.get("job_fit") or {}).items():
        if stage not in ("Awareness", "Consideration", "Conversion", "Full funnel"):
            problems.append(f"job_fit: unknown stage {stage}")
        if not all(rule.get(k) for k in ("justification", "must_haves", "red_flags")):
            problems.append(f"job_fit/{stage}: needs justification, must_haves and red_flags")
    if not client.data.get("brief_hash") and not client.data.get("derived_from"):
        problems.append("not traceable to a brief")
    return problems


def resolve(vertical_id=DEFAULT_PACK, client_path=None, verticals=VERTICALS):
    """Core options + vertical pack + client codebook, client winning last."""
    vertical = load(vertical_id, verticals)
    if not client_path:
        return vertical, None
    client = load_client(client_path)
    problems = client_problems(client)
    if problems:
        raise ValueError("client codebook rejected: " + "; ".join(problems))
    merged = {**vertical.data.get("parameters", {}), **(client.data.get("parameters") or {})}
    data = {"pack_id": f"{vertical.id}+{client.id}", "version": vertical.version,
            "category": vertical.data.get("category", ""),
            "fits": vertical.data.get("fits", {}), "parameters": merged,
            "job_fit": {**vertical.data.get("job_fit", {}),
                        **client.data.get("job_fit", {})}}
    return Pack(data), client


def require_client(config, run_dir, parameter="STR-11"):
    """A run that declares a client codebook must actually have one."""
    path = config.get("client_pack")
    if not path:
        if config.get("pack") and config["pack"] != DEFAULT_PACK:
            raise ValueError("client codebook required for STR-11 when a non-default pack is pinned")
        return None
    target = Path(path)
    target = target if target.is_absolute() else (Path(run_dir) / target)
    if not target.is_file():
        raise FileNotFoundError(
            f"client codebook missing: {target}. Author it from the brief before the run: "
            f"python tools/v21_pack_author.py --brief <brief.json> --client-id <brand> "
            f"--params {parameter} --client-out {target}"
        )
    client = load_client(target)
    problems = client_problems(client)
    brief = Path(run_dir) / "brief.json"
    if brief.is_file() and client.data.get("brief_hash"):
        current = hashlib.sha256(brief.read_bytes()).hexdigest()[:16]
        if client.data["brief_hash"] != current:
            problems.append("brief hash differs from pinned client codebook")
    if problems:
        raise ValueError("client codebook rejected: " + "; ".join(problems))
    return target
