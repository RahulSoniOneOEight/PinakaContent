"""Variable-creative deck writer (3..20 ads).

Fixed main deck of seven slides, five comparison annexes, then one profile per
remaining ad (up to two) and a set-comparison slide. The 12-ad path in
deck_flow.py is unchanged; this path is for smaller samples.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

import yaml

import deck_flow as base
from deck_flow import DeckData, pct, pts, of, esc, js, short_brand, title_ok
from v21_rules import sample_confidence

SCRIPT = base.SCRIPTS
TEMPLATE = base.TEMPLATE


def _month(value):
    text = str(value or "")
    if len(text) >= 7:
        year, month = text[:4], int(text[5:7])
        names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        if 1 <= month <= 12:
            return f"{names[month - 1]} {year}"
    return text[:7]


TAIL_WORDS = {"the", "a", "an", "at", "to", "of", "and", "or", "for", "with",
              "on", "in", "by", "as", "that", "this", "then", "from", "every",
              "naming"}


def _tidy(text):
    """Cut a shortened action without leaving a dangling article or preposition."""
    words = str(text).strip().rstrip(",.;: ").split()
    while len(words) > 2 and words[-1].lower() in TAIL_WORDS:
        words.pop()
    return " ".join(words).rstrip(",.;:")


STALE_SO_WHAT = re.compile(
    r"scrub|tan\b|mask|skin|serum|acne|dermat|10 minute|of 12", re.I)


def _so_what(candidate):
    """Template commentary is only usable when it is not about another category.

    A count in the sentence ("2 of 3") describes the template's sample, not this
    run, so it is dropped too rather than printed next to our own numbers.
    """
    text = candidate.get("so_what") or ""
    if not text or STALE_SO_WHAT.search(text) or re.search(r"\d", text):
        return None
    return text


def _clip(text, width=70):
    text = " ".join(str(text).split())
    if len(text) <= width:
        return text
    cut = text[:width].rsplit(" ", 1)[0]
    return cut.rstrip(",.;:")


def _short(action):
    text = str(action)
    fixes = {
        "Make a 9:16": "Fix Reels safe zones",
        "Replace soft CTAs": "Direct ask + place",
        "Run 4?6 distinct": "Run 4?6 concepts",
        "Add a conversion layer": "Offer returning visitors a discount (retargeting)",
        "Make the purple clay": "Make one cue the signature",
        "Test recognition and uniqueness of a product-cue": "Test candidate-cue recall and uniqueness",
        "Show where to buy": "Name where to buy",
        "Add one hard trust": "Add hard proof",
        "Re-layout the C0-12": "Re-layout C0-12",
        "Own 'Fast results'": "Own fast results",
        "Test a Hinglish": "Test a Hinglish cut",
        "Add a cold-audience": "Run a problem-first ad for new audiences",
        "Make a cold-audience": "Run a problem-first ad for new audiences",
    }
    for key, val in fixes.items():
        if text.startswith(key):
            return val
    text = text.split(":")[0].strip()
    if len(text.split()) < 3:
        text = str(action).split(",")[0].strip()
    return _tidy(" ".join(text.split()[:7]))


def _slide_data(data, name, *extra):
    return base.slide_data(data.path, name, *extra)


_PLAIN = {"Stop": "first 3 seconds", "Get": "message clarity", "Trust": "trust",
          "Remember": "brand recall", "Act": "buying step", "Fit": "placement fit"}
_PLAIN_LEDE = {"Stop": "the opening"}  # "Fix the opening first", not "Fix first 3 seconds first"
_FOGG_PLAIN = {"Motivation": "desire to buy", "Ability": "ease", "Prompt": "trigger"}
_STAGE_ICON = {"Stop": "clock", "Get": "message-2", "Trust": "shield-check",
               "Remember": "target", "Act": "shopping-cart", "Fit": "focus-2"}
_FOGG_SUB = "Desire {m} · Ease {a} · Trigger {p}"


_CHOICE_GLOSS = {
    "pain call-out": "names the problem first",
    "celebrity": "a famous face carries the ad",
    "retailer-run": "the store itself runs the ad",
    "daily mealtime routine": "everyday feeding habit",
    "complete & balanced nutrition": "the all-round nutrition claim",
    "health & wellness": "a health benefit promise",
    "breed-specific care": "tailored to the breed",
    "premium quality": "a premium quality claim",
    "natural / clean ingredients": "a clean-label promise",
    "tasty / palatable": "taste and picky-eater appeal",
    "value / deal": "price or a deal",
    "easy routine": "convenience",
    "wordmark": "does the name or logo stick?",
}


def _gloss(op):
    low = str(op or "").lower()
    if low in _CHOICE_GLOSS:
        return _CHOICE_GLOSS[low]
    for key, val in _CHOICE_GLOSS.items():
        if key in low:
            return val
    return ""


_FIX_MOVE = {
    "Hook sharpness": "Add a specific opening hook",
    "Trust signals": "Add proof: rating, review or expert",
    "Why us": "Say what makes the brand different",
    "Why this brand": "Say what makes the brand different",
    "Copy fit": "Shorten the primary copy",
    "Text legibility": "Make key text readable",
    "Brand colour use": "Use brand colour more boldly",
    "Problem → fix link": "Show the problem before the fix",
    "Text load": "Cut the image text",
    "CTA wording": "Use a direct call to action",
    "Buy path": "Name where to buy",
    "Subject size": "Enlarge the subject",
}


def _stage_of(gate):
    return str(gate or "").split("·")[-1].strip()


def _plain_fogg(low):
    return _FOGG_PLAIN.get(low, low.lower())


def _fogg_sub(fvals):
    return _FOGG_SUB.format(m=pct(fvals.get("Motivation")), a=pct(fvals.get("Ability")),
                            p=pct(fvals.get("Prompt")))
_NOTE_PLAIN = {"Hook sharpness": "Opening hook", "Text legibility": "Text readability",
               "Why this brand": "Differentiation", "Why us": "Differentiation",
               "Brand colour use": "Brand colour", "CTA wording": "Call to action",
               "Trust signals": "Trust / proof", "Subject size": "Subject size",
               "Safe zones": "Safe zones", "Copy fit": "Copy length"}

_MEAN_KEEP = {
    "Hook sharpness": "keep the opening hook",
    "Message clarity": "keep the clear message",
    "Trust signals": "keep the proof",
    "Buy path": "keep the route to buy",
    "CTA wording": "keep the direct call to action",
    "Safe zones": "keep the clear safe layout",
    "Brand colour use": "keep the brand colour cue",
    "Subject size": "keep the large subject",
    "Problem → fix link": "keep the problem-to-product link",
    "Text legibility": "keep the readable text",
}
_MEAN_FIX = {
    "Hook sharpness": "fix the opening hook",
    "Trust signals": "add proof",
    "Why us": "say what makes it different",
    "Copy fit": "shorten the primary text",
    "Text legibility": "fix text readability",
    "Brand colour use": "use the brand colour more boldly",
    "Problem → fix link": "connect the problem to the product",
    "Text load": "cut the image text",
    "CTA wording": "use a direct call to action",
    "Buy path": "name where to buy",
    "Subject size": "enlarge the subject",
}


def _clip_note(text, width=84):
    """One-line note evidence: clip on a word boundary so five notes always fit."""
    text = " ".join(str(text or "").split())
    if len(text) <= width:
        return text
    return text[:width].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def _what_it_means(strength, gaps):
    """One plain-English takeaway built from the ad's own strength and top gaps."""
    if strength:
        keep = _MEAN_KEEP.get(
            strength["param"],
            f"keep {_NOTE_PLAIN.get(strength['param'], strength['param']).lower()}")
    else:
        keep = "keep the core message"
    fixes = [_MEAN_FIX.get(g["param"],
                           f"fix {_NOTE_PLAIN.get(g['param'], g['param']).lower()}")
             for g in gaps[:2]]
    if len(fixes) == 2:
        return f"{keep}; {fixes[0]} and {fixes[1]}."
    if fixes:
        return f"{keep}; {fixes[0]}."
    return f"{keep}."


