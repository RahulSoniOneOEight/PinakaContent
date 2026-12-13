#!/usr/bin/env python3
"""Find the moments in the voice that the slides animate on, and write cues.json.

Usage: python cues.py PROJECT --voice hm_omega
Reads PROJECT/audio/<voice>/*.wav and timeline.json; writes PROJECT/audio/<voice>/cues.json:
  pins/pulse  slide 3: pins drop after the first sentence ("But watch the end.")
  gridStart   cut from slide 4 to slide 5 after "the big calls"
  grid        slide 5: Fix lights on "what to fix", Test on "what to A-B test", the other two just before the cut
  road        slide 6: cut to the roadmap on "and when to do it"
  annex       the four annex tables share the time of line b5
  v6, cta     slide 7: when the close starts, and the zoom to the call button on "Book…"
  endStart    the end card (Pinaka branding + large Calendly QR) after "That's Pinaka Studio,"
Cues come from the pauses between words, so they follow any voice and speed.
If a line was reworded and the pauses no longer match, the script prints a warning and
falls back to an even split; check the PNG stills before rendering.
"""
import argparse, json, pathlib
import numpy as np, soundfile as sf


def gaps(path):
    x, sr = sf.read(path)
    x = x.mean(1) if x.ndim > 1 else x
    win = int(0.02 * sr)
    e = np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, len(x) - win, win)])
    sil = e < e.max() * 0.04
    out, i = [], 0
    while i < len(sil):
        if sil[i]:
            j = i
            while j < len(sil) and sil[j]:
                j += 1
            if (j - i) * 0.02 >= 0.08:
                out.append((round(i * 0.02, 2), round(j * 0.02, 2)))
            i = j
        else:
            i += 1
    return out, len(x) / sr


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--voice", default="hm_omega")
    a = ap.parse_args()
    P = pathlib.Path(a.project); A = P / "audio" / a.voice
    tl = json.load(open(P / "timeline.json", encoding="utf-8"))
    st = tl["start"]; warn = []
    # slide 3: a voiced split after the first sentence is exact; fall back to a pause
    b3p = A / "b3_parts.json"
    if b3p.exists():
        pins = st["b3"] + json.load(open(b3p, encoding="utf-8"))["split"] - 0.05
    else:
        g3, d3 = gaps(A / "b3.wav")
        apart = next((g for g in g3 if g[0] > 0.8 and g[1] - g[0] >= 0.2), None)
        if not apart: warn.append("b3: no pause after 'apart'"); apart = (d3 * 0.35, d3 * 0.4)
        pins = st["b3"] + apart[1] - 0.05
    # line b4 = "<big calls>, <what to fix>, <what to A-B test>, <and when to do it>":
    # its last three pauses mark the cut to slide 5, the Test box, and the cut to slide 6.
    g4, d4 = gaps(A / "b4.wav")
    ph = A / "b4_phrases.json"
    if ph.exists() and len(json.load(open(ph, encoding="utf-8"))["phrase_starts"]) == 4:
        bounds = json.load(open(ph, encoding="utf-8"))["phrase_starts"][1:]  # exact: tts.py voiced b4 phrase by phrase
    else:
        bounds = None
    # the last three pauses of 0.1 s or more (the opening words may have their own pause, e.g. "Inside the pack:")
    cand = [g for g in g4 if g[0] > 0.6 and g[1] < d4 - 0.3 and g[1] - g[0] >= 0.1][-3:]
    if bounds:
        pass
    elif len(cand) < 3:
        warn.append("b4: three pauses not found, using an even split")
        bounds = [d4 * 0.33, d4 * 0.55, d4 * 0.78]
    else:
        bounds = [g[1] for g in cand]
    fix, test, road_rel = (st["b4"] + b for b in bounds)
    grid_start = round(fix - 0.1, 2)
    # boxes in the order double down, fix, test, stop: fix and test light on their words,
    # double down and stop come up together just before the roadmap
    both = round(st["b4"] + bounds[2] - 0.45, 2)
    grid = [both, round(fix, 2), round(test, 2), both]
    road = round(road_rel - 0.05, 2)
    # annex beat covers line b5; the close starts 0.35 s after it
    _, d5 = gaps(A / "b5.wav")
    annex_end = round(st["b5"] + d5 + 0.2, 2); a0 = st["b5"] - 0.05
    annex = [round(a0 + i * (annex_end - a0) / 4, 2) for i in range(4)]
    v6 = round(st["b5"] + d5 + 0.35, 2)
    g6, d6 = gaps(A / "b6.wav")
    book = next((g for g in g6 if g[0] > 2.2 and g[1] - g[0] >= 0.18), None)
    if not book: warn.append("b6: no pause before 'Book'"); book = (d6 * 0.7, d6 * 0.72)
    # end card (large Calendly QR) comes in after "That's Pinaka Studio,"
    b6p = A / "b6_parts.json"
    if b6p.exists():
        end_start = round(v6 + json.load(open(b6p, encoding="utf-8"))["split"] - 0.05, 2)
    else:
        first6 = next((g for g in g6 if g[0] > 0.6 and g[1] - g[0] >= 0.15), (d6 * 0.3, d6 * 0.32))
        end_start = round(v6 + first6[1] - 0.1, 2)
    cues = {"endStart": end_start, "pins": round(pins, 2), "pulse": round(pins + 0.32, 2), "grid": grid, "gridStart": grid_start, "road": road,
            "annex": annex, "annexEnd": annex_end, "v6": v6, "cta": round(v6 + book[1] - 0.05, 2),
            "voStart": {**st, "b6": v6}}
    json.dump(cues, open(A / "cues.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps({"cues": cues, "warnings": warn}, indent=1))


if __name__ == "__main__":
    main()
