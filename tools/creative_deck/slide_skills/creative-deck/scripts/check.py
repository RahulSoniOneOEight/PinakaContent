#!/usr/bin/env python3
"""Render every slide of a running Slidev deck at 1280x720 and check layout quality.

Usage:  python check.py http://localhost:3030 SLIDE_COUNT [--out out] [--only 3,5]

Saves out/slide-N.png (2x) and prints one line per problem. Exit code 1 if any ERROR.
Checks (ERROR unless noted):
  * text under 14 px
  * element outside the 1280 x 720 canvas, or content overflowing the body zone
  * overlapping text boxes
  * image that failed to load, icon rendered at zero size
  * text contrast under 4.5:1 against its nearest painted background
  * WARN: empty horizontal band taller than 48 px inside the body zone
"""
import argparse, json, pathlib, sys
from playwright.sync_api import sync_playwright

JS = r"""
() => {
  const root = document.querySelector('.slidev-page.slidev-page-' + window.__N + ' .slidev-layout')
            || document.querySelector('#slide-content .slidev-layout') || document.querySelector('.slidev-layout');
  if (!root) return {fatal: 'no .slidev-layout found'};
  const R = root.getBoundingClientRect();
  const sc = R.width / 1280;
  const out = [];
  const box = el => { const r = el.getBoundingClientRect(); return {x:(r.left-R.left)/sc, y:(r.top-R.top)/sc, w:r.width/sc, h:r.height/sc}; };
  const txt = el => [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length);
  const vis = el => { const s = getComputedStyle(el); return s.display !== 'none' && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0.05; };
  const rgb = c => { const m = c.match(/[\d.]+/g); return m ? m.map(Number) : [0,0,0,0]; };
  const lum = ([r,g,b]) => { const f = v => { v/=255; return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }; return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b); };
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c[3] === undefined || c[3] > 0.5) return c; } return [255,255,255,1]; };
  const texts = [];
  root.querySelectorAll('*').forEach(el => {
    if (!vis(el)) return;
    const b = box(el);
    if (el.tagName === 'IMG') {
      if (!el.complete || el.naturalWidth === 0) out.push(['ERROR', 'image did not load: ' + (el.getAttribute('src') || '')]);
    }
    if ([...el.classList].some(c => c.startsWith('i-tabler-')) && (b.w < 1 || b.h < 1)) out.push(['ERROR', 'icon renders at zero size: ' + el.className]);
    if (b.w > 0 && b.h > 0 && (b.x < -1 || b.y < -1 || b.x + b.w > 1281 || b.y + b.h > 721)) out.push(['ERROR', `outside canvas: <${el.tagName.toLowerCase()} class="${el.className}"> at ${Math.round(b.x)},${Math.round(b.y)} ${Math.round(b.w)}x${Math.round(b.h)}`]);
    if (txt(el) && b.w > 0) {
      const s = getComputedStyle(el); const fs = parseFloat(s.fontSize);
      const t = el.textContent.trim().slice(0, 40);
      if (fs < 13.5) out.push(['ERROR', `text ${fs}px < 14px: "${t}"`]);
      const fg = rgb(s.color), bg = bgOf(el);
      const L1 = lum(fg), L2 = lum(bg); const cr = (Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
      if (cr < 4.5) out.push(['ERROR', `contrast ${cr.toFixed(2)}:1 < 4.5:1: "${t}"`]);
      texts.push({b, t, el});
    }
  });
  // overflow of scroll containers inside the slide
  root.querySelectorAll('main, main *').forEach(el => {
    if (el.scrollHeight > el.clientHeight + 2 && getComputedStyle(el).overflowY !== 'visible') out.push(['ERROR', `content clipped in <${el.tagName.toLowerCase()} class="${el.className}">: ${el.scrollHeight - el.clientHeight}px hidden`]);
  });
  const main = root.querySelector(':scope > main');
  if (main) {
    const mb = box(main);
    let maxBottom = 0;
    main.querySelectorAll('*').forEach(el => { if (!vis(el)) return; const b = box(el); if (b.h > 0) maxBottom = Math.max(maxBottom, b.y + b.h); });
    if (maxBottom > mb.y + mb.h + 1) out.push(['ERROR', `body content runs ${Math.round(maxBottom - (mb.y + mb.h))}px past the body zone into the footer`]);
    // empty bands
    const spans = [];
    main.querySelectorAll(':scope > *').forEach(el => { const b = box(el); if (b.h > 0) spans.push([b.y, b.y + b.h]); });
    spans.sort((a, b) => a[0] - b[0]);
    let cur = mb.y + 8;
    for (const [a, z] of spans) { if (a - cur > 48) out.push(['WARN', `empty band ${Math.round(a - cur)}px at y ${Math.round(cur)}`]); cur = Math.max(cur, z); }
    if (mb.y + mb.h - 8 - cur > 48) out.push(['WARN', `empty band ${Math.round(mb.y + mb.h - 8 - cur)}px at bottom of body (y ${Math.round(cur)})`]);
  }
  // overlapping text leaves (ignore nesting)
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
    const A = texts[i], B = texts[j];
    if (A.el.contains(B.el) || B.el.contains(A.el)) continue;
    const ox = Math.min(A.b.x + A.b.w, B.b.x + B.b.w) - Math.max(A.b.x, B.b.x);
    const oy = Math.min(A.b.y + A.b.h, B.b.y + B.b.h) - Math.max(A.b.y, B.b.y);
    if (ox > 3 && oy > 3) out.push(['ERROR', `text overlaps: "${A.t}" / "${B.t}"`]);
  }
  return {issues: out};
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url"); ap.add_argument("count", type=int)
    ap.add_argument("--out", default="out"); ap.add_argument("--only")
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    only = {int(x) for x in a.only.split(",")} if a.only else None
    bad = 0
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        for n in range(1, a.count + 1):
            if only and n not in only:
                continue
            pg.goto(f"{a.url.rstrip('/')}/{n}?embedded=true", wait_until="networkidle")
            pg.evaluate(f"window.__N = {n}")
            pg.wait_for_timeout(900)  # fonts, fade transition
            pg.evaluate("document.fonts.ready")
            res = pg.evaluate(JS)
            el = pg.query_selector(f".slidev-page-{n}") or pg.query_selector("#slide-content")
            (el or pg).screenshot(path=str(out / f"slide-{n}.png"))
            if "fatal" in res:
                print(f"slide {n}: ERROR {res['fatal']}"); bad += 1; continue
            seen = set()
            for lvl, msg in res["issues"]:
                if msg in seen:
                    continue
                seen.add(msg)
                print(f"slide {n}: {lvl} {msg}")
                bad += lvl == "ERROR"
            if not res["issues"]:
                print(f"slide {n}: ok")
        br.close()
    print(json.dumps({"errors": bad, "png_dir": str(out)}))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
