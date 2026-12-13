import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pitch_flow  # noqa: E402


def fixture_data(focal="Brand"):
    return {
        "meta": {"focal": focal, "focal_ids": ["A-1", "A-2", "A-3"]},
        "stages": [
            {"name": "Stop", "per_brand": {focal: 0.9}, "rivals": 0.7},
            {"name": "Act", "per_brand": {focal: 0.4}, "rivals": 0.8},
            {"name": "Overall", "per_brand": {focal: 0.7}, "rivals": 0.7},
        ],
        "flags": [
            {"flag": "No hard trust signal",
             "per_creative": {"A-1": 1, "A-2": 1, "A-3": 0}},
            {"flag": "No place to buy shown",
             "per_creative": {"A-1": 1, "A-2": 1, "A-3": 1}},
            {"flag": "CTA is not a direct action",
             "per_creative": {"A-1": 1, "A-2": 0, "A-3": 0}},
        ],
        "matrix": {f"P{i}": {} for i in range(69)},
    }


def make_deck(tmp_path):
    from PIL import Image
    deck = tmp_path / "deck"
    (deck / "out").mkdir(parents=True)
    for n in range(1, 17):
        Image.new("RGB", (32, 18), "white").save(deck / "out" / f"slide-{n}.png")
    data = fixture_data()
    (deck / "deck-data.json").write_text(json.dumps(data), encoding="utf-8")
    slides = {sid: deck / "out" / f"slide-{pitch_flow.SLIDE_MAP[sid]}.png"
              for sid in pitch_flow.SLIDE_ORDER}
    return deck, data, slides


def blue_tokai_data():
    matrix = {f"B{i:02d}": {} for i in range(1, 30)}
    matrix.update({f"S{i:02d}": {} for i in range(1, 26)})
    return {
        "meta": {
            "focal": "Blue Tokai",
            "focal_ids": ["C0-1"],
            "rivals": ["Third Wave", "Araku"],
            "brands": ["Blue Tokai", "Third Wave", "Araku"],
            "n_focal": 1,
            "n_rival": 2,
        },
        "stages": [
            {"name": "Ask", "per_brand": {"Blue Tokai": 1.0}, "rivals": 0.0},
            {"name": "Promise", "per_brand": {"Blue Tokai": 0.0}, "rivals": 1.0},
            {"name": "Proof", "per_brand": {"Blue Tokai": 0.0}, "rivals": 0.5},
            {"name": "Overall", "per_brand": {"Blue Tokai": 0.5}, "rivals": 0.7},
        ],
        "flags": [
            {"flag": "Promise is a saving", "per_creative": {"C0-1": 1}},
            {"flag": "No visible proof", "per_creative": {"C0-1": 1}},
        ],
        "matrix": matrix,
    }


def test_number_words():
    assert pitch_flow.number_words(7) == "seven"
    assert pitch_flow.number_words(54) == "fifty-four"
    assert pitch_flow.number_words(69) == "sixty-nine"
    assert pitch_flow.number_words(100) == "one hundred"


def test_script_is_derived_from_deck_data():
    result = pitch_flow.derive_script(fixture_data())
    lines = result["lines"]
    assert lines["b2"] == "Your openings are stronger than theirs."
    assert lines["b3"] == "You lose people at the end: nowhere to buy, nothing to trust."
    assert lines["b5"] == "Backed by a sixty-nine-parameter analysis per creative."
    assert result["strength"]["name"] == "Stop"
    assert result["weak"]["name"] == "Act"
    assert lines["b4"] == "This analysis pack gives you decisions, what to fix, what to A-B test, and when."
    assert result["total_words"] == 64
    assert pitch_flow.qc_script(lines, fixture_data())["issues"] == []


def test_blue_tokai_script_derivation():
    data = blue_tokai_data()
    result = pitch_flow.derive_script(data)
    lines = result["lines"]
    assert lines["b1b"] == "We looked at your ad beside your rivals'."
    assert lines["b2"] == "Your ask is stronger than theirs."
    assert lines["b3"] == "You lose people at the promise: a code, not the coffee."
    assert lines["b4"] == "This analysis pack gives you decisions, what to fix, what to A-B test, and when."
    assert lines["b5"] == "Backed by a fifty-four-parameter analysis per creative."
    assert result["total_words"] == 63
    assert pitch_flow.qc_script(lines, data)["issues"] == []


