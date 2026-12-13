#!/usr/bin/env python3
"""Lay the voice lines and the temple bell on the timeline, and join them to the picture.

Usage: python mix.py PROJECT --voice hm_omega --out "Pinaka Studio pitch 30s.mp4"
Voice lines start at cues.json voStart; the bell (assets/bell.wav) strikes at 0.44 s as the
logo's arrow lands. Voice is levelled to -16 LUFS (social video), the bell sits under it.
"""
import argparse, json, pathlib, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("--voice", default="hm_omega"); ap.add_argument("--out")
ap.add_argument("--seconds", type=float, default=30.0); ap.add_argument("--bell-volume", type=float, default=0.55)
a = ap.parse_args()
P = pathlib.Path(a.project).resolve(); A = P / "audio" / a.voice
st = json.load(open(A / "cues.json", encoding="utf-8"))["voStart"]
keys = ["b1a", "b1b", "b2", "b3", "b4", "b5", "b6"]
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(P / "assets" / "bell.wav")]
for k in keys:
    cmd += ["-i", str(A / f"{k}.wav")]
f = [f"[0]volume={a.bell_volume},apad=whole_dur={a.seconds}[bell]"]
for i, k in enumerate(keys, 1):
    f.append(f"[{i}]aresample=48000,adelay={int(round(st[k] * 1000))}:all=1[v{i}]")
f.append("".join(f"[v{i}]" for i in range(1, 8)) + "amix=inputs=7:normalize=0,pan=stereo|c0=c0|c1=c0,"
         "loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000[vo]")
f.append(f"[bell][vo]amix=inputs=2:normalize=0,atrim=0:{a.seconds},afade=t=out:st={a.seconds - 0.6}:d=0.6[a]")
mixwav = P / f"mix-{a.voice}.wav"
subprocess.check_call(cmd + ["-filter_complex", ";".join(f), "-map", "[a]", "-ar", "48000", str(mixwav)])
out = P / (a.out or f"Pinaka Studio pitch 30s - {a.voice}.mp4")
tmp = out.with_name(out.stem + ".tmp.mp4")
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(P / f"picture-{a.voice}.mp4"), "-i", str(mixwav),
                       "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(tmp)])
out.unlink(missing_ok=True)
tmp.replace(out)
print(json.dumps({"video": str(out)}))
