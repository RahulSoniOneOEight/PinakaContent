import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from v21_flow import PARAM_RE, _fingerprint  # noqa: E402
from validate import schema_errors  # noqa: E402

PREFIXES = [("STR", 14), ("STP", 7), ("GET", 14), ("TRU", 4),
            ("REM", 6), ("ACT", 8), ("FIT", 16)]
CREATIVES = [f"C0-{i}" for i in range(1, 4)] + [f"C1-{i}" for i in range(1, 4)] + \
            [f"C2-{i}" for i in range(1, 4)] + [f"C3-{i}" for i in range(1, 4)]


def matrix():
    params = []
    for prefix, count in PREFIXES:
        for i in range(1, count + 1):
            pid = f"{prefix}-{i:02d}"
            params.append({
                "gate": "0 · Strategy", "id": pid, "name": pid, "type": "Choice",
                "pick": "One", "labels": {cid: "Label" for cid in CREATIVES},
            })
    assert len(params) == 69
    return {
        "version": 1, "brand": "Brand", "product": "Product",
        "creatives": [{"id": cid, "brand": "Brand", "format": "Image"}
                      for cid in CREATIVES],
        "parameters": params,
    }


def test_v21_matrix_schema_accepts_complete_matrix():
    assert schema_errors(matrix(), "v21_matrix") == []


def test_v21_matrix_schema_rejects_short_matrix():
    data = matrix()
    data["parameters"].pop()
    assert schema_errors(data, "v21_matrix")


def test_fingerprint_tracks_labels_and_creatives():
    data = matrix()
    first = _fingerprint(data)
    changed = copy.deepcopy(data)
    changed["parameters"][0]["labels"][CREATIVES[0]] = "Other"
    second = _fingerprint(changed)
    assert first != second
    assert _fingerprint(copy.deepcopy(data)) == first


def test_parameter_code_pattern():
    assert PARAM_RE.match("STR-01")
    assert PARAM_RE.match("FIT-16")
    assert not PARAM_RE.match("B01")


def test_v21_schema_accepts_three_creatives():
    data = matrix()
    keep = CREATIVES[:3]
    data["creatives"] = [c for c in data["creatives"] if c["id"] in keep]
    for p in data["parameters"]:
        p["labels"] = {k: v for k, v in p["labels"].items() if k in keep}
    assert schema_errors(data, "v21_matrix") == []


def test_v21_schema_rejects_two_creatives():
    data = matrix()
    keep = CREATIVES[:2]
    data["creatives"] = [c for c in data["creatives"] if c["id"] in keep]
    for p in data["parameters"]:
        p["labels"] = {k: v for k, v in p["labels"].items() if k in keep}
    assert schema_errors(data, "v21_matrix")


def _with_count(count):
    data = matrix()
    ids = [f"C0-{i}" for i in range(1, count + 1)]
    data["creatives"] = [{"id": cid, "brand": "Brand", "format": "Image"} for cid in ids]
    for p in data["parameters"]:
        p["labels"] = {cid: "Label" for cid in ids}
    return data


def test_v21_schema_accepts_twenty_creatives():
    assert schema_errors(_with_count(20), "v21_matrix") == []


def test_v21_schema_rejects_twenty_one_creatives():
    assert schema_errors(_with_count(21), "v21_matrix")