def test_blue_tokai_conversational_script():
    data = blue_tokai_data()
    lines = {
        "b1a": "Hi, Pinaka Studio here.",
        "b1b": "We looked at your ad beside your rivals'.",
        "b2": "Your ask is actually stronger than theirs.",
        "b3": "Your offer code leads. The coffee promise is behind.",
        "b4": "This analysis pack gives you decisions, what to fix, what to A-B test, and when.",
        "b5": "Backed by a fifty-four-parameter analysis per creative.",
        "b6": "That's Pinaka Studio, an AI plus human crew. Book your free call.",
    }
    qc = pitch_flow.qc_script(lines, data)
    assert qc["issues"] == []
    assert qc["total"] == 62
    assert ". " in lines["b3"]
    assert "offer code" in lines["b3"].lower()


def test_fixed_script_accepts_the_meeting_voice():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    qc = pitch_flow.qc_script(lines, fixture_data())
    assert qc["issues"] == []
    assert any("meeting voice" in warning for warning in qc["warnings"])


def test_script_qc_allows_second_person_creative_language():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b1b"] = "Your creative sits beside your rivals'."
    assert pitch_flow.qc_script(lines, fixture_data())["issues"] == []


def test_script_qc_rejects_filler_and_digits():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b1b"] = "But watch the end: you lose the sale."
    lines["b5"] = "We checked every creative on 69 parameters."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("filler" in issue for issue in issues)
    assert any("digits" in issue for issue in issues)


def test_script_qc_rejects_client_name():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b1b"] = "Brand looked at its ads beside its rivals'."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("client's name" in issue for issue in issues)


def test_script_qc_rejects_wrong_b4_order():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b4"] = "This analysis pack gives you what to fix, decisions, what to A-B test, and when."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("b4 phrase" in issue for issue in issues)


def test_script_qc_rejects_missing_brand_mention():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b6"] = "That's the studio, an AI plus human crew. Book your free call."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("Pinaka Studio" in issue for issue in issues)


def test_script_qc_rejects_lowercase_client_name():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b1b"] = "brand looked at its ads beside its rivals'."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("client's name" in issue for issue in issues)


def test_script_qc_rejects_lowercase_real_brand():
    data = fixture_data("Foxtale")
    lines = pitch_flow.derive_script(data)["lines"]
    lines["b1b"] = "foxtale looked at its ads beside its rivals'."
    issues = pitch_flow.qc_script(lines, data)["issues"]
    assert any("client's name" in issue for issue in issues)


def test_script_qc_allows_generic_stage_word():
    data = fixture_data("Brand")
    data["stages"] = [
        {"name": "Stop", "per_brand": {"Brand": 0.9}, "rivals": 0.7},
        {"name": "Remember", "per_brand": {"Brand": 0.4}, "rivals": 0.8},
    ]
    lines = pitch_flow.derive_script(data)["lines"]
    assert "the brand" in lines["b3"]
    assert pitch_flow.qc_script(lines, data)["issues"] == []


def test_script_qc_rejects_edited_generic_brand_in_b3():
    data = fixture_data("Brand")
    lines = pitch_flow.derive_script(data)["lines"]
    lines["b3"] = "You lose people at the Brand: nowhere to buy, nothing to trust."
    issues = pitch_flow.qc_script(lines, data)["issues"]
    assert any("client's name" in issue for issue in issues)


def test_script_qc_rejects_generic_brand_in_b1b():
    data = fixture_data("Brand")
    lines = pitch_flow.derive_script(data)["lines"]
    lines["b1b"] = "The Brand looked at your ads beside your rivals'."
    issues = pitch_flow.qc_script(lines, data)["issues"]
    assert any("client's name" in issue for issue in issues)


def test_fingerprint_tracks_focal_ids():
    base = fixture_data()
    changed = fixture_data()
    changed["meta"]["focal_ids"] = ["A-3"]
    assert pitch_flow.deck_fingerprint(base) != pitch_flow.deck_fingerprint(changed)


def test_script_qc_rejects_million_count():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b5"] = "We checked every creative on sixty-nine million parameters."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("codebook count" in issue for issue in issues)


def test_script_qc_rejects_capitalized_name_in_b3():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b3"] = "You lose people at Brand: nowhere to buy, nothing to trust."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("client's name" in issue for issue in issues)


