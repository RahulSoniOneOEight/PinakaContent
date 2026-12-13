#!/usr/bin/env python3
"""Film the video page frame by frame and encode the picture.

Usage:
  python film.py PROJECT --voice hm_omega --stills 1,7,12.5,17.5,22,27   # check frames first (JPEGs in PROJECT/stills)
  python film.py PROJECT --voice hm_omega                                   # all 900 frames -> PROJECT/picture-<voice>.mp4
The page's timing comes from PROJECT/audio/<voice>/cues.json (made by cues.py).
Needs Python Playwright with Chromium, and ffmpeg.
"""
import argparse, json, pathlib, shutil, subprocess
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("--voice", default="hm_omega"); ap.add_argument("--stills")
ap.add_argument("--fps", type=int, default=30); ap.add_argument("--seconds", type=float, default=30.0)
a = ap.parse_args()
P = pathlib.Path(a.project).resolve()
cues = json.load(open(P / "audio" / a.voice / "cues.json", encoding="utf-8"))
out = P / ("stills" if a.stills else f"frames-{a.voice}")
shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto((P / "video.html").as_uri() + "?film", wait_until="load")
    pg.wait_for_function("window.__masterReady === true", timeout=30000)
    pg.wait_for_function("[...document.images].every(i => i.complete)")
    bad = pg.evaluate("[...document.images].filter(i => !i.naturalWidth).map(i => i.getAttribute('src'))")
    if bad:
        errors.append(f"images that did not load: {bad}")
    pg.evaluate("c => window.CUES = c", cues)
    times = [float(t) for t in a.stills.split(",")] if a.stills else [i / a.fps for i in range(int(a.seconds * a.fps))]
    for i, t in enumerate(times):
        pg.evaluate(f"renderAll({t})")
        name = f"t{t:06.2f}.jpg" if a.stills else f"f{i:04d}.jpg"
        pg.screenshot(path=str(out / name), type="jpeg", quality=92)
    b.close()
if not a.stills:
    tmp = P / f"picture-{a.voice}.tmp.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", str(out / "f%04d.jpg"),
                           "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(tmp)])
    target = P / f"picture-{a.voice}.mp4"
    target.unlink(missing_ok=True)
    tmp.replace(target)
print(json.dumps({"out": str(out if a.stills else P / f'picture-{a.voice}.mp4'), "frames": len(times), "page_errors": errors[:5]}))