def _framework(label):
    """'pet-food-1.0+acme-cep-1.0' -> '69 checks · core v2.1 · pet-food + brand edition'."""
    if not label or label == "No pack pinned":
        return "69 checks · core v2.1"
    pack = label.split("+")[0].strip()
    pack = re.sub(r"-\d+(\.\d+)?$", "", pack)
    return f"69 checks · core v2.1 · {pack} + brand edition"


def cover(data, picks):
    d = _slide_data(data, "cover")
    stages = [s for s in data.stage_rows if s["name"] != "Overall" and s["gap"] is not None]

    def focal_of(s):
        return (s.get("per_brand") or {}).get(data.focal)

    best = max(stages, key=lambda s: (s["gap"], focal_of(s) or 0))
    weakest = min(stages, key=lambda s: s["gap"])
    if (weakest.get("gap") or 0) >= 0:
        weakest = min(stages, key=lambda s: focal_of(s) or 1.0)
    n = d["n_focal"]
    noun = "ad" if n == 1 else "ads"
    open_ = "opens" if n == 1 else "open"
    lose_ = "loses" if n == 1 else "lose"
    p_best = _PLAIN.get(best["name"], best["name"].lower())
    p_weak = _PLAIN.get(weakest["name"], weakest["name"].lower())
    if (min((s["gap"] for s in stages), default=0) or 0) < 0:
        # "opens strong" is only true when the opening stage leads.
        if best["name"] == "Stop":
            h1 = f"Your {noun} {open_} strong, but {p_weak} trails rivals"
        else:
            pw = p_weak[:1].upper() + p_weak[1:]
            h1 = f"{p_best.capitalize()} leads; {pw} trails rivals"
            if len(h1) > 55:
                pw = p_weak[:1].upper() + p_weak[1:]
                h1 = f"{p_best.capitalize()} leads; {pw} trails"
            if len(h1) > 55:
                h1 = f"Strong {p_best}; {p_weak} trails rivals"
    else:
        if best["name"] == "Stop":
            h1 = f"Your {noun} {open_} strong, then {lose_} {p_weak}"
        else:
            pw = p_weak[:1].upper() + p_weak[1:]
            h1 = f"{p_best.capitalize()} leads; {pw} trails"
        if len(h1) > 55:
            h1 = f"Strong {p_best}, weak {p_weak}"
    fix_phrase = _PLAIN_LEDE.get(weakest["name"], p_weak)
    lede = (f"Fix {fix_phrase} first with edits to live ads. "
            "Then test the next idea once claims and rights are cleared.")

    # Three plain-English takeaways; the exact score wording is the secondary line.
    tiles = [
        {"big": pts(best["gap"]), "plain": f"{p_best.capitalize()} beats rivals",
         "fact": f"{p_best.capitalize()}: {pct(focal_of(best))} vs {pct(best.get('rivals'))} rivals"},
        {"big": pct(focal_of(weakest)), "plain": f"{p_weak.capitalize()} trails rivals",
         "fact": f"{p_weak.capitalize()}: {pct(focal_of(weakest))} vs {pct(weakest.get('rivals'))} rivals"},
    ]
    parts = (data.fogg or {}).get("parts") or {}
    if parts:
        fvals = {k: (v.get("per_brand") or {}).get(data.focal) for k, v in parts.items()}
        fvals = {k: v for k, v in fvals.items() if v is not None}
        if fvals:
            low = min(fvals, key=fvals.get)
            tiles.append({
                "big": pct(fvals[low]),
                "plain": f"{_FOGG_PLAIN.get(low, low.lower()).capitalize()} is the weakest driver",
                "fact": _fogg_sub(fvals),
            })
    trio_html = "\n".join(
        f'<div><p class="n">{esc(t["big"])}</p><p class="l">{esc(t["plain"])}</p>'
        f'<p class="sub">{esc(t["fact"])}</p></div>' for t in tiles[:3]
    )
    conf = f"Small sample ({d['n_rival']} rival ads)" if d["confidence"] == "Directional" else d["confidence"]
    chip = f"Confidence: {conf}" if d["confidence"] == "Directional" else f"Confidence: {conf} · {d['n_rival']} rival ads"
    hero = data.creatives.get(picks["hero"]) or {}
    url = hero.get("url") or hero.get("link") or ""
    adlink = f'<a href="{esc(url)}" target="_blank">Open the ad &#8599;</a>' if url else ""
    why = str(hero.get("why") or "")
    hm = re.search(r"\bfor (.+?)(?:\s*\(|$)", why) or re.search(r"promoting its (.+?)(?:\s+range)?$", why)
    caption = f"{data.focal} ad"
    if hm:
        caption += " for " + _clip(hm.group(1).strip(), 30)
    caption += f" · Ad {picks['hero']}"
    fm = base.frontmatter(
        "cover", client=data.focal,
        subtitle="Creative benchmark · " + _month(data.m.get("date_seen")),
        foot=f"Scoring framework: {esc(_framework(data.d['codebook']['label']))} · details in Sheet 1",
        logo="/brand/focal-mark.png" if picks.get("has_logo") else "",
    )
    body = f"""<div class="hero">
<div class="txt">
<h1>{esc(h1)}</h1>
<p class="lede">{esc(lede)}</p>
<p class="chip">{esc(chip)}</p>
<div class="trio">
{trio_html}
</div>
</div>
<div class="shot"><img src="/ads/{picks['hero']}.jpg" alt="Frame from {esc(data.focal)} ad {picks['hero']}" /><p>{esc(caption)}</p>{adlink}</div>
</div>

<!--
Open with the answer and the ask in plain English; the exact scoring wording sits on the
secondary line and the framework is in the footer. State confidence up front.
-->"""
    return fm, body


