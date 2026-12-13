#!/usr/bin/env python3
"""Voice the script with Kokoro (free, Apache-2.0, runs locally), one WAV per line.

Usage: python tts.py PROJECT --voice hm_omega [--models DIR]
  PROJECT holds script.json and timeline.json (copied from template/).
  Writes PROJECT/audio/<voice>/<line>.wav and PROJECT/audio/<voice>/lengths.json.

Each line is spoken at speed 1.0; if it is longer than its slot it is re-spoken faster,
up to timeline.max_speed. A line that still does not fit is reported: shorten its words.
Voices: hm_omega, hm_psi (Indian male), hf_alpha, hf_beta (Indian female), am_michael (US male) …
A blend changes a voice slightly: --voice "hm_omega:0.7+hm_psi:0.3" (weights add to 1);
give it a short folder name with --name, e.g. --name male_blend.
Models (about 120 MB) download once from the kokoro-onnx GitHub release into --models.
"""
import argparse, json, os, pathlib, subprocess, sys

REL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ["kokoro-v1.0.int8.onnx", "voices-v1.0.bin"]


def ensure(models):
    models.mkdir(parents=True, exist_ok=True)
    try:
        import kokoro_onnx, soundfile  # noqa
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "kokoro-onnx", "soundfile"])
    for f in FILES:
        p = models / f
        if not p.exists() or p.stat().st_size < 1_000_000:
            subprocess.check_call(["curl", "-sSL", "-o", str(p), REL + f])


def _trim(s, sr):
    import numpy as np
    e = np.abs(s); thr = e.max() * 0.02
    idx = np.where(e > thr)[0]
    return s[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.03 * sr)] if len(idx) else s


def phrases(k, text, voice, speed, gap=0.18):
    """Voice line b4 one comma phrase at a time and join them with a short pause.
    Returns audio, sample rate and the start time of each phrase."""
    import numpy as np
    parts = [p.strip() for p in text.split(",") if p.strip()]
    out, starts, sr = [], [], 24000
    for i, p in enumerate(parts):
        s, sr = k.create(p + ("," if i < len(parts) - 1 and not p.endswith((".", "?", "!")) else ""), voice=voice, speed=speed, lang="en-us")
        s = _trim(s, sr)
        if out:
            out.append(np.zeros(int(gap * sr), dtype=s.dtype))
        starts.append(round(sum(len(x) for x in out) / sr, 3))
        out.append(s)
    return np.concatenate(out), sr, starts


def split_line(k, text, voice, speed, marker, gap=0.25):
    """Voice a two-part line and join with a longer pause.
    Returns audio, sample rate and the start time of part two, so a slide cut can
    land exactly after the first sentence instead of guessing from a pause."""
    import numpy as np
    a, b = text.split(marker, 1)
    parts = [(a + marker).strip(), b.strip()]
    out, starts, sr = [], [], 24000
    for p in parts:
        s, sr = k.create(p, voice=voice, speed=speed, lang="en-us")
        s = _trim(s, sr)
        if out:
            out.append(np.zeros(int(gap * sr), dtype=s.dtype))
        starts.append(round(sum(len(x) for x in out) / sr, 3))
        out.append(s)
    return np.concatenate(out), sr, starts[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("--voice", default="hm_omega"); ap.add_argument("--name")
    ap.add_argument("--models", default=os.path.expanduser("~/.cache/kokoro"))
    a = ap.parse_args()
    P = pathlib.Path(a.project); models = pathlib.Path(a.models); ensure(models)
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro(str(models / FILES[0]), str(models / FILES[1]))
    script = json.load(open(P / "script.json", encoding="utf-8"))["lines"]
    tl = json.load(open(P / "timeline.json", encoding="utf-8"))
    voice = a.voice
    if ":" in a.voice:   # blend of preset voices
        voice = sum(float(w) * k.get_voice_style(n) for n, w in (part.split(":") for part in a.voice.split("+")))
    name = a.name or a.voice.replace(":", "").replace("+", "_")
    out = P / "audio" / name; out.mkdir(parents=True, exist_ok=True)
    lengths, problems = {}, []
    for key, text in script.items():
        slot = tl["slot"].get(key)
        if key == "b6" and "b5" in lengths:
            b6_start = tl["start"]["b5"] + lengths["b5"]["seconds"] + 0.35
            slot = tl["slot"]["b6_must_end_by"] - b6_start
        speed = 1.0
        while True:
            if key == "b4":   # spoken phrase by phrase, so the slide cues land exactly on each phrase
                s, sr, starts = phrases(k, text, voice, speed)
            elif key == "b3":  # first sentence, short pause, then the gap line
                marker = ":" if ":" in text else ". "
                s, sr, split = split_line(k, text, voice, speed, marker, gap=0.35)
            elif key == "b6":  # name, short pause, then the crew and the ask
                s, sr, split = split_line(k, text, voice, speed, ",", gap=0.30)
            else:
                s, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
            dur = len(s) / sr
            if slot is None or dur <= slot or speed >= tl["max_speed"]:
                break
            speed = min(tl["max_speed"], round(speed * dur / slot + 0.01, 3))
        if slot is not None and dur > slot:
            problems.append(f"{key}: {dur:.2f}s at speed {speed} is longer than its {slot}s slot: cut words")
        sf.write(out / f"{key}.wav", s, sr)
        if key == "b4":
            json.dump({"phrase_starts": starts}, open(out / "b4_phrases.json", "w", encoding="utf-8"))
        elif key in ("b3", "b6"):
            json.dump({"split": round(split, 3), "gap": 0.25},
                      open(out / f"{key}_parts.json", "w", encoding="utf-8"))
        lengths[key] = {"seconds": round(dur, 3), "speed": speed}
    # the close must end by b6_must_end_by
    b6_start = tl["start"]["b5"] + lengths["b5"]["seconds"] + 0.35
    if b6_start + lengths["b6"]["seconds"] > tl["slot"]["b6_must_end_by"]:
        problems.append(f"b6 ends at {b6_start + lengths['b6']['seconds']:.2f}s, after {tl['slot']['b6_must_end_by']}s: shorten b5 or b6")
    json.dump(lengths, open(out / "lengths.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps({"voice": a.voice, "name": name, "lengths": lengths, "problems": problems}, indent=1))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