def test_script_qc_rejects_wrong_parameter_count():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b5"] = "We checked every creative on ninety-nine parameters."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("codebook count" in issue for issue in issues)


def test_b3_stays_within_limit_for_long_flags():
    data = fixture_data()
    data["flags"] = [
        {"flag": "Low text legibility",
         "per_creative": {"A-1": 1, "A-2": 1, "A-3": 1}},
        {"flag": "Key element under platform UI",
         "per_creative": {"A-1": 1, "A-2": 1, "A-3": 1}},
    ]
    result = pitch_flow.derive_script(data)
    assert len(result["lines"]["b3"].split()) <= 13
    assert "text you cannot read" in result["lines"]["b3"]
    assert "hidden text" in result["lines"]["b3"]


def test_existing_script_is_reused_and_not_overwritten(tmp_path):
    deck, data, _ = make_deck(tmp_path)
    project = tmp_path / "pitch"
    project.mkdir()
    custom = pitch_flow.derive_script(data)["lines"]
    custom["b1b"] = "Your ads sit beside your rivals'."
    (project / "script.json").write_text(
        json.dumps({"_note": "keep this", "lines": custom}, ensure_ascii=False),
        encoding="utf-8")
    (project / "script_meta.json").write_text(
        json.dumps({"deck_fingerprint": pitch_flow.deck_fingerprint(data),
                    "source": "approved"}), encoding="utf-8")
    result = pitch_flow.build(deck.parent, deck=deck, out=project, plan_only=True)
    assert Path(result["script_source"]).resolve() == (project / "script.json").resolve()
    kept = json.loads((project / "script.json").read_text(encoding="utf-8"))
    assert kept["_note"] == "keep this"
    assert kept["lines"]["b1b"] == "Your ads sit beside your rivals'."
    pitch_flow.build(deck.parent, deck=deck, out=project, plan_only=True, rederive=True)
    replaced = json.loads((project / "script.json").read_text(encoding="utf-8"))
    assert replaced["lines"]["b1b"] == "We looked at your ads beside your rivals'."


def test_changed_deck_requires_script_review(tmp_path):
    deck, data, _ = make_deck(tmp_path)
    project = tmp_path / "pitch"
    project.mkdir()
    custom = pitch_flow.derive_script(data)["lines"]
    custom["b1b"] = "Your ads sit beside your rivals'."
    (project / "script.json").write_text(
        json.dumps({"lines": custom}, ensure_ascii=False), encoding="utf-8")
    (project / "script_meta.json").write_text(
        json.dumps({"deck_fingerprint": pitch_flow.deck_fingerprint(data),
                    "source": "approved"}), encoding="utf-8")
    changed = json.loads((deck / "deck-data.json").read_text(encoding="utf-8"))
    changed["stages"][0]["per_brand"]["Brand"] = 0.1
    (deck / "deck-data.json").write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(RuntimeError, match="differs from the current deck"):
        pitch_flow.build(deck.parent, deck=deck, out=project, plan_only=True)


def test_missing_deck_marks_failed_and_invalidates(tmp_path):
    project = tmp_path / "pitch"
    project.mkdir()
    (project / "pitch_qc.json").write_text("{}", encoding="utf-8")
    (project / "Pinaka Studio pitch 30s - Indian male voice.mp4").write_bytes(b"old")
    with pytest.raises(RuntimeError):
        pitch_flow.build(tmp_path, deck=tmp_path / "missing", out=project)
    assert not (project / "pitch_qc.json").exists()
    assert (project / "stale" / "Pinaka Studio pitch 30s - Indian male voice.mp4").is_file()
    status = json.loads((project / "pitch_status.json").read_text(encoding="utf-8"))
    assert status["state"] == "failed"


def test_plan_only_failure_marks_planning(tmp_path):
    project = tmp_path / "pitch"
    project.mkdir()
    (project / "pitch_qc.json").write_text("{}", encoding="utf-8")
    with pytest.raises(RuntimeError):
        pitch_flow.build(tmp_path, deck=tmp_path / "missing", out=project, plan_only=True)
    status = json.loads((project / "pitch_status.json").read_text(encoding="utf-8"))
    assert status["state"] == "planning"
    assert status["mode"] == "plan"
    assert "error" in status