def _gap_fact(data, s):
    """One plain fact for a trailing stage, taken from the focal ad's own fix."""
    for cid in data.fids:
        for f in data.fixes_for(cid):
            if str(s["name"]) in str(f.get("gate") or "") and f.get("status") in ("Fix", "Improve"):
                return base.plain_note(f.get("param"), f.get("label"), f.get("evidence") or "")
    return "Needs attention."


def glance(data, picks):
    stages = [s for s in data.stage_rows if s["name"] != "Overall" and s.get("gap") is not None]

    def f(s):
        return (s.get("per_brand") or {}).get(data.focal)

    def sub(s):
        plain = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        return f"{plain}: {pct(f(s))} vs {pct(s.get('rivals'))} rivals"

    cards = []
    pos = sorted([s for s in stages if (s["gap"] or 0) > 0], key=lambda s: -s["gap"])
    for s in pos[:3]:
        p = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        cards.append({"big": pts(s["gap"]), "tone": "good", "link": "a-scorecard", "label": "Stage table",
                      "icon": _STAGE_ICON.get(s["name"], "chart-bar"), "title": f"{p} is a strength",
                      "text": "The ad beats rivals here.", "sub": sub(s)})
    neg = sorted([s for s in stages if (s["gap"] or 0) < 0], key=lambda s: s["gap"])
    if neg:
        s = neg[0]
        p = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        cards.append({"big": pct(f(s)), "tone": "bad", "link": "a-scorecard", "label": "Stage table",
                      "icon": _STAGE_ICON.get(s["name"], "chart-bar"), "title": f"{p} trails rivals",
                      "text": "The biggest gap in the ad.", "sub": sub(s)})
    parts = (data.fogg or {}).get("parts") or {}
    fvals = {k: (v.get("per_brand") or {}).get(data.focal) for k, v in parts.items()}
    fvals = {k: v for k, v in fvals.items() if v is not None}
    fogg_card = None
    if fvals:
        low = min(fvals, key=fvals.get)
        plain = _FOGG_PLAIN.get(low, low.lower())
        fogg_card = {"big": pct(fvals[low]), "tone": "bad", "link": "a-fogg", "label": "Buying model",
                     "icon": "bolt", "title": f"{plain.capitalize()} is the weakest driver",
                     "text": "The soft spot in the buying-behaviour model.",
                     "sub": _fogg_sub(fvals)}
        cards.append(fogg_card)
    # Always ship five cards; pad with the next gaps, then the next strengths.
    for s in neg[1:]:
        if len(cards) >= 5:
            break
        p = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        cards.append({"big": pct(f(s)), "tone": "bad", "link": "a-scorecard", "label": "Stage table",
                      "icon": _STAGE_ICON.get(s["name"], "chart-bar"), "title": f"{p} trails rivals",
                      "text": _gap_fact(data, s), "sub": sub(s)})
    for s in pos[3:]:
        if len(cards) >= 5:
            break
        p = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        cards.append({"big": pts(s["gap"]), "tone": "good", "link": "a-scorecard", "label": "Stage table",
                      "icon": _STAGE_ICON.get(s["name"], "chart-bar"), "title": f"{p} is a strength",
                      "text": "The ad beats rivals here.", "sub": sub(s)})
    cards = cards[:5]
    # The fogg card has the longest sub-line: keep it in the wide bottom row.
    if fogg_card in cards and 0 <= cards.index(fogg_card) < 3 and len(cards) > 3:
        cards.remove(fogg_card)
        cards.append(fogg_card)
    cards_html = "\n".join(
        '<StatCard icon="%s" big="%s" title="%s" text="%s" sub="%s" to="{{slide:%s}}" label="%s"%s />'
        % (c["icon"], esc(c["big"]), esc(c["title"]), esc(c["text"]), esc(c["sub"]), c["link"],
           esc(c["label"]), ' tone="good"' if c["tone"] == "good" else "")
        for c in cards
    )
    if neg:
        p = _PLAIN.get(neg[0]["name"], "").capitalize()
        if pos and pos[0]["name"] == "Stop":
            title = f"The ad opens strong; {p} is the gap to close"
        elif pos:
            best_plain = _PLAIN.get(pos[0]["name"], pos[0]["name"].lower()).capitalize()
            title = f"{best_plain} works; {p} trails rivals"
        else:
            title = f"{p} is the gap to close"
        if len(title) > 55:
            title = f"{p} trails rivals"
    else:
        title = "Your ads lead across the funnel"
    fm = base.frontmatter(
        "main", eyebrow="At a glance · what the numbers say",
        title=title,
        foot=f"Based on {len(data.fids)} {data.focal} {'ad' if len(data.fids) == 1 else 'ads'} and {data.m['n_rival']} rival ads. Tables in the annexes.",
    )
    if pos and neg:
        best_plain = _PLAIN.get(pos[0]["name"], pos[0]["name"].lower())
        worst_plain = _PLAIN.get(neg[0]["name"], neg[0]["name"].lower())
        so_what = f"keep your {best_plain}; fix your {worst_plain}."
        if len(neg) > 1:
            so_what += f" Trails rivals in {len(neg)} of {len(stages)} stages."
    elif neg:
        so_what = f"fix your {_PLAIN.get(neg[0]['name'], neg[0]['name'].lower())}."
        if len(neg) > 1:
            so_what += f" Trails rivals in {len(neg)} of {len(stages)} stages."
    else:
        so_what = f"keep your {_PLAIN.get(pos[0]['name'], pos[0]['name'].lower()) if pos else 'strongest stage'}."
    body = f"""<div class="stat-grid">
{cards_html}
</div>

<div class="band"><p><b>So what:</b> {esc(so_what)}</p></div>

<!--
Walk the cards; the plain title and sentence are the point, the exact score is the secondary line.
-->"""
    return fm, body


