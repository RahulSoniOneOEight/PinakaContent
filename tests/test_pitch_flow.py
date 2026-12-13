import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pitch_flow  # noqa: E402


def fixture_data():
    return {
        "meta": {"focal": "Brand", "focal_ids": ["A-1", "A-2", "A-3"]},
        "stages": [
            {"name": "Stop", "per_brand": {"Brand": 0.9}, "rivals": 0.7},
            {"name": "Act", "per_brand": {"Brand": 0.4}, "rivals": 0.8},
            {"name": "Overall", "per_brand": {"Brand": 0.7}, "rivals": 0.7},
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
    assert lines["b5"] == "We checked every creative on sixty-nine parameters."
    assert result["strength"]["name"] == "Stop"
    assert result["weak"]["name"] == "Act"
    assert result["total_words"] == 64
    assert pitch_flow.qc_script(lines, fixture_data())["issues"] == []


def test_fixed_script_accepts_the_meeting_voice():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    qc = pitch_flow.qc_script(lines, fixture_data())
    assert qc["issues"] == []
    assert any("meeting voice" in warning for warning in qc["warnings"])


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
    lines["b4"] = "In the pack: what to fix, the big calls, what to A-B test, and when."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("b4 phrase" in issue for issue in issues)


def test_script_qc_rejects_missing_brand_mention():
    lines = pitch_flow.derive_script(fixture_data())["lines"]
    lines["b6"] = "That's the studio, an AI plus human crew. Book your free call."
    issues = pitch_flow.qc_script(lines, fixture_data())["issues"]
    assert any("Pinaka Studio" in issue for issue in issues)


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