def test_changed_focal_ids_requires_script_review(tmp_path):
    deck, data, _ = make_deck(tmp_path)
    project = tmp_path / "pitch"
    project.mkdir()
    custom = pitch_flow.derive_script(data)["lines"]
    custom["b1b"] = "Your ads sit beside your rivals'."
    (project / "script.json").write_text(
        json.dumps({"lines": custom}, ensure_ascii=False), encoding="utf-8")
    (project / "script_meta.json").write_text(
        json.dumps({"deck_fingerprint": pitch_flow.deck_fingerprint(data),
                    "source": "approved"}), encoding="utf-8")
    changed = json.loads((deck / "deck-data.json").read_text(encoding="utf-8"))
    changed["meta"]["focal_ids"] = ["A-3"]
    (deck / "deck-data.json").write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(RuntimeError, match="differs from the current deck"):
        pitch_flow.build(deck.parent, deck=deck, out=project, plan_only=True)


def test_plan_only_marks_planning_and_keeps_qc(tmp_path):
    deck, _, _ = make_deck(tmp_path)
    project = tmp_path / "pitch"
    project.mkdir()
    old_qc = '{"issues": []}'
    (project / "pitch_qc.json").write_text(old_qc, encoding="utf-8")
    (project / "pitch_status.json").write_text('{"state": "complete"}', encoding="utf-8")
    pitch_flow.build(deck.parent, deck=deck, out=project, plan_only=True)
    assert (project / "pitch_qc.json").read_text(encoding="utf-8") == old_qc
    status = json.loads((project / "pitch_status.json").read_text(encoding="utf-8"))
    assert status["state"] == "planning"
    assert status["mode"] == "plan"


def test_no_film_writes_plan_not_qc(tmp_path):
    deck, _, _ = make_deck(tmp_path)
    project = tmp_path / "pitch"
    project.mkdir()
    old_qc = '{"issues": []}'
    (project / "pitch_qc.json").write_text(old_qc, encoding="utf-8")
    pitch_flow.build(deck.parent, deck=deck, out=project, film=False, voices=[])
    assert (project / "pitch_qc.json").read_text(encoding="utf-8") == old_qc
    assert (project / "pitch_plan.json").is_file()
    status = json.loads((project / "pitch_status.json").read_text(encoding="utf-8"))
    assert status["state"] == "planning"
    assert status["mode"] == "stills"


def test_build_resolves_relative_paths(tmp_path, monkeypatch):
    deck, _, _ = make_deck(tmp_path)
    run = tmp_path / "run"
    shutil.copytree(deck, run / "deck")
    monkeypatch.chdir(tmp_path)
    result = pitch_flow.build(Path("run"), plan_only=True)
    assert Path(result["project"]).is_absolute()
    assert (run / "pitch" / "script.json").is_file()


def test_begin_run_invalidates_prior_deliverables(tmp_path):
    project = tmp_path / "pitch"
    project.mkdir()
    (project / "Pinaka Studio pitch 30s - Indian male voice.mp4").write_bytes(b"old")
    (project / "thumbnail-1920.jpg").write_bytes(b"old")
    (project / "pitch_qc.json").write_text("{}", encoding="utf-8")
    pitch_flow._begin_run(project)
    assert not (project / "pitch_qc.json").exists()
    assert (project / "stale" / "Pinaka Studio pitch 30s - Indian male voice.mp4").is_file()
    assert (project / "stale" / "thumbnail-1920.jpg").is_file()
    status = json.loads((project / "pitch_status.json").read_text(encoding="utf-8"))
    assert status["state"] == "running"


def test_failed_build_invalidates_qc_and_writes_failed_status(tmp_path):
    deck, data, _ = make_deck(tmp_path)
    project = tmp_path / "pitch"
    project.mkdir()
    (project / "pitch_qc.json").write_text("{}", encoding="utf-8")
    (project / "Pinaka Studio pitch 30s - Indian male voice.mp4").write_bytes(b"old")
    lines = pitch_flow.derive_script(data)["lines"]
    lines["b5"] = "We checked every creative on ninety-nine parameters."
    (project / "script.json").write_text(
        json.dumps({"lines": lines}, ensure_ascii=False), encoding="utf-8")
    (project / "script_meta.json").write_text(
        json.dumps({"deck_fingerprint": pitch_flow.deck_fingerprint(data),
                    "source": "approved"}), encoding="utf-8")
    with pytest.raises(RuntimeError):
        pitch_flow.build(deck.parent, deck=deck, out=project)
    assert not (project / "pitch_qc.json").exists()
    assert (project / "stale" / "Pinaka Studio pitch 30s - Indian male voice.mp4").is_file()
    status = json.loads((project / "pitch_status.json").read_text(encoding="utf-8"))
    assert status["state"] == "failed"
    assert "codebook count" in status["error"]


