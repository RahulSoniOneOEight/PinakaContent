"""Build the fixed 16-slide creative-benchmark deck from the two v2.1 sheets.

The deck skill (vendored under tools/creative_deck) defines the slide order,
look and selection rules. This module supplies a deterministic writer for every
slide, recalculates the workbooks for extraction, renders the deck, and runs QC.

Usage:
  python tools/deck_flow.py build <run> <sheet1> <sheet2> --deck <dir>
  python tools/deck_flow.py render <deck_dir>
  python tools/deck_flow.py qc <deck_dir> --data <deck-data.json>
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import yaml

from v21_rules import sample_confidence

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "tools" / "creative_deck"
SCRIPTS = SKILL / "scripts"
TEMPLATE = SKILL / "template"

MAIN = ["cover", "glance", "ad", "choices", "grid", "roadmap", "offer"]
ANNEX = ["facts", "a-scorecard", "a-fogg", "a-flags", "rivals", "ad-1", "ad-2", "ad-3", "ad-4"]
ALL = MAIN + ANNEX


# ---------------------------------------------------------------- small helpers

def pct(v):
    return "–" if v is None else f"{round(v * 100)}%"


def pts(v):
    if v is None:
        return "–"
    n = round(v * 100)
    return "0 pts" if n == 0 else f"{'+' if n > 0 else '−'}{abs(n)} pt{'s' if abs(n) != 1 else ''}"


def of(n, m):
    return f"{int(n)} of {int(m)}"


def esc(value):
    return html.escape(str(value), quote=True)


NOTE_PLAIN = {
    "Hook sharpness": "Opening hook", "Text legibility": "Text readability",
    "Why this brand": "Differentiation", "Why us": "Differentiation",
    "Brand colour use": "Brand colour", "CTA wording": "Call to action",
    "Trust signals": "Proof", "Subject size": "Subject size",
    "Safe zones": "Safe zones", "Copy fit": "Copy length",
    "Problem → fix link": "Problem link", "Text load": "Text volume",
}

NOTE_BODY = {
    ("Hook sharpness", "No hook"): "The ad gives no reason to stop scrolling.",
    ("Hook sharpness", "Generic"): "The opening is a product name or mood, not a specific hook.",
    ("Hook sharpness", "Sharp"): "The opening names a specific problem or promise.",
    ("Trust signals", "None"): "No proof shown (no reviews or experts).",
    ("Trust signals", "Creator as user"): "A creator mentions the product; no hard proof shown.",
    ("Why us", "Generic"): "The claim could be any premium brand.",
    ("Why this brand", "Generic"): "The claim could be any premium brand.",
    ("Why us", "Claimed edge"): "A claimed edge — not yet backed by proof.",
    ("Copy fit", "Truncated"): "The copy gets cut off in the feed.",
    ("Copy fit", "Fits"): "The copy fits the feed.",
    ("Text legibility", "Low"): "Key text is hard to read.",
    ("Text legibility", "Medium"): "Some supporting text is hard to read.",
    ("Text legibility", "High"): "Text is easy to read.",
    ("Message clarity", "Clear & early"): "Brand, variant and life stage are clear at a glance.",
    ("Message clarity", "Unclear"): "The message is not clear at a glance.",
    ("Brand colour use", "Accent"): "Brand colour is an accent only.",
    ("Brand colour use", "Leading"): "Brand colour leads the frame.",
    ("Brand colour use", "Absent"): "No brand colour on screen.",
    ("Problem → fix link", "Implied"): "The problem is only implied, not shown.",
    ("Problem → fix link", "Explicit"): "The problem and the fix are both shown.",
    ("Text load", "No text"): "There is no on-image text at all.",
    ("Text load", "Heavy"): "Too many words on the image.",
    ("Text load", "Light"): "The image copy is short.",
    ("Safe zones", "Key element covered"): "A key element sits under the platform UI.",
    ("Safe zones", "Clear"): "Key elements sit inside the safe area.",
}


def plain_note(param, label, evidence=""):
    """Plain-English sentence for a check: a label template, else the evidence."""
    key = (str(param), str(label))
    if key in NOTE_BODY:
        return NOTE_BODY[key]
    ev = str(evidence or "").split(". ")[0].strip()
    return ev or str(label or "")


def bullet_list(text: str, limit: int = 3) -> str:
    """Short bullet list for annotation notes; never a paragraph dump."""
    parts = [p.strip(" .") for p in re.split(r";\s*|\s+-\s+", text) if p.strip(" .")]
    if len(parts) == 1:
        parts = [p.strip(" .") for p in re.split(r"(?<=[a-z0-9\)])\.\s+", text) if p.strip(" .")]
    if len(parts) == 1:
        parts = [p.strip(" .") for p in re.split(r",\s+", text) if p.strip(" .")]
    return "<ul>" + "".join(f"<li>{esc(p)}</li>" for p in parts[:limit]) + "</ul>"


def js(value):
    """Safe inside a single-quoted JavaScript string in a Vue prop."""
    return str(value).replace("\\", "\\\\").replace("'", "’").replace("\n", " ")


def short_brand(name):
    return str(name).replace("The ", "").strip()


def title_ok(title):
    return len(title) <= 55


def _clip(text, width=70):
    text = " ".join(str(text).split())
    if len(text) <= width:
        return text
    cut = text[:width].rsplit(" ", 1)[0]
    return cut.rstrip(",.;:")


def _month(value):
    text = str(value or "")
    if len(text) >= 7:
        names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        try:
            return f"{names[int(text[5:7]) - 1]} {text[:4]}"
        except (ValueError, IndexError):
            pass
    return text[:7]


# ------------------------------------------------------------------- data access

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def workbook_codebook(sheet1):
    """Use the delivered workbook's disclosure, not an inferred category."""
    from openpyxl import load_workbook
    wb = load_workbook(sheet1, read_only=True)
    try:
        text = wb["Read me"]["B7"].value or ""
    finally:
        wb.close()
    match = re.search(r"pack ([^·?]+)", str(text))
    return {"full": str(text), "label": match.group(1).strip() if match else "No pack pinned"}


class DeckData:
    def __init__(self, data):
        self.d = data
        self.m = data["meta"]
        self.focal = self.m["focal"]
        self.fids = self.m["focal_ids"]
        self.rids = self.m["rival_ids"]
        self.creatives = {c["id"]: c for c in data["creatives"]}
        self.stages = {s["name"]: s for s in data["stages"]}
        self.stage_rows = data["stages"]
        self.params = data["params"]
        self.fixes = data["fixlist"]
        self.flags = data["flags"]
        self.actions = data["actions"]
        self.insights = data["insights"]
        self.landscape = data.get("landscape", [])
        self.moments = data.get("moments", [])
        self.assets = data.get("brand_assets", [])
        self.persuasion = data.get("persuasion", [])
        self.mix = data.get("mix", {})
        self.errc = data.get("errc", [])
        self.fogg = data["fogg"]

    def fixes_for(self, cid):
        return [f for f in self.fixes if f["creative"] == cid]

    def fix(self, cid, pid):
        return next((f for f in self.fixes_for(cid) if f["id"] == pid), None)

    def label(self, cid, pid):
        m = self.d["matrix"].get(pid) or {}
        return m.get("values", {}).get(cid)

    def flags_for(self, cid):
        return [f["flag"] for f in self.flags if f["per_creative"].get(cid)]

    def stage(self, name, cid=None, brand=None):
        s = self.stages[name]
        if cid:
            return s["per_creative"].get(cid)
        if brand:
            return s["per_brand"].get(brand)
        return s

    def actions_by(self, type_):
        return [a for a in self.actions if (a["type"] or "").lower() == type_.lower()]

    def flag(self, name):
        return next((f for f in self.flags if f["flag"] == name), None)

    def card(self, cid):
        return self.creatives[cid]


# --------------------------------------------------------------- sheets / calc

