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
        "Add a conversion layer": "Add a retargeting offer",
        "Make the purple clay": "Make one cue the signature",
        "Test recognition and uniqueness of a product-cue": "Test candidate-cue recall and uniqueness",
        "Show where to buy": "Name where to buy",
        "Add one hard trust": "Add hard proof",
        "Re-layout the C0-12": "Re-layout C0-12",
        "Own 'Fast results'": "Own fast results",
        "Test a Hinglish": "Test a Hinglish cut",
        "Add a cold-audience": "Add a cold-audience ad",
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


_PLAIN = {"Stop": "attention grab", "Get": "message clarity", "Trust": "trust",
          "Remember": "brand recall", "Act": "buying step", "Fit": "placement fit"}
_FOGG_PLAIN = {"Motivation": "motivation", "Ability": "ease", "Prompt": "trigger"}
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
            h1 = f"Your {p_best} beats rivals, but {p_weak} trails rivals"
        if len(h1) > 55:
            h1 = f"{p_best.capitalize()} beats rivals, but {p_weak} trails rivals"
        if len(h1) > 55:
            h1 = f"Strong {p_best}, {p_weak} trails rivals"
    else:
        if best["name"] == "Stop":
            h1 = f"Your {noun} {open_} strong, then {lose_} {p_weak}"
        else:
            h1 = f"{p_best.capitalize()} leads, then {lose_} {p_weak}"
        if len(h1) > 55:
            h1 = f"Strong {p_best}, weak {p_weak}"
    lede = (f"Fix {p_weak} first with edits to live ads. "
            "Then test the next idea once claims and rights are cleared.")

    # Three plain-English takeaways; the exact score wording is the secondary line.
    tiles = [
        {"big": pts(best["gap"]), "plain": f"Your {p_best} beats rivals",
         "fact": f"{best['name']} stage: {pct(focal_of(best))} vs {pct(best.get('rivals'))} for rivals"},
        {"big": pct(focal_of(weakest)), "plain": f"Your {p_weak} is the gap to close",
         "fact": f"{weakest['name']} stage: {pct(focal_of(weakest))} vs {pct(weakest.get('rivals'))} for rivals"},
    ]
    parts = (data.fogg or {}).get("parts") or {}
    if parts:
        fvals = {k: (v.get("per_brand") or {}).get(data.focal) for k, v in parts.items()}
        fvals = {k: v for k, v in fvals.items() if v is not None}
        if fvals:
            low = min(fvals, key=fvals.get)
            tiles.append({
                "big": pct(fvals[low]),
                "plain": f"{_FOGG_PLAIN.get(low, low.lower()).capitalize()} is your weakest buying driver",
                "fact": (f"Buying-motivation model: Motivation {pct(fvals.get('Motivation'))}, "
                         f"Ease {pct(fvals.get('Ability'))}, Trigger {pct(fvals.get('Prompt'))}"),
            })
    trio_html = "\n".join(
        f'<div><p class="n">{esc(t["big"])}</p><p class="l">{esc(t["plain"])}</p>'
        f'<p class="sub">{esc(t["fact"])}</p></div>' for t in tiles[:3]
    )
    conf = "Indicative (small sample)" if d["confidence"] == "Directional" else d["confidence"]
    hero = data.creatives.get(picks["hero"]) or {}
    url = hero.get("url") or hero.get("link") or ""
    adlink = f'<a href="{esc(url)}" target="_blank">Open the ad &#8599;</a>' if url else ""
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
<p class="chip">Confidence: {esc(conf)} · {d['n_rival']} rival ads</p>
<div class="trio">
{trio_html}
</div>
</div>
<div class="shot"><img src="/ads/{picks['hero']}.jpg" alt="Frame from {esc(data.focal)} ad {picks['hero']}" /><p>{picks['hero']}</p>{adlink}</div>
</div>

