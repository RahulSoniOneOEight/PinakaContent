"""Vertical packs: selection, freeze parity, applicability and fail-closed QC."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import v21_pack  # noqa: E402
import v21_pack_author as author  # noqa: E402
from v21_rules import OPTIONS, PARAMS, Engine  # noqa: E402

BEAUTY_BOUND = ["STR-11", "STR-14", "TRU-01", "TRU-04", "STR-04", "FIT-07"]


def test_pack_selection_is_deterministic():
    assert v21_pack.select({"product_type": "roasted and ground coffee"})[0] == "coffee-1.0"
    assert v21_pack.select({"product_type": "face serum"})[0] == "beauty-1.0"
    pack, basis, score = v21_pack.select({"product_type": "wireless earbuds"})
    assert pack is None and basis == "new_vertical_required"


def test_beauty_pack_freezes_current_vocabulary():
    """Golden master: the beauty pack must reproduce today's option text exactly."""
    pack = v21_pack.load("beauty-1.0")
    for pid in BEAUTY_BOUND:
        current = [(o["option"], o["explainer"], o["score"]) for o in OPTIONS[pid]]
        packed = [(o["option"], o["explainer"], o["score"]) for o in pack.options[pid]]
        assert packed == current, pid


def test_not_applicable_parameter_drops_out_of_scores():
    matrix = {"brand": "Brand", "creatives": [{"id": "C0-1", "brand": "Brand", "format": "Image"}],
              "parameters": []}
    for pid, p in PARAMS.items():
        matrix["parameters"].append({"gate": p["gate"], "id": pid, "name": p["name"],
                                     "type": p["type"], "pick": p["pick"],
                                     "labels": {"C0-1": "x"}})
    matrix["_pack_na"] = {"STR-14"}
    engine = Engine(matrix)
    assert engine.label("STR-14", "C0-1") == "n/a (not in pack)"
    assert engine.coded("STR-14") == []
    assert engine.label("STR-11", "C0-1") == "x"


def test_validation_rejects_wrong_option_count():
    draft = {"parameters": {"STR-11": {"status": "options", "options": [{"option": "one"}]}}}
    accepted, issues = author.validate(draft, {})
    assert not accepted
    assert any("options" in i for i in issues)


def test_fail_closed_and_provisional():
    draft = {"parameters": {
        "STR-14": {"status": "options", "options": [
            {"option": f"o{i}", "explainer": "e", "score": "–"} for i in range(10)]},
        "STR-11": {"status": "options", "options": [
            {"option": f"m{i}", "explainer": "e", "score": "–"} for i in range(8)]},
        "STR-04": {"status": "options", "options": [
            {"option": f"p{i}", "explainer": "e", "score": "–"} for i in range(9)]},
    }}
    verdicts = {"STR-14": {"confidence": "medium", "equivalent": False, "note": "no mapping"},
                "STR-11": {"confidence": "high", "equivalent": True},
                "STR-04": {"confidence": "medium", "equivalent": True, "note": "one label shifts"}}
    accepted, issues = author.validate(draft, verdicts)
    assert not issues
    final, audit = author.fail_closed(accepted, verdicts)
    assert final["STR-14"]["status"] == "not_applicable"
    assert final["STR-11"]["status"] == "options"
    assert final["STR-04"].get("provisional") is True
    outcomes = {row["parameter"]: row["outcome"] for row in audit}
    assert outcomes["STR-14"] == "not_applicable_in_pack"
    assert outcomes["STR-04"] == "accepted_provisional"


