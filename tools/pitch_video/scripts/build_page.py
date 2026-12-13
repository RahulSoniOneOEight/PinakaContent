#!/usr/bin/env python3
"""Build the video page: logo intro + the deck's own slides, ready to film.

Usage: python build_page.py PROJECT --deck DECK_DIR --uploads UPLOADS_DIR [--profile ad-c014]
  DECK_DIR    the deck's project/ folder: deck.css and slides/<id>.html (read_file with paths)
  UPLOADS_DIR one file per upload the slides use, named <upload id>.<ext> (read_asset)
  PROJECT     the video project (created from template/ if empty)

The cover (slides/answer.html) is rebuilt so the Pinaka Studio logo and wordmark can fly
into its brand bar. The other slides are copied as they are; speaker notes are dropped.
Exits with a list of anything missing: a slide id the timeline needs, or an upload file.
"""
import argparse, json, pathlib, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent.parent
ORDER = ["glance", "ad", "choices", "grid", "roadmap", "a-scorecard", "a-flags", "PROFILE", "rivals", "offer"]
WORD = ('<p class="bb-n" id="word">' + "".join(f'<span class="ch">{c}</span>' for c in "Pinaka") + '<span class="ch">&nbsp;</span>'
        + "".join(f'<span class="ch" style="color:#9AFFFF">{c}</span>' for c in "Studio") + "</p>")
LOGO = ('<div class="pnk" id="logo" role="img" aria-label="Pinaka Studio logo"><img id="tile" src="assets/tile-ice.png" alt="">'
        '<div id="clip"><img id="cb" src="assets/chev-back.png" alt=""><img id="cf" src="assets/chev-front.png" alt=""><div id="sheen"></div></div></div>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("--deck", required=True); ap.add_argument("--uploads", required=True)
    ap.add_argument("--profile")
    a = ap.parse_args()
    P, D, U = pathlib.Path(a.project), pathlib.Path(a.deck), pathlib.Path(a.uploads)
    P.mkdir(parents=True, exist_ok=True)
    for f in (HERE / "template").iterdir():
        dst = P / f.name
        if f.is_dir():
            shutil.copytree(f, dst, dirs_exist_ok=True)
        elif not dst.exists() or f.name in ("page.html", "master.js", "icons.js", "brand-blobs.json"):
            shutil.copy(f, dst)
    shutil.copy(D / "deck.css", P / "deck.css")
    brand = {k: v for k, v in json.load(open(P / "brand-blobs.json", encoding="utf-8")).items() if not k.startswith("_")}
    files = {p.stem: p for p in U.iterdir()} if U.exists() else {}
    missing = []

    def fix_uploads(html):
        def sub(m):
            i = m.group(1)
            if i in brand:
                return brand[i]
            if i in files:
                shutil.copy(files[i], P / "assets" / files[i].name)
                return "assets/" + files[i].name
            missing.append(f"upload {i}"); return m.group(0)
        return re.sub(r"/_blob/([0-9a-f]{32})", sub, html)

    def slide(sid):
        f = D / "slides" / f"{sid}.html"
        if not f.exists():
            missing.append(f"slide {sid}"); return ""
        return fix_uploads(re.sub(r"<aside>.*?</aside>", "", f.read_text(), flags=re.S))

    # ---- cover, rebuilt for the logo hand-over
    cov = slide("answer")
    if cov:
        cov = cov.replace('<div class="bb-l">', '<div class="bb-l" data-cover>', 1)
        cov = cov.replace('<div class="hero">', '<div class="hero" data-cover>', 1)
        cov = re.sub(r'<p class="(foot-line|pgno)"', r'<p class="\1" data-cover', cov)
        m = re.search(r'<div class="bb-r">(.*?)</div>\s*</div>\s*</div>', cov, flags=re.S)
        if not m:
            missing.append("cover brand bar (.bb-r) not in the expected shape")
        else:
            r = m.group(1)
            r = r.replace('<p class="bb-k">', '<p class="bb-k" data-cover>', 1)
            r = re.sub(r'<img class="pnk"[^>]*>', LOGO, r, count=1)
            r = re.sub(r'<p class="bb-n">.*?</p>', WORD, r, count=1, flags=re.S)
            r = r.replace('<p class="bb-s">', '<p class="bb-s" data-cover>', 1)
            cov = cov.replace(m.group(1), r, 1)
        cov = cov.replace('class="dark foot"', 'class="dark foot"', 1)
    # ---- other slides as layers
    prof = a.profile or next((p.stem for p in sorted((D / "slides").glob("ad-*.html"))), "PROFILE")
    layers = []
    for sid in ORDER:
        sid = prof if sid == "PROFILE" else sid
        html = slide(sid)
        layers.append(f'<div class="layer" id="L-{sid}" style="display:none"><div class="cam2">{html}</div></div>')
    page = (P / "page.html").read_text().replace("<!--COVER-->", cov).replace("<!--LAYERS-->", "\n".join(layers) + f'\n<script>window.PROFILE = "{prof}";</script>')
    (P / "video.html").write_text(page)
    (P / "profile.txt").write_text(prof)
    if missing:
        print("MISSING:\n  " + "\n  ".join(sorted(set(missing)))); sys.exit(1)
    print(f"video.html written: cover + {len(layers)} slides (ad profile: {prof})")


if __name__ == "__main__":
    main()
