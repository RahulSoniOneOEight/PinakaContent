"""Client codebooks: CEP vocabulary authored per brand before the run."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import v21_pack  # noqa: E402

CLIENT = ROOT / "knowledge" / "v21" / "clients" / "blue-tokai-cep-1.0.json"


def test_client_codebook_overrides_cep_only():
    pack, client = v21_pack.resolve("coffee-1.0", CLIENT)
    labels = [o["option"] for o in pack.options["STR-11"]]
    assert labels[0] == "Morning first cup"
    assert len(labels) == 8
    # Parameters the client did not touch keep the vertical pack's wording.
    assert pack.options["TRU-01"] == v21_pack.load("coffee-1.0").options["TRU-01"]
    assert client is not None


def test_client_codebook_is_traceable_to_the_brief():
    client = v21_pack.load_client(CLIENT)
    assert client.data["brief_hash"]
    assert v21_pack.client_problems(client) == []


def test_client_cap_and_justification(tmp_path):
    data = {"pack_id": "x", "brief_hash": "abc", "parameters": {
        f"STR-{i:02d}": {"status": "options", "options": [{"option": "a"}]} for i in range(1, 7)}}
    path = tmp_path / "too-big.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    problems = v21_pack.client_problems(v21_pack.Pack(data))
    assert any("cap" in p for p in problems)

    data = {"pack_id": "x", "brief_hash": "abc", "parameters": {
        "STR-11": {"status": "options", "options": [{"option": "a"}]}}}
    problems = v21_pack.client_problems(v21_pack.Pack(data))
    assert any("justification" in p for p in problems)


def test_run_without_its_client_codebook_fails_closed(tmp_path):
    config = {"client_pack": "knowledge/v21/clients/missing.json"}
    with pytest.raises(FileNotFoundError) as exc:
        v21_pack.require_client(config, tmp_path)
    assert "Author it from the brief" in str(exc.value)


def test_new_vertical_cannot_fall_back_to_default_cep(tmp_path):
    with pytest.raises(ValueError, match="required for STR-11"):
        v21_pack.require_client({"pack": "coffee-1.0"}, tmp_path)


def test_no_client_pack_keeps_the_vertical_default():
    pack, client = v21_pack.resolve("coffee-1.0", None)
    assert client is None
    assert pack.options["STR-11"] == v21_pack.load("coffee-1.0").options["STR-11"]


def test_build_gate_rejects_changed_brief_and_invalid_codebook(tmp_path):
    brief = tmp_path / "brief.json"
    brief.write_text('{"product":"coffee"}', encoding="utf-8")
    data = json.loads(CLIENT.read_text(encoding="utf-8"))
    target = tmp_path / "client.json"
    target.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="brief hash"):
        v21_pack.require_client({"client_pack": "client.json"}, tmp_path)
    brief.unlink()
    data["parameters"]["STR-11"]["options"][1]["option"] = data["parameters"]["STR-11"]["options"][0]["option"]
    target.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        v21_pack.require_client({"client_pack": "client.json"}, tmp_path)


def test_preflight_blocks_a_run_without_its_cep_codebook(tmp_path):
    import v21_pack_author as author
    (tmp_path / "v21_config.json").write_text(json.dumps(
        {"pack": "coffee-1.0", "client_pack": str(tmp_path / "missing.json")}), encoding="utf-8")
    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps({"product_type": "roasted and ground coffee"}), encoding="utf-8")
    assert author.preflight({"product_type": "roasted and ground coffee"}, tmp_path) == 1


def test_preflight_passes_the_blue_tokai_run():
    import v21_pack_author as author
    run = ROOT / "runs" / "blue-tokai-2026-11-29"
    if not (run / "brief.json").is_file():
        pytest.skip("pilot run not present")
    assert author.preflight({"product_type": "roasted and ground coffee"}, run) == 0