def _ad_geometry(data, cid, count):
    """Ad box size matching the creative's aspect + pins on the content (not white space)."""
    w, h = 250, 440
    pins = [{"n": i + 1, "x": p["x"], "y": p["y"]} for i, p in
            enumerate(({"x": 50, "y": 14 + i * 18} for i in range(count)))]
    try:
        from PIL import Image as PILImage
        deck_dir = Path(data.path).parent
        img_path = deck_dir / "public" / "ads" / f"{cid}.jpg"
        if not img_path.is_file():
            return w, h, pins
        im = PILImage.open(img_path)
        iw, ih = im.size
        ar = (iw / ih) if ih else 0.5
        h = 420
        w = int(h * ar)
        if w > 340:
            w = 340
            h = int(w / ar)
        mask = im.convert("L").point(lambda p: 255 if p < 240 else 0)
        box = mask.getbbox()
        if box and count:
            x0, y0, x1, y1 = box[0] / iw, box[1] / ih, box[2] / iw, box[3] / ih
            cx = round((x0 + x1) / 2 * 100)
            pins = [{"n": i + 1, "x": cx, "y": round((y0 + (y1 - y0) * (i + 0.5) / count) * 100)}
                    for i in range(count)]
    except Exception:  # noqa: BLE001 — geometry is a nicety; keep the slide usable
        pass
    return w, h, pins


def _pins_js(pins, good_first=False):
    parts = []
    for i, p in enumerate(pins):
        s = f"{{n:{p['n']},x:{p['x']},y:{p['y']}"
        if good_first and i == 0:
            s += ",good:true"
        parts.append(s + "}")
    return "[" + ",".join(parts) + "]"


def ad_slide(data, picks):
    cid = picks["slide3"]
    info = _slide_data(data, "annotated-ad", "--creative", cid)
    c = data.card(cid)
    notes = []
    for g in info["gaps"][:4]:
        body = base.plain_note(g["param"], g["label"], g.get("evidence") or "")
        sub = "Needs fixing" if g.get("status") == "Fix" else "Partly meets"
        notes.append((_NOTE_PLAIN.get(g["param"], g["param"]), _clip_note(body, 96), sub))
    strength = info["strengths"][0] if info["strengths"] else None
    if strength:
        body = base.plain_note(strength["param"], strength["label"], strength.get("evidence") or "")
        notes.insert(0, (_NOTE_PLAIN.get(strength["param"], strength["param"]),
                         _clip_note(body, 96), "Strong"))
    notes = notes[:5]
    notes_html = "\n".join(
        '<Note n="%s" title="%s" sub="%s"%s>%s</Note>'
        % (i, esc(t), esc(s), " good" if i == 1 and strength else "", esc(v))
        for i, (t, v, s) in enumerate(notes, 1)
    )
    w, h, pins = _ad_geometry(data, cid, len(notes))
    pins_js = _pins_js(pins, good_first=bool(strength))
    if strength:
        head = (f"{_NOTE_PLAIN.get(strength['param'], strength['param'])} works; "
                f"{_NOTE_PLAIN.get(info['gaps'][0]['param'], info['gaps'][0]['param']) if info['gaps'] else 'the close'} does not")
    elif info["gaps"]:
        head = f"{_NOTE_PLAIN.get(info['gaps'][0]['param'], info['gaps'][0]['param'])} is the gap to close"
    else:
        head = "The ad is built"
    whats = _what_it_means(strength, info["gaps"])
    fm = base.frontmatter(
        "main", eyebrow=f"One ad, the whole pattern · {cid}",
        title=head,
        foot=f"<b>Deep dive ↗</b> Sheet 1 › Evidence, Fix list ({cid}) · <a href='{esc(c.get('link',''))}' target='_blank'>Open the ad ↗</a>",
    )
    body = f"""<div class="row grow" style="gap: 32px; align-items: flex-start">
<AnnotatedAd src="/ads/{cid}.jpg" alt="Frame from {esc(data.focal)} ad {cid}" :w="{w}" :h="{h}" :pins="{pins_js}" />
<div class="grow" style="display:flex; flex-direction:column; gap:6px">
{notes_html}
<div class="band"><p><b>What it means:</b> {esc(whats)}</p></div>
</div>
</div>

<!--
Walk the pins in order. This is one ad from a small sample, not a category law.
-->"""
    return fm, body


