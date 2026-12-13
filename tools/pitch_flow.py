"""Build the 30-second Pinaka Studio pitch video from a rendered creative deck.

The deck is the source of truth. The script is derived from the same
``deck-data.json`` that drives slide 2 (strength), slide 3 (gap) and the codebook
count. The picture is the deck's rendered PNGs, not a second HTML build.

  python tools/pitch_flow.py runs/<run>                 # plan + both voices + QC
  python tools/pitch_flow.py runs/<run> --plan-only     # script, timeline, page
  python tools/pitch_flow.py runs/<run> --voice male    # one configured voice

The fixed shape is the supplied 30-second template: logo intro + temple bell,
cover, glance, annotated ad, choices, fix/test grid, roadmap, four annexes,
offer, QR end card. Only the script lines and the slides change per client.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
PITCH = HERE / "pitch_video"
SCRIPTS = PITCH / "scripts"
TEMPLATE = PITCH / "template"

SLIDE_MAP = {
    "cover": 1, "glance": 2, "ad": 3, "choices": 4, "grid": 5,
    "roadmap": 6, "offer": 7, "scorecard": 9, "flags": 11,
    "rivals": 12, "profile": 13,
}
SLIDE_ORDER = ["cover", "glance", "ad", "choices", "grid", "roadmap",
               "offer", "scorecard", "flags", "profile", "rivals"]

TIMELINE = {
    "_note": ("Seconds. Voice lines start at these times; each must fit its slot. "
              "b1a starts 1 s after the bell strike (0.44 s). b6 starts 0.35 s after b5 ends."),
    "start": {"b1a": 1.45, "b1b": 3.45, "b2": 6.45, "b3": 10.25,
              "b4": 14.8, "b5": 20.25},
    "slot": {"b1a": 1.9, "b1b": 2.85, "b2": 3.6, "b3": 4.35,
             "b4": 5.4, "b5": 4.0, "b6_must_end_by": 29.0},
    "max_speed": 1.12,
    "end": 30.0,
}

ASSETS = [
    "bell.wav", "tile-ice.png", "chev-back.png", "chev-front.png",
    "logo-ice-hq.png", "qr-calendly.png",
    "space-grotesk-latin-500-normal.woff2", "space-grotesk-latin-700-normal.woff2",
    "inter-latin-400-normal.woff2", "inter-latin-600-normal.woff2",
]

DEFAULT_VOICES = [
    {"voice": "hm_omega:0.7+hm_psi:0.3", "name": "male_blend", "label": "Indian male voice"},
    {"voice": "hf_alpha", "name": "female", "label": "Indian female voice"},
]

STAGE_STRENGTH = {
    "Stop": "openings", "Get": "messages", "Trust": "proof points",
    "Remember": "brand cues", "Act": "buying steps", "Fit": "placements",
}
STAGE_WEAK = {
    "Stop": "the opening", "Get": "the message", "Trust": "the proof",
    "Remember": "the brand", "Act": "the end", "Fit": "the placement",
}
GAP_PHRASES = {
    "No place to buy shown": "nowhere to buy",
    "No hard trust signal": "nothing to trust",
    "CTA is not a direct action": "no clear next step",
    "Brand appears after 2 s": "no brand early",
    "Low text legibility": "text you cannot read",
    "Key element under platform UI": "text hidden by the app",
    "Promise needs sound on": "a promise you cannot hear",
    "Opener is generic": "a generic opening",
    "Conversion ad with no incentive": "no reason to act now",
    "Ready-to-buy pitch with no offer": "no offer",
}
GAP_ORDER = {
    "No place to buy shown": 0,
    "No hard trust signal": 1,
    "CTA is not a direct action": 2,
    "Brand appears after 2 s": 3,
    "Low text legibility": 4,
    "Key element under platform UI": 5,
    "Promise needs sound on": 6,
    "Opener is generic": 7,
}
FILLER = ["Good news first", "But watch the end", "Here's what stood out",
          "That part's working", "Quick one", "Clearly", "Let's talk"]

ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
        "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
        "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
        "eighty", "ninety"]


def number_words(n: int) -> str:
    n = int(n)
    if n < 20:
        return ONES[n]
    if n < 100:
        tens, ones = divmod(n, 10)
        return TENS[tens] + (("-" + ONES[ones]) if ones else "")
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        out = ONES[hundreds] + " hundred"
        return out + ((" and " + number_words(rest)) if rest else "")
    return str(n)


def word_count(lines: dict) -> int:
    return sum(len(str(text).replace("—", " ").split()) for text in lines.values())


def stage_rows(data: dict) -> list[dict]:
    focal = data["meta"]["focal"]
    rows = []
    for stage in data.get("stages", []):
        if stage.get("name") == "Overall":
            continue
        f = (stage.get("per_brand") or {}).get(focal)
        r = stage.get("rivals")
        if f is None or r is None:
            continue
        rows.append({"name": stage["name"], "focal": float(f),
                     "rivals": float(r), "gap": float(f) - float(r)})
    if not rows:
        raise RuntimeError("deck-data.json has no usable stage rows")
    return rows


def gap_phrase(data: dict) -> tuple[str, list[dict]]:
    focal_ids = set(data["meta"]["focal_ids"])
    rows = []
    for index, flag in enumerate(data.get("flags", [])):
        n = sum(1 for cid, value in (flag.get("per_creative") or {}).items()
                if value and cid in focal_ids)
        if n:
            rows.append((n, index, flag["flag"]))
    rows.sort(key=lambda row: (-row[0], GAP_ORDER.get(row[2], 99), row[1]))
    phrases = []
    for _, _, flag in rows:
        phrase = GAP_PHRASES.get(flag)
        if not phrase:
            phrase = flag.lower()
            if not phrase.startswith("no "):
                phrase = "no " + phrase
        if phrase not in phrases:
            phrases.append(phrase)
        if len(phrases) == 2:
            break
    if not phrases:
        phrases = ["no clear reason to act"]
    detail = [{"flag": flag, "focal_ads": n} for n, _, flag in rows]
    return ", ".join(phrases), detail


def derive_script(data: dict) -> dict:
    rows = stage_rows(data)
    best = max(rows, key=lambda row: row["gap"])
    worst = min(rows, key=lambda row: row["gap"])
    strength = STAGE_STRENGTH.get(best["name"], best["name"].lower())
    weak = STAGE_WEAK.get(worst["name"], worst["name"].lower())
    b2 = (f"Your {strength} are stronger than theirs." if best["gap"] > 0.02
          else f"Your {strength} hold up best against theirs.")
    gap, flag_rows = gap_phrase(data)
    b3 = f"You lose people at {weak}: {gap}."
    parameters = len(data.get("matrix") or data.get("parameters") or data.get("params") or [])
    if not parameters:
        raise RuntimeError("deck-data.json has no codebook matrix")
    lines = {
        "b1a": "Hi, Pinaka Studio here.",
        "b1b": "We looked at your ads beside your rivals'.",
        "b2": b2,
        "b3": b3,
        "b4": "In the pack: the big calls, what to fix, what to A-B test, and when.",
        "b5": f"We checked every creative on {number_words(parameters)} parameters.",
        "b6": "That's Pinaka Studio, an AI plus human crew. Book your free call.",
    }
    return {"lines": lines, "strength": best, "weak": worst,
            "gap_flags": flag_rows, "parameters": parameters,
            "total_words": word_count(lines)}


def qc_script(lines: dict, data: dict | None = None) -> dict:
    issues, warnings = [], []
    expected = ["b1a", "b1b", "b2", "b3", "b4", "b5", "b6"]
    if list(lines) != expected:
        issues.append("script must have exactly b1a, b1b, b2, b3, b4, b5, b6")
    words = {key: len(str(lines.get(key, "")).split()) for key in expected}
    total = sum(words.values())
    if not 55 <= total <= 72:
        issues.append(f"script is {total} words; keep it between 55 and 72")
    limits = {"b1b": 9, "b2": 8, "b3": 13, "b4": 15, "b5": 8}
    for key, limit in limits.items():
        if words.get(key, 0) > limit:
            issues.append(f"{key} has {words[key]} words; limit is {limit}")
    text = " ".join(str(lines.get(key, "")) for key in expected)
    if sum(str(v).count("Pinaka Studio") for v in lines.values()) != 2:
        issues.append("Pinaka Studio must be spoken exactly twice (b1a and b6)")
    if "Pinaka Studio" not in lines.get("b1a", "") or "Pinaka Studio" not in lines.get("b6", ""):
        issues.append("b1a and b6 must each name Pinaka Studio")
    if ":" not in lines.get("b3", ""):
        issues.append("b3 needs a colon between the weak stage and the gap")
    if "," not in lines.get("b6", ""):
        issues.append("b6 needs a comma after the brand name")
    if len([p for p in lines.get("b4", "").split(",") if p.strip()]) != 4:
        issues.append("b4 must have exactly four comma phrases")
    else:
        phrases = [p.strip().lower() for p in lines["b4"].split(",") if p.strip()]
        for i, need in enumerate(("big calls", "fix", "test", "when")):
            if need not in phrases[i]:
                issues.append(f"b4 phrase {i + 1} must be the {need} phrase")
        if "a-b test" not in phrases[2]:
            issues.append('b4 must say "A-B test"')
    if re.search(r"\d", text):
        issues.append("write numbers in words; no digits in the spoken script")
    for phrase in FILLER:
        if phrase.lower() in text.lower():
            issues.append(f"filler phrase in the first 15 s: {phrase}")
    if re.search(r"\bso\b", " ".join(str(lines.get(k, "")) for k in ("b1a", "b1b", "b2", "b3")),
                 flags=re.IGNORECASE):
        issues.append("filler word in the first 15 s: So")
    b5 = lines.get("b5", "").lower()
    if "creative" not in b5:
        issues.append('b5 must say "creative", not "ad"')
    if "parameters" not in b5:
        issues.append("b5 must name the parameter count")
    if re.search(r"\bads?\b", b5):
        issues.append('b5 must not say "ad"')
    if data:
        focal = str(data["meta"]["focal"])
        if re.search(rf"\b{re.escape(focal)}\b", text):
            issues.append("the client's name must never be spoken")
    if lines.get("b1a") != "Hi, Pinaka Studio here.":
        issues.append("b1a is fixed")
    if lines.get("b6") != "That's Pinaka Studio, an AI plus human crew. Book your free call.":
        issues.append("b6 is fixed")
    if not issues:
        warnings.append("spoken pitch uses the approved meeting voice ('we'); the written deck stays second-person")
    return {"issues": issues, "warnings": warnings, "words": words, "total": total}


def load_deck(deck: Path) -> tuple[dict, dict]:
    deck = Path(deck)
    data_path = deck / "deck-data.json"
    if not data_path.is_file():
        raise RuntimeError(f"{data_path} missing; run the deck stage first")
    data = json.loads(data_path.read_text(encoding="utf-8"))
    slides, missing = {}, []
    for sid in SLIDE_ORDER:
        path = deck / "out" / f"slide-{SLIDE_MAP[sid]}.png"
        if path.is_file():
            slides[sid] = path
        else:
            missing.append(str(path))
    if missing:
        raise RuntimeError("deck render missing: " + ", ".join(missing[:4]))
    return data, slides


def load_script(path: Path) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    lines = raw.get("lines", raw)
    return {key: str(value).strip() for key, value in lines.items()}


def write_project(project: Path, data: dict, slides: dict, lines: dict,
                  qr: Path | None = None) -> dict:
    project = Path(project)
    (project / "assets").mkdir(parents=True, exist_ok=True)
    (project / "slides").mkdir(parents=True, exist_ok=True)
    for name in ASSETS:
        src = TEMPLATE / "assets" / name
        if not src.is_file():
            raise RuntimeError(f"pitch asset missing: {src}")
        if name == "qr-calendly.png" and qr:
            shutil.copy2(qr, project / "assets" / name)
        else:
            shutil.copy2(src, project / "assets" / name)
    for sid, src in slides.items():
        shutil.copy2(src, project / "slides" / f"{sid}.png")

    (project / "script.json").write_text(
        json.dumps({"_note": "One line per beat. Edit the words, keep the ids. "
                             "b4: big calls, fix, test, when.", "lines": lines},
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (project / "timeline.json").write_text(
        json.dumps(TIMELINE, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    report = {
        "lines": lines,
        "words": {key: len(value.split()) for key, value in lines.items()},
        "total_words": word_count(lines),
        "qc": qc_script(lines, data),
        "derived": derive_script(data),
    }
    (project / "script_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    page = (TEMPLATE / "page_png.html").read_text(encoding="utf-8")
    focal = html.escape(str(data["meta"]["focal"]))
    layers = []
    for sid in SLIDE_ORDER:
        rings = ('<div class="grid-ring" id="grid-fix"></div>'
                 '<div class="grid-ring" id="grid-test"></div>') if sid == "grid" else ""
        layers.append(
            f'<div class="layer" id="L-{sid}"><div class="cam">'
            f'<img src="slides/{sid}.png" alt="{focal} deck slide {SLIDE_MAP[sid]}">'
            f'{rings}</div></div>')
    layers = "\n".join(layers)
    page = page.replace("<!--LAYERS-->", layers)
    (project / "video.html").write_text(page, encoding="utf-8")
    return report


def _run(script: Path, *args) -> str:
    cmd = [sys.executable, str(script), *map(str, args)]
    result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr)
    if result.returncode:
        raise RuntimeError(f"{script.name} failed ({result.returncode})")
    return result.stdout.strip()


def _ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)], text=True).strip()
    return float(out)


def _embed_cover(output: Path, still: Path, project: Path) -> dict:
    """Make 1920 and 1280 thumbnails and attach the 1920 one as MP4 cover art."""
    from PIL import Image
    if not still.is_file():
        raise RuntimeError(f"cover still missing: {still}")
    image = Image.open(still).convert("RGB")
    large = project / "thumbnail-1920.jpg"
    small = project / "thumbnail-1280.jpg"
    image.save(large, quality=92)
    image.resize((1280, 720), Image.LANCZOS).save(small, quality=92)
    tmp = output.with_name(output.stem + ".cover.mp4")
    subprocess.check_call(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(output), "-i", str(large),
         "-map", "0", "-map", "1", "-c", "copy", "-c:v:1", "mjpeg",
         "-disposition:v:1", "attached_pic", str(tmp)])
    output.unlink(missing_ok=True)
    tmp.replace(output)
    return {"thumbnail_1920": str(large), "thumbnail_1280": str(small)}


def _qr_decode(path: Path) -> dict:
    try:
        import cv2
    except ImportError:
        return {"ok": None, "reason": "opencv not installed"}
    image = cv2.imread(str(path))
    if image is None:
        return {"ok": False, "reason": "still not readable"}
    detector = cv2.QRCodeDetector()
    data, _, _ = detector.detectAndDecode(image)
    if not data:
        ok, decoded, _, _ = detector.detectAndDecodeMulti(image)
        data = decoded[0] if ok and decoded else ""
    return {"ok": bool(data), "data": data}


def _voice_qc(project: Path, name: str, output: Path) -> dict:
    issues = []
    duration = _ffprobe_duration(output)
    if abs(duration - 30.0) > 0.06:
        issues.append(f"{name}: {duration:.3f}s, expected 30.0s")
    if output.stat().st_size < 500_000:
        issues.append(f"{name}: output is under 500 KB")
    try:
        probe = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(output)],
            text=True))
        cover = any(stream.get("disposition", {}).get("attached_pic") == 1
                    for stream in probe.get("streams", []))
    except (ValueError, subprocess.SubprocessError):
        cover = False
    if not cover:
        issues.append(f"{name}: cover art is not attached")
    cues = json.loads((project / "audio" / name / "cues.json").read_text(encoding="utf-8"))
    lengths = json.loads((project / "audio" / name / "lengths.json").read_text(encoding="utf-8"))
    if not 10.1 < cues.get("pins", 0) < 14.7:
        issues.append(f"{name}: pins cue {cues.get('pins')} is outside the ad slide")
    if not cues.get("gridStart", 0) < cues.get("road", 0):
        issues.append(f"{name}: grid cue is after the roadmap cue")
    if not cues.get("annexEnd", 0) < cues.get("v6", 0):
        issues.append(f"{name}: annex cue is after the close")
    if not cues.get("v6", 0) < cues.get("endStart", 30) < 29.2:
        issues.append(f"{name}: end card cue {cues.get('endStart')} is outside the close")
    for key, slot in TIMELINE["slot"].items():
        if key == "b6_must_end_by":
            continue
        seconds = float(lengths.get(key, {}).get("seconds", 0))
        if seconds > slot + 0.01:
            issues.append(f"{name}: {key} is {seconds:.2f}s, over its {slot}s slot")
    b6_end = float(cues["voStart"]["b6"]) + float(lengths["b6"]["seconds"])
    if b6_end > 29.01:
        issues.append(f"{name}: voice ends at {b6_end:.2f}s, after 29.0s")
    still = project / "stills" / "t029.50.jpg"
    qr = _qr_decode(still) if still.is_file() else {"ok": False, "reason": "still missing"}
    if not qr.get("ok"):
        issues.append(f"{name}: QR did not decode from the 29.5s still")
    elif "calendly.com/rs-pinakaintelligence/30min" not in str(qr.get("data")):
        issues.append(f"{name}: QR points to {qr.get('data')!r}, not the booking link")
    return {"name": name, "output": str(output), "duration": round(duration, 3),
            "cover": bool(cover), "thumbnail_1920": str(project / "thumbnail-1920.jpg"),
            "thumbnail_1280": str(project / "thumbnail-1280.jpg"),
            "cues": cues, "lengths": lengths, "qr": qr, "issues": issues}


def build(run: Path, deck: Path | None = None, out: Path | None = None,
          voices: list[dict] | None = None, script: Path | None = None,
          plan_only: bool = False, film: bool = True) -> dict:
    run = Path(run)
    deck = Path(deck) if deck else run / "deck"
    project = Path(out) if out else run / "pitch"
    data, slides = load_deck(deck)
    lines = load_script(script) if script else derive_script(data)["lines"]
    report = write_project(project, data, slides, lines)
    if report["qc"]["issues"]:
        raise RuntimeError("pitch script invalid: " + "; ".join(report["qc"]["issues"]))
    for warning in report["qc"]["warnings"]:
        print("WARN", warning)
    print(f"pitch plan: {report['total_words']} words · {len(slides)} slides · {project}")
    if plan_only:
        return {"project": str(project), "script": report, "plan_only": True}

    voices = voices or DEFAULT_VOICES
    results = []
    for voice in voices:
        name = voice["name"]
        print(f"pitch voice: {voice.get('label', name)}")
        _run(SCRIPTS / "tts.py", project, "--voice", voice["voice"], "--name", name)
        _run(SCRIPTS / "cues.py", project, "--voice", name)
        stills = "1,3.2,5,7.5,11,12.5,15.5,17.5,19.5,21,23,25.5,29.5"
        still_out = _run(SCRIPTS / "film.py", project, "--voice", name, "--stills", stills)
        page_errors = []
        try:
            page_errors = json.loads(still_out.splitlines()[-1]).get("page_errors", [])
        except (ValueError, IndexError):
            page_errors = ["could not read film stills report"]
        if page_errors:
            raise RuntimeError(f"pitch page errors: {page_errors[:3]}")
        if film:
            _run(SCRIPTS / "film.py", project, "--voice", name)
            out_name = f"Pinaka Studio pitch 30s - {voice.get('label', name)}.mp4"
            _run(SCRIPTS / "mix.py", project, "--voice", name, "--out", out_name)
            output = project / out_name
            _embed_cover(output, project / "stills" / "t005.00.jpg", project)
            result = _voice_qc(project, name, output)
            results.append(result)
            if result["issues"]:
                for issue in result["issues"]:
                    print("ISSUE", issue)
            else:
                print(f"pitch ready: {output.name} · {result['duration']}s · QR ok")
    qc = {"project": str(project), "script": report, "voices": results,
          "issues": [issue for result in results for issue in result["issues"]]}
    (project / "pitch_qc.json").write_text(
        json.dumps(qc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return qc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--deck", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--script", type=Path)
    parser.add_argument("--voice", help="voice folder name from v21_config.json")
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--no-film", action="store_true")
    args = parser.parse_args()
    voices = None
    if args.voice:
        config = args.run / "v21_config.json"
        if config.is_file():
            configured = (json.loads(config.read_text(encoding="utf-8")).get("pitch") or {}).get("voices") or []
            voices = [v for v in configured if v.get("name") == args.voice]
        if not voices:
            voices = [v for v in DEFAULT_VOICES if v["name"] == args.voice]
        if not voices:
            parser.error(f"unknown voice: {args.voice}")
    try:
        result = build(args.run, deck=args.deck, out=args.out, voices=voices,
                       script=args.script, plan_only=args.plan_only, film=not args.no_film)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print("BLOCKED", exc, file=sys.stderr)
        return 1
    return 1 if result.get("issues") else 0


if __name__ == "__main__":
    sys.exit(main())