<!--
Open with the answer and the ask in plain English; the exact scoring wording sits on the
secondary line and the framework is in the footer. State confidence up front.
-->"""
    return fm, body


def glance(data, picks):
    stages = [s for s in data.stage_rows if s["name"] != "Overall" and s.get("gap") is not None]

    def f(s):
        return (s.get("per_brand") or {}).get(data.focal)

    cards = []
    pos = sorted([s for s in stages if (s["gap"] or 0) > 0], key=lambda s: -s["gap"])
    for s in pos[:3]:
        p = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        cards.append({"big": pts(s["gap"]), "tone": "good", "link": "a-scorecard", "label": "Scorecard",
                      "icon": "chart-bar", "title": f"{p} is a strength",
                      "text": "Your ad beats rivals here.",
                      "sub": f"{s['name']} stage: {pct(f(s))} vs {pct(s.get('rivals'))} for rivals"})
    neg = sorted([s for s in stages if (s["gap"] or 0) < 0], key=lambda s: s["gap"])
    gap_text = ("The one place the ad falls short of the category." if len(neg) == 1
                else f"Trails rivals in {len(neg)} of {len(stages)} stages.")
    if neg:
        s = neg[0]
        p = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        cards.append({"big": pct(f(s)), "tone": "bad", "link": "a-scorecard", "label": "Scorecard",
                      "icon": "chart-bar", "title": f"{p} trails rivals",
                      "text": gap_text,
                      "sub": f"{s['name']} stage: {pct(f(s))} vs {pct(s.get('rivals'))} for rivals"})
    parts = (data.fogg or {}).get("parts") or {}
    fvals = {k: (v.get("per_brand") or {}).get(data.focal) for k, v in parts.items()}
    fvals = {k: v for k, v in fvals.items() if v is not None}
    fogg_card = None
    if fvals:
        low = min(fvals, key=fvals.get)
        plain = _FOGG_PLAIN.get(low, low.lower()).capitalize()
        fogg_card = {"big": pct(fvals[low]), "tone": "bad", "link": "a-fogg", "label": "Fogg model",
                     "icon": "message-2", "title": f"{plain} is the lowest part",
                     "text": "Desire to act is the soft spot in the buying-behaviour model.",
                     "sub": (f"Buying-motivation model: Motivation {pct(fvals.get('Motivation'))}, "
                             f"Ease {pct(fvals.get('Ability'))}, Trigger {pct(fvals.get('Prompt'))}")}
        cards.append(fogg_card)
    # Always ship five cards; pad with the next gaps, then the next strengths.
    for s in neg[1:]:
        if len(cards) >= 5:
            break
        p = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        cards.append({"big": pct(f(s)), "tone": "bad", "link": "a-scorecard", "label": "Scorecard",
                      "icon": "chart-bar", "title": f"{p} trails rivals",
                      "text": "Another gap to close.",
                      "sub": f"{s['name']} stage: {pct(f(s))} vs {pct(s.get('rivals'))} for rivals"})
    for s in pos[3:]:
        if len(cards) >= 5:
            break
        p = _PLAIN.get(s["name"], s["name"].lower()).capitalize()
        cards.append({"big": pts(s["gap"]), "tone": "good", "link": "a-scorecard", "label": "Scorecard",
                      "icon": "chart-bar", "title": f"{p} is a strength",
                      "text": "Your ad beats rivals here.",
                      "sub": f"{s['name']} stage: {pct(f(s))} vs {pct(s.get('rivals'))} for rivals"})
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
    elif neg:
        so_what = f"fix your {_PLAIN.get(neg[0]['name'], neg[0]['name'].lower())}."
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


def ad_slide(data, picks):
    cid = picks["slide3"]
    info = _slide_data(data, "annotated-ad", "--creative", cid)
    c = data.card(cid)
    notes = []
    for g in info["gaps"][:4]:
        evidence = _clip_note((g.get("evidence") or "").split(". ")[0])
        notes.append((_NOTE_PLAIN.get(g["param"], g["param"]),
                      evidence or g["label"], f"{g['param']} · {g['label']}"))
    strength = info["strengths"][0] if info["strengths"] else None
    if strength:
        evidence = _clip_note((strength.get("evidence") or "").split(". ")[0])
        notes.insert(0, (_NOTE_PLAIN.get(strength["param"], strength["param"]),
                         evidence or strength["label"], f"{strength['param']} · {strength['label']}"))
    notes = notes[:5]
    notes_html = "\n".join(
        '<Note n="%s" title="%s" sub="%s"%s>%s</Note>'
        % (i, esc(t), esc(s), " good" if i == 1 and strength else "", esc(v))
        for i, (t, v, s) in enumerate(notes, 1)
    )
    pins = "[{n:1,x:18,y:18},{n:2,x:82,y:18},{n:3,x:28,y:52},{n:4,x:72,y:64},{n:5,x:50,y:90}]"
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
<AnnotatedAd src="/ads/{cid}.jpg" alt="Frame from {esc(data.focal)} ad {cid}" :w="250" :h="500" :pins="{pins}" />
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
            return ["1 of 1; rivals 0", "Validate before claiming"]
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
            title = "Keep the current ad running"
            main = f"{share} of ads build the brand"
            move = "Plan a brand-building test next"
        elif kind == "moment":
            title = f"Test {op}" if op else "Test a buying moment"
            main = f"Test the {op} moment" if op else "Test a buying moment"
            move = "Validate before scaling"
        elif kind == "asset_test":
            title = f"Test recall of {op}" if op and len(op) < 28 else "Test an asset for recall"
            main = f"Test recall of {op}" if op and len(op) < 28 else "Test recall of the asset"
            move = "Check recognition first"
        elif kind == "lever_gap":
            principle = c["source"].split(" \u00b7 ")[-1]
            title = f"Add {principle}"
            main = f"Add {principle} proof"
            move = "Add the missing proof"
        elif kind == "focal_only":
            title = f"Test {op}" if op and len(op) < 32 else "Test the difference"
            main = f"Only your ad uses {op}" if op and len(op) < 32 else "Only your ad uses this"
            move = "Validate in more ads"
        else:
            title = f"Test {op}" if op and len(op) < 32 else "Test an unobserved idea"
            main = f"No ad uses {op}" if op and len(op) < 32 else "No ad uses this"
            move = "Test it next sprint"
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
    ts = [item(a["action"], a["applies"]) for a in d["test"][:3]]
    st = [item(a["action"], a.get("where", "")) for a in d["stop"][:3]]
    locks = {
        "dd": "Locked — needs more ads to confirm what to keep.",
        "fx": "Locked — no live-ad fixes in this sample; discuss before adding anything here.",
        "ts": "Locked — needs a discussion to pick the next test.",
        "st": "Locked — needs more data to flag what to stop.",
    }
    boxes = [("dd", "Double down", "Keep in every brief", dd, locks["dd"]),
             ("fx", "Fix", "Next 30 days", fx, locks["fx"]),
             ("ts", "Test", "Weeks 5–12, with guardrails", ts, locks["ts"]),
             ("st", "Stop", "Now", st, locks["st"])]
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


def roadmap(data, picks):
    d = _slide_data(data, "roadmap")
    rows = [("Check claims, rights and buy link", 1, 2, "p", "W1–2")]
    for a in d["actions"]:
        if a["type"] == "Protect":
            continue
        label = _short(a["action"])
        start = 2 if a["bucket"] == "Core 70%" else 5 if a["bucket"] == "Iterate 20%" else 9
        end = min(start + 2, 4) if start == 2 else min(start + 2, 8) if start == 5 else 12
        kpi = re.split(r"[,;]", a["kpi"] or "")[0].strip()
        rows.append((label, start, end, a["tone"], _clip(kpi, 16)))
    rows = rows[:9]
    js_rows = ",".join(
        f"{{label:'{js(label)}',from:{a},to:{b},tone:'{tone}',text:'{js(text)}'}}"
        for label, a, b, tone, text in rows
    )
    fm = base.frontmatter(
        "main", eyebrow="12-week roadmap",
        title="Prove by week 4, scale by 8, compound by 12",
        foot="Workstreams from Sheet 2 › Actionables.",
    )
    body = f"""<Gantt :phases="[{{label:'Prove · W1–4',from:1,to:4,tone:'p'}},{{label:'Scale · W5–8',from:5,to:8,tone:'s'}},{{label:'Compound · W9–12',from:9,to:12,tone:'c'}}]" :rows="[{js_rows}]" />

