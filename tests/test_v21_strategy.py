"""Strategy outputs must fail closed on sparse evidence and unapproved assets."""
import json
import sys
from pathlib import Path

import pytest
from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from v21_strategy import apply_brand_assets, apply_cep, apply_job_fit, apply_persuasion, load_assets  # noqa: E402
from v21_pack import load  # noqa: E402
from deck_flow import workbook_codebook  # noqa: E402
import deck_flow_variable  # noqa: E402
from v21_sheet_tabs import hedge_landscape  # noqa: E402
from v21_dynamic import _play  # noqa: E402

MATRIX = {"brand": "Blue Tokai", "creatives": [
    {"id": "C0-1", "brand": "Blue Tokai", "url": "https://example.com/one"},
    {"id": "C1-1", "brand": "Rival", "url": "https://example.com/two"},
    {"id": "C2-1", "brand": "Other", "url": "https://example.com/three"},
]}


def _cep():
    wb = Workbook()
    ws = wb.active
    ws.title = "CEP map"
    for col, text in enumerate(("Buying moment", "Explainer", "Blue Tokai", "Rival",
                                "Other", "Current owner", "Blue Tokai status",
                                "Size", "Fit", "Priority", "Note"), 1):
        ws.cell(5, col, text)
    for row, moment in enumerate(("Morning first cup", "Weekend slow brew", "Not clear"), 6):
        ws.cell(row, 1, moment)
    return wb


def test_cep_zero_is_not_an_owned_opportunity():
    wb = _cep()
    apply_cep(wb, MATRIX)
    ws = wb["CEP map"]
    assert "Not observed" in ws["J7"].value
    assert "Claim" not in ws["J7"].value
    assert "Not assessed" == ws["H7"].value == ws["I7"].value
    assert "Not observed in sample" in ws["F7"].value
    assert ws["J8"].value == "Avoid"
    assert ws["F5"].value == "Most observed in sample"
    assert "ownership" in ws["A1"].value


def test_cep_repetition_requires_three_ads_on_each_side():
    wb = _cep()
    apply_cep(wb, MATRIX)
    assert "Repeated focal use" not in wb["CEP map"]["J6"].value
    larger = {**MATRIX, "creatives": MATRIX["creatives"] + [
        {"id": "C0-2", "brand": "Blue Tokai"},
        {"id": "C0-3", "brand": "Blue Tokai"},
        {"id": "C1-2", "brand": "Rival"},
    ]}
    apply_cep(wb, larger)
    assert "Repeated focal use" in wb["CEP map"]["J6"].value


def test_landscape_zero_is_an_observation_not_an_opportunity():
    wb = Workbook()
    ws = wb.active
    ws.title = "Landscape"
    ws["L4"] = "Play"
    ws["L5"] = '=IF(E5=0,"Untapped","Shared")'
    fw = wb.create_sheet("Framework")
    fw["A22"], fw["C22"] = "Untapped", "TEST CHEAPLY — white space"
    hedge_landscape(wb)
    assert '"Not observed"' in ws["L5"].value
    assert fw["A22"].value == "Not observed"
    assert "white space" not in fw["C22"].value
    assert _play(0, 0, 3) == "Not observed"


def test_asset_inventory_requires_citation_and_no_unchecked_zero(tmp_path):
    data = {"assets": [{
        "name": "Dhak illustrated pouch", "how": "Tree illustration",
        "evidence": "In the saved first ad", "source_creative": "C0-1",
        "observed_creatives": ["C0-1"], "checked_creatives": ["C0-1", "C1-1"],
    }]}
    p = tmp_path / "assets.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    items = load_assets(p, MATRIX)
    wb = Workbook()
    ws = wb.active
    ws.title = "Brand assets"
    for col, text in enumerate(("Asset", "How it shows up", "Blue Tokai", "Rival",
                                "Other", "Quadrant", "Note"), 1):
        ws.cell(5, col, text)
    apply_brand_assets(wb, MATRIX, items)
    assert [ws.cell(6, c).value for c in (3, 4, 5)] == [1, 0, None]
    assert ws["G6"].hyperlink.target == "https://example.com/one"
    assert ws["F6"].value == "Survey needed"
    assert ws.row_dimensions[7].hidden
    data["assets"][0]["source_creative"] = "C2-1"
    p.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="linked observed"):
        load_assets(p, MATRIX)


def test_missing_asset_inventory_clears_generic_cues():
    wb = Workbook()
    ws = wb.active
    ws.title = "Brand assets"
    ws["A5"], ws["F5"], ws["G5"] = "Asset", "Quadrant", "Note"
    ws["A6"], ws["C6"] = "Logo", 1
    apply_brand_assets(wb, MATRIX, None)
    assert ws["A6"].value is ws["C6"].value is None
    assert "No sourced" in ws["A14"].value


def test_coffee_job_fit_is_not_beauty_template_copy():
    wb = Workbook()
    ws = wb.active
    ws.title = "Framework"
    ws["D27"] = "on skin"
    apply_job_fit(wb, load("coffee-1.0"))
    assert "cup" in ws["D27"].value
    assert "blend" in ws["D29"].value
    assert "skin" not in " ".join(str(ws.cell(r, c).value).lower() for r in range(27, 31) for c in range(1, 6))
    assert ws["A30"].value == "Full funnel"


def test_job_fit_list_values_are_written_as_text():
    from v21_pack import Pack
    pack = Pack({"pack_id": "x-1.0", "job_fit": {
        "Awareness": {"must_haves": ["Show the pet", "One reason to care"],
                      "red_flags": ["Unsupported claim"]}}})
    wb = Workbook()
    ws = wb.active
    ws.title = "Framework"
    apply_job_fit(wb, pack)
    assert ws["D27"].value == "Show the pet; One reason to care"
    assert ws["E27"].value == "Unsupported claim"