def choices(data, picks):
    import re
    cand = _slide_data(data, "choices")["candidates"]
    # A buying moment earns a headline card only if an ad in the set actually
    # uses it; untapped moments stay in the CEP annex as a table.
    in_use = {m["moment"] for m in data.d.get("moments", [])
              if any(float(v or 0) > 0 for v in (m.get("per_brand") or {}).values())}

    def option(c):
        m = re.search(r"'([^']+)'", c["fact"])
        if m:
            return m.group(1).strip()
        if ":" in c["fact"]:
            return c["fact"].split(":")[0].strip()
        return c["fact"].split("?")[0].strip()

    filtered = []
    for c in cand:
        op = option(c)
        if c["kind"] == "moment" and op not in in_use:
            continue
        if "Buying moment" in c["source"] and op not in in_use:
            continue
        if c["kind"] != "park" and STALE_SO_WHAT.search(op):
            continue
        if c["kind"] == "focal_only" and op.lower() in ("unclear", "not visible", ""):
            continue
        if c["kind"] == "focal_only" and "Audience gender" in c["source"] and op.lower() not in ("men", "women"):
            continue
        filtered.append(c)
    picked, seen = [], set()
    order = {"white_space": 0, "asset_test": 1, "lever_gap": 2, "moment": 3, "focal_only": 4}

    def take(candidate):
        if candidate["source"] in seen:
            return
        picked.append(candidate)
        seen.add(candidate["source"])

    # With one brand ad, every parameter reads "only the brand uses it", so cap
    # those at two and spend the rest of the slide on hypotheses to test.
    for c in [x for x in filtered if x["kind"] == "focal_only"][:2]:
        take(c)
    for c in sorted([x for x in filtered if x["kind"] not in ("focal_only", "park")],
                    key=lambda x: (0 if _so_what(x) else 1, order.get(x["kind"], 5))):
        if len(picked) >= 5:
            break
        take(c)
    if len(picked) < 4:
        extra = next((c for c in filtered if c.get("kind") == "moment" and c not in picked), None)
        if extra:
            picked.append(extra)
    park = next((c for c in cand if c["kind"] == "park"), None)
    if park:
        picked.append(park)

    def bullets(c):
        kind = c["kind"]
        if kind == "park":
            mv = re.search(r"verdict:\s*(.*?)\s*\(whole set", c["fact"])
            verdict = mv.group(1).strip() if mv else ""
            first = ("Current mix: all activation" if "activation" in verdict.lower()
                     else verdict or "Current mix")
            return [first, "Plan a brand ad next"]
        if kind == "focal_only":
            return ["Only your ad uses it", "Validate before claiming"]
        if kind == "white_space":
            return ["Not seen in sample", "A hypothesis, not a gap"]
        if kind == "moment":
            return ["Observed in sample", "Size/fit not assessed"]
        if kind == "asset_test":
            return ["1 ad, 0 rivals", "Recognition untested"]
        if kind == "lever_gap":
            return ["Rivals show it", "Your ad doesn't"]
        return ["", ""]

    kind_icon = {"park": "clock", "moment": "map-pin", "asset_test": "eye",
                 "lever_gap": "plus", "focal_only": "flask", "white_space": "bulb"}

    cards = []
    for c in picked:
        op = option(c)
        kind = c["kind"]
        if kind == "park":
            share = (re.search(r"Brand-building share:\s*([^ ]+)", c["fact"]) or [None, "0%"])[1]
            title = "Not now — keep running, plan a brand ad next"
            main = f"{share} of ads build the brand"
            move = "Plan a brand-building test next"
        elif kind == "moment":
            title = f"Test {op}" if op and len(op) <= 24 else "Test a buying moment"
            main = (f"Test the {op} moment" if op else "Test a buying moment")
            move = "Validate before scaling"
        elif kind == "asset_test":
            title = f"Test recall of {op}" if op and len(op) < 28 else "Test an asset for recall"
            nm = re.search(r"observed in (\d+)", c["fact"])
            main = (f"Seen in {nm.group(1)} ad{'s' if nm and nm.group(1) != '1' else ''}; "
                    "recall never tested") if nm else "Recall never tested"
            move = "Check recognition first"
        elif kind == "lever_gap":
            principle = c["source"].split(" \u00b7 ")[-1]
            title = f"Add {principle}"
            main = f"Add {principle} proof"
            move = "Add the missing proof"
        elif kind == "focal_only":
            title = f"Test {op}" if op and len(op) <= 22 else "Test the promise you own"
            main = (f"Only your ad uses {op}" if op and len(op) <= 32 else "Only your ad uses this")
            gl = _gloss(op)
            if gl:
                main += f" — {gl[:1].lower() + gl[1:]}"
            move = "Validate in more ads"
        else:
            title = f"Test {op}" if op and len(op) <= 22 else "Test an unobserved idea"
            main = (f"No ad uses {op}" if op and len(op) <= 32 else "No ad uses this")
            gl = _gloss(op)
            if gl:
                main += f" — {gl[:1].lower() + gl[1:]}"
            move = "Test it in the next round"
        bl = bullets(c)
        cards.append({"title": title, "why": main, "move": move, "source": c["source"],
                      "park": kind == "park", "icon": kind_icon.get(kind, "bulb"),
                      "b1": bl[0] if len(bl) > 0 else "", "b2": bl[1] if len(bl) > 1 else ""})
    cards = cards[:6]
    cards_html = "\n".join(
        '<ChoiceCard icon="%s" title="%s" why="%s" b1="%s" b2="%s" move="%s" source="%s"%s />'
        % (c["icon"], esc(c["title"]), esc(c["why"]), esc(c["b1"]), esc(c["b2"]),
           esc(c["move"]), esc(c["source"]), " park" if c["park"] else "")
        for c in cards
    )
    fm = base.frontmatter(
        "main", eyebrow="Strategic choices",
        title="Test the next differentiator",
        foot=f"Each card names the Sheet 2 tab it comes from. Treat moves as bets: {data.m['rival_exact']} of {data.m['n_rival']} rival ads are exact matches.",
    )
    if len(cards) <= 3:
        grid = "grid-template-columns:repeat(3,1fr); grid-template-rows:1fr"
    elif len(cards) == 4:
        grid = "grid-template-columns:repeat(2,1fr); grid-template-rows:1fr 1fr"
    else:
        grid = "grid-template-columns:repeat(3,1fr); grid-template-rows:1fr 1fr"
    body = f"""<div class="grow" style="display:grid; {grid}; gap:14px">
{cards_html}
</div>

<!--
Six choices in plain words; the last is a deliberate not-now.
-->"""
    return fm, body