<div class="band"><p><b>Decisions today:</b> approve the fixes · clear claims · fund the tests (amount to be approved) · name the benchmark owner.</p></div>

<!--
Every test changes one thing; week 8 is the first read-out.
-->"""
    return fm, body


def compare(data, picks):
    rows = []
    shown = data.m["focal_ids"][:3] + data.m["rival_ids"][:3]
    for cid in shown:
        c = data.card(cid)
        cells = "".join(f'<td class="c">{esc(pct(data.stage(g, cid=cid)))}</td>'
                        for g in ("Stop", "Get", "Trust", "Remember", "Act", "Fit"))
        rows.append(f'<tr><td class="k">{cid}</td><td>{esc(c["brand"])}</td>{cells}</tr>')
    fm = base.frontmatter(
        "annex", eyebrow="Annex · Set comparison",
        title=f"The sample at a glance ({len(shown)} of {len(data.creatives)})",
        foot="% of benchmark met per stage. Source: Sheet 1 › Scorecard A.",
    )
    body = f"""<table class="t roomy"><tbody>
<tr><th>Ad</th><th>Brand</th><th class="c">Stop</th><th class="c">Get</th><th class="c">Trust</th><th class="c">Remember</th><th class="c">Act</th><th class="c">Fit</th></tr>
{chr(10).join(rows)}
</tbody></table>