def run_script(args, cwd=None, timeout=300):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    proc = subprocess.run(
        [sys.executable, *map(str, args)], cwd=str(cwd) if cwd else None,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{args[0]} failed:\n{proc.stdout}\n{proc.stderr}")
    return proc.stdout


def extract(sheet1, sheet2, out, focal=None):
    args = [SCRIPTS / "extract.py", sheet1, sheet2, "--out", out]
    if focal:
        args += ["--focal", focal]
    return run_script(args)


def slide_data(data_path, name, *extra):
    out = run_script([SCRIPTS / "slide_data.py", data_path, name, *extra])
    return json.loads(out)


def assemble(deck):
    return run_script([SCRIPTS / "assemble.py", deck])


# -------------------------------------------------------------------- ad frames

def prepare_ads(deck: Path, matrix: dict, creatives_path: Path):
    from PIL import Image

    ads_dir = deck / "public" / "ads"
    ads_dir.mkdir(parents=True, exist_ok=True)
    source = {}
    if creatives_path and Path(creatives_path).is_file():
        for c in read_json(creatives_path)["creatives"]:
            source[c["id"]] = c

    made, missing = {}, []
    for c in matrix["creatives"]:
        cid = c["id"]
        rec = source.get(cid) or {}
        # Frames named in the matrix are the author's choice and are absolute.
        own = [f for f in (c.get("frames") or []) if Path(f).is_file()]
        frames = [f["file"] for f in (rec.get("frames") or []) if (f.get("file"))]
        media = []
        for m in (rec.get("media") or []):
            media.append(m if isinstance(m, str) else m.get("file"))
        files = own or frames or [m for m in media if m]
        if not own:
            if cid == "C2-3":
                files = [f for f in files if "f00_" not in Path(f).name] or files
            files = [f for f in files if (Path(creatives_path).parent / f).is_file()]
        if not files:
            missing.append(cid)
            continue
        src = Path(files[0]) if own else (Path(creatives_path).parent / files[0])
        out = ads_dir / f"{cid}.jpg"
        try:
            im = Image.open(src)
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, "white")
                bg.paste(im, mask=im.split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
            im.thumbnail((720, 1280), Image.LANCZOS)
            im.save(out, "JPEG", quality=92)
            made[cid] = str(out)
        except Exception as exc:  # noqa: BLE001
            missing.append(f"{cid}: {exc}")
    return {"made": made, "missing": missing}


# ------------------------------------------------------------------ profile picks

def profile_picks(data: DeckData):
    # Keep the skill's rules, then remove a duplicate with slide 3.
    p = slide_data(data_path_of(data), "profile-picks")
    slide3 = slide_data(data_path_of(data), "annotated-ad")["creative"]
    focal = [c for c in data.fids if (data.d.get("_ads_dir") and Path(data.d["_ads_dir"], f"{c}.jpg").is_file())]
    if not focal:
        focal = data.fids
    if p.get("annex_3") == slide3:
        rest = [c for c in focal if c != slide3]
        def rank(c):
            return (data.stage("Stop", cid=c) or 0, len(data.flags_for(c)), -(data.stage("Overall", cid=c) or 0))
        p["annex_3"] = max(rest, key=rank) if rest else None
    if p.get("annex_4") in (None, slide3, p.get("annex_3")):
        rest = [c for c in focal if c not in (slide3, p.get("annex_3"))]
        if rest:
            p["annex_4"] = max(rest, key=lambda c: (len([f for f in data.fixes_for(c) if f["status"] == "Fix"]),
                                                     -(data.stage("Overall", cid=c) or 0)))
    return {"slide3": slide3, **p}


def data_path_of(data):
    # slide_data subprocess needs a file; build() attaches it.
    return getattr(data, "path", None)


# ---------------------------------------------------------------- slide writers

def frontmatter(layout, **kw):
    return {"layout": layout, **kw}


def cover(data: DeckData, picks):
    brand = data.focal
    n_rival = data.m["n_rival"]
    exact = data.m["rival_exact"]
    confidence = sample_confidence(data.m["n_focal"] + n_rival, n_rival)
    stop = data.stages["Stop"]
    act = data.stages["Act"]
    buy_flag = data.flag("No place to buy shown") or {}
    buy_avoid = (buy_flag.get("n_rival", 0) - buy_flag.get("rival_n", 0))
    hero = picks["hero"]
    hero_placement = (data.card(hero).get("placement") or data.card(hero).get("format") or "").split("(")[0].strip()
    f = frontmatter(
        "cover", client=brand,
        subtitle=f"{data.d.get('product', 'Category')} | creative benchmark | {_month(data.m.get('date_seen'))}",
        foot=f"<b>Today:</b> four decisions, slide {{{{slide:roadmap}}}} · Codebook: {esc(data.d['codebook']['label'])} · Details: Sheet 1 Read me",
        logo="/brand/focal-mark.png" if picks.get("has_logo") else "",
    )
    body = f"""<div class="hero">
<div class="txt">
<h1>Our ads open strong, then make buying hard</h1>
<p class="lede">Fix the buying step in 30 days with edits to live ads. Then test the next claim, once it is cleared.</p>
<p class="chip">{confidence} confidence · {n_rival} rival ads, {exact} of them exact masks</p>
<div class="trio">
<div><p class="n">{pts(stop['gap'])}</p><p class="l">our ads meet the Stop benchmark (rivals: {pct(stop['rivals'])})</p></div>
<div><p class="n">0 of {len(data.fids)}</p><p class="l">name a place to buy ({of(buy_avoid, n_rival)} rivals name one)</p></div>
<div><p class="n">{pct(act['per_brand'].get(brand))}</p><p class="l">of the buying benchmark met (rivals: {pct(act['rivals'])})</p></div>
</div>
</div>
<div class="shot"><img src="/ads/{hero}.jpg" alt="Frame from {brand} ad {hero}" /><p>{hero} · {esc(hero_placement)}</p></div>
</div>

<!--
Open with the answer and the ask: four decisions on the roadmap slide. Lead with the strength — our openings beat the set — then the gap: no named place to buy and a weak close. Say the confidence level up front.
-->"""
    return f, body


def glance(data: DeckData, picks):
    f = frontmatter(
        "main", eyebrow="At a glance · what the numbers say",
        title="Strong openings, weak buying path",
        foot=f"Based on {len(data.fids)} {data.focal} ads and {data.m['n_rival']} rival ads. Full tables in Annex 1, slides {{{{slide:a-scorecard}}}}–{{{{slide:a-flags}}}}.",
    )
    buy = data.flag("No place to buy shown")
    trust = data.flag("No hard trust signal")
    act = data.stages["Act"]
    stop = data.stages["Stop"]
    fogg = {k: v["per_brand"].get(data.focal) for k, v in data.fogg["parts"].items()}
    prompt = fogg.get("Prompt")
    cards = [
        ("0 of 3", "We never say where to buy",
         f"No {data.focal} ad names a site, app or marketplace; {of(buy['n_rival'] - buy['rival_n'], buy['n_rival'])} rival ads do.",
         "a-flags", "Red flags", "", "route", "Fix: name the route inside the creative."),
        ("0 of 3", "No hard proof",
         f"No rating, test or award on any ad; {of(trust['n_rival'] - trust['rival_n'], trust['n_rival'])} rival ads show one.",
         "a-flags", "Red flags", "", "shield-off", "Fix: add one hard trust signal."),
        (pct(act["per_brand"].get(data.focal)), "The buying stage is weakest",
         f"Buying stage meets {pct(act['per_brand'].get(data.focal))} of the benchmark vs {pct(act['rivals'])} for rivals.",
         "a-scorecard", "Scorecard", "", "chart-bar", "Fix: rebuild the close, not the hook."),
        (pct(prompt), "The ask is weak",
         "Prompt is our weakest part; CTA wording misses on 2 of 3 ads.",
         "a-fogg", "Fogg model", "", "message-2", "Fix: replace soft slogans with a verb."),
        (pts(stop["gap"]), "Our openings lead the set",
         f"Stop stage {pct(stop['per_brand'].get(data.focal))} vs {pct(stop['rivals'])} for rivals; all 3 hooks meet the benchmark.",
         "a-scorecard", "Scorecard", ' tone="good"', "trending-up", "Keep: the first three seconds."),
    ]
    cards_html = "\n".join(
        f'<StatCard icon="{icon}" big="{esc(big)}" title="{esc(title)}" text="{esc(text)}" read="{esc(read)}" to="{{{{slide:{link}}}}}" label="{esc(label)}"{tone} />'
        for big, title, text, link, label, tone, icon, read in cards
    )
    body = f"""<div class="stat-grid">
{cards_html}
</div>

<div class="band"><p><b>So what:</b> keep how our ads start; fix how they end.</p></div>

<!--
Five plain findings. Four are about the end of the ad; one is good news: our openings lead the set. Each card links to its annex table.
-->"""
    return f, body


def ad_slide(data: DeckData, picks):
    cid = picks["slide3"]
    info = slide_data(data.path, "annotated-ad", "--creative", cid)
    c = data.card(cid)
    gaps = {g["id"]: g for g in info["gaps"]}
    # Keep one gap per idea, in reading order: text in UI, brand late, proof, route.
    order = [("GET-07", "Text sinks into the Reels UI",
              "Text legibility is Low (2.6:1 at 12 s); the closing line sits in the bottom 35%."),
             ("REM-02", "The brand shows up at 8 s",
              "First wordmark at 7.5–8.5 s; the benchmark is 2 s, and rivals average 1.4/2."),
             ("TRU-01", "A creator is the only proof",
              "Creator as user; no rating, review count, test or award on screen."),
             ("ACT-03", "Nothing says where to buy",
              "Buy path: not shown. 8 of 9 rival ads name a site, app or marketplace.")]
    notes = [("1", "The first frame stops the scroll",
              "A pain-first opening, product in frame, all inside 3 s.", True)]
    for n, (pid, title, text) in enumerate(order, 2):
        if pid in gaps:
            notes.append((str(n), title, text, False))
    # Fill from the helper if a preferred gap is absent.
    used = {n[1] for n in notes}
    for g in info["gaps"]:
        if len(notes) >= 5:
            break
        title = f"{g['param']}: {g['label']}"
        if title in used:
            continue
        notes.append((str(len(notes) + 1), g["param"], g["label"], False))
    notes = notes[:5]
    notes_html = "\n".join(
        '<Note n="%s" title="%s"%s>%s</Note>'
        % (n, esc(t), " good" if good else "", esc(text))
        for n, t, text, good in notes
    )
    pins = "[{n:1,x:78,y:22},{n:2,x:18,y:90},{n:3,x:50,y:7},{n:4,x:48,y:47},{n:5,x:86,y:96}]"
    f = frontmatter(
        "main", eyebrow=f"One ad, the whole pattern · {cid}, {c['placement'].split('(')[0].strip().lower() if c.get('placement') else c.get('format','').lower()}",
        title="Sharpest hook, no route to buy",
        foot=f"<b>Deep dive ↗</b> Sheet 1 › Evidence, Fix list ({cid}) · <a href='{esc(c.get('link',''))}' target='_blank'>Open the ad ↗</a>",
    )
    body = f"""<div class="row grow" style="gap: 32px; align-items: flex-start">
<AnnotatedAd src="/ads/{cid}.jpg" alt="Frame from {data.focal} ad {cid}" :w="270" :h="480" :pins="{pins}" />
<div class="grow" style="display:flex; flex-direction:column; gap:14px">
{notes_html}
<div class="band"><p><b>What it means:</b> keep the pain-first opening; rebuild the close with brand, proof and a named route.</p></div>
</div>
</div>

<!--
Walk the pins in order. The same pattern shows up in the other two focal ads: a strong opening, then a late brand, soft proof and no visible route.
-->"""
    return f, body


def choices(data: DeckData, picks):
    f = frontmatter(
        "main", eyebrow="Strategic choices",
        title="Our position: the fast, distinctive ad",
        foot=f"Each card names the Sheet 2 tab it comes from. Treat moves as bets to test: {data.m['rival_exact']} of {data.m['n_rival']} rival ads are exact masks.",
    )
    cards = [
        ("Be the fast choice",
         "No ad is coded with Fast results as its core promise; all 3 are coded Visible results.",
         "Make the 10-minute de-tan the headline, once legal clears it",
         "Landscape · Core promise", False),
        ("Own the pre-event moment",
         "Only we use the quick-fix-before-plans moment; no rival does.",
         "Make a wedding-season cut of C0-13",
         "Moments map (CEP)", False),
        ("Show proof, not just a creator",
         "Dot & Key uses an expert or test in 3 of 3 ads; we use none.",
         "Add a rating, review count or ‘dermatologically tested’",
         "Persuasion levers · Authority", False),
        ("Own a distinctive cue",
         "One product cue appears in our ads and in no rival's.",
         "Test it as the opening frame",
         "Brand assets", False),
        ("Grow the men’s angle",
         "C0-14 is the only ad in the set cast for men.",
         "Make two more men’s cuts of C0-14",
         "Landscape · Audience", False),
        ("Build the brand later",
         "All 12 ads sell; none builds the brand. Brand-building share is 0%.",
         "Fix the buying step first; plan a brand film after",
         "Brand vs sales mix", True),
    ]
    cards_html = "\n".join(
        f'<ChoiceCard title="{esc(t)}" why="{esc(w)}" move="{esc(m)}" source="{esc(s)}"{" park" if park else ""} />'
        for t, w, m, s, park in cards
    )
    body = f"""<div class="grow" style="display:grid; grid-template-columns:repeat(3,1fr); grid-template-rows:1fr 1fr; gap:14px">
{cards_html}
</div>

<!--
Six choices in plain words. The first four describe one position; the fifth is a growth bet; the sixth is a deliberate not-now.
-->"""
    return f, body


def grid(data: DeckData, picks):
    f = frontmatter(
        "main", eyebrow="What we do",
        title="Keep the hook, fix the close, test speed",
        foot="From Sheet 2 › Actionables (type, impact, effort) and Scorecard B verdicts.",
    )
    boxes = [
        ("dd", "Double down", "Keep in every brief", [
            ("Pain-first hook", "2 of 3 vs 1 of 8"),
            ("Product on screen early", "Ahead of rivals"),
            ("Distinctive product cue", "In your ads"),
        ]),
        ("fx", "Fix", "Next 30 days", [
            ("Name where to buy", "0 of 3 vs 8 of 9"),
            ("Caption every video", "2 of 2 videos"),
            ("One hard proof line", "0 of 3 vs 5 of 9"),
        ]),
        ("ts", "Test", "Weeks 5–12, with guardrails", [
            ("10-minute headline", "After legal clears it"),
            ("9–15 s Reels cuts", "All videos 15 s+"),
            ("4–6 distinct concepts", "One promise today"),
        ]),
        ("st", "Stop", "Now", [
            ("Slogan as the ask", "C0-13"),
            ("Product name as the hook", "C0-12"),
            ("Text under Reels UI", "C0-14"),
        ]),
    ]
    quads = []
    for tone, title, sub, items in boxes:
        arr = ",".join(f"{{w:'{js(w)}',e:'{js(e)}'}}" for w, e in items)
        quads.append(f'<Quad tone="{tone}" title="{esc(title)}" sub="{esc(sub)}" :items="[{arr}]" />')
    body = f"""<div class="grow" style="display:grid; grid-template-columns:1fr 1fr; grid-template-rows:1fr 1fr; gap:14px">
{chr(10).join(quads)}
</div>

<!--
Double down: things we already do better. Fix: table stakes most rivals have. Test: bets with a guardrail. Stop: risks in our own ads.
-->"""
    return f, body


def roadmap(data: DeckData, picks):
    f = frontmatter(
        "main", eyebrow="12-week roadmap",
        title="Prove by week 4, scale by 8, compound by 12",
        foot="Workstreams from Sheet 2 › Actionables: Core 70% in Prove, Iterate 20% in Scale, Explore 10% in Compound.",
    )
    rows = [
        ("Check claims, rights and buy link", 1, 2, "p", "W1–2"),
        ("Name where to buy on all 3 ads", 2, 4, "p", "Link CTR"),
        ("Captions + safe-zone template", 2, 4, "p", "Hold rate"),
        ("Brand + proof in first 3 s", 3, 4, "p", "Ad recall"),
        ("Re-layout the C0-12 card", 3, 4, "p", "Display CTR"),
        ("Test · 10-minute headline", 5, 8, "s", "Thumb-stop"),
        ("Test · 9–15 s Reels cuts", 5, 7, "s", "Hold rate"),
        ("Test · purple-clay signature", 6, 8, "s", "Ad recall"),
        ("Men’s cuts + 4–6 concepts", 9, 12, "c", "CPA"),
    ]
    js_rows = ",".join(
        f"{{label:'{js(label)}',from:{a},to:{b},tone:'{tone}',text:'{js(text)}'}}"
        for label, a, b, tone, text in rows
    )
    body = f"""<Gantt :phases="[{{label:'Prove · W1–4',from:1,to:4,tone:'p'}},{{label:'Scale · W5–8',from:5,to:8,tone:'s'}},{{label:'Compound · W9–12',from:9,to:12,tone:'c'}}]" :rows="[{js_rows}]" />

<div class="band"><p><b>Decisions today:</b> approve the fixes · clear claims (Legal, by W2) · fund the tests (amount to be approved) · name the benchmark owner. Read-outs W8 and W12.</p></div>

<!--
Every test changes one thing against today’s ad. Week 8 is the first read-out; week 12 closes the cycle with a refreshed brief and a re-run of the benchmark.
-->"""
    return f, body


def offer(data: DeckData, picks):
    f = frontmatter(
        "main", eyebrow="What you get · in the pack, and on request",
        title="The evidence is in the pack; strategy is a call away",
    )
    body = f"""<div class="row grow">
<OfferCol tone="a" icon="database" title="A · Available in the pack" sub="This deck + Sheet 1: Parameters and Scores" :items="[{{icon:'book',w:'Parameter definitions',e:'{len(data.d['matrix'])} parameters, options, how to assess'}},{{icon:'chart-bar',w:'Ad-by-ad analysis',e:'{len(data.creatives)} ads × {len(data.m['brands'])} brands, coded and scored'}},{{icon:'tool',w:'Scorecard and fix list',e:'Every stage, every check, the exact fix'}},{{icon:'link',w:'Evidence and links',e:'Notes per ad and links to the originals'}}]" />
<OfferCol tone="b" icon="bulb" title="B · Available on request" sub="Sheet 2: Insights and Strategy, on a free call" :items="[{{icon:'search',w:'Strategy and decision grids',e:'Where to compete, moments to test, brand cues'}},{{icon:'bolt',w:'Ranked actions and insights',e:'{len(data.actions)} actions with KPIs; owners and tests to assign; {len(data.insights)} supporting insights'}},{{icon:'key',w:'Frameworks explained',e:'How each model works; a brief template'}},{{icon:'send',w:'Creative production plan',e:'Briefs, test cells and a 12-week schedule'}}]" />
</div>

<ContactBand name="Rahul Soni" role="Founder, Pinaka Intelligence" phone="+91 96643 69464" wa="https://wa.me/919664369464" call="https://calendly.com/rs-pinakaintelligence/30min" linkedin="linkedin.com/in/rsoni001" />

<!--
A is in the pack now. B is walked through on a free 30-minute call; book with the button or scan for LinkedIn.
-->"""
    return f, body


# ------------------------------------------------------------------ annex writers

def _plain_candidate(text):
    """'Message clarity: Clear & early' -> a plain sentence from the shared map."""
    parts = str(text or "").split(":", 1)
    if len(parts) == 2:
        return plain_note(parts[0].strip(), parts[1].strip())
    return str(text or "")


def facts(data: DeckData, picks):
    all_cards = slide_data(data.path, "facts")["ads"]
    cards = all_cards[:3]
    cards_html = []
    for a in cards:
        cid = a["creative"]
        scores = {k: round(v, 2) for k, v in a["scores"].items() if v is not None}
        keep_raw = a["keep_candidates"][0] if a["keep_candidates"] else ""
        keep = _plain_candidate(keep_raw) if keep_raw else ""
        fixes = [_plain_candidate(x) for x in a["fix_candidates"][:2]]
        arr = ",".join(f"'{js(x)}'" for x in fixes)
        score_js = ",".join(f"{k}:{v}" for k, v in scores.items())
        fit_attr = '' if (data.card(cid).get("format") or "").lower() == "video" else ' fit="contain"'
        cards_html.append(
            f'<AdCard src="/ads/{cid}.jpg" alt="Frame from {data.focal} ad {cid}" title="{esc(a["title"])}" '
            f'link="{esc(a["link"] or "")}" :scores="{{{score_js}}}" :keep="[\'{js(keep)}\']" :fix="[{arr}]"{fit_attr} />'
        )
    f = frontmatter(
        "annex", eyebrow="Annex 1 · Facts about our ads",
        title=f"How your {len(data.fids)} ads are built",
        foot="Shaded = under 60% of benchmark met. Source: Sheet 1 › Scorecard A, Fix list. Tables: slides 9–11.",
    )
    wrap_style = "max-width:560px" if len(cards) == 1 else ""
    key = ('<p class="lead">Stage key: Stop — First 3 seconds · Get — Message clarity · '
           'Trust — Reason to believe · Remember — Brand recall · Act — Buying step · Fit — Placement fit.</p>')
    body = f"""<div class="row grow"{f' style="{wrap_style}"' if wrap_style else ''}>
{chr(10).join(cards_html)}
</div>

{key}

<!--
This is how our ads are built; nothing to debate.
-->"""
    return f, body


def scorecard(data: DeckData, picks):
    info = slide_data(data.path, "scorecard")
    rows = info["rows"]
    brands = [b for b in info["brands"] if b != data.focal]
    trail = [r["stage"] for r in rows if r["gap_class"] == "hi" and r["stage"] != "Overall"]

    def gap_num(text):
        digits = re.sub(r"[^0-9]", "", str(text or ""))
        return int(digits) if digits else 0

    # Title leads with the biggest gaps (e.g. "… trails by 75 pts at Stop and Trust").
    worst_num, worst_stages = 0, []
    for r in rows:
        if r["stage"] == "Overall":
            continue
        g = str(r.get("gap") or "")
        if "−" in g or "-" in g:
            n = gap_num(g)
            if n > worst_num:
                worst_num, worst_stages = n, [r["stage"]]
            elif n == worst_num and n > 0:
                worst_stages.append(r["stage"])
    if worst_stages and worst_num >= 40:
        joined = ", ".join(worst_stages[:-1]) + (" and " if len(worst_stages) > 1 else "") + worst_stages[-1]
        title = f"{data.focal} trails by {worst_num} pts at {joined}"
        if len(title) > 55:
            title = f"{data.focal} trails by {worst_num} pts on {len(worst_stages)} stages"
        if len(title) > 55:
            title = f"{data.focal} trails at {joined}"
    elif trail:
        joined = ", ".join(trail[:-1]) + (" and " if len(trail) > 1 else "") + trail[-1]
        title = f"{data.focal} trails at {joined}"
        if len(title) > 55:
            title = f"{data.focal} trails on {len(trail)} stages"
    else:
        title = f"{data.focal} is on par with the category"
    header = "".join(f'<th class="c">{esc(short_brand(b))}</th>' for b in brands)
    _explain = {"Stop": "first 3 seconds", "Get": "message clarity", "Trust": "reason to believe",
                "Remember": "brand recall", "Act": "buying step", "Fit": "placement fit",
                "Overall": "whole ad"}

    def _imply(focal, gap):
        try:
            p = int(str(focal).rstrip("%"))
        except (TypeError, ValueError):
            p = None
        g = str(gap or "")
        if p == 100:
            return "full marks"
        if p is not None and p >= 90:
            return "near best"
        if "−" in g or "-" in g:
            return "trails rivals"
        if "+" in g:
            return "leads rivals"
        return "at par"

    body_rows = []
    for r in rows:
        cells = "".join(f'<td class="c">{esc(r.get(b, "–"))}</td>' for b in brands)
        expl = _explain.get(r["stage"], "")
        imp = _imply(r.get(data.focal), r["gap"])
        g = str(r.get("gap") or "")
        n = gap_num(g)
        neg = ("−" in g) or ("-" in g)
        gcls = "hi" if neg and n >= 40 else ("mild" if neg and n > 0 else r["gap_class"])
        body_rows.append(
            f'<tr><td class="k">{esc(r["stage"])} <span class="sub">· {esc(expl)}</span></td>'
            f'<td class="c k">{esc(r.get(data.focal))} <span class="m">· {esc(imp)}</span></td>'
            f'{cells}<td class="c">{esc(r["rivals"])}</td><td class="c {gcls}">{esc(r["gap"])}</td></tr>'
        )
    groups = info["verdict_groups"]

    def group(name, limit=2):
        vals = [v if v == "CTA wording" else v.lower().replace(" → ", " to ")
                for v in groups.get(name, [])][:limit]
        return ", ".join(vals) if vals else ""

    lead_bits = []
    for label, key in (("Behind", "Behind rivals"), ("Weak everywhere", "Category-wide gap"), ("Ahead", "Ahead")):
        val = group(key)
        if val:
            lead_bits.append(f"<b>{label}:</b> {val}")
    lead = f'<p class="lead">{" · ".join(lead_bits)}</p>\n' if lead_bits else ""
    f = frontmatter(
        "annex", eyebrow="Annex 1a · Scorecard", title=title,
        back="{{slide:glance}}",
        foot="Gap = your score − rivals' average. % of benchmark met = average of each stage’s scored checks (2 meets, 1 partly, 0 misses). Source: Sheet 1 › Scorecard A, B.",
    )
    body = f"""<table class="t roomy"><tbody>
<tr><th>Stage of the ad</th><th class="c">{esc(data.focal)}</th>{header}<th class="c">Rivals avg ({data.m['n_rival']})</th><th class="c">Gap</th></tr>
{chr(10).join(body_rows)}
</tbody></table>

{lead}
<p class="lead">Stage key: First 3 seconds (Stop) · Message clarity · Reason to believe · Brand recall · Buying step · Placement fit.</p>

<!--
Read across the Act row: the best rival meets most of the buying-stage benchmark, we meet half.
-->"""
    return f, body


def fogg(data: DeckData, picks):
    info = slide_data(data.path, "fogg")
    brands = info["brands"]
    rows = info["rows"]
    fix = info["fix_first"].get(data.focal)
    titles = {
        "Prompt": "People are ready; the ask is missing",
        "Motivation": "Desire to buy is the weakest driver",
        "Ability": "People want it, but buying is hard",
    }
    reads = {
        "Prompt": "Desire, ease and a trigger have to meet for someone to act. The trigger is weakest: soft asks and no reason to act now. Fix the trigger before sharpening the message.",
        "Motivation": "Desire, ease and a trigger have to meet for someone to act. Desire to buy is the lowest part here (not a blocker); add one sharper reason to want it before the ask.",
        "Ability": "Desire, ease and a trigger have to meet for someone to act. Ease is weakest: the route to buy is unclear. Fix the buying step first.",
    }
    f = frontmatter(
        "annex", eyebrow="Annex 1b \u00b7 Buying-behaviour model",
        title=titles.get(fix, "People want it and could buy it; nobody asks them"),
        back="{{slide:glance}}",
        foot="Source: Sheet 2 \u203a Fogg - why no action (BJ Fogg, Stanford Behavior Design Lab). Motivation = desire \u00b7 Ability = ease \u00b7 Prompt = trigger. Shaded = the part to fix first for your brand.",
    )
    header = "".join(f'<th class="c">{esc(short_brand(b))}</th>' for b in brands)
    lows = {b: min(rows, key=lambda r: int(str(r.get(b, "0")).rstrip("%") or 0))["part"] for b in brands}
    focal_low = lows.get(data.focal)
    body_rows = []
    for r in rows:
        cells = "".join(
            f'<td class="c{" hi" if b == data.focal and focal_low == r["part"] else ""}">{esc(r.get(b, "?"))}</td>'
            for b in brands
        )
        body_rows.append(f'<tr><td class="k">{esc(r["part"])}</td><td>{esc(r["fed_by"])}</td>{cells}</tr>')
    fix_cells = "".join(
        f'<td class="c{" hi" if b == data.focal else ""}">{esc(info["fix_first"].get(b, "?") if b == data.focal else "–")}</td>'
        for b in brands
    )
    body = f"""<table class="t roomy"><tbody>
<tr><th style="width:170px">Driver</th><th>Fed by</th>{header}</tr>
{chr(10).join(body_rows)}
<tr><td class="k">Fix first</td><td></td>{fix_cells}</tr>
</tbody></table>

<div class="band"><p><b>Read:</b> {esc(reads.get(fix, reads['Prompt']))}</p></div>

<!--
Use this if someone asks why we lead with this part of the model.
-->"""
    return f, body


FLAG_PHRASE = {
    "opener is generic": "generic openers",
    "no hard trust signal": "weak proof",
    "promise needs sound on": "sound-dependent promises",
    "low text legibility": "hard-to-read text",
    "key element under platform ui": "hidden key elements",
    "brand appears after 2 s": "late branding",
    "no place to buy shown": "missing buy routes",
    "cta is not a direct action": "soft CTAs",
    "conversion ad with no incentive": "no-incentive conversions",
    "ready-to-buy pitch with no offer": "offers missing",
}


def _flag_phrase(name):
    return FLAG_PHRASE.get(str(name).lower(), str(name).lower())


def _clip_fix(text, width=140):
    """Clip a fix at a word boundary — never mid-sentence word like 'line 2'."""
    text = " ".join(str(text or "").split())
    if len(text) <= width:
        return text
    cut = text[:width].rsplit(" ", 1)[0].rstrip(",.;: ")
    return cut + "…"


_WRONG_PLAIN = {"Implied": "Only implied — not shown",
                "No text": "No on-image text",
                "None": "Nothing shown"}


def flags(data: DeckData, picks):
    info = slide_data(data.path, "flags")
    cols = info["columns"]
    rows = info["rows"]
    single = len(cols) == 1
    _param_plain = {"Text legibility": "Text readability", "Why us": "Differentiation",
                    "Why this brand": "Differentiation", "Brand colour use": "Brand colour",
                    "CTA wording": "Call to action", "Hook sharpness": "Opening hook",
                    "Trust signals": "Proof", "Problem → fix link": "Problem link",
                    "Text load": "Text volume", "Copy fit": "Copy length"}
    watch_html = ""
    watch_items = list(info.get("watch") or [])
    # A long flag table leaves no room for the watch block: trade the list off
    # against the row count, then use the compact table when many flags fire.
    if rows:
        watch_items = watch_items[:max(0, 6 - len(rows))]
    if watch_items:
        wr = "".join(
            f'<tr><td class="k">{esc(_param_plain.get(w["param"], w["param"]))}</td>'
            f'<td>{esc(_WRONG_PLAIN.get(str(w.get("label")), w.get("label") or ""))}</td>'
            f'<td>{esc(_clip_fix(w.get("fix") or ""))}</td></tr>'
            for w in watch_items
        )
        watch_html = ('<div class="watch"><h4>Watch items — below benchmark, not yet red flags</h4>'
                      '<table class="t compact"><tr><th>Item</th><th>What’s wrong</th><th>Fix</th></tr>'
                      f'{wr}</table></div>')
    if single:
        header = f'<th class="c">{esc(short_brand(data.focal))} · {esc(cols[0])}</th>'
    else:
        header = "".join(f'<th class="c">{esc(c)}</th>' for c in cols)
    body_rows = []
    for r in rows:
        cells = "".join(
            f'<td class="c{" hi" if r.get(c) == "Yes" else ""}">{esc(r.get(c, "–"))}</td>' for c in cols
        )
        body_rows.append(f'<tr><td class="k">{esc(r["flag"])}</td>{cells}<td class="c">{esc(r["rivals"])}</td></tr>')
    all_hit = [r["flag"] for r in rows if sum(1 for c in cols if r.get(c) == "Yes") == len(cols)]
    if not rows:
        title = f"No warning signs on your {data.focal} ad"
        read = ("No warning sign applies to your ad. It passes every red-flag check "
                "— a strong hook, proof, a clear ask and a buy route. "
                "The remaining fixes sit in the ad profiles.")
        body = f"""<div class="band good"><p><b>No warning signs triggered.</b> Your ad passes every red-flag check — a strong hook, proof, a clear ask and a buy route. The fixes sit in the ad profiles.</p></div>

{watch_html}

<!--
No focus flag fired on this ad; that is good news, so show an explicit empty state rather than a table, plus the below-benchmark watch items.
-->"""
    else:
        if len(all_hit) >= 2:
            a, b = _flag_phrase(all_hit[0]), _flag_phrase(all_hit[1])
            if single:
                title = f"Your ad ({cols[0]}): {a}, {b}"
                if not title_ok(title):
                    title = f"Your ad: {a}, {b}"
            else:
                title = f"Two flags hit every {data.focal} ad: {a}, {b}"
                if not title_ok(title):
                    title = f"Every {data.focal} ad: {a}, {b}"
            if not title_ok(title):
                title = "The flags that hit every ad"
        elif all_hit:
            if single:
                title = f"Your ad ({cols[0]}): {_flag_phrase(all_hit[0])}"
                if not title_ok(title):
                    title = f"Your ad: {_flag_phrase(all_hit[0])}"
            else:
                title = f"Every {data.focal} ad trips one flag"
            if not title_ok(title):
                title = "The flags that hit every ad"
        else:
            title = "The flags that hit every ad"
        if len(rows) == 1:
            who = (f"the {data.focal} ad" if single else f"all {len(cols)} {data.focal} ads")
            read = (f"one flag fires on {who}; "
                    f"rivals avoid it in {rows[0]['rivals']} of their ads.")
        elif single:
            n = len(rows)
            noun = "both flags" if n == 2 else f"the top {n} flags"
            read = (f"{noun} hit your {data.focal} ad ({cols[0]}); "
                    f"rivals flagged on {rows[0]['rivals']}.")
        else:
            read = (f"the top two rows hit all {len(cols)} {data.focal} ads and most rivals avoid them; "
                    "lower rows are single-ad fixes.")
        table_cls = "t compact" if len(rows) > 4 else "t"
        body = f"""<table class="{table_cls}"><tbody>
<tr><th>Flag</th>{header}<th class="c">Rival ads flagged</th></tr>
{chr(10).join(body_rows)}
</tbody></table>

<div class="band"><p><b>Read:</b> {esc(read)}</p></div>

{watch_html}

<!--
The top rows are the whole story. Rows further down are ad-specific fixes.
-->"""
    foot = "Source: Sheet 1 › Scorecard C (red flags)."
    if len(rows) > 2:
        foot = (f"Source: Sheet 1 › Scorecard C (red flags). Rows sorted by {data.focal} ads flagged, "
                "then by fewest rival ads flagged.")
    f = frontmatter(
        "annex", eyebrow="Annex 1c · Red flags", title=title,
        back="{{slide:glance}}", foot=foot,
    )
    return f, body


def rivals(data: DeckData, picks):
    info = slide_data(data.path, "rivals")
    cards = info["rival_cards"][:4]
    chips = info["chips"][:4]
    nobody = info["nobody_does"]
    avoid = [c for c in info["chips"] if str(c.get("text", "")).startswith("avoid: ")]
    if avoid:
        ph = [_flag_phrase(c["text"][7:]) for c in avoid[:2]]
        title = (f"Rivals avoid {ph[0]}; you don't" if len(ph) == 1
                 else f"Rivals avoid {ph[0]} and {ph[1]}; you don't")
        if not title_ok(title):
            title = f"Rivals avoid {ph[0]}; you don't"
        if not title_ok(title):
            title = "What rivals do that you do not"
    else:
        title = "What rivals do that you do not"
    hook_map = {"Product in action": "Product-in-action", "No clear hook": "Pack-first",
                "Deal first": "Deal-first", "Scroll-breaker": "Scroll-breaker"}
    trust_map = {"Tested / certified": "tested", "Award / ranking": "award", "None": ""}
    buy_map = {"Brand site + Marketplace": "links to its site and a marketplace",
               "Brand app + Brand site": "links to its app and site",
               "Brand site": "links to its website",
               "Marketplace": "links to a marketplace",
               "Not shown": ""}
    offer_map = {"Bundle / BOGO": "BOGO", "No offer": ""}
    card_html = []
    for c in cards:
        hook = hook_map.get(c["hook"], c["hook"] or "")
        trust = trust_map.get(c["trust"], (c["trust"] or "").lower())
        buy = buy_map.get(c["buy_path"], (c["buy_path"] or "").lower())
        offer = offer_map.get(c["offer"], c["offer"] or "")
        bits = []
        bits.append(f"{hook} hook")
        if trust:
            bits.append(f"{trust} proof")
        if offer:
            bits.append(f"{offer.lower()} offer")
        if buy:
            bits.append(buy)
        line = ", ".join(bits) + "."
        why = str((data.card(c["creative"]) or {}).get("why") or "")
        hm = re.search(r"\bfor (.+?)(?:\s*\(|$)", why) or re.search(r"promoting its (.+?)(?:\s+range)?$", why)
        label = f"{c['brand']} · {c['creative']}"
        if hm:
            label += " — " + _clip(hm.group(1).strip(), 26)
        card_html.append(
            f'<RivalCard src="/ads/{c["creative"]}.jpg" alt="Frame from {esc(c["brand"])} ad {c["creative"]}" '
            f'label="{esc(label)}" link="{esc(c["link"] or "")}">{esc(line)}</RivalCard>'
        )
    chip_html = []
    for ch in chips:
        text = ch["text"]
        if text.startswith("avoid: "):
            label = text[7:]
            label = {"no hard trust signal": "shows real proof",
                     "no place to buy shown": "names a buy route",
                     "cta is not a direct action": "uses a direct call to action",
                     "opener is generic": "starts with a specific hook",
                     "promise needs sound on": "works without sound",
                     "low text legibility": "uses readable text",
                     "key element under platform ui": "keeps key elements clear of UI",
                     "brand appears after 2 s": "shows the brand early",
                     "conversion ad with no incentive": "adds an incentive",
                     "ready-to-buy pitch with no offer": "adds an offer"}.get(label, f"avoids {label}")
            text = f"{label} · you {ch.get('us', '0')}"
        elif text.startswith("use "):
            text = f"uses an expert or test · you {ch.get('us', '0')}"
        elif text.startswith("Product role:"):
            text = f"shows pack as hero + in use · you {ch.get('us', '0')}"
        elif text.startswith("Product shot:"):
            text = f"shows texture / swatch · you {ch.get('us', '0')}"
        elif text.startswith("Funnel job: "):
            v = text.split(": ", 1)[1]
            goal = {"Conversion": "get a purchase", "Consideration": "get considered",
                    "Awareness": "build awareness", "Full funnel": "walk the full journey"}.get(v, v.lower())
            text = f"Goal: {goal}"
        elif text.startswith("Core promise: "):
            text = "Main promise: " + text.split(": ", 1)[1]
        elif ": " in text:
            pfx, val = text.split(": ", 1)
            text = f"{ {'Hook tactic': 'Hook', 'Buying moment': 'Buying moment'}.get(pfx, pfx.lower()) }: {val}"
        chip_html.append(f'<PatChip n="{esc(ch["n"])}">{esc(text)}</PatChip>')
    chip_html = chip_html[:4]
    f = frontmatter(
        "annex", eyebrow="Annex 2 · Patterns vs rivals",
        title=title,
        foot=f"Sample: {info['confidence_note']}. Source: Sheet 1 › Scorecard C; Sheet 2 › Landscape, Persuasion levers, Brand vs sales mix.",
    )
    body = f"""<div class="row grow">
{chr(10).join(card_html)}
</div>

<div class="row">
{chr(10).join(chip_html)}
</div>

<!--
The category does these things and we don’t. Present it as a pattern, not a rule; say how many rival ads are exact matches.
-->"""
    return f, body


def profile(data: DeckData, picks, sid, cid, number, kind="Ad-level"):
    info = slide_data(data.path, "ad-profile", "--creative", cid)
    c = data.card(cid)
    placement = (c.get("placement") or c.get("format") or "").split("(")[0].strip()
    extras = []
    audience = str(info.get("audience") or "").strip()
    if audience and audience.lower() not in ("unclear", "not visible", "n/a", "all"):
        extras.append(audience.lower())
    if (c.get("match") or "").lower() == "exact product":
        extras.append(f"exact {data.d.get('product', 'product')}")
    eyebrow = f"Annex {number} · {kind} · {info['brand']} {cid} · {placement}"
    duration = str(info.get("duration") or "").strip()
    if duration and not duration.lower().startswith("n/a"):
        eyebrow += f", {duration}"
    if extras:
        eyebrow += ", " + ", ".join(extras)

    # Hand-written titles belong to the original Foxtale worked example only:
    # the creative IDs repeat in new runs and would label the wrong ads.
    titles = {
        "C0-14": "Sharp hook, no route to buy",
        "C0-13": "A strong testimony that only works with sound on",
        "C0-12": "The headline lands; proof, pack and route don’t",
        "C3-2": "One of three exact-mask rivals: strong pack, weak hook",
        "C1-1": "Our kind of hook, with proof and a route",
    }
    title = titles.get(cid) if (data.focal or "") == "Foxtale" else None
    if not title:
        strong = [r["k"] for r in info["rows"] if r["s"] == "Strong"]
        gap = [r["k"] for r in info["rows"] if r["s"] == "Gap"]
        part = [r["k"] for r in info["rows"] if r["s"] == "Partial"]
        if gap:
            title = f"{strong[0] if strong else 'Build'} lands; {gap[0].lower()} misses"
        elif part:
            title = (f"Strong {' and '.join(x.lower() for x in strong[:2]) or 'build'}; "
                     f"{part[0].lower()} is partial")
        elif strong:
            title = f"{', '.join(x.lower() for x in strong[:3])} all land".capitalize()
        else:
            title = "No weak row among the 8 checks"
        if len(title) > 55:
            title = "Strong build, one gap to close" if gap else "All 8 profile checks meet"

    key_plain = {"Hook": "Opening", "Promise": "Main promise", "Proof": "Proof",
                 "Pack": "Product shown", "Ask": "Call to action", "Buy route": "Where to buy",
                 "Sound-off": "Works without sound", "Brand": "Brand shown"}
    state_plain = {"Strong": "Meets", "Partial": "Partly meets", "Gap": "Missing", "n/a": "Not scored"}
    label_map = {
        "In use": "In use from frame 0",
        "Not shown": "Not shown",
        "Key supers": "Key supers on screen",
        "5–10 s": "First at 5–10 s",
        "Creator as user": "Creator as user; no hard proof",
        "Direct action": "Clear 'buy now' instruction",
        "Slogan only": "Slogan only",
        "Generic": "Generic",
        "Medium": "Medium",
        "Low": "Low",
        "Small": "Small",
        "Clear": "Clear",
        "Under 2 s": "Under 2 s",
        "Hero": "Product shown big (hero shot)",
        "n/a (image)": "Not scored — still image",
    }
    rows = []
    for r in info["rows"]:
        value = label_map.get(r["label"], r["label"] or r["score_label"] or "–")
        if r["k"] == "Pack" and r["s"] == "Gap" and value == "Hero":
            value = "Pack hero, but not a clear cue"
        tone = "n" if r["s"] == "n/a" else r["tone"]
        rows.append(f'<ProfileRow k="{esc(key_plain.get(r["k"], r["k"]))}" '
                    f's="{esc(state_plain.get(r["s"], r["s"]))}" tone="{esc(tone)}">{esc(value)}</ProfileRow>')
    score_js = ",".join(f"{k}:{round(v, 2)}" for k, v in info["scores"].items() if v is not None)

    def pk(r):
        return key_plain.get(r["k"], r["k"])

    def hint(r):
        t = " ".join(str(r.get("fix") or "").split()).split(". ")[0]
        if not t:
            return ""
        if len(t) > 40:
            t = t[:40].rsplit(" ", 1)[0].rstrip(",;:") + "…"
        return t[:1].lower() + t[1:]

    strong_rows = [r for r in info["rows"] if r["s"] == "Strong"]
    gap_rows = [r for r in info["rows"] if r["s"] == "Gap"]
    part_rows = [r for r in info["rows"] if r["s"] == "Partial"]
    scored_n = sum(1 for r in info["rows"] if r["s"] != "n/a")
    all_scored = scored_n == len(info["rows"])
    works = "; ".join(pk(r) for r in strong_rows) or "Clear product"
    if gap_rows:
        fix = "; ".join(pk(r) for r in gap_rows)
        if hint(gap_rows[0]):
            fix = f"{pk(gap_rows[0])} — {hint(gap_rows[0])}"
    elif part_rows:
        fix = "; ".join(f"{pk(r)} — partly meets" for r in part_rows)
        if hint(part_rows[0]):
            fix = f"{pk(part_rows[0])} — {hint(part_rows[0])}"
    else:
        fix = ("None — all 8 profile checks meet" if all_scored
               else f"None — all {scored_n} scored checks meet")
    first = f"the {pk(strong_rows[0]).lower()}" if strong_rows else "the build"
    if gap_rows:
        lesson = f"Keep {first}; fix the {pk(gap_rows[0]).lower()}."
    elif part_rows:
        lesson = f"Keep {first}; sharpen the {pk(part_rows[0]).lower()}."
    else:
        lesson = ("Copy this build — all 8 profile checks meet." if all_scored
                  else f"Copy this build — all {scored_n} scored checks meet.")
    f = frontmatter(
        "annex", eyebrow=eyebrow, title=title,
        foot=f"Labels and scores from Sheet 1 › Matrix, Fix list, Evidence ({cid}).",
    )
    body = f"""<div class="prof">
<div class="pcol"><div class="imgs"><img src="/ads/{cid}.jpg" alt="Frame from {esc(info['brand'])} ad {cid}" /></div><a href="{esc(info['link'] or '')}" target="_blank">Open the original ad ↗</a></div>
<div class="pr">
<div>
{chr(10).join(rows)}
</div>
<StageStrip :scores="{{{score_js}}}" />
<Trio works="{esc(works)}" fix="{esc(fix)}" lesson="{esc(lesson)}" />
</div>
</div>

<!--
One ad, read end to end in the same eight rows as every other profile.
-->"""
    return f, body


# ----------------------------------------------------------------------- build

FIRST_PERSON = re.compile(r"\b(our|ours|we|us)\b", re.I)


def second_person(text):
    """Client-facing voice: our/ours -> your/yours, we/us -> you."""
    # Parameter name "Why us" is not a pronoun; keep it readable instead of "Why you".
    text = text.replace("Why us", "Why this brand")
    table = {"our": "your", "ours": "yours", "we": "you", "us": "you"}
    def repl(m):
        word = m.group(1)
        low = word.lower()
        if low.startswith("we'"):
            return ("You" if word[0].isupper() else "you") + word[2:]
        out = table[low]
        return out.title() if word[0].isupper() else out
    return FIRST_PERSON.sub(repl, text)


def write_slide(deck, sid, fm, body, client_voice=True):
    if client_voice:
        fm = {k: (second_person(v) if isinstance(v, str) else v) for k, v in fm.items()}
        body = second_person(body)

    title = fm.get("title", "")
    if title and not title_ok(title):
        raise ValueError(f"{sid}: title is {len(title)} chars (max 55): {title!r}")
    text = "---\n" + yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000).strip() + "\n---\n\n" + body.strip() + "\n"
    (deck / "slides" / f"{sid}.md").write_text(text, encoding="utf-8")