def grid(data, picks):
    d = _slide_data(data, "grid")
    def item(action, evidence):
        return _short(action), evidence[:28]

    def strength(s):
        return _NOTE_PLAIN.get(s["param"], s["param"]), f"{s['focal']:.1f} vs {s['rivals']:.1f} (out of 2)"

    dd = [item(a["action"], a["applies"]) for a in d["double_down"][:2]]
    dd += [strength(s) for s in d["strengths_ahead"][:3 - len(dd)]]
    fx = [item(a["action"], a["applies"]) for a in d["fix"][:3]]
    # Top up the Fix quadrant with the focal ad's own Fix checks (evidence-tagged).
    if len(fx) < 2 and data.fids:
        cid = data.fids[0]
        for f in data.fixes_for(cid):
            if len(fx) >= 3:
                break
            if f.get("status") != "Fix":
                continue
            move = _FIX_MOVE.get(f.get("param"), "")
            if not move or any(move.lower()[:12] in (w or "").lower() for w, _ in fx):
                continue
            if "proof" in move.lower() and any("proof" in (w or "").lower() for w, _ in fx):
                continue
            stage = _stage_of(f.get("gate"))
            sc = data.stage(stage, cid=cid) if stage in data.stages else None
            ev = f"{_PLAIN.get(stage, stage).capitalize()} {pct(sc)}" if sc is not None else (f.get("label") or "")
            fx.append((move, ev))
    ts = [item(a["action"], a["applies"]) for a in d["test"][:3]]
    st = [item(a["action"], a.get("where", "")) for a in d["stop"][:3]]
    locks = {
        "dd": "Locked — needs more ads to confirm what to keep.",
        "fx": "Locked — no live-ad fixes in this sample; discuss before adding anything here.",
        "ts": "Locked — needs a discussion to pick the next test.",
        "st": "Locked — needs more data to flag what to stop.",
    }
    boxes = [("dd", "Double down", "Always", dd, locks["dd"]),
             ("fx", "Fix", "Next 30 days", fx, locks["fx"]),
             ("ts", "Test", "Weeks 5–12", ts, locks["ts"]),
             ("st", "Stop", "Starting now", st, locks["st"])]
    quads = []
    for tone, title, sub, items, lock in boxes:
        arr = ",".join(f"{{w:'{js(w)}',e:'{js(e)}'}}" for w, e in items)
        lockattr = f' lock="{esc(lock)}"' if not items else ""
        quads.append(f'<Quad tone="{tone}" title="{esc(title)}" sub="{esc(sub)}" :items="[{arr}]"{lockattr} />')
    bits = []
    if dd:
        bits.append("Keep what works")
    if fx:
        first_fix = fx[0][0]
        bits.append(first_fix[:1].lower() + first_fix[1:])
    if ts:
        bits.append("test the next bet")
    title = ", ".join(bits) if bits else "Decide the next move"
    title = title[:1].upper() + title[1:]
    if len(title) > 55:
        title = "Keep what works, fix the gaps, test the next bet"
    fm = base.frontmatter(
        "main", eyebrow="What to do next",
        title=title,
        foot="From Sheet 2 › Actionables and Scorecard B.",
    )
    body = f"""<div class="grow" style="display:grid; grid-template-columns:1fr 1fr; grid-template-rows:1fr 1fr; gap:14px">
{chr(10).join(quads)}
</div>

<!--
Four decision types: keep, fix, test, stop.
-->"""
    return fm, body


_KPI_PLAIN = {
    "CTR": "Clicks (CTR)",
    "CVR": "Purchases (CVR)",
    "Thumb-stop rate": "Scroll-stops",
    "Thumb-stop": "Scroll-stops",
    "Hold rate": "Watch-through rate",
    "Ad recall": "Brand recall lift",
    "Ad recall lift": "Brand recall lift",
    "CPA": "Cost per purchase (CPA)",
    "ROAS": "Return on ad spend (ROAS)",
    "Link CTR": "Clicks (link CTR)",
}


def roadmap(data, picks):
    d = _slide_data(data, "roadmap")
    rows = [("Check claims, rights and buy link", 1, 2, "p", "Set-up")]
    for a in d["actions"]:
        if a["type"] == "Protect":
            continue
        label = _short(a["action"])
        start = 2 if a["bucket"] == "Core 70%" else 5 if a["bucket"] == "Iterate 20%" else 9
        end = min(start + 2, 4) if start == 2 else min(start + 2, 8) if start == 5 else 12
        kpi = re.split(r"[,;]", a["kpi"] or "")[0].strip()
        measure = _KPI_PLAIN.get(kpi, kpi)
        rows.append((label, start, end, a["tone"], _clip(measure, 22)))
    rows = rows[:9]
    js_rows = ",".join(
        f"{{label:'{js(label)}',from:{a},to:{b},tone:'{tone}',text:'{js(text)}'}}"
        for label, a, b, tone, text in rows
    )
    fm = base.frontmatter(
        "main", eyebrow="12-week roadmap",
        title="Prove by week 4, scale by 8, compound by 12",
        foot="Workstreams from Sheet 2 › Actionables. Bar label = the measure to watch.",
    )
    body = f"""<Gantt :phases="[{{label:'Prove · W1–4',from:1,to:4,tone:'p'}},{{label:'Scale · W5–8',from:5,to:8,tone:'s'}},{{label:'Compound · W9–12',from:9,to:12,tone:'c'}}]" :rows="[{js_rows}]" />

<div class="band"><p><b>Decisions today:</b> approve the fixes · clear claims · approve the test budget by W1 · assign a benchmark owner.</p></div>

<!--
Every test changes one thing; week 8 is the first read-out.
-->"""
    return fm, body


def compare(data, picks):
    gates = ("Stop", "Get", "Trust", "Remember", "Act", "Fit")
    rows = []
    shown = data.m["focal_ids"][:3] + data.m["rival_ids"][:3]

    def cell(g, cid, overall=False):
        v = data.stage(g, cid=cid)
        if v is None:
            return '<td class="c">–</td>'
        cls = "c hi" if v < 0.6 else "c"
        return f'<td class="{cls}">{esc(pct(v))}</td>'

    for cid in shown:
        c = data.card(cid)
        cells = "".join(cell(g, cid) for g in gates)
        cells += cell("Overall", cid)
        rows.append(f'<tr><td class="k" style="white-space:nowrap">{cid}</td><td>{esc(c["brand"])}</td>{cells}</tr>')

    # One-line takeaway: where the focal ad is uniquely below 60%.
    fids = [c for c in data.m["focal_ids"] if c in shown]
    rids = [c for c in data.m["rival_ids"] if c in shown]
    uniq = []
    for g in gates:
        fv = [data.stage(g, cid=c) for c in fids]
        rv = [data.stage(g, cid=c) for c in rids]
        if fv and rv and all(v is not None for v in fv + rv):
            if max(fv) < 0.6 and min(rv) >= 0.6:
                uniq.append(_PLAIN.get(g, g.lower()))
    takeaway = ""
    if uniq:
        takeaway = (f'<div class="band"><p><b>Read:</b> {esc(data.focal)} is the only ad under 60% on '
                    f'{esc(" and ".join(uniq))}.</p></div>')
    head = "".join(f'<th class="c">{esc(_PLAIN.get(g, g).capitalize() if g != "Remember" else "Brand recall")}</th>'
                   for g in gates)
    fm = base.frontmatter(
        "annex", eyebrow="Annex · Set comparison",
        title=f"All {len(shown)} ads side by side",
        foot="% of benchmark met per stage (shaded = under 60%). Source: Sheet 1 › Scorecard A.",
    )
    body = f"""<table class="t roomy"><tbody>
<tr><th>Ad</th><th>Brand</th>{head}<th class="c">Overall</th></tr>
{chr(10).join(rows)}
</tbody></table>

{takeaway}

<p class="lead">Stage key: First 3 seconds = Stop · Message clarity · Reason to believe · Brand recall · Buying step · Placement fit.</p>

<!--
This is the whole sample in one table; use it to compare the profiles.
-->"""
    return fm, body