def test_commitment_is_not_guessed_from_unrelated_moments():
    wb = Workbook()
    ws = wb.active
    ws.title = "Persuasion levers"
    ws["A11"], ws["B11"], ws["C11"], ws["O11"] = (
        "Commitment", "Weekly self-care", '=IF(Matrix!F25="Weekly self-care","✓","")', "=COUNTIF(C11:N11,\"✓\")")
    apply_persuasion(wb, load("coffee-1.0"))
    assert "Not assessed" in ws["B11"].value
    assert ws["C11"].value is ws["O11"].value is None


def test_directional_deck_cards_say_test_not_own(monkeypatch):
    monkeypatch.setattr(deck_flow_variable, "_slide_data", lambda data, kind: {
        "candidates": [
            {"kind": "focal_only", "source": "Landscape · Funnel job",
             "fact": "Only Blue Tokai uses Funnel job 'Conversion' (1 of 1; rivals 0)"},
            {"kind": "moment", "source": "Moments map (CEP)",
             "fact": "Morning first cup: observed in 1 of 1 focal and 0 of 2 rival ads; fit not assessed"},
        ],
    })
    class Fake:
        d = {"moments": [{"moment": "Morning first cup", "per_brand": {"Blue Tokai": 1}}]}
        m = {"rival_exact": 0, "n_rival": 2}
    fm, body = deck_flow_variable.choices(Fake(), {})
    assert "Test the next differentiator" in fm["title"]
    assert 'title="Test Conversion"' in body
    assert 'title="Test Morning first cup"' in body
    assert "Defend" not in body and "Own " not in body


def test_cover_names_the_stage_that_trails_rivals(monkeypatch):
    class Fake:
        focal = "Acme"
        m = {"date_seen": "2026-12-21", "brands": ["Acme"]}
        d = {"codebook": {"label": "pet-food-1.0+acme-cep-1.0"}}
        fogg = {"parts": {
            "Motivation": {"per_brand": {"Acme": 0.88}},
            "Ability": {"per_brand": {"Acme": 1.0}},
            "Prompt": {"per_brand": {"Acme": 0.88}}}}
        creatives = {"C0-1": {"url": "https://example.com/ad"}}
        stage_rows = [
            {"name": "Stop", "gap": 0.75, "per_brand": {"Acme": 1.0}, "rivals": 0.25},
            {"name": "Trust", "gap": 0.38, "per_brand": {"Acme": 0.88}, "rivals": 0.5},
            {"name": "Remember", "gap": -0.12, "per_brand": {"Acme": 0.75}, "rivals": 1.0},
        ]
    monkeypatch.setattr(deck_flow_variable, "_slide_data",
                        lambda data, kind: {"n_focal": 1, "n_rival": 2,
                                            "confidence": "Directional", "trio": []})
    fm, body = deck_flow_variable.cover(Fake(), {"hero": "C0-1"})
    assert "Your ad opens strong, but brand recall trails rivals" in body
    assert "Fix brand recall first" in body
    assert "loses trust" not in body
    assert "Indicative (small sample)" in body
    assert "Your attention grab beats rivals" in body
    assert "Buying-motivation model" in body
    assert "Motivation is your weakest buying driver" in body
    assert "Scoring framework: 69 checks · core v2.1 · pet-food + brand edition" in fm["foot"]
    assert "Open the ad" in body


def test_deck_guidelines_qc(tmp_path):
    sdir = tmp_path / "slides"
    sdir.mkdir()

    def write(name, text):
        (sdir / f"{name}.md").write_text(text, encoding="utf-8")

    write("cover", "foot Scoring framework: 69 checks · core v2.1 · pet-food + brand edition\n"
                   '<div class="hero"><p class="sub">x</p></div> Open the ad ↗\nIndicative (small sample)')
    write("glance", "So what: keep how the ads start; fix how they end.\n<StatCard sub=\"x\" />")
    write("ad", "What it means: keep the opening.\n<Note sub=\"x\">x</Note>")
    write("choices", '<ChoiceCard icon="bulb" :bullets="[]" move="x" source="x" />')
    write("grid", "(out of 2)")
    write("a-scorecard", "Stage key: Attention grab")
    write("a-fogg", "Motivation = desire · Ability = ease · Prompt = trigger")
    write("a-flags", "No warning signs triggered\nwatch")
    write("compare", "Stage key: Attention grab")
    write("method", "Indicative (small sample)")
    assert deck_flow_variable.deck_guidelines_qc(tmp_path) == []

    write("cover", "Your ad opens strong\nDirectional · 2 rival ads")
    write("a-flags", "")
    issues = deck_flow_variable.deck_guidelines_qc(tmp_path)
    assert any("cover" in i for i in issues)
    assert any("Directional" in i for i in issues)
    assert any("flags" in i for i in issues)


def test_candidate_asset_action_is_not_truncated_into_an_approval():
    action = ("Test recognition and uniqueness of a product-cue candidate; "
              "use it consistently only if validated.")
    assert deck_flow_variable._short(action) == "Test candidate-cue recall and uniqueness"


def test_deck_codebook_reads_workbook_disclosure(tmp_path):
    wb = Workbook()
    wb.active.title = "Read me"
    wb.active["B7"] = "core-2.1 · pack coffee-1.0+blue-tokai-cep-1.0 · client blue-tokai-cep-1.0"
    path = tmp_path / "sheet.xlsx"
    wb.save(path)
    result = workbook_codebook(path)
    assert result["label"] == "coffee-1.0+blue-tokai-cep-1.0"
    assert "client blue-tokai" in result["full"]
