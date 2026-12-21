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
    assert "Small sample (2 rival ads)" in body
    assert "First 3 seconds beats rivals" in body
    assert "Desire 88% · Ease 100% · Trigger 88%" in body
    assert "Desire to buy is the weakest driver" in body
    assert "Scoring framework: 69 checks · core v2.1 · pet-food + brand edition" in fm["foot"]
    assert "Open the ad" in body


def test_deck_guidelines_qc(tmp_path):
    sdir = tmp_path / "slides"
    sdir.mkdir()

    def write(name, text):
        (sdir / f"{name}.md").write_text(text, encoding="utf-8")

    write("cover", "foot Scoring framework: 69 checks · core v2.1 · pet-food + brand edition\n"
                   '<div class="hero"><p class="sub">x</p></div> Open the ad ↗\nSmall sample (2 rival ads)')
    write("glance", "So what: keep how the ads start; fix how they end.\n<StatCard sub=\"x\" />")
    write("ad", "What it means: keep the opening.\n<Note sub=\"x\">x</Note>")
    write("choices", '<ChoiceCard icon="bulb" b1="a" b2="b" move="x" source="x" />')
    write("grid", "(out of 2)")
    write("a-scorecard", "Stage key: First 3 seconds")
    write("a-fogg", "Motivation = desire · Ability = ease · Prompt = trigger")
    write("a-flags", "No warning signs triggered\nwatch")
    write("compare", "Stage key: First 3 seconds")
    write("method", "Small sample (2 rival ads)")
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

def test_cover_headline_does_not_say_opens_strong_when_recall_leads(monkeypatch):
    class Fake:
        focal = "Acme"
        m = {"date_seen": "2026-12-21", "brands": ["Acme"]}
        d = {"codebook": {"label": "pet-food-1.0+acme-cep-1.0"}}
        fogg = {"parts": {"Motivation": {"per_brand": {"Acme": 0.12}},
                          "Ability": {"per_brand": {"Acme": 0.67}},
                          "Prompt": {"per_brand": {"Acme": 0.88}}}}
        creatives = {"C0-1": {"url": "https://example.com/ad"}}
        stage_rows = [
            {"name": "Stop", "gap": -0.75, "per_brand": {"Acme": 0.0}, "rivals": 0.75},
            {"name": "Remember", "gap": 0.06, "per_brand": {"Acme": 1.0}, "rivals": 0.94},
            {"name": "Trust", "gap": -0.75, "per_brand": {"Acme": 0.0}, "rivals": 0.75},
        ]
    monkeypatch.setattr(deck_flow_variable, "_slide_data",
                        lambda data, kind: {"n_focal": 1, "n_rival": 2, "confidence": "Directional"})
    _, body = deck_flow_variable.cover(Fake(), {"hero": "C0-1"})
    assert "opens strong" not in body
    assert "Brand recall leads; First 3 seconds trails rivals" in body
    assert "Fix the opening first" in body


def test_glance_always_five_cards_and_data_driven_band():
    class Fake:
        focal = "Supertails"
        m = {"n_rival": 2, "brands": ["Supertails", "Heads Up For Tails", "Royal Canin"]}
        fids = ["C0-12"]
        def fixes_for(self, cid):
            return []
        fogg = {"parts": {"Motivation": {"per_brand": {"Supertails": 0.12}},
                          "Ability": {"per_brand": {"Supertails": 0.67}},
                          "Prompt": {"per_brand": {"Supertails": 0.88}}}}
        stage_rows = [
            {"name": "Stop", "gap": -0.75, "per_brand": {"Supertails": 0.0}, "rivals": 0.75},
            {"name": "Get", "gap": -0.06, "per_brand": {"Supertails": 0.86}, "rivals": 0.92},
            {"name": "Trust", "gap": -0.75, "per_brand": {"Supertails": 0.0}, "rivals": 0.75},
            {"name": "Remember", "gap": 0.06, "per_brand": {"Supertails": 1.0}, "rivals": 0.94},
            {"name": "Act", "gap": -0.33, "per_brand": {"Supertails": 0.67}, "rivals": 1.0},
            {"name": "Fit", "gap": 0.0, "per_brand": {"Supertails": 1.0}, "rivals": 1.0},
            {"name": "Overall", "gap": -0.16, "per_brand": {"Supertails": 0.76}, "rivals": 0.92},
        ]
    fm, body = deck_flow_variable.glance(Fake(), {})
    assert body.count("<StatCard") == 5
    assert "opens strong" not in fm["title"]
    assert "Brand recall works; First 3 seconds trails rivals" == fm["title"]
    assert "keep your brand recall; fix your first 3 seconds." in body
    assert "Trails rivals in 4 of 6 stages." in body
    # the long fogg card stays in the wide bottom row (last of five)
    assert body.rfind("Buying model") > body.rfind("The biggest gap in the ad.")