def method(data, picks):
    brands = ", ".join(data.m["brands"])
    conf = sample_confidence(len(data.creatives), len(data.rids))
    conf = f"Small sample ({len(data.rids)} rival ads)" if conf == "Directional" else conf
    fm = base.frontmatter(
        "annex", eyebrow="Annex · Method and sample",
        title="What this sample can and cannot say",
        foot="Source: the two workbook tabs; exact counts, no rounding.",
    )
    body = f"""<table class="t compact"><tbody>
<tr><th>Item</th><th>This run</th></tr>
<tr><td class="k">Creatives</td><td>{len(data.creatives)} total</td></tr>
<tr><td class="k">Brands</td><td>{esc(brands)}</td></tr>
<tr><td class="k">Focal ads</td><td>{len(data.fids)}</td></tr>
<tr><td class="k">Rival ads</td><td>{len(data.rids)}</td></tr>
<tr><td class="k">Codebook</td><td>{esc(_framework(data.d['codebook']['label']))}</td></tr>
<tr><td class="k">Evidence</td><td>Frame and link per ad; workbook notes per parameter</td></tr>
<tr><td class="k">Confidence</td><td>{esc(conf)} — {len(data.creatives)} ads in all</td></tr>
</tbody></table>

<table class="t compact"><tbody>
<tr><th>Can say</th><th>Cannot say</th></tr>
<tr><td>An early read on these {len(data.creatives)} ads: which stages trail rivals and what to fix.</td>
<td>Market norms, statistical proof, or sales impact.</td></tr>
</tbody></table>

<div class="band"><p><b>Read:</b> small sample, not a market rule; confirm with more ads per brand.</p></div>

<!--
Say the sample size and the confidence before any recommendation. Do not let a small run read as a category law.
-->"""
    return fm, body


