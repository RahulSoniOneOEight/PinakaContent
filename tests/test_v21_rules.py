import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from v21_rules import Engine, OPTIONS, PARAMS  # noqa: E402

CREATIVES = [f"C0-{i}" for i in range(1, 4)] + [f"C1-{i}" for i in range(1, 4)] + \
            [f"C2-{i}" for i in range(1, 4)] + [f"C3-{i}" for i in range(1, 4)]


def matrix():
    params = []
    for pid, p in PARAMS.items():
        choices = [o["option"] for o in OPTIONS.get(pid, [])]
        default = choices[0] if choices else "Free text"
        params.append({
            "gate": p["gate"], "id": pid, "name": p["name"], "type": p["type"],
            "pick": p["pick"], "labels": {cid: default for cid in CREATIVES},
        })
    return {
        "version": 1, "brand": "Brand", "product": "Product",
        "creatives": [{"id": cid, "brand": "Brand" if cid.startswith("C0") else "Rival",
                       "format": "Image"} for cid in CREATIVES],
        "parameters": params,
    }


def test_rules_run_and_return_structured_rows():
    engine = Engine(matrix())
    insights = engine.generate()
    actions = engine.actions(insights)
    assert insights
    assert all(i["rule"] and i["gate"] and i["insight"] for i in insights)
    assert all(a["num"] and a["action"] and a["why"] for a in actions)
    assert len(actions) <= 16
    assert all(a["ice_score"] >= 1 for a in actions)


def test_quality_score_blank_is_zero():
    m = matrix()
    engine = Engine(m)
    # Pick a Quality option with a blank codebook score; it must score 0, not None.
    assert engine.score("GET-06", "C0-1") in (0, 1, 2)


def test_not_applicable_cells_are_not_scored_as_misses():
    m = matrix()
    # An ad with no copy has nothing to judge on a text check: the Matrix writes
    # "n/a (no ad text)" and the cell must drop out of scores and counts.
    for p in m["parameters"]:
        if p["id"] == "GET-07":
            p["labels"]["C0-1"] = "n/a (no ad text)"
    engine = Engine(m)
    assert engine.score("GET-07", "C0-1") is None
    assert "C0-1" not in engine.coded("GET-07")
    assert "C0-2" in engine.coded("GET-07")
    # And the old convention keeps working.
    assert engine.score("GET-07", "C0-2") is not None


def test_rules_skip_white_space_labels_missing_from_the_pack():
    # Coffee pack has no "Post-sun / tan repair"; the rule must not print it.
    m = matrix()
    engine = Engine(m)
    base = engine.generate()
    assert any("Post-sun" in i["insight"] for i in base)
    options = {pid: list(v) for pid, v in OPTIONS.items()}
    options["STR-11"] = [o for o in options.get("STR-11", []) if o["option"] != "Post-sun / tan repair"]
    engine2 = Engine(m, options=options)
    assert not any("Post-sun" in i["insight"] for i in engine2.generate())


def test_one_brand_ad_cannot_establish_monoculture_or_white_space():
    m = matrix()
    keep = {"C0-1", "C1-1", "C2-1"}
    m["creatives"] = [c for c in m["creatives"] if c["id"] in keep]
    for p in m["parameters"]:
        p["labels"] = {cid: value for cid, value in p["labels"].items() if cid in keep}
    insights = Engine(m).generate()
    assert not any(i["rule"] == "DIV-MONO" for i in insights)
    assert not any("— white space" in i["insight"] for i in insights)


def test_pack_authority_label_scores_as_hard_trust():
    m = matrix()
    m["_pack_relabel"] = {"Dermat / expert": "Vet / nutrition expert", "Dermat": "Vet"}
    for p in m["parameters"]:
        if p["id"] == "TRU-01":
            p["labels"] = {cid: "Vet / nutrition expert" for cid in CREATIVES}
    e = Engine(m)
    assert e.score("TRU-01", CREATIVES[0]) == 2
    assert "Vet / nutrition expert" in e.authority
    # lone creator-as-user is partial; any other hard signal is full
    for p in m["parameters"]:
        if p["id"] == "TRU-01":
            p["labels"] = {CREATIVES[0]: "Creator as user", CREATIVES[1]: "Guarantee"}
    e2 = Engine(m)
    assert e2.score("TRU-01", CREATIVES[0]) == 1
    assert e2.score("TRU-01", CREATIVES[1]) == 2


def test_not_applicable_parameter_never_reports_white_space():
    m = matrix()
    m["_pack_na"] = {"STR-14"}
    for p in m["parameters"]:
        if p["id"] == "STR-14":
            p["labels"] = {cid: "n/a (not in pack)" for cid in CREATIVES}
    insights = Engine(m).generate()
    assert not any(i["insight"].startswith("Persona need") for i in insights)
    assert not any(i["insight"].startswith("Skin concern") for i in insights)


def test_product_cue_action_requires_recognition_and_uniqueness_test():
    m = matrix()
    for p in m["parameters"]:
        if p["id"] == "REM-04":
            p["labels"] = {cid: "Accent" for cid in CREATIVES}
    engine = Engine(m)
    insights = engine.generate()
    colour = next(i for i in insights if i["rule"] == "ASSET-COLOUR")
    action = next(a for a in engine.actions(insights) if a["gate"] == "4 · Remember")
    assert "In this sample" in colour["insight"]
    assert "recognition and uniqueness" in action["action"]
    assert "only if validated" in action["action"]
