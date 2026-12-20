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