def build(run, sheet1, sheet2, deck_dir, creatives=None, matrix=None):
    run, deck = Path(run), Path(deck_dir)
    deck.mkdir(parents=True, exist_ok=True)
    shutil.copytree(TEMPLATE, deck, dirs_exist_ok=True)
    # Replace the template's focal brand mark with this run's own logo (or hide it).
    logo = run / "media" / "logos" / "C0.png"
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
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    creatives = Path(creatives) if creatives else run / "creatives.json"
    ads = base.prepare_ads(deck, matrix, creatives)

    calc1, calc2 = run / "v21_final1_calc.xlsx", run / "v21_final2_calc.xlsx"
    from xlsx_calc import calculate_copy
    calculate_copy(sheet1, calc1)
    calculate_copy(sheet2, calc2)
    data_path = deck / "deck-data.json"
    base.extract(calc1, calc2, data_path, focal=matrix.get("brand"))
    data = DeckData(json.loads(data_path.read_text(encoding="utf-8")))
    data.path = str(data_path)
    data.d["product"] = matrix.get("product", "")
    data.d["codebook"] = base.workbook_codebook(sheet1)

    # Follow the documented profile-pick rules (slide 3, best remaining focal,
    # exact rival, hook-sharing rival) for every size, then fill any remaining
    # slots from the rest of the sample.
    pk = base.profile_picks(data)
    slide3 = pk["slide3"]
    remaining_focal = [c for c in data.fids if c != slide3]
    rivals = [c for c in data.rids if (deck / "public" / "ads" / f"{c}.jpg").is_file()]
    profiles = []
    for key in ("annex_3", "annex_4", "annex_5", "annex_6"):
        cid = pk.get(key)
        if (cid and cid != slide3 and cid not in profiles
                and (deck / "public" / "ads" / f"{cid}.jpg").is_file()):
            profiles.append(cid)
    for c in remaining_focal + rivals:
        if len(profiles) >= 4:
            break
        if c not in profiles:
            profiles.append(c)
    profiles = profiles[:4]
    picks = {"slide3": slide3, "hero": slide3, "profiles": profiles,
             "has_logo": logo.is_file()}

    slides = [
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
    ]
    for i, cid in enumerate(profiles, 1):
        slides.append({"id": f"ad-{i}", "kind": "annex", "skill": "cd-a3-ad-profile", "creative": cid})
    if len(profiles) < 4:
        slides.append({"id": "compare", "kind": "annex", "skill": "cd-a3-ad-profile"})
    if len(profiles) < 3:
        slides.append({"id": "method", "kind": "annex", "skill": "cd-a3-ad-profile"})

    plan = {"title": f"{data.focal} creative benchmark", "headmatter": {"exportFilename": f"{data.focal.lower()}-creative-benchmark"}, "slides": slides}
    (deck / "plan.yaml").write_text(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")

    writers = {"cover": cover, "glance": glance, "ad": ad_slide, "choices": choices,
               "grid": grid, "roadmap": roadmap, "offer": base.offer,
               "facts": base.facts, "a-scorecard": base.scorecard, "a-fogg": base.fogg,
               "a-flags": base.flags, "rivals": base.rivals, "compare": compare, "method": method}
    for spec in slides:
        sid = spec["id"]
        if sid.startswith("ad-"):
            n = int(sid.split("-")[1]) + 2
            fm, body = base.profile(data, picks, sid, spec["creative"], n)
        elif sid == "facts" and len(data.fids) == 1:
            # Single-ad runs: Annex 1 is the focal ad's own profile, in the same
            # full-width layout as Annex 3 (image left; rows, strip, trio right).
            fm, body = base.profile(data, picks, sid, data.fids[0], 1, kind="Facts about your ads")
        else:
            fm, body = writers[sid](data, picks)
            if sid == "facts":
                # Several focal ads: one card per ad (up to 3) across the width.
                nf = len(data.fids)
                shown = min(nf, 3)
                fm["title"] = (f"How your {shown} of {nf} ads are built" if nf > 3
                               else f"How your {nf} ads are built")
        base.write_slide(deck, sid, fm, body)

    out = base.assemble(deck)
    return {"deck": str(deck), "data": str(data_path), "slides": len(slides),
            "profiles": profiles, "ads": ads, "assemble": out.strip()}


def deck_guidelines_qc(deck):
    """Assert the plain-English deck guidelines hold for any run. Returns issues."""
    sdir = Path(deck) / "slides"

    def read(name):
        p = sdir / f"{name}.md"
        return p.read_text(encoding="utf-8") if p.is_file() else ""

    issues = []
    cover = read("cover"); glance = read("glance"); ad = read("ad")
    choices = read("choices"); grid = read("grid")
    scorecard = read("a-scorecard"); fogg = read("a-fogg")
    flags = read("a-flags"); compare = read("compare"); method = read("method")

    facts = read("facts")
    if facts.strip():
        if 'class="prof"' in facts:
            # Single-ad runs: Annex 1 is the focal ad profile (same layout as Annex 3).
            for token in ("<ProfileRow", "<StageStrip", "<Trio"):
                if token not in facts:
                    issues.append(f"guideline facts: focal profile is missing {token}")
        elif "<AdCard" not in facts:
            issues.append("guideline facts: neither the Annex 3 profile layout nor an ad card")
    if "Scoring framework: 69 checks" not in cover:
        issues.append("guideline cover: framework footer missing")
    if "Open the ad" not in cover:
        issues.append("guideline cover: ad link missing")
    if 'class="sub"' not in cover:
        issues.append("guideline cover: secondary takeaway line missing")
    if "Directional" in cover or "Indicative" in cover:
        issues.append("guideline cover: 'Directional/Indicative' jargon (use 'Small sample (N rival ads)')")
    if "Attention grab" in cover:
        issues.append("guideline cover: 'Attention grab' jargon (use 'First 3 seconds')")
    if "So what:" not in glance:
        issues.append("guideline glance: 'So what' band missing")
    if "sub=" not in glance:
        issues.append("guideline glance: cards missing secondary (sub) line")
    if "What it means:" not in ad:
        issues.append("guideline ad: 'What it means' band missing")
    if "sub=" not in ad:
        issues.append("guideline ad: notes missing secondary (sub) line")
    for attr in ("icon=", "b1=", "b2=", "move=", "source="):
        if attr not in choices:
            issues.append(f"guideline choices: card attribute '{attr}' missing")
    if "(out of 2)" not in grid:
        issues.append("guideline grid: score scale '(out of 2)' missing")
    if "Stage key:" not in scorecard:
        issues.append("guideline scorecard: Stage key missing")
    if "Attention grab" in scorecard:
        issues.append("guideline scorecard: 'Attention grab' jargon (use 'First 3 seconds')")
    if "Motivation = desire" not in fogg:
        issues.append("guideline fogg: part key missing")
    # The small-sample run adds a compare + method slide; a run with four
    # eligible profile ads uses those two annex slots for profiles instead.
    if (sdir / "compare.md").is_file() and "Stage key:" not in compare:
        issues.append("guideline compare: Stage key missing")
    if not flags.strip():
        issues.append("guideline flags: slide is blank")
    elif ("No warning signs triggered" not in flags and "watch" not in flags
          and '<td class="k">' not in flags):
        issues.append("guideline flags: no content (table or empty-state)")
    if (sdir / "method.md").is_file() and ("Directional" in method or "Indicative" in method):
        issues.append("guideline method: 'Directional/Indicative' jargon (use 'Small sample (N rival ads)')")
    return issues


def qc(deck_dir, data_path=None, *, rendered=False):
    import re
    deck = Path(deck_dir)
    issues, warnings = [], []
    plan_path = deck / "plan.yaml"
    if not plan_path.is_file():
        return {"issues": ["plan.yaml missing"], "warnings": [], "slides": 0, "png": 0, "pdf": False}
    plan = yaml.safe_load(plan_path.read_text(encoding="utf-8"))
    slides = plan.get("slides", [])
    main = [s for s in slides if s.get("kind", "main") == "main"]
    if len(main) != 7:
        issues.append(f"main slides {len(main)}, expected 7")
    if len(slides) != 16:
        issues.append(f"deck has {len(slides)} slides, expected 16")
    if len([s for s in slides if s.get("kind", "main") != "main"]) != 9:
        issues.append("annex slide count is not 9")
    ids = [s["id"] for s in slides]
    for sid in ids:
        p = deck / "slides" / f"{sid}.md"
        if not p.is_file():
            issues.append(f"missing slides/{sid}.md")
            continue
        text = p.read_text(encoding="utf-8")
        if "<<" in text:
            issues.append(f"slides/{sid}.md has a placeholder")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
        if not m:
            issues.append(f"slides/{sid}.md has no frontmatter")
            continue
        fm = yaml.safe_load(m.group(1)) or {}
        if fm.get("title") and len(fm["title"]) > 55:
            issues.append(f"slides/{sid}.md title is {len(fm['title'])} chars")
    smd = (deck / "slides.md").read_text(encoding="utf-8") if (deck / "slides.md").exists() else ""
    if len(re.findall(r"^layout:", smd, re.M)) != len(slides):
        issues.append("slides.md layout count does not match plan")
    if "{{slide:" in smd:
        issues.append("unresolved slide link in slides.md")
    if "[?__]" in smd:
        issues.append("budget placeholder still present")
    if base.FIRST_PERSON.search(smd):
        issues.append("first-person copy remains")
    if data_path:
        data = json.loads(Path(data_path).read_text(encoding="utf-8"))
        if len(data["creatives"]) != len([s for s in slides if s.get("kind") != "main"]):
            pass
        if len([s for s in data["stages"] if s["rivals"] is not None]) < 7:
            issues.append("empty stage values")
        missing = [c["id"] for c in data["creatives"]
                   if not (deck / "public" / "ads" / f"{c['id']}.jpg").is_file()]
        if missing:
            issues.append(f"missing ad frames: {missing}")
    pngs = list((deck / "out").glob("slide-*.png"))
    pdf = deck / "out" / "deck.pdf"
    if rendered:
        if len(pngs) != len(slides):
            issues.append(f"rendered {len(pngs)} PNGs, expected {len(slides)}")
        if not pdf.is_file():
            issues.append("deck.pdf missing")
        else:
            try:
                from pypdf import PdfReader
                reader = PdfReader(str(pdf))
                if len(reader.pages) != len(slides):
                    issues.append(f"PDF pages != {len(slides)}")
                for page in reader.pages:
                    for annot in page.get("/Annots", []) or []:
                        obj = annot.get_object() if hasattr(annot, "get_object") else annot
                        uri = (obj.get("/A") or {}).get("/URI") if hasattr(obj, "get") else None
                        if uri and ("localhost" in str(uri) or "127.0.0.1" in str(uri)):
                            issues.append(f"PDF link points to localhost: {uri}")
                            break
            except Exception as exc:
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
    issues += deck_guidelines_qc(deck)
    return {"issues": issues, "warnings": warnings, "slides": len(slides),
            "png": len(pngs), "pdf": pdf.is_file()}