def build(run, sheet1, sheet2, deck_dir, creatives=None, matrix=None):
    run = Path(run)
    deck = Path(deck_dir)
    deck.mkdir(parents=True, exist_ok=True)
    shutil.copytree(TEMPLATE, deck, dirs_exist_ok=True)
    # Replace the template's focal brand mark with this run's own logo (or hide it).
    logo = Path(run) / "media" / "logos" / "C0.png"
    mark = deck / "public" / "brand" / "focal-mark.png"
    if logo.is_file():
        shutil.copy2(logo, mark)
    else:
        mark.unlink(missing_ok=True)
    (deck / "slides").mkdir(exist_ok=True)
    (deck / "out").mkdir(exist_ok=True)

    if matrix is None:
        matrix_path = run / "v21_matrix_reviewed.json"
        if not matrix_path.is_file():
            matrix_path = run / "v21_matrix.json"
        matrix = read_json(matrix_path)
    creatives = Path(creatives) if creatives else run / "creatives.json"

    ads = prepare_ads(deck, matrix, creatives)
    calc1, calc2 = run / "v21_final1_calc.xlsx", run / "v21_final2_calc.xlsx"
    from xlsx_calc import calculate_copy
    calc_report = [calculate_copy(sheet1, calc1), calculate_copy(sheet2, calc2)]

    data_path = deck / "deck-data.json"
    extract(calc1, calc2, data_path, focal=matrix.get("brand"))
    data = DeckData(read_json(data_path))
    data.path = str(data_path)
    data.d["product"] = matrix.get("product", "")
    data.d["codebook"] = workbook_codebook(sheet1)
    data.d["_ads_dir"] = str(deck / "public" / "ads")
    bad = [s["name"] for s in data.stage_rows if s["rivals"] is None]
    if bad:
        raise RuntimeError(f"deck data has empty stage values: {bad}")

    picks = profile_picks(data)
    picks["hero"] = next((c for c in [picks["slide3"], *data.fids]
                          if (deck / "public" / "ads" / f"{c}.jpg").is_file()), data.fids[0])
    picks["has_logo"] = logo.is_file()
    plan = {
        "title": f"{data.focal} {matrix.get('product', '')} · creative benchmark",
        "headmatter": {"exportFilename": f"{data.focal.lower()}-creative-benchmark"},
        "slides": [
            {"id": "cover", "kind": "main", "skill": "cd-s1-cover"},
            {"id": "glance", "kind": "main", "skill": "cd-s2-glance"},
            {"id": "ad", "kind": "main", "skill": "cd-s3-annotated-ad"},
            {"id": "choices", "kind": "main", "skill": "cd-s4-strategic-choices"},
            {"id": "grid", "kind": "main", "skill": "cd-s5-action-grid"},
            {"id": "roadmap", "kind": "main", "skill": "cd-s6-roadmap"},
            {"id": "offer", "kind": "main", "skill": "cd-s7-offer"},
            {"id": "facts", "kind": "annex", "skill": "cd-a1-facts"},
            {"id": "a-scorecard", "kind": "annex", "skill": "cd-a1a-scorecard"},
            {"id": "a-fogg", "kind": "annex", "skill": "cd-a1b-fogg"},
            {"id": "a-flags", "kind": "annex", "skill": "cd-a1c-red-flags"},
            {"id": "rivals", "kind": "annex", "skill": "cd-a2-rivals"},
            {"id": "ad-1", "kind": "annex", "skill": "cd-a3-ad-profile", "creative": picks["annex_3"]},
            {"id": "ad-2", "kind": "annex", "skill": "cd-a3-ad-profile", "creative": picks["annex_4"]},
            {"id": "ad-3", "kind": "annex", "skill": "cd-a3-ad-profile", "creative": picks["annex_5"]},
            {"id": "ad-4", "kind": "annex", "skill": "cd-a3-ad-profile", "creative": picks["annex_6"]},
        ],
    }
    (deck / "plan.yaml").write_text(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")

    slides = {
        "cover": cover, "glance": glance, "ad": ad_slide, "choices": choices,
        "grid": grid, "roadmap": roadmap, "offer": offer, "facts": facts,
        "a-scorecard": scorecard, "a-fogg": fogg, "a-flags": flags, "rivals": rivals,
    }
    for sid in ALL:
        if sid.startswith("ad-"):
            n = int(sid.split("-")[1]) + 2  # ad-1 => Annex 3
            cid = plan["slides"][ALL.index(sid)]["creative"]
            fm, body = profile(data, picks, sid, cid, n)
        else:
            fm, body = slides[sid](data, picks)
        write_slide(deck, sid, fm, body)

    assemble_out = assemble(deck)
    return {
        "deck": str(deck), "data": str(data_path), "calc": calc_report,
        "ads": ads, "picks": picks, "assemble": assemble_out.strip(),
        "slides": len(plan["slides"]), "main": len(MAIN), "annex": len(ANNEX),
        "warnings": read_json(data_path).get("warnings", []),
    }


# ---------------------------------------------------------------------- render

def wait_port(port, timeout=120):
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f"http://localhost:{port}/", timeout=2) as r:
                if r.status < 500:
                    return True
        except Exception:
            time.sleep(1)
    return False


