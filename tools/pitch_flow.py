"""Build the 30-second Pinaka Studio pitch video from a rendered creative deck.

The deck is the source of truth. The script is derived from the same
``deck-data.json`` that drives slide 2 (strength), slide 3 (gap) and the codebook
count. The picture is the deck's rendered PNGs, not a second HTML build.

  python tools/pitch_flow.py runs/<run>                 # plan + both voices + QC
  python tools/pitch_flow.py runs/<run> --plan-only     # script, timeline, page
  python tools/pitch_flow.py runs/<run> --voice male    # one configured voice
  python tools/pitch_flow.py runs/<run> --rederive      # replace pitch/script.json
  python tools/pitch_flow.py runs/<run> --slide-map map.json  # different deck order
  python tools/pitch_flow.py runs/<run> --page-options page.json  # wide ad/glance, no rings

Every full render starts with the fixed `assets/pinaka-intro-2.5s.mp4`:
the actual logo build runs to 2.1 s, then fades into the client's cover.

An existing ``pitch/script.json`` is reused only for the deck fingerprint it was
approved for; a changed deck requires ``--script`` or ``--rederive``. Plan-only
and no-film runs mark ``pitch_status.json`` as planning and never replace the
delivery QC.


The fixed shape is the supplied 30-second template: logo intro + temple bell,
cover, glance, annotated ad, choices, fix/test grid, roadmap, four annexes,
offer, QR end card. Only the script lines and the slides change per client.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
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
    "start": {"b1a": 1.45, "b1b": 3.45, "b2": 7.1, "b3": 10.25,
              "b4": 14.4, "b5": 20.25},
    "slot": {"b1a": 1.9, "b1b": 2.85, "b2": 3.15, "b3": 4.35,
             "b4": 5.85, "b5": 4.0, "b6_must_end_by": 29.0},
    "max_speed": 1.12,
    "end": 30.0,
}

ASSETS = [
    "bell.wav", "tile-ice.png", "chev-back.png", "chev-front.png",
    "logo-ice-hq.png", "qr-calendly.png",
    "space-grotesk-latin-500-normal.woff2", "space-grotesk-latin-700-normal.woff2",
    "inter-latin-400-normal.woff2", "inter-latin-600-normal.woff2",
    "pinaka-intro-2.5s.mp4",
]

DEFAULT_VOICES = [
    {"voice": "hm_omega:0.7+hm_psi:0.3", "name": "male_blend", "label": "Indian male voice"},
    {"voice": "hf_alpha", "name": "female", "label": "Indian female voice"},
]

STAGE_STRENGTH = {
    "Stop": "openings", "Get": "messages", "Trust": "proof points",
    "Remember": "brand cues", "Act": "buying steps", "Fit": "placements",
    "Ask": "ask", "Promise": "promise", "Proof": "proof",
}
STAGE_WEAK = {
    "Stop": "the opening", "Get": "the message", "Trust": "the proof",
    "Remember": "the brand", "Act": "the end", "Fit": "the placement",
    "Ask": "the ask", "Promise": "the promise", "Proof": "the proof",
}
PLURAL_STRENGTHS = {"openings", "messages", "proof points", "brand cues",
                    "buying steps", "placements"}
GENERIC_BRAND_WORDS = {
    "brand", "brands", "message", "messages", "proof", "proofs",
    "opening", "openings", "end", "placement", "placements",
    "buying step", "buying steps", "brand cue", "brand cues",
    "proof point", "proof points",
}
STAGE_PHRASES = [
    "the brand", "brand cues", "the message", "messages", "the proof",
    "proof points", "the opening", "openings", "the end", "buying steps",
    "the placement", "placements",
]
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
    "Promise is a saving": "a code, not the coffee",
    "No visible proof": "nothing to trust",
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
    "Promise is a saving": 8,
    "No visible proof": 9,
}
GAP_SHORT = {
    "No place to buy shown": "nowhere to buy",
    "No hard trust signal": "nothing to trust",
    "CTA is not a direct action": "no next step",
    "Brand appears after 2 s": "no brand early",
    "Low text legibility": "unreadable text",
    "Key element under platform UI": "hidden text",
    "Promise needs sound on": "a silent promise",
    "Opener is generic": "a generic hook",
    "Conversion ad with no incentive": "no urgency",
    "Ready-to-buy pitch with no offer": "no offer",
    "Promise is a saving": "a code, not the coffee",
    "No visible proof": "nothing to trust",
}
EXPECTED_QR = "https://calendly.com/rs-pinakaintelligence/30min"
FILLER = ["Good news first", "But watch the end", "Here's what stood out",
          "That part's working", "Quick one", "Clearly", "Let's talk"]
# Audio may use second person ("you", "your", "your creative/ad"). The client's
# name is never spoken; qc_script enforces that on every line.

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


def deck_fingerprint(data: dict) -> str:
    """Fingerprint only the fields that drive b2, b3 and b5."""
    payload = {
        "focal": data["meta"]["focal"],
        "focal_ids": sorted(str(x) for x in (data["meta"].get("focal_ids") or [])),
        "stages": [{"name": s.get("name"), "per_brand": s.get("per_brand"),
                    "rivals": s.get("rivals")} for s in data.get("stages", [])],
        "flags": [{"flag": f.get("flag"), "per_creative": f.get("per_creative")}
                  for f in data.get("flags", [])],
        "parameters": len(data.get("matrix") or data.get("parameters")
                          or data.get("params") or []),
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def script_payload(lines: dict) -> str:
    return json.dumps(
        {"_note": "One line per beat. Edit the words, keep the ids. "
                  "b4: big calls, fix, test, when. Audio may use you/your/"
                  "your creative/ad; never speak the client's name.",
         "lines": lines},
        ensure_ascii=False, indent=1) + "\n"


def write_script_meta(project: Path, fingerprint: str, source: str) -> None:
    payload = {"deck_fingerprint": fingerprint, "source": source,
               "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    (project / "script_meta.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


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


def gap_phrase(data: dict, max_words: int = 7) -> tuple[str, list[dict]]:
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
        long = GAP_PHRASES.get(flag)
        if not long:
            long = flag.lower()
            if not long.startswith("no "):
                long = "no " + long
        short = GAP_SHORT.get(flag, long)
        for phrase in (long, short):
            if phrase in phrases:
                break
            if len(", ".join(phrases + [phrase]).split()) <= max_words:
                phrases.append(phrase)
                break
        if len(phrases) == 2:
            break
    if not phrases:
        phrases = ["no clear ask"]
    detail = [{"flag": flag, "focal_ads": n} for n, _, flag in rows]
    return ", ".join(phrases), detail


def derive_script(data: dict) -> dict:
    rows = stage_rows(data)
    best = max(rows, key=lambda row: row["gap"])
    worst = min(rows, key=lambda row: row["gap"])
    strength = STAGE_STRENGTH.get(best["name"], best["name"].lower())
    weak = STAGE_WEAK.get(worst["name"], worst["name"].lower())
    plural = strength in PLURAL_STRENGTHS
    if best["gap"] > 0.02:
        b2 = f"Your {strength} {'are' if plural else 'is'} stronger than theirs."
    else:
        b2 = f"Your {strength} {'hold' if plural else 'holds'} up best against theirs."
    prefix = f"You lose people at {weak}:"
    gap, flag_rows = gap_phrase(data, max_words=max(3, 13 - len(prefix.split())))
    b3 = f"{prefix} {gap}."
    parameters = len(data.get("matrix") or data.get("parameters") or data.get("params") or [])
    if not parameters:
        raise RuntimeError("deck-data.json has no codebook matrix")
    focal_ids = data["meta"].get("focal_ids") or []
    b1b = ("We looked at your ad beside your rivals'." if len(focal_ids) == 1
           else "We looked at your ads beside your rivals'.")
    lines = {
        "b1a": "Hi, Pinaka Studio here.",
        "b1b": b1b,
        "b2": b2,
        "b3": b3,
        "b4": "This analysis pack gives you decisions, what to fix, what to A-B test, and when.",
        "b5": f"Backed by a {number_words(parameters)}-parameter analysis per creative.",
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
    b3_line = lines.get("b3", "")
    if ":" not in b3_line and ". " not in b3_line:
        issues.append("b3 needs a colon or a sentence break before the gap")
    if "," not in lines.get("b6", ""):
        issues.append("b6 needs a comma after the brand name")
    if len([p for p in lines.get("b4", "").split(",") if p.strip()]) != 4:
        issues.append("b4 must have exactly four comma phrases")
    else:
        phrases = [p.strip().lower() for p in lines["b4"].split(",") if p.strip()]
        if not any(word in phrases[0] for word in ("big calls", "decisions")):
            issues.append("b4 phrase 1 must be the big-calls/decisions phrase")
        for i, need in enumerate(("fix", "test"), start=1):
            if need not in phrases[i]:
                issues.append(f"b4 phrase {i + 1} must be the {need} phrase")
        if not any(word in phrases[3] for word in ("when", "timing")):
            issues.append("b4 phrase 4 must be the when/timing phrase")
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
    if "parameter" not in b5:
        issues.append("b5 must name the parameter count")
    if re.search(r"\bads?\b", b5):
        issues.append('b5 must not say "ad"')
    if data:
        # b2/b3 legitimately contain generic stage words such as "brand cues";
        # check the other lines so a brand literally called "Brand" is not a
        # false positive, while a spoken client name anywhere else is caught.
        focal = str(data["meta"]["focal"])
        non_stage = " ".join(str(lines.get(key, ""))
                            for key in ("b1a", "b1b", "b4", "b5", "b6"))
        name_match = re.search(rf"\b{re.escape(focal)}\b", non_stage, flags=re.IGNORECASE)
        if not name_match:
            derived = derive_script(data)["lines"]
            b2 = str(lines.get("b2", ""))
            b3 = str(lines.get("b3", ""))
            if focal.lower() in GENERIC_BRAND_WORDS:
                if b2 == derived.get("b2"):
                    for phrase in STAGE_PHRASES:
                        b2 = re.sub(rf"\b{re.escape(phrase)}\b", " ", b2,
                                    flags=re.IGNORECASE)
                if b3 == derived.get("b3"):
                    for phrase in STAGE_PHRASES:
                        b3 = re.sub(rf"\b{re.escape(phrase)}\b", " ", b3,
                                    flags=re.IGNORECASE)
            name_match = re.search(rf"\b{re.escape(focal)}\b", b2 + " " + b3,
                                   flags=re.IGNORECASE)
        if name_match:
            issues.append("the client's name must never be spoken")
        parameters = len(data.get("matrix") or data.get("parameters") or data.get("params") or [])
        if parameters:
            expected = number_words(parameters)
            count_forms = (f"on {expected} parameters", f"{expected}-parameter")
            if not any(form in b5 for form in count_forms):
                issues.append(f"b5 must state the codebook count ({expected})")
        else:
            warnings.append("deck data has no codebook count; b5 count check skipped")
    if lines.get("b1a") != "Hi, Pinaka Studio here.":
        issues.append("b1a is fixed")
    if lines.get("b6") != "That's Pinaka Studio, an AI plus human crew. Book your free call.":
        issues.append("b6 is fixed")
    if not issues:
        warnings.append("spoken pitch uses the approved meeting voice ('we'); the written deck stays second-person")
    return {"issues": issues, "warnings": warnings, "words": words, "total": total}


def normalise_slide_map(slide_map: dict | None = None) -> dict:
    mapping = dict(SLIDE_MAP)
    if slide_map:
        mapping.update({str(key): int(value) for key, value in slide_map.items()})
    missing = [sid for sid in SLIDE_ORDER if sid not in mapping]
    if missing:
        raise RuntimeError("slide map missing: " + ", ".join(missing))
    return mapping


def load_deck(deck: Path, slide_map: dict | None = None) -> tuple[dict, dict]:
    deck = Path(deck)
    data_path = deck / "deck-data.json"
    if not data_path.is_file():
        raise RuntimeError(f"{data_path} missing; run the deck stage first")
    data = json.loads(data_path.read_text(encoding="utf-8"))
    mapping = normalise_slide_map(slide_map)
    slides, missing = {}, []
    for sid in SLIDE_ORDER:
        path = deck / "out" / f"slide-{mapping[sid]}.png"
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
                  qr: Path | None = None, write_script: bool = True,
                  script_source: str = "derived", fingerprint: str = "",
                  slide_map: dict | None = None,
                  page_options: dict | None = None) -> dict:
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

    if write_script:
        (project / "script.json").write_text(script_payload(lines), encoding="utf-8")
    (project / "timeline.json").write_text(
        json.dumps(TIMELINE, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    report = {
        "lines": lines,
        "script_source": script_source,
        "deck_fingerprint": fingerprint,
        "words": {key: len(value.split()) for key, value in lines.items()},
        "total_words": word_count(lines),
        "qc": qc_script(lines, data),
        "derived": derive_script(data),
    }
    (project / "script_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    page = (TEMPLATE / "page_png.html").read_text(encoding="utf-8")
    focal = html.escape(str(data["meta"]["focal"]))
    mapping = normalise_slide_map(slide_map)
    layers = []
    for sid in SLIDE_ORDER:
        rings = ('<div class="grid-ring" id="grid-fix"></div>'
                 '<div class="grid-ring" id="grid-test"></div>') if sid == "grid" else ""
        layers.append(
            f'<div class="layer" id="L-{sid}"><div class="cam">'
            f'<img src="slides/{sid}.png" alt="{focal} deck slide {mapping[sid]}">'
            f'{rings}</div></div>')
    layers = "\n".join(layers)
    page = page.replace("<!--LAYERS-->", layers)
    options = json.dumps(page_options or {}, ensure_ascii=False)
    page = page.replace("<!--PAGE_OPTIONS-->",
                        f"<script>window.PAGE_OPTIONS = {options};</script>")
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


def _prepend_intro(picture: Path, intro: Path, seconds: float = 2.1,
                   fade: float = 0.3) -> None:
    """Replace the generated page intro with the fixed Pinaka Studio intro."""
    s, f = float(seconds), float(fade)
    if not 0 < s < 30:
        raise RuntimeError(f"intro seconds must be between 0 and 30: {s}")
    tmp = picture.with_name(picture.stem + ".intro.mp4")
    filt = (
        f"[0:v]trim=0:{s},setpts=PTS-STARTPTS,fps=30,scale=1920:1080,setsar=1,"
        f"fade=t=out:st={max(0, s - f)}:d={f}[a];"
        f"[1:v]trim=start={s},setpts=PTS-STARTPTS,fps=30,scale=1920:1080,setsar=1,"
        f"fade=t=in:st=0:d={f}[b];"
        "[a][b]concat=n=2:v=1:a=0[v]"
    )
    subprocess.check_call(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(intro), "-i", str(picture),
         "-filter_complex", filt, "-map", "[v]", "-an", "-c:v", "libx264",
         "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(tmp)])
    picture.unlink(missing_ok=True)
    tmp.replace(picture)


def _intro_review_frames(output: Path, project: Path,
                         times=(0.5, 1.0, 1.5, 2.0, 2.5)) -> None:
    stills = project / "stills"
    stills.mkdir(exist_ok=True)
    for t in times:
        path = stills / f"t{t:06.2f}.jpg"
        subprocess.check_call(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}",
             "-i", str(output), "-map", "0:v:0", "-frames:v", "1",
             "-q:v", "2", str(path)])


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


def _status(project: Path, state: str, **extra) -> None:
    payload = {"state": state,
               "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    payload.update(extra)
    (project / "pitch_status.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _begin_run(project: Path) -> None:
    """Invalidate prior deliverables before a new render starts."""
    project.mkdir(parents=True, exist_ok=True)
    (project / "pitch_qc.json").unlink(missing_ok=True)
    old = (list(project.glob("Pinaka Studio pitch 30s - *.mp4"))
           + list(project.glob("thumbnail-*.jpg"))
           + list(project.glob("qr-check-*.jpg")))
    if old:
        stale = project / "stale"
        stale.mkdir(exist_ok=True)
        for path in old:
            target = stale / path.name
            target.unlink(missing_ok=True)
            path.replace(target)
    _status(project, "running")


def _probe_media(output: Path) -> dict:
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
         str(output)], text=True)
    data = json.loads(raw)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"
                  and s.get("disposition", {}).get("attached_pic") != 1), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    cover = next((s for s in streams
                  if s.get("disposition", {}).get("attached_pic") == 1), {})
    return {"video": video, "audio": audio, "cover": cover,
            "format": data.get("format", {})}


def _qr_from_video(output: Path, project: Path, name: str) -> dict:
    frame = project / f"qr-check-{name}.jpg"
    subprocess.check_call(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "29.5", "-i", str(output),
         "-map", "0:v:0", "-frames:v", "1", "-q:v", "2", str(frame)])
    return _qr_decode(frame)


def _thumbnail_qc(project: Path) -> list[str]:
    from PIL import Image
    issues = []
    for name, size in (("thumbnail-1920.jpg", (1920, 1080)),
                       ("thumbnail-1280.jpg", (1280, 720))):
        path = project / name
        if not path.is_file():
            issues.append(f"{name} missing")
            continue
        with Image.open(path) as image:
            if image.size != size:
                issues.append(f"{name} is {image.size}, expected {size}")
    return issues


def _voice_qc(project: Path, name: str, output: Path) -> dict:
    issues = []
    duration = _ffprobe_duration(output)
    if abs(duration - 30.0) > 0.06:
        issues.append(f"{name}: {duration:.3f}s, expected 30.0s")
    if output.stat().st_size < 500_000:
        issues.append(f"{name}: output is under 500 KB")
    try:
        media = _probe_media(output)
    except (ValueError, subprocess.SubprocessError):
        media = {"video": {}, "audio": {}, "cover": {}, "format": {}}
    video, audio, cover = media["video"], media["audio"], media["cover"]
    if video.get("codec_name") != "h264":
        issues.append(f"{name}: video codec is {video.get('codec_name')!r}, expected h264")
    if (video.get("width"), video.get("height")) != (1920, 1080):
        issues.append(f"{name}: video is {video.get('width')}x{video.get('height')}, expected 1920x1080")
    if video.get("r_frame_rate") != "30/1":
        issues.append(f"{name}: frame rate is {video.get('r_frame_rate')!r}, expected 30/1")
    if audio.get("codec_name") != "aac":
        issues.append(f"{name}: audio codec is {audio.get('codec_name')!r}, expected aac")
    if str(audio.get("sample_rate")) != "48000":
        issues.append(f"{name}: audio rate is {audio.get('sample_rate')!r}, expected 48000")
    if int(audio.get("channels") or 0) != 2:
        issues.append(f"{name}: audio has {audio.get('channels')} channels, expected 2")
    if cover.get("codec_name") != "mjpeg":
        issues.append(f"{name}: cover art is not an attached mjpeg stream")
    if (cover.get("width"), cover.get("height")) != (1920, 1080):
        issues.append(f"{name}: cover art is {cover.get('width')}x{cover.get('height')}, expected 1920x1080")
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
    try:
        qr = _qr_from_video(output, project, name)
    except (OSError, subprocess.SubprocessError):
        qr = {"ok": False, "reason": "could not extract the 29.5s frame"}
    if not qr.get("ok"):
        issues.append(f"{name}: QR did not decode from the final MP4 at 29.5s")
    elif str(qr.get("data")).strip().rstrip("/") != EXPECTED_QR:
        issues.append(f"{name}: QR points to {qr.get('data')!r}, not {EXPECTED_QR}")
    return {"name": name, "output": str(output), "duration": round(duration, 3),
            "cover": cover.get("codec_name") == "mjpeg",
            "media": {
                "video": {key: video.get(key) for key in
                          ("codec_name", "width", "height", "r_frame_rate")},
                "audio": {key: audio.get(key) for key in
                          ("codec_name", "sample_rate", "channels")},
                "cover": {key: cover.get(key) for key in
                          ("codec_name", "width", "height")},
            },
            "thumbnail_1920": str(project / "thumbnail-1920.jpg"),
            "thumbnail_1280": str(project / "thumbnail-1280.jpg"),
            "cues": cues, "lengths": lengths, "qr": qr, "issues": issues}


def build(run: Path, deck: Path | None = None, out: Path | None = None,
          voices: list[dict] | None = None, script: Path | None = None,
          plan_only: bool = False, film: bool = True,
          rederive: bool = False, slide_map: dict | None = None,
          page_options: dict | None = None, intro_video: Path | None = None,
          intro_seconds: float = 2.1, intro_fade: float = 0.3) -> dict:
    run = Path(run).resolve()
    deck = Path(deck).resolve() if deck else run / "deck"
    project = Path(out).resolve() if out else run / "pitch"
    script = Path(script).resolve() if script else None
    delivery = film and not plan_only
    page_options = dict(page_options or {})
    intro_path = (Path(intro_video).resolve() if intro_video
                  else TEMPLATE / "assets" / "pinaka-intro-2.5s.mp4")
    if not intro_path.is_file():
        intro_path = None
    if intro_path:
        page_options["introEnd"] = intro_seconds
    if delivery:
        _begin_run(project)
    try:
        data, slides = load_deck(deck, slide_map=slide_map)
        fingerprint = deck_fingerprint(data)
        existing = project / "script.json"
        meta_path = project / "script_meta.json"
        recorded = {}
        if meta_path.is_file():
            try:
                recorded = json.loads(meta_path.read_text(encoding="utf-8"))
            except ValueError:
                recorded = {}
        fresh = None
        if script:
            lines = load_script(script)
            source = str(script)
            write_script = True
        elif existing.is_file() and not rederive:
            lines = load_script(existing)
            if recorded.get("deck_fingerprint") == fingerprint:
                source = str(existing)
                write_script = False
            else:
                fresh = derive_script(data)["lines"]
                if lines == fresh:
                    source = str(existing)
                    write_script = False
                else:
                    raise RuntimeError(
                        "pitch/script.json differs from the current deck; "
                        "pass --script to approve it or --rederive to replace it")
        else:
            lines = derive_script(data)["lines"]
            source = "derived"
            write_script = True
        report = write_project(project, data, slides, lines,
                               write_script=write_script, script_source=source,
                               fingerprint=fingerprint, slide_map=slide_map,
                               page_options=page_options)
        write_script_meta(project, fingerprint, source)
        if report["qc"]["issues"]:
            raise RuntimeError("pitch script invalid: " + "; ".join(report["qc"]["issues"]))
        for warning in report["qc"]["warnings"]:
            print("WARN", warning)
        print(f"pitch plan: {report['total_words']} words · {len(slides)} slides · "
              f"{project} · script: {source}")
        if plan_only:
            _status(project, "planning", mode="plan")
            return {"project": str(project), "script": report, "plan_only": True,
                    "script_source": source, "deck_fingerprint": fingerprint}

        if voices is None:
            voices = DEFAULT_VOICES
        results, still_results = [], []
        for voice in voices:
            name = voice["name"]
            print(f"pitch voice: {voice.get('label', name)}")
            _run(SCRIPTS / "tts.py", project, "--voice", voice["voice"], "--name", name)
            _run(SCRIPTS / "cues.py", project, "--voice", name)
            stills = "1,3.2,5,7.5,11,12.5,13.2,15.5,17.5,19.5,21,23,25.5,29.5"
            still_out = _run(SCRIPTS / "film.py", project, "--voice", name, "--stills", stills)
            page_errors = []
            try:
                page_errors = json.loads(still_out.splitlines()[-1]).get("page_errors", [])
            except (ValueError, IndexError):
                page_errors = ["could not read film stills report"]
            if page_errors:
                raise RuntimeError(f"pitch page errors: {page_errors[:3]}")
            still_results.append({"name": name, "page_errors": page_errors})
            if film:
                _run(SCRIPTS / "film.py", project, "--voice", name)
                if intro_path:
                    _prepend_intro(project / f"picture-{name}.mp4", intro_path,
                                   intro_seconds, intro_fade)
                out_name = f"Pinaka Studio pitch 30s - {voice.get('label', name)}.mp4"
                _run(SCRIPTS / "mix.py", project, "--voice", name, "--out", out_name)
                output = project / out_name
                if intro_path:
                    _intro_review_frames(output, project)
                _embed_cover(output, project / "stills" / "t005.00.jpg", project)
                result = _voice_qc(project, name, output)
                results.append(result)
                if result["issues"]:
                    for issue in result["issues"]:
                        print("ISSUE", issue)
                else:
                    print(f"pitch ready: {output.name} · {result['duration']}s · QR ok")
        if not film:
            plan = {"project": str(project), "script": report,
                    "deck_fingerprint": fingerprint, "stills": still_results,
                    "issues": [], "plan_only": False}
            (project / "pitch_plan.json").write_text(
                json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            _status(project, "planning", mode="stills")
            return plan
        thumb_issues = _thumbnail_qc(project)
        for issue in thumb_issues:
            print("ISSUE", issue)
        qc = {"project": str(project), "script_source": source,
              "deck_fingerprint": fingerprint, "script": report,
              "voices": results,
              "issues": [issue for result in results for issue in result["issues"]] + thumb_issues}
        (project / "pitch_qc.json").write_text(
            json.dumps(qc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        _status(project, "complete" if not qc["issues"] else "issues",
                voices=len(results), issues=qc["issues"])
        return qc
    except Exception as exc:
        if delivery:
            _status(project, "failed", error=str(exc))
        elif project.exists():
            _status(project, "planning", mode="plan" if plan_only else "stills",
                    error=str(exc))
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--deck", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--script", type=Path)
    parser.add_argument("--voice", help="voice folder name from v21_config.json")
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--no-film", action="store_true")
    parser.add_argument("--rederive", action="store_true",
                        help="replace an existing pitch/script.json with a fresh derived script")
    parser.add_argument("--slide-map", type=Path,
                        help="JSON object mapping logical slide ids to deck slide numbers")
    parser.add_argument("--page-options", type=Path,
                        help="JSON object passed to the video page (e.g. gridRings: false)")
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
    slide_map = (json.loads(args.slide_map.read_text(encoding="utf-8"))
                 if args.slide_map else None)
    page_options = (json.loads(args.page_options.read_text(encoding="utf-8"))
                    if args.page_options else None)
    try:
        result = build(args.run, deck=args.deck, out=args.out, voices=voices,
                       script=args.script, plan_only=args.plan_only,
                       film=not args.no_film, rederive=args.rederive,
                       slide_map=slide_map, page_options=page_options)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
        print("BLOCKED", exc, file=sys.stderr)
        return 1
    return 1 if result.get("issues") else 0


if __name__ == "__main__":
    sys.exit(main())