def test_page_uses_the_pins_cue():
    page = (ROOT / "tools" / "pitch_video" / "template" / "page_png.html").read_text(
        encoding="utf-8")
    assert "const pins = Math.max(11.65, Number(C.pins) || 12.0)" in page
    assert "pins + 0.9" in page


def test_project_script_round_trips_unicode(tmp_path):
    deck, data, slides = make_deck(tmp_path)
    lines = pitch_flow.derive_script(data)["lines"]
    lines["b1b"] = "We looked at your ads beside your rivals’."
    project = tmp_path / "pitch"
    pitch_flow.write_project(project, data, slides, lines)
    raw = (project / "script.json").read_text(encoding="utf-8")
    assert "rivals’" in raw
    assert json.loads(raw)["lines"]["b1b"].endswith("rivals’.")


def test_custom_slide_map_uses_the_requested_pngs(tmp_path):
    deck, _, _ = make_deck(tmp_path)
    mapping = dict(pitch_flow.SLIDE_MAP)
    mapping.update({"cover": 10, "glance": 11, "grid": 6})
    _, slides = pitch_flow.load_deck(deck, slide_map=mapping)
    assert slides["cover"].name == "slide-10.png"
    assert slides["glance"].name == "slide-11.png"
    assert slides["grid"].name == "slide-6.png"


def test_page_options_are_injected(tmp_path):
    deck, data, slides = make_deck(tmp_path)
    lines = pitch_flow.derive_script(data)["lines"]
    project = tmp_path / "pitch"
    pitch_flow.write_project(project, data, slides, lines,
                             page_options={"gridRings": False, "introEnd": 2.1})
    page = (project / "video.html").read_text(encoding="utf-8")
    assert 'window.PAGE_OPTIONS = {"gridRings": false, "introEnd": 2.1};' in page
    assert "<!--PAGE_OPTIONS-->" not in page


def test_fixed_intro_asset_is_present():
    intro = ROOT / "tools" / "pitch_video" / "template" / "assets" / "pinaka-intro-2.5s.mp4"
    assert intro.is_file()
    assert intro.stat().st_size > 100_000


def test_write_project_builds_the_page_and_script(tmp_path):
    from PIL import Image
    deck = tmp_path / "deck"
    (deck / "out").mkdir(parents=True)
    for n in range(1, 17):
        Image.new("RGB", (32, 18), "white").save(deck / "out" / f"slide-{n}.png")
    data = fixture_data()
    slides = {sid: deck / "out" / f"slide-{pitch_flow.SLIDE_MAP[sid]}.png"
              for sid in pitch_flow.SLIDE_ORDER}
    lines = pitch_flow.derive_script(data)["lines"]
    project = tmp_path / "pitch"
    report = pitch_flow.write_project(project, data, slides, lines)
    assert report["qc"]["issues"] == []
    assert report["total_words"] == 64
    assert (project / "script.json").is_file()
    assert (project / "timeline.json").is_file()
    assert (project / "script_report.json").is_file()
    assert len(list((project / "slides").glob("*.png"))) == 11
    page = (project / "video.html").read_text(encoding="utf-8")
    assert 'id="L-cover"' in page
    assert 'id="L-grid"' in page
    assert 'id="grid-fix"' in page
    assert "window.renderAll" in page
    timeline = json.loads((project / "timeline.json").read_text(encoding="utf-8"))
    assert timeline["start"]["b1a"] == 1.45
    assert timeline["slot"]["b6_must_end_by"] == 29.0


def test_template_qr_decodes_to_the_booking_link():
    import pytest
    cv2 = pytest.importorskip("cv2")
    qr = ROOT / "tools" / "pitch_video" / "template" / "assets" / "qr-calendly.png"
    image = cv2.imread(str(qr))
    data, _, _ = cv2.QRCodeDetector().detectAndDecode(image)
    assert "calendly.com/rs-pinakaintelligence/30min" in data