def test_glance_pads_a_short_run_to_five_cards():
    class Fake:
        focal = "Acme"
        m = {"n_rival": 2, "brands": ["Acme"]}
        fids = ["C0-1"]
        def fixes_for(self, cid):
            return []
        fogg = {"parts": {}}
        stage_rows = [
            {"name": "Stop", "gap": 0.1, "per_brand": {"Acme": 1.0}, "rivals": 0.9},
            {"name": "Get", "gap": 0.2, "per_brand": {"Acme": 1.0}, "rivals": 0.8},
            {"name": "Trust", "gap": 0.3, "per_brand": {"Acme": 1.0}, "rivals": 0.7},
            {"name": "Remember", "gap": 0.4, "per_brand": {"Acme": 1.0}, "rivals": 0.6},
            {"name": "Act", "gap": 0.5, "per_brand": {"Acme": 1.0}, "rivals": 0.5},
            {"name": "Fit", "gap": 0.0, "per_brand": {"Acme": 1.0}, "rivals": 1.0},
        ]
    _, body = deck_flow_variable.glance(Fake(), {})
    assert body.count("<StatCard") == 5


def test_ad_slide_band_and_spacing_are_data_driven(monkeypatch):
    info = {
        "creative": "C0-12",
        "gaps": [
            {"param": "Hook sharpness", "label": "No hook", "evidence": "", "status": "Fix", "impact": "High"},
            {"param": "Trust signals", "label": "None", "evidence": "None: no validation shown.", "status": "Fix", "impact": "High"},
            {"param": "Why us", "label": "Generic", "evidence": "Generic claim.", "status": "Fix", "impact": "High"},
            {"param": "Copy fit", "label": "Truncated", "evidence": "Formal copy.", "status": "Fix", "impact": "Low"},
        ],
        "strengths": [{"param": "Message clarity", "label": "Clear & early", "evidence": "Clear & early."}],
    }
    monkeypatch.setattr(deck_flow_variable, "_slide_data", lambda data, kind, *extra: info)

    class Fake:
        focal = "Supertails"
        def card(self, cid):
            return {"link": "https://example.com/ad"}
    fm, body = deck_flow_variable.ad_slide(Fake(), {"slide3": "C0-12"})
    assert 'class="grow" style="display:flex; flex-direction:column; gap:6px"' in body
    assert "What it means:</b> keep the clear message; fix the opening hook and add proof." in body
    assert body.count("<Note") == 5
    assert fm["title"] == "Message clarity works; Opening hook does not"


def test_grid_title_follows_the_quadrants(monkeypatch):
    monkeypatch.setattr(deck_flow_variable, "_slide_data", lambda data, kind: {
        "double_down": [{"action": "Keep what works: one clear message in the first 3 s.", "applies": "All Supertails"}],
        "fix": [{"action": "Add one hard trust signal per ad: rating or test result.", "applies": "C0-12"}],
        "test": [{"action": "Add a conversion layer for retargeting only.", "applies": "Retargeting cut"}],
        "stop": [],
        "strengths_ahead": [],
    })
    class Fake:
        fids = []
        stages = {}
    fm, body = deck_flow_variable.grid(Fake(), {})
    assert fm["title"] == "Keep what works, add hard proof, test the next bet"
    assert "Keep the opening" not in body


def test_scorecard_title_joins_stages(monkeypatch):
    import deck_flow
    info = {"brands": ["Supertails", "Heads Up For Tails", "Royal Canin"],
            "rows": [
                {"stage": "Stop", "Supertails": "0%", "Heads Up For Tails": "100%", "Royal Canin": "50%",
                 "rivals": "75%", "gap": "?75 pts", "gap_class": "hi"},
                {"stage": "Get", "Supertails": "86%", "Heads Up For Tails": "95%", "Royal Canin": "86%",
                 "rivals": "92%", "gap": "?6 pts", "gap_class": "hi"},
                {"stage": "Trust", "Supertails": "0%", "Heads Up For Tails": "75%", "Royal Canin": "75%",
                 "rivals": "75%", "gap": "?75 pts", "gap_class": "hi"},
                {"stage": "Act", "Supertails": "67%", "Heads Up For Tails": "100%", "Royal Canin": "100%",
                 "rivals": "100%", "gap": "?33 pts", "gap_class": "hi"},
            ],
            "verdict_groups": {}}
    monkeypatch.setattr(deck_flow, "slide_data", lambda path, name: info)
    class Fake:
        focal = "Supertails"
        path = "x"
        m = {"n_rival": 2}
    fm, body = deck_flow.scorecard(Fake(), {})
    assert fm["title"] == "Supertails trails at Stop, Get, Trust and Act"
    assert "Stop <span class=\"sub\">\u00b7 first 3 seconds</span>" in body


