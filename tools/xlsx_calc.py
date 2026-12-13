"""Headless recalculation for the v2.1 workbooks.

The delivered workbooks keep their formulas. The deck stage needs values, so it
calculates a throw-away copy and writes the results over the formulas there.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

os.environ.setdefault("TQDM_DISABLE", "1")

import formulas
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


KEY_RE = re.compile(r"^'\[(?P<book>[^\]]+)\](?P<sheet>[^']+)'!(?P<cell>\$?[A-Z]+\$?\d+)$")


def _scalar(value):
    """Pull one scalar out of a formulas Ranges / numpy result."""
    try:
        if hasattr(value, "value") and not isinstance(value, (str, bytes)):
            value = value.value
        if hasattr(value, "flat") and not isinstance(value, (str, bytes)):
            flat = list(value.flat)
            value = flat[0] if flat else None
        while isinstance(value, (list, tuple)) and len(value) == 1:
            value = value[0]
        if hasattr(value, "item") and not isinstance(value, (str, bytes)):
            value = value.item()
    except Exception:
        return None
    return value


def calculate_values(src: Path) -> dict[tuple[str, str], object]:
    """Return calculated values keyed by (sheet, cell), without saving."""
    src = Path(src)
    model = formulas.ExcelModel().loads(str(src)).finish()
    solution = model.calculate()
    values: dict[tuple[str, str], object] = {}
    for key, result in solution.items():
        m = KEY_RE.match(str(key))
        if not m:
            continue
        sheet = m.group("sheet").upper()
        cell = m.group("cell").replace("$", "")
        value = _scalar(result)
        if isinstance(value, bool):
            values[(sheet, cell)] = value
        elif isinstance(value, (int, float)):
            values[(sheet, cell)] = value
        elif isinstance(value, str):
            values[(sheet, cell)] = value
        elif value is None:
            values[(sheet, cell)] = None
        else:
            values[(sheet, cell)] = value
    return values


def calculate_copy(src: Path, dst: Path) -> dict:
    """Calculate `src` and save a values-only copy to `dst`."""
    src, dst = Path(src), Path(dst)
    values = calculate_values(src)
    wb = load_workbook(src)
    filled = 0
    missing = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if not (isinstance(cell.value, str) and cell.value.startswith("=")):
                    continue
                value = values.get((ws.title.upper(), cell.coordinate))
                if value is None and (ws.title.upper(), cell.coordinate) not in values:
                    missing += 1
                    continue
                cell.value = value
                filled += 1
    wb.calculation.fullCalcOnLoad = True
    wb.save(dst)
    return {"filled": filled, "missing": missing, "cells": len(values), "dst": str(dst)}