<p class="lead">Stage key: Attention grab · Message clarity · Reason to believe · Brand recall · Buying step · Placement fit.</p>

<!--
This is the whole sample in one table; use it to compare the profiles.
-->"""
    return fm, body


def method(data, picks):
    brands = ", ".join(data.m["brands"])
    conf = sample_confidence(len(data.creatives), len(data.rids))
    conf = "Indicative (small sample)" if conf == "Directional" else conf
    fm = base.frontmatter(
        "annex", eyebrow="Annex · Method and sample",
        title="What this sample can and cannot say",
        foot="Source: the two workbook tabs; counts are strict.",
    )
    body = f"""<table class="t roomy"><tbody>
<tr><th>Item</th><th>This run</th></tr>
<tr><td class="k">Creatives</td><td>{len(data.creatives)} total</td></tr>
<tr><td class="k">Brands</td><td>{esc(brands)}</td></tr>
<tr><td class="k">Focal ads</td><td>{len(data.fids)}</td></tr>
<tr><td class="k">Rival ads</td><td>{len(data.rids)}</td></tr>
<tr><td class="k">Codebook</td><td>{esc(_framework(data.d['codebook']['label']))}</td></tr>
<tr><td class="k">Evidence</td><td>Frame and link per ad; workbook notes per parameter</td></tr>
<tr><td class="k">Confidence</td><td>{esc(conf)} — {len(data.rids)} rival ads ({len(data.creatives)} ads in all)</td></tr>
</tbody></table>

<div class="band"><p><b>Read:</b> indicative sample, not a market rule; confirm with more ads per brand.</p></div>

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
        else:
            fm, body = writers[sid](data, picks)
        if sid == "facts":
            nf = len(data.fids)
            shown = min(nf, 3)
            fm["title"] = (f"How your one ad is built" if nf == 1
                           else f"How your {shown} of {nf} ads are built" if nf > 3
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

    if "Scoring framework: 69 checks" not in cover:
        issues.append("guideline cover: framework footer missing")
    if "Open the ad" not in cover:
        issues.append("guideline cover: ad link missing")
    if 'class="sub"' not in cover:
        issues.append("guideline cover: secondary takeaway line missing")
    if "Directional" in cover:
        issues.append("guideline cover: 'Directional' jargon (use 'Indicative (small sample)')")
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
    if (sdir / "method.md").is_file() and "Directional" in method:
        issues.append("guideline method: 'Directional' jargon (use 'Indicative (small sample)')")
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