def test_flags_title_names_the_real_flags(monkeypatch):
    import deck_flow
    info = {"columns": ["C0-12"],
            "rows": [
                {"flag": "Opener is generic", "C0-12": "Yes", "rivals": "0 of 2"},
                {"flag": "No hard trust signal", "C0-12": "Yes", "rivals": "0 of 2"},
            ],
            "watch": []}
    monkeypatch.setattr(deck_flow, "slide_data", lambda path, name: info)
    class Fake:
        focal = "Supertails"
        path = "x"
    fm, body = deck_flow.flags(Fake(), {})
    assert "no route" not in fm["title"]
    assert "generic openers" in fm["title"]
    assert "weak proof" in fm["title"]
    assert len(fm["title"]) <= 55
    assert "rivals flagged on 0 of 2" in body
    assert "Supertails · C0-12" in body


def test_rivals_title_follows_the_chips(monkeypatch):
    import deck_flow
    info = {"chips": [
                {"n": "2 of 2", "text": "avoid: opener is generic", "us": "0 of 1"},
                {"n": "2 of 2", "text": "avoid: no hard trust signal", "us": "0 of 1"}],
            "nobody_does": [], "rival_cards": [],
            "confidence_note": "0 of 2 rival ads are exact product matches"}
    monkeypatch.setattr(deck_flow, "slide_data", lambda path, name: info)
    class Fake:
        focal = "Supertails"
        path = "x"
    fm, body = deck_flow.rivals(Fake(), {})
    assert fm["title"] == "Rivals avoid generic openers and weak proof; you don't"
    assert "starts with a specific hook" in body


def test_profile_titles_are_not_reused_from_the_foxtale_example(monkeypatch):
    import deck_flow
    info = {"creative": "C1-1", "brand": "Heads Up For Tails", "focal": False,
            "format": "Image", "placement": "Facebook + Instagram Feed", "match": "Same product type",
            "duration": "n/a (image)", "audience": "All", "link": "https://example.com/ad",
            "image": "/ads/C1-1.jpg", "overall": "94%", "flags": [], "only_in_set": [],
            "scores": {"Stop": 1.0, "Get": 0.95},
            "rows": [
                {"k": "Hook", "label": "Sharp", "score_label": "Sharp", "score": 2.0, "tone": "g", "s": "Strong"},
                {"k": "Promise", "label": "Health & wellness", "score_label": "Clear & early", "score": 2.0, "tone": "g", "s": "Strong"},
                {"k": "Proof", "label": "Tested / certified", "score_label": "Tested / certified", "score": 2.0, "tone": "g", "s": "Strong"},
            ]}
    monkeypatch.setattr(deck_flow, "slide_data", lambda path, name, *extra: info)
    class Fake:
        focal = "Supertails"
        path = "x"
        d = {"product": "Pet Food"}
        def card(self, cid):
            return {"placement": "Facebook + Instagram Feed", "format": "Image", "match": "Same product type"}
    fm, body = deck_flow.profile(Fake(), {}, "ad-1", "C1-1", 3)
    assert fm["title"] == "Hook, promise, proof all land"
    assert "None — all 8 profile checks meet" in body
    assert "Late close" not in body
    assert "Keep the opening" not in body


