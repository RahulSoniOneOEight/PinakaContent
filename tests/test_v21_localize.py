"""Localising a v2.1 workbook pair to its own client must not leave the template's."""
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import v21_localize as loc  # noqa: E402

MATRIX = {
    "version": 1, "brand": "Blue Tokai Coffee Roasters", "product": "Coffee",
    "creatives": [
        {"id": "C0-12", "brand": "Blue Tokai Coffee Roasters", "format": "Image"},
        {"id": "C1-1", "brand": "Third Wave Coffee", "format": "Video"},
    ],
    "parameters": [],
}


def workbook_with(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    ws["B5"] = "3 live paid ads: 1 Foxtale"
    matrix = wb.create_sheet("Matrix")
    # Row 5 = brand labels, row 6 = creative IDs; columns F..Q hold 12 template slots.
    for i, (brand, cid) in enumerate([("Foxtale", "C0-12"), ("Foxtale", "C0-13"),
                                      ("Dot & Key", "C1-1"), ("The Derma Co", "C2-1")]):
        matrix.cell(5, 6 + 2 * i, brand)
        matrix.cell(6, 6 + 2 * i, cid)
    fix = wb.create_sheet("Fix list")
    fix["A4"] = "Creative"
    fix["B4"] = "Brand"
    fix["A5"], fix["B5"] = "C0-12", "Foxtale"
    fix["A6"], fix["B6"] = "C2-1", "Foxtale"
    fix["A7"], fix["B7"] = "C3-1", "Foxtale"
    evidence = wb.create_sheet("Evidence")
    evidence["A5"] = "B01"
    evidence.cell(4, 6, "C0-12")
    evidence.cell(5, 6, "Foxtale's mask note")
    wb.save(path)


def test_brand_names_notes_and_slots_are_localised(tmp_path):
    out1 = tmp_path / "one.xlsx"
    out2 = tmp_path / "two.xlsx"
    workbook_with(out1)
    workbook_with(out2)

    report = loc.localize(
        out1, out2, MATRIX,
        brand_map={"Foxtale": "Blue Tokai Coffee Roasters", "Dot & Key": "Third Wave Coffee",
                   "The Derma Co": "Araku Coffee"},
        evidence={"C0-12": {"B01": "The first screen is a designed pack shot."}},
    )

    wb = load_workbook(out1)
    assert wb["Read me"]["B5"].value == "3 live paid ads: 1 Blue Tokai Coffee Roasters"
    assert wb["Evidence"].cell(5, 6).value == "The first screen is a designed pack shot."
    assert wb["Fix list"]["B5"].value == "Blue Tokai Coffee Roasters"
    # An ad the run does not use loses its rows, not just its brand name.
    assert wb["Fix list"]["A6"].value is None
    assert wb["Fix list"]["B7"].value is None
    # Unused template slots lose the first client's brand from the header row.
    matrix = wb["Matrix"]
    assert matrix.cell(5, 8).value is None          # C0-13
    assert matrix.cell(5, 10).value == "Third Wave Coffee"
    assert matrix.cell(5, 12).value is None          # C2-1 is not in this run
    assert report["evidence_notes"] == 1


def test_overrides_clear_or_replace_a_cell(tmp_path):
    out1 = tmp_path / "one.xlsx"
    out2 = tmp_path / "two.xlsx"
    workbook_with(out1)
    workbook_with(out2)
    loc.localize(out1, out2, MATRIX, brand_map={}, overrides={
        "Sheet 2": {"Read me!B5": "Scope rewritten for this run"},
        "Sheet 1": {"Read me!B5": None},
    })
    assert load_workbook(out1)["Read me"]["B5"].value is None
    assert load_workbook(out2)["Read me"]["B5"].value == "Scope rewritten for this run"


def test_brand_replacement_is_case_insensitive():
    wb = Workbook()
    ws = wb.active
    ws.title = "Evidence"
    ws["A1"] = "the foxtale wordmark on the jar"
    ws["A2"] = '=IF(B1="Foxtale","x","y")'
    loc.replace_brands(wb, {"Foxtale": "Acme Skin"})
    assert ws["A1"].value == "the Acme Skin wordmark on the jar"
    assert "Acme Skin" in ws["A2"].value

