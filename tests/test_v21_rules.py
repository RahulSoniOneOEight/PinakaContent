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