def test_single_ad_facts_slide_uses_the_annex_3_profile_layout(monkeypatch):
    import deck_flow
    info = {"creative": "C0-12", "brand": "Supertails", "focal": True,
            "format": "Image", "placement": "Facebook + Instagram Feed", "match": "Same product type",
            "duration": "n/a (image)", "audience": "All", "link": "https://example.com/ad",
            "image": "/ads/C0-12.jpg", "overall": "76%", "flags": [], "only_in_set": [],
            "scores": {"Stop": 0.0, "Get": 0.86},
            "rows": [
                {"k": "Hook", "label": "Sharp", "score_label": "Sharp", "score": 2.0, "tone": "g", "s": "Strong"},
                {"k": "Promise", "label": "Health & wellness", "score_label": "Clear & early", "score": 2.0, "tone": "g", "s": "Strong"},
                {"k": "Proof", "label": "Tested / certified", "score_label": "Tested / certified", "score": 2.0, "tone": "g", "s": "Strong"},
                {"k": "Ask", "label": "Direct action", "score_label": "Direct action", "score": 2.0, "tone": "g", "s": "Strong"},
                {"k": "Buy route", "label": "Brand site", "score_label": "Brand site", "score": 2.0, "tone": "g", "s": "Strong"},
                {"k": "Pack", "label": "Hero", "score_label": "n/a (image)", "score": None, "tone": "m", "s": "n/a"},
                {"k": "Sound-off", "label": "n/a (image)", "score_label": "n/a (image)", "score": None, "tone": "m", "s": "n/a"},
                {"k": "Brand", "label": "n/a (image)", "score_label": "n/a (image)", "score": None, "tone": "m", "s": "n/a"},
            ]}
    monkeypatch.setattr(deck_flow, "slide_data", lambda path, name, *extra: info)
    class Fake:
        focal = "Supertails"
        path = "x"
        d = {"product": "Pet Food"}
        def card(self, cid):
            return {"placement": "Facebook + Instagram Feed", "format": "Image", "match": "Same product type"}
    fm, body = deck_flow.profile(Fake(), {}, "facts", "C0-12", 1, kind="Facts about your ads")
    assert fm["eyebrow"].startswith("Annex 1 · Facts about your ads · Supertails C0-12")
    assert 'class="prof"' in body
    for token in ("<ProfileRow", "<StageStrip", "<Trio"):
        assert token in body
    assert "all 5 scored checks meet" in body
    assert "all 8 profile checks meet" not in body


def test_variable_builder_rejects_brand_slot_mismatch():
    import v21_variable
    bad = {"brand": "Supertails", "creatives": [
        {"id": "C0-12", "brand": "Heads Up For Tails"},
        {"id": "C1-1", "brand": "Royal Canin"},
        {"id": "C2-1", "brand": "Supertails"}]}
    with pytest.raises(ValueError, match="slot order does not match"):
        v21_variable._check_brand_slots(bad)
    good = {"brand": "Supertails", "creatives": [
        {"id": "C0-12", "brand": "Supertails"},
        {"id": "C1-1", "brand": "Heads Up For Tails"},
        {"id": "C2-1", "brand": "Royal Canin"}]}
    v21_variable._check_brand_slots(good)


def test_deck_extract_passes_the_matrix_focal(monkeypatch):
    import deck_flow
    seen = {}
    def fake_run(args):
        seen["args"] = [str(a) for a in args]
        return ""
    monkeypatch.setattr(deck_flow, "run_script", fake_run)
    deck_flow.extract("a.xlsx", "b.xlsx", "data.json", focal="Supertails")
    assert "--focal" in seen["args"]
    assert seen["args"][seen["args"].index("--focal") + 1] == "Supertails"


def test_clip_note_shortens_long_note_text():
    long = ("Reconciled from the independent checker against saved Acme Skin frames "
            "and measures: measure: key benefit text contrast")
    out = deck_flow_variable._clip_note(long)
    assert len(out) <= 85
    assert out.endswith("\u2026")
    assert deck_flow_variable._clip_note("Short line.") == "Short line."


def test_flags_with_many_rows_uses_compact_table_and_drops_watch(monkeypatch):
    import deck_flow
    rows = [{"flag": f"Flag {i}", "C0-12": "Yes", "rivals": "0 of 9"} for i in range(6)]
    info = {"columns": ["C0-12"], "rows": rows,
            "watch": [{"param": "Text load", "label": "Heavy", "fix": "Cut copy."}]}
    monkeypatch.setattr(deck_flow, "slide_data", lambda path, name: info)

    class Fake:
        focal = "Acme Skin"
        path = "x"

    fm, body = deck_flow.flags(Fake(), {})
    assert 'class="t compact"' in body
    assert 'class="watch"' not in body
    assert len(fm["title"]) <= 55


def test_cep_map_accepts_and_renames_legacy_fit_with_mask_header():
    from openpyxl import Workbook
    from v21_strategy import apply_cep
    wb = Workbook()
    ws = wb.active
    ws.title = "CEP map"
    headers = ["Buying moment", "Explainer", "Blue Tokai", "Rival", "Current owner",
               "Blue Tokai status", "Size", "Fit with mask", "Priority", "Note"]
    for i, h in enumerate(headers, 1):
        ws.cell(5, i, h)
    ws.cell(6, 1, "Morning first cup")
    apply_cep(wb, MATRIX)
    assert ws.cell(5, 8).value == "Fit with need"