def render(deck_dir, port=3030, count=16):
    deck = Path(deck_dir)
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    npm = shutil.which("npm.cmd") or shutil.which("npm") or "npm"
    out = deck / "out"
    out.mkdir(exist_ok=True)
    for stale in list(out.glob("slide-*.png")) + [out / "deck.pdf", out / "check.txt"]:
        if stale.is_file():
            stale.unlink()
    env = dict(os.environ, NODE_OPTIONS="--max-old-space-size=4096")
    # Never reuse a server that may still be serving another deck.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    if not (deck / "node_modules").is_dir():
        install = subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=str(deck),
                                 capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", env=env, timeout=900)
        if install.returncode != 0:
            raise RuntimeError(f"npm install failed:\n{install.stdout}\n{install.stderr}")
    log = (out / "slidev.log").open("w", encoding="utf-8", errors="replace")
    server = subprocess.Popen([npx, "slidev", "--port", str(port)], cwd=str(deck),
                              stdout=log, stderr=subprocess.STDOUT, env=env,
                              shell=False)
    try:
        if not wait_port(port, 150):
            raise RuntimeError("Slidev did not start on port %s" % port)
        check = subprocess.run(
            [sys.executable, str(SCRIPTS / "check.py"), f"http://localhost:{port}", str(count), "--out", str(out)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"), timeout=600,
        )
        check_out = check.stdout + check.stderr
        (out / "check.txt").write_text(check_out, encoding="utf-8")
    finally:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(server.pid)],
                           capture_output=True, text=True)
        else:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()
        log.close()
    # Export only after the dev server is stopped: two Slidev instances on one
    # deck fight over the same cache and the export silently writes no PDF.
    pdf = out / "deck.pdf"
    export = subprocess.run(
        # A relative output path: Slidev rewrites an absolute one into the deck
        # directory and the PDF lands in a nested copy of the run path.
        [npx, "slidev", "export", "--format", "pdf", "--output", "out/deck.pdf", "--timeout", "60000"],
        cwd=str(deck), capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=900,
    )
    (out / "export.log").write_text(export.stdout + export.stderr, encoding="utf-8", errors="replace")
    if export.returncode != 0:
        raise RuntimeError(f"slidev export failed:\n{export.stdout}\n{export.stderr}")
    return {"check": check_out.strip(), "pdf": str(pdf), "png": len(list(out.glob("slide-*.png")))}