def test_non_beauty_pack_neutralises_parameters_and_explainer_text():
    from openpyxl import Workbook
    wb = Workbook()
    p = wb.active
    p.title = "Parameters"
    p["A4"], p["B4"], p["C4"], p["D4"], p["H4"], p["I4"] = (
        "0 · Strategy", "STR-14", "Skin concern", "Which skin problems?", "Options", "shown on skin")
    p["A5"], p["B5"], p["C5"] = "0 · Strategy", "STR-04", "Core promise"
    opt = wb.create_sheet("Options")
    opt["A4"], opt["B4"], opt["C4"], opt["D4"], opt["E4"], opt["F4"] = (
        "Gate", "ID", "Parameter", "Type", "Option", "Explainer")
    opt["A5"], opt["B5"], opt["C5"], opt["D5"], opt["E5"], opt["F5"] = (
        "0 · Strategy", "STR-13", "Age band", "Choice", "35+", "mature skin, parents")
    code = wb.create_sheet("Codebook")
    code["A4"], code["B4"], code["C4"], code["D4"], code["E4"], code["F4"], code["G4"] = (
        "Key", "ID", "Gate", "Parameter", "Type", "Option", "Explainer")
    code["A5"], code["B5"], code["C5"], code["D5"], code["E5"], code["F5"], code["G5"] = (
        "STR-13|35+", "STR-13", "0 · Strategy", "Age band", "Choice", "35+", "mature skin, parents")
    pack = v21_pack.Pack({"pack_id": "pet-food-1.0", "parameters": {
        "STR-14": {"status": "not_applicable", "display_name": "Persona need", "reason": "x"}}})
    v21_pack.apply_to_workbook(wb, pack)
    assert p["C4"].value == "Persona need"
    assert "excluded from coding" in p["D4"].value
    assert "skin" not in p["D4"].value.lower()
    assert "n/a (not in pack)" in p["H4"].value and "?" not in p["H4"].value
    assert opt["F5"].value == "mature adults, parents"
    assert code["G5"].value == "mature adults, parents"


def test_landscape_na_rows_cleared_after_rename():
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Landscape"
    ws["A4"], ws["B4"], ws["C4"], ws["D4"] = "Gate", "Parameter", "Option", "Explainer"
    ws["A5"], ws["B5"], ws["C5"], ws["D5"] = "0 · Strategy", "Persona need", "Acne / breakouts", "x"
    ws["A6"], ws["B6"], ws["C6"], ws["D6"] = "0 · Strategy", "Persona need", "Blackheads", "x"
    pack = v21_pack.Pack({"pack_id": "pet-food-1.0", "parameters": {
        "STR-14": {"status": "not_applicable", "display_name": "Persona need"}}})
    v21_pack.apply_to_lookup_tabs(wb, pack)
    assert ws["C5"].value is None and ws["C6"].value is None
    assert ws.row_dimensions[5].hidden and ws.row_dimensions[6].hidden


def test_explicit_relabels_are_independent_of_option_order():
    from openpyxl import Workbook
    wb = Workbook()
    wb.active.title = "Persuasion levers"
    wb.active["A1"] = '=IF(ISNUMBER(SEARCH("Dermat",A2)),1,0)'
    wb.active["A2"] = "Dermat / expert"
    wb.create_sheet("Evidence")["A2"] = "Ad actually names Dermat / expert"
    data = v21_pack.load("coffee-1.0").data
    reord = json.loads(json.dumps(data))
    reord["parameters"]["TRU-04"]["options"].reverse()
    v21_pack.apply_to_workbook(wb, v21_pack.Pack(reord))
    assert '"Roaster"' in wb.active["A1"].value
    assert wb.active["A2"].value == "Roaster / coffee expert"
    assert wb["Evidence"]["A2"].value == "Ad actually names Dermat / expert"


def test_matrix_dropdown_points_to_active_codebook_items():
    from openpyxl import Workbook
    wb = Workbook()
    m = wb.active
    m.title = "Matrix"
    m["B15"] = "STR-14"
    m["F6"] = "C0-1"
    m["G6"] = "C1-1"
    code = wb.create_sheet("Codebook")
    code["B5"] = "STR-14"
    code["F5"] = "n/a (not in pack)"
    v21_pack.align_matrix_validation(wb, v21_pack.load("coffee-1.0"))
    match = [v for v in m.data_validations.dataValidation if "F15:G15" in str(v.sqref)]
    assert len(match) == 1
    assert match[0].formula1 == '"n/a (not in pack)"'
