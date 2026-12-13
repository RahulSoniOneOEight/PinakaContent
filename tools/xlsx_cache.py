"""Inject cached formula results into a delivered XLSX without removing formulas.

openpyxl can write formulas but not their cached values. Excel recalculates on
open; previewers and `data_only=True` see blanks. This post-processor calculates
the workbook and writes the cached value into each formula cell's XML.
"""
from __future__ import annotations

import math
import re
import shutil
import zipfile
from pathlib import Path

from lxml import etree

from xlsx_calc import calculate_values

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
Q = lambda tag: f"{{{NS}}}{tag}"


def _sheet_paths(zf: zipfile.ZipFile) -> dict[str, str]:
    wb = etree.fromstring(zf.read("xl/workbook.xml"))
    rels = etree.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    targets = {
        rel.get("Id"): rel.get("Target")
        for rel in rels.findall(f"{{{PKG_REL_NS}}}Relationship")
    }
    out = {}
    for sheet in wb.find(f"{{{NS}}}sheets"):
        name = sheet.get("name")
        rid = sheet.get(f"{{{REL_NS}}}id")
        target = targets.get(rid, "")
        if target.startswith("/"):
            target = target.lstrip("/")
        elif not target.startswith("xl/"):
            target = "xl/" + target
        out[name] = target
    return out


ERRORS = {"#NULL!", "#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A", "#GETTING_DATA"}


def _cell_value(value):
    if isinstance(value, bool):
        return ("b", "1" if value else "0")
    if isinstance(value, (int, float)):
        if not math.isfinite(float(value)):
            return (None, None)
        return (None, repr(value))
    if isinstance(value, str):
        return ("e", value) if value in ERRORS else ("str", value)
    return (None, None)


def inject(src: Path, dst: Path) -> dict:
    """Calculate `src`, copy it to `dst`, and add cached results to formula cells."""
    src, dst = Path(src), Path(dst)
    values = calculate_values(src)
    shutil.copy2(src, dst)
    tmp = dst.with_suffix(".cache.tmp")
    filled = 0
    skipped = 0
    with zipfile.ZipFile(src) as zin:
        paths = _sheet_paths(zin)
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                sheet_name = next((n for n, p in paths.items() if p == item.filename), None)
                if sheet_name and item.filename.startswith("xl/worksheets/"):
                    root = etree.fromstring(data)
                    for c in root.iter(Q("c")):
                        f = c.find(Q("f"))
                        if f is None:
                            continue
                        ref = c.get("r")
                        if not ref:
                            continue
                        key = (sheet_name.upper(), ref.replace("$", ""))
                        if key not in values:
                            continue
                        value = values[key]
                        old = c.find(Q("v"))
                        if old is not None:
                            c.remove(old)
                        t, text = _cell_value(value)
                        if text is None:
                            skipped += 1
                            continue
                        if t:
                            c.set("t", t)
                        else:
                            c.attrib.pop("t", None)
                        v = etree.SubElement(c, Q("v"))
                        v.text = text
                        filled += 1
                    data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                zout.writestr(item, data)
    tmp.replace(dst)
    return {"filled": filled, "skipped": skipped, "dst": str(dst)}


if __name__ == "__main__":
    import sys
    print(inject(Path(sys.argv[1]), Path(sys.argv[2])))