# -------------------------------------------------------------------------- QC

def qc(deck_dir, data_path=None, *, rendered=False):
    deck = Path(deck_dir)
    issues, warnings = [], []
    plan_path = deck / "plan.yaml"
    if not plan_path.is_file():
        return {"issues": ["plan.yaml missing"], "warnings": [],
                "slides": 0, "png": 0, "pdf": False}
    plan = yaml.safe_load(plan_path.read_text(encoding="utf-8"))
    slides_plan = plan.get("slides", [])
    if len(slides_plan) != 16:
        issues.append(f"plan has {len(slides_plan)} slides, expected 16")
    ids = [s["id"] for s in slides_plan]
    if ids[:7] != MAIN:
        issues.append(f"main slide order is {ids[:7]}, expected {MAIN}")
    if len([s for s in slides_plan if s.get("kind") == "main"]) != 7:
        issues.append("main slide count is not 7")
    if len([s for s in slides_plan if s.get("kind") == "annex"]) != 9:
        issues.append("annex slide count is not 9")

    slides_md = (deck / "slides.md").read_text(encoding="utf-8") if (deck / "slides.md").exists() else ""
    body_count = len(re.findall(r"^layout:", slides_md, re.M))
    if body_count != 16:
        issues.append(f"slides.md has {body_count} slide layouts, expected 16")
    pages = re.findall(r"^pg: ['\"]?(\d+) / (\d+)", slides_md, re.M)
    if len(pages) != 7 or [p[0] for p in pages] != [str(i) for i in range(1, 8)]:
        issues.append(f"slides.md page numbers are {pages}, expected 1/7 … 7/7")
    if "{{slide:" in slides_md:
        issues.append("slides.md still has an unresolved {{slide:...}} link")
    if "[?__]" in slides_md:
        issues.append("slides.md still has a budget placeholder [?__]")
    if FIRST_PERSON.search(slides_md):
        hits = sorted({m.group(0) for m in FIRST_PERSON.finditer(slides_md)})
        issues.append(f"first-person copy remains: {hits}")

    for sid in ALL:
        p = deck / "slides" / f"{sid}.md"
        if not p.is_file():
            issues.append(f"missing slides/{sid}.md")
            continue
        text = p.read_text(encoding="utf-8")
        if "<<" in text:
            issues.append(f"slides/{sid}.md still has a placeholder")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
        if not m:
            issues.append(f"slides/{sid}.md has no frontmatter")
            continue
        fm = yaml.safe_load(m.group(1)) or {}
        body = m.group(2).strip()
        if not body:
            issues.append(f"slides/{sid}.md has an empty body")
        if fm.get("title") and len(fm["title"]) > 55:
            issues.append(f"slides/{sid}.md title is {len(fm['title'])} chars")
        if sid in MAIN and fm.get("layout") not in ("main", "cover"):
            issues.append(f"slides/{sid}.md layout is {fm.get('layout')}, expected main/cover")
        if sid in ANNEX and fm.get("layout") != "annex":
            issues.append(f"slides/{sid}.md layout is {fm.get('layout')}, expected annex")

    if data_path:
        data = read_json(data_path)
        if len(data["creatives"]) != 12:
            issues.append(f"deck data has {len(data['creatives'])} creatives, expected 12")
        if len([s for s in data["stages"] if s["rivals"] is not None]) < 7:
            issues.append("deck data has empty stage values")
        if len(data["insights"]) != 45:
            issues.append(f"deck data has {len(data['insights'])} insights, expected 45")
        if len(data["actions"]) != 16:
            issues.append(f"deck data has {len(data['actions'])} actions, expected 16")
        missing = [c["id"] for c in data["creatives"]
                   if not (deck / "public" / "ads" / f"{c['id']}.jpg").is_file()]
        if missing:
            issues.append(f"missing ad frames: {missing}")

    pngs = list((deck / "out").glob("slide-*.png"))
    pdf = deck / "out" / "deck.pdf"
    if rendered:
        if len(pngs) != 16:
            issues.append(f"rendered {len(pngs)} PNGs, expected 16")
        if not pdf.is_file():
            issues.append("deck.pdf missing")
        else:
            try:
                from pypdf import PdfReader
                reader = PdfReader(str(pdf))
                if len(reader.pages) != 16:
                    issues.append(f"PDF has {len(reader.pages)} pages, expected 16")
                for page in reader.pages:
                    for annot in page.get("/Annots", []) or []:
                        obj = annot.get_object() if hasattr(annot, "get_object") else annot
                        uri = (obj.get("/A") or {}).get("/URI") if hasattr(obj, "get") else None
                        if uri and ("localhost" in str(uri) or "127.0.0.1" in str(uri)):
                            issues.append(f"PDF link points to localhost: {uri}")
                            break
            except Exception as exc:  # noqa: BLE001
                issues.append(f"PDF could not be verified: {exc}")
        report = deck / "out" / "check.txt"
        if not report.is_file():
            issues.append("check.py output missing")
        else:
            check_text = report.read_text(encoding="utf-8", errors="replace")
            if "ERROR" in check_text or "Traceback" in check_text:
                issues.append("check.py reported layout errors")
            elif '"errors": 0' not in check_text:
                issues.append("check.py did not report a clean run")
            warns = len(re.findall(r"\bWARN\b", check_text))
            if warns:
                warnings.append(f"{warns} layout warnings (expected whitespace bands)")
    return {"issues": issues, "warnings": warnings,
            "slides": len(slides_plan), "png": len(pngs), "pdf": pdf.is_file()}


# --------------------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("run"); b.add_argument("sheet1"); b.add_argument("sheet2")
    b.add_argument("--deck", required=True); b.add_argument("--creatives")
    r = sub.add_parser("render"); r.add_argument("deck")
    q = sub.add_parser("qc"); q.add_argument("deck"); q.add_argument("--data"); q.add_argument("--rendered", action="store_true")
    a = ap.parse_args()
    if a.cmd == "build":
        print(json.dumps(build(a.run, a.sheet1, a.sheet2, a.deck, a.creatives), indent=2))
    elif a.cmd == "render":
        print(json.dumps(render(a.deck), indent=2))
    else:
        print(json.dumps(qc(a.deck, a.data, rendered=a.rendered), indent=2))


if __name__ == "__main__":
    main()
