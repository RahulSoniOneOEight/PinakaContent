import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import deck_flow  # noqa: E402


def test_deck_has_fixed_sixteen_slide_order():
    assert deck_flow.MAIN == ["cover", "glance", "ad", "choices", "grid", "roadmap", "offer"]
    assert deck_flow.ANNEX == ["facts", "a-scorecard", "a-fogg", "a-flags", "rivals",
                               "ad-1", "ad-2", "ad-3", "ad-4"]
    assert len(deck_flow.ALL) == 16


def test_percent_and_point_formatting():
    assert deck_flow.pct(0.5) == "50%"
    assert deck_flow.pct(None) == "–"
    assert deck_flow.pts(0.13) == "+13 pts"
    assert deck_flow.pts(-0.32) == "−32 pts"
    assert deck_flow.pts(0) == "0 pts"


def test_titles_fit_the_house_limit():
    assert deck_flow.title_ok("Our position: the fast mask") is True
    assert deck_flow.title_ok("A title that is deliberately far too long for one line at forty pixels") is False


def test_qc_rejects_a_directory_that_is_not_a_deck(tmp_path):
    result = deck_flow.qc(tmp_path)
    assert result["issues"]
    assert any("plan" in issue for issue in result["issues"])


def test_formula_scalar_unwraps_numpy_arrays():
    import numpy as np
    from xlsx_calc import _scalar
    assert _scalar(np.array([[1.0]])) == 1.0
    assert _scalar(np.array([["50%"]])) == "50%"


def test_deck_copy_is_second_person():
    assert deck_flow.second_person("Our ads help us; we win") == "Your ads help you; you win"
    assert deck_flow.FIRST_PERSON.search(deck_flow.second_person("Our ads help us; we win")) is None


def test_second_person_handles_ours():
    assert deck_flow.second_person("Our ads help ours; we win, us too.") == "Your ads help yours; you win, you too."


def test_cache_types_keep_errors_and_strings_distinct():
    from xlsx_cache import _cell_value
    assert _cell_value("#N/A") == ("e", "#N/A")
    assert _cell_value("#not-an-excel-error") == ("str", "#not-an-excel-error")
    assert _cell_value(True) == ("b", "1")
    assert _cell_value(float("nan")) == (None, None)


def test_workbook_builder_routes_twelve_ad_template_runs_to_variable():
    import pipeline
    approved = ["C0-12", "C0-13", "C0-14", "C1-1", "C1-2", "C1-3",
                "C2-1", "C2-2", "C2-3", "C3-1", "C3-2", "C3-3"]
    twelve = {"creatives": [{"id": cid} for cid in approved]}
    assert pipeline.workbook_builder(twelve, approved) == "variable"
    unknown = {"creatives": [{"id": "C9-1"}]}
    assert pipeline.workbook_builder(unknown, approved) == "dynamic"
    thirteen = {"creatives": twelve["creatives"] + [{"id": "C0-99"}]}
    assert pipeline.workbook_builder(thirteen, approved) == "dynamic"


def test_deck_run_uses_data_driven_builder_for_a_twelve_ad_run(tmp_path, monkeypatch):
    import json
    import pipeline
    import deck_flow
    import deck_flow_variable
    matrix = {"brand": "Acme", "creatives": [{"id": f"C0-{i}"} for i in range(1, 13)]}
    (tmp_path / "m.json").write_text(json.dumps(matrix), encoding="utf-8")
    (tmp_path / "creatives.json").write_text(json.dumps({"creatives": []}), encoding="utf-8")
    (tmp_path / "o1.xlsx").write_text("x", encoding="utf-8")
    (tmp_path / "o2.xlsx").write_text("x", encoding="utf-8")
    called = {}

    def fake_build(run, out1, out2, deck, creatives=None, matrix=None):
        called["build"] = True
        return {"data": str(tmp_path / "d.json"), "slides": 16}

    def fail_build(*a, **k):
        raise AssertionError("legacy deck_flow.build must not be used for a fresh run")

    monkeypatch.setattr(deck_flow_variable, "build", fake_build)
    monkeypatch.setattr(deck_flow_variable, "qc",
                        lambda deck, data, rendered=False: {"issues": [], "warnings": [],
                                                            "slides": 16, "png": 0, "pdf": False})
    monkeypatch.setattr(deck_flow, "build", fail_build)
    config = {"out1": "o1.xlsx", "out2": "o2.xlsx", "deck_dir": "deck", "matrix": "m.json",
              "creatives": "creatives.json", "render_deck": False, "deck_qc": "deck_qc.json"}
    assert pipeline.deck_run(tmp_path, config) == 0
    assert called.get("build")

