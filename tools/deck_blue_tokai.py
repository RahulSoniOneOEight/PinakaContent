"""Build the Blue Tokai 3-ad pilot deck from the existing run report.

This is a v1 pilot deck, not the 69-parameter v2.1 format: the run has 54
parameters (29 business, 25 style) and one creative per brand.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml
from PIL import Image

import deck_flow as base

RUN = Path(r"D:\ContentBenchmark\runs\blue-tokai-2026-11-29")
OUT = Path(r"D:\ContentBenchmark\runs\blue-tokai-pilot-deck-2026-12-12")
DECK = OUT / "deck"


def prep_images():
    ads = DECK / "public" / "ads"
    ads.mkdir(parents=True, exist_ok=True)
    brand = DECK / "public" / "brand"
    brand.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RUN / "media" / "logos" / "C0.png", brand / "focal-mark.png")
    sources = {
        "C0-1": RUN / "media" / "C0-1" / "creative-1-full.png",
        "C1-1": RUN / "media" / "C1-1" / "0s.jpg",
        "C2-1": RUN / "media" / "C2-1" / "ad.png",
    }
    for cid, src in sources.items():
        im = Image.open(src)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        im.thumbnail((720, 1280), Image.LANCZOS)
        im.save(ads / f"{cid}.jpg", "JPEG", quality=92)


def write_slide(sid, fm, body):
    base.write_slide(DECK, sid, fm, body)


REPORT = json.loads((RUN / "report_content.json").read_text(encoding="utf-8"))


def short(value, limit=150):
    text = str(value or "").strip().replace("\n", " ")
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def parameter_table(rows):
    out = [
        '<table class="t compact"><tbody>',
        "<tr><th>Parameter</th><th>Blue Tokai</th><th>Rivals</th><th>Read</th></tr>",
    ]
    for row in rows:
        cls = {"gap": "hi", "lead": "ok"}.get(row.get("status"), "")
        out.append(
            f'<tr><td class="k">{base.esc(row.get("parameter", ""))}</td>'
            f'<td>{base.esc(short(row.get("brand"), 100))}</td>'
            f'<td>{base.esc(short(row.get("market"), 90))}</td>'
            f'<td class="{cls}">{base.esc(short(row.get("gap"), 80))}</td></tr>'
        )
    out.append("</tbody></table>")
    return "".join(out)


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(base.TEMPLATE, DECK)
    (DECK / "slides").mkdir()
    (DECK / "out").mkdir()
    prep_images()

    plan = {
        "title": "Blue Tokai coffee · pilot creative benchmark",
        "headmatter": {"exportFilename": "blue-tokai-pilot-creative-benchmark"},
        "slides": [{"id": f"s{i}", "kind": "main", "skill": "pilot"} for i in range(1, 9)]
        + [{"id": f"s{i}", "kind": "annex", "skill": "pilot-annex"} for i in range(9, 15)],
    }
    (DECK / "plan.yaml").write_text(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")

    write_slide("s1", base.frontmatter(
        "cover", client="Blue Tokai Coffee Roasters",
        subtitle="Roasted & ground coffee · pilot creative benchmark · Nov 2026",
        foot="<b>Today:</b> three decisions, slide 7 · Pack: this deck + pilot report",
    ), """<div class="hero">
<div class="txt">
<h1>The coffee is premium; the ad leads with a discount</h1>
<p class="lede">Lead with the Dhak Blend's roast and tasting notes. Keep the 10% code as one readable line.</p>
<p class="chip">Low confidence · 1 Blue Tokai ad + 2 rival ads · 54 parameters</p>
<div class="trio">
<div><p class="n">2 of 2</p><p class="l">rivals promise quality (Blue Tokai leads with 10% off)</p></div>
<div><p class="n">2 of 3</p><p class="l">lead claims have no visible proof</p></div>
<div><p class="n">0</p><p class="l">faces across three ads — nobody brews or tastes</p></div>
</div>
</div>
<div class="shot"><img src="/ads/C0-1.jpg" alt="Blue Tokai Dhak Blend static ad" style="object-fit:contain;background:#F7F5F1" /><p>C0-1 · Blue Tokai</p></div>
</div>

<!--
Open with the tension: the category sells the coffee, Blue Tokai sells the saving. Say it is a pilot, three creatives, direction only.
-->""")

    write_slide("s2", base.frontmatter(
        "main", eyebrow="At a glance · what the pilot says",
        title="The category sells coffee; we sell a code",
        foot="Based on 1 Blue Tokai ad + 2 rival ads, 54 parameters. Pilot sample: direction, not a market rule.",
    ), """<div class="stat-grid">
<StatCard icon="award" big="2 of 2" title="Rivals sell quality" text="Both rivals promise quality; Blue Tokai leads with 10% off (1 of 1)." read="Fix: lead with origin and tasting notes." label="B03" to="" />
<StatCard icon="shield-off" big="2 of 3" title="Two claims lack proof" text="Only Araku's pack carries a certification claim; no certifying seal is legible." read="Fix: show a certification seal, not pack text." label="B16, B18" to="" />
<StatCard icon="user-off" big="0" title="Three ads, zero faces" text="No person brews, tastes or chooses; only a hand on the French press." read="Fix: put one roaster or customer on camera." label="B19" to="" />
<StatCard icon="camera" big="3 of 3" title="All high-production" text="Studio packshots, built sets and retouch; no native or UGC creative." read="Fix: test one native cut against the studio set." label="S03" to="" />
<StatCard icon="contrast" big="2.0–2.7:1" title="The brand mark is weakest" text="The white lockup sits under the 3:1 large-text floor; selling lines clear 4.5:1." read="Fix: rebuild the lockup at 4.5:1." label="S08" to="" tone="good" />
</div>

<div class="band"><p><b>So what:</b> lead with the coffee; keep the saving as a footer.</p></div>

<!--
Five plain findings. Four are about the end of the ad; one is good news: our openings lead the set. Each card links to its annex table.
-->""")

    write_slide("s3", base.frontmatter(
        "main", eyebrow="The three ads",
        title="One discount card, one range reel, one silent packshot",
        foot="Frames and links from the pilot run. Each brand gave one exact-product creative.",
    ), """<div class="row grow" style="gap:16px; align-items:stretch">
<RivalCard icon="percentage" src="/ads/C0-1.jpg" alt="Blue Tokai Dhak Blend static" label="Blue Tokai · C0-1" link="https://www.facebook.com/ads/library/?id=1598852308371275"><ul><li>10% code is the tallest line</li><li>BESTSELLER arc has no ranking behind it</li><li>No person in frame; one hand on the press</li><li>Keep the direct route; fix the ranking claim</li></ul></RivalCard>
<RivalCard icon="video" src="/ads/C1-1.jpg" alt="Third Wave Coffee range reel" label="Third Wave · C1-1" link="https://www.instagram.com/thirdwavecoffeeindia/reel/DfFPUR3yMFB/"><ul><li>Seven packs in 10.6 s</li><li>No face, no offer, no CTA inside the video</li><li>Colour drifts across the packs</li><li>Test this native format at 10–12 s</li></ul></RivalCard>
<RivalCard icon="package" src="/ads/C2-1.jpg" alt="Araku Coffee Selection packshot" label="Araku · C2-1" link="https://www.facebook.com/ads/library/?id=1033749869648307"><ul><li>Still packshot, 94 days</li><li>Two packs, no headline</li><li>All argument printed on the packaging</li><li>Put the certification seal on the creative</li></ul></RivalCard>
</div>

<!--
These three are the entire sample. Name the format and the single biggest difference for each.
-->""")

    write_slide("s4", base.frontmatter(
        "main", eyebrow="Behind and ahead",
        title="Behind on promise and proof; ahead on the ask",
        foot="Counts are strict: brand 1 of 1, market 2 of 2. Source: 54-parameter pilot codebook.",
    ), """<table class="t roomy"><tbody>
<tr><th>Move</th><th>Blue Tokai</th><th>Rivals</th><th>Read</th></tr>
<tr><td class="k">Promise</td><td>Price / savings 1 of 1</td><td>Quality 2 of 2</td><td class="hi">We discount; they sell coffee.</td></tr>
<tr><td class="k">Proof</td><td>None 1 of 1</td><td>Certification 1 of 2; none 1 of 2</td><td>No third-party proof anywhere.</td></tr>
<tr><td class="k">Brand colour</td><td>Absent 1 of 1</td><td>Accent only 2 of 2</td><td class="hi">Our lockup is the least legible element.</td></tr>
<tr><td class="k">Frame density</td><td>Balanced 1 of 1</td><td>Generous 2 of 2</td><td>Our props compete with the pack.</td></tr>
<tr><td class="k">CTA</td><td>Platform button + code 1 of 1</td><td>None 1 of 2</td><td class="ok">We are the only ad asking for the order.</td></tr>
<tr><td class="k">Funnel</td><td>Action 1 of 1</td><td>Consideration 2 of 2</td><td class="ok">We are the only Action-stage ad.</td></tr>
</tbody></table>

<!--
Read the first three rows as the gap, the last two as the advantage. Proof is a tie at zero, not a win.
-->""")

    write_slide("s5", base.frontmatter(
        "main", eyebrow="Patterns vs rivals",
        title="The category sells the coffee, not the person",
        foot="Two competitor creatives, one each. Treat as a pattern to test, not a rule.",
    ), """<div class="grow" style="display:grid; grid-template-columns:1fr 1fr; grid-template-rows:1fr 1fr; gap:14px">
<ChoiceCard title="Sell the range, not one SKU" why="Third Wave shows seven packs in 10.6 s with roast level and notes on screen for each." move="Make a 10–12 s sound-off range reel" source="C1-1 · S04" />
<ChoiceCard title="Let the pack carry proof" why="Araku's only trust signal is 'certified organic' printed on the pack; no seal is legible." move="Put verifiable origin and roast date on the creative" source="C2-1 · B16" />
<ChoiceCard title="Put a person in the frame" why="0 faces across all three ads; nobody brews, tastes or chooses." move="Test one roaster or customer on camera" source="B19 · S03" />
<ChoiceCard title="Keep the ask" why="Blue Tokai is the only ad with a code on the image and a Shop Now button." move="Keep the direct route; make the code readable" source="C0-1 · B23" />
</div>

<!--
The first three are open space; the fourth is the one thing to keep.
-->""")

    write_slide("s6", base.frontmatter(
        "main", eyebrow="What to test next",
        title="Three tests, one change each",
        foot="From the pilot decision set. Every test keeps the image and offer fixed unless stated.",
    ), """<div class="grow" style="display:grid; grid-template-columns:repeat(3,1fr); gap:14px">
<ChoiceCard title="Quality-first card" why="Rivals sell quality 2 of 2; we lead with 10% off. Move Dhak Blend and its notes to the top copy." move="Change only the top copy; keep image, set and offer" source="B03 · high priority" />
<ChoiceCard title="9:16 range reel" why="Third Wave sells seven packs in 10.6 s; we run one SKU in a still." move="10–12 s sound-off montage, code on end card" source="S04 · medium priority" />
<ChoiceCard title="Verified proof strip" why="BESTSELLER has no ranking; Araku at least prints a certification claim." move="Replace the arc with verified origin and roast date" source="B18 · low priority" />
</div>

<div class="band"><p><b>Guardrail:</b> cost per first order must not rise; no claim may appear that the pack cannot support.</p></div>

<!--
Each test changes one layer. The range reel changes format, ratio and pacing together, so it cannot attribute a win to one element.
-->""")

    write_slide("s7", base.frontmatter(
        "main", eyebrow="8-week plan",
        title="Prove the quality-first card, then the range reel",
        foot="Pilot plan. Read-outs at week 4 and week 8.",
    ), """<Gantt :weeks="8" :phases="[{label:'Prove · W1–4',from:1,to:4,tone:'p'},{label:'Scale · W5–8',from:5,to:8,tone:'s'}]" :rows="[
{label:'Verify origin and roast date',from:1,to:2,tone:'p',text:'W1–2'},
{label:'Quality-first static',from:2,to:4,tone:'p',text:'Add-to-cart'},
{label:'Read-out 1',from:4,to:4,tone:'p',text:'W4'},
{label:'9:16 range reel',from:3,to:5,tone:'p',text:'Range clicks'},
{label:'Scale the winning card',from:5,to:8,tone:'s',text:'CPA'},
{label:'Read-out 2',from:8,to:8,tone:'s',text:'W8'}]" />

<div class="band"><p><b>Decisions today:</b> approve the tests · verify the proof with the roastery · name the benchmark owner.</p></div>

<!--
Week 4 decides whether the quality-first card beats the discount-first control. Week 8 decides whether the range reel scales.
-->""")

    write_slide("s8", base.frontmatter(
        "main", eyebrow="What you get",
        title="The pilot gives direction; the full map is next",
    ), """<div class="row grow">
<OfferCol tone="a" icon="database" title="A · In this pilot" sub="3 ads · 54 parameters · one creative per brand" :items="[{icon:'book',w:'Three ad reads',e:'Blue Tokai, Third Wave, Araku'},{icon:'chart-bar',w:'54-parameter audit',e:'29 business, 25 style'},{icon:'tool',w:'Findings and tests',e:'Five findings, three tests'},{icon:'link',w:'Evidence and links',e:'Measured text, colour, faces and frames'}]" />
<OfferCol tone="b" icon="bulb" title="B · Next full benchmark" sub="3+ creatives per brand, same codebook" :items="[{icon:'search',w:'Category patterns',e:'More creatives per rival'},{icon:'bolt',w:'Ranked actions',e:'What to fix, test and stop'},{icon:'key',w:'Proof system',e:'What can be claimed and shown'},{icon:'send',w:'Production plan',e:'Briefs, test cells and an 8-week schedule'}]" />
</div>

<ContactBand name="Rahul Soni" role="Founder, Pinaka Intelligence" phone="+91 96643 69464" wa="https://wa.me/919664369464" call="https://calendly.com/rs-pinakaintelligence/30min" linkedin="linkedin.com/in/rsoni001" />

<!--
A is the pilot. B is the next step: more creatives per brand, same lens.
-->""")

    business_ids = ["B03", "B16", "B18", "B22", "B23", "B10"]
    style_ids = ["S01", "S03", "S08", "S11", "S18", "S19"]
    business_rows = [
        row for row in REPORT["business_table"]["rows"] if row["parameter"] in business_ids
    ]
    style_rows = [
        row for row in REPORT["style_table"]["rows"] if row["parameter"] in style_ids
    ]

    write_slide("s9", base.frontmatter(
        "annex", eyebrow="Annex A · Business parameters",
        title="The gap is the promise and the proof, not the ask",
        foot="Source: Sheet 1 › Business parameters. Read-only summary; full rows in the workbook.",
        back="2",
    ), f"""<div class="grow">{parameter_table(business_rows)}</div>

<div class="band"><p><b>So what:</b> the brand wins the ask; it loses the promise and the proof.</p></div>

<!--
Six business rows: the promise, proof, route, ask, funnel and offer. The lead rows show where the brand already wins.
-->""")

    write_slide("s10", base.frontmatter(
        "annex", eyebrow="Annex B · Style parameters",
        title="Premium set, weak brand mark",
        foot="Source: Sheet 1 › Style parameters. Measured text, colour and composition facts where available.",
        back="2",
    ), f"""<div class="grow">{parameter_table(style_rows)}</div>

<div class="band"><p><b>So what:</b> the premium set is there; the brand mark is the weak link.</p></div>

<!--
Six style rows: construction, production, contrast, brand assets and format. The logo lockup is the only measured legibility failure.
-->""")

    write_slide("s11", base.frontmatter(
        "annex", eyebrow="Annex C · Blue Tokai · C0-1 · Feed static",
        title="A café table, a discount code, a small logo",
        foot="Source: 54-parameter pilot analysis · <a href='https://www.facebook.com/ads/library/?id=1598852308371275' target='_blank'>Open the ad ↗</a>",
        back="3",
    ), """<div class="prof">
<div class="pcol"><div class="imgs"><img src="/ads/C0-1.jpg" alt="Blue Tokai Dhak Blend static ad" /></div><a href="https://www.facebook.com/ads/library/?id=1598852308371275" target="_blank">Open the original ad ↗</a></div>
<div class="pr">
<ProfileRow k="Hook" s="Strong" tone="g">DHAK BLEND + “An ode to one of our favourite Indian trees”</ProfileRow>
<ProfileRow k="Promise" s="Gap" tone="b">Price / savings: 10% off a first order, not the coffee</ProfileRow>
<ProfileRow k="Proof" s="Gap" tone="b">None; the BESTSELLER arc has no ranking behind it</ProfileRow>
<ProfileRow k="Pack" s="Strong" tone="g">Hero: pouch + French press, about 45% of frame height</ProfileRow>
<ProfileRow k="Ask" s="Strong" tone="g">Shop Now platform button + USE CODE: TRY10</ProfileRow>
<ProfileRow k="Buy route" s="Strong" tone="g">Own website, roasted-and-ground collection</ProfileRow>
<ProfileRow k="Sound-off" s="Strong" tone="g">Every selling line clears 4.5:1</ProfileRow>
<ProfileRow k="Brand" s="Gap" tone="b">Top-right lockup at 2.0–2.7:1, below the 3:1 floor</ProfileRow>
<Trio works="Premium café-table set, clear offer, direct route." fix="Promise is a saving; proof is only a popularity badge." lesson="Lead with the coffee; keep the route." />
</div>
</div>

<!--
One ad read end to end. The opening is premium and clear; the gap is the promise and the proof, not the route.
-->""")

    write_slide("s12", base.frontmatter(
        "annex", eyebrow="Annex D · Third Wave · C1-1 · Page reel, 10.56 s",
        title="Range in motion, no ask",
        foot="Source: 54-parameter pilot analysis · <a href='https://www.instagram.com/thirdwavecoffeeindia/reel/DfFPUR3yMFB/' target='_blank'>Open the ad ↗</a>",
        back="3",
    ), """<div class="prof">
<div class="pcol"><div class="imgs"><img src="/ads/C1-1.jpg" alt="Third Wave Coffee range reel" /></div><a href="https://www.instagram.com/thirdwavecoffeeindia/reel/DfFPUR3yMFB/" target="_blank">Open the original ad ↗</a></div>
<div class="pr">
<ProfileRow k="Hook" s="Partial" tone="m">“A GOOD BREW MAKES THE WORLD GO ROUND.” Slogan, no problem.</ProfileRow>
<ProfileRow k="Promise" s="Strong" tone="g">Quality / café experience</ProfileRow>
<ProfileRow k="Proof" s="Partial" tone="m">100% arabica + “freshly roasted”; no rating, test or award</ProfileRow>
<ProfileRow k="Pack" s="Strong" tone="g">Seven packs in 10.6 s, one colour per pack</ProfileRow>
<ProfileRow k="Ask" s="Gap" tone="b">No CTA inside the video</ProfileRow>
<ProfileRow k="Buy route" s="Partial" tone="m">Offline café or caption link; no route on the creative</ProfileRow>
<ProfileRow k="Sound-off" s="Strong" tone="g">Key supers on screen; no speech</ProfileRow>
<ProfileRow k="Brand" s="Strong" tone="g">Brand on pack at 0 s</ProfileRow>
<Trio works="Range in motion, brand early, native reel." fix="No offer and no CTA inside the video." lesson="Add an end card with a route and a reason to act." />
</div>
</div>

<!--
The format is the strength; the missing close is the gap. The caption carries the only route.
-->""")

    write_slide("s13", base.frontmatter(
        "annex", eyebrow="Annex E · Araku · C2-1 · Feed static",
        title="Premium pack, buried proof",
        foot="Source: 54-parameter pilot analysis · <a href='https://www.facebook.com/ads/library/?id=1033749869648307' target='_blank'>Open the ad ↗</a>",
        back="3",
    ), """<div class="prof">
<div class="pcol"><div class="imgs"><img src="/ads/C2-1.jpg" alt="Araku Coffee Selection packshot" /></div><a href="https://www.facebook.com/ads/library/?id=1033749869648307" target="_blank">Open the original ad ↗</a></div>
<div class="pr">
<ProfileRow k="Hook" s="Gap" tone="b">Pack print only; no headline.</ProfileRow>
<ProfileRow k="Promise" s="Strong" tone="g">Certified organic specialty coffee</ProfileRow>
<ProfileRow k="Proof" s="Partial" tone="m">Certification printed on pack; no seal legible</ProfileRow>
<ProfileRow k="Pack" s="Strong" tone="g">Two packs, 94 days running</ProfileRow>
<ProfileRow k="Ask" s="Gap" tone="b">No CTA</ProfileRow>
<ProfileRow k="Buy route" s="Strong" tone="g">Own website</ProfileRow>
<ProfileRow k="Sound-off" s="Strong" tone="g">Fully readable static</ProfileRow>
<ProfileRow k="Brand" s="Partial" tone="m">Pack logo; no separate lockup</ProfileRow>
<Trio works="Premium pack, clear origin, long-running." fix="No headline, no CTA, proof buried on pack." lesson="Put the seal and a route on the creative." />
</div>
</div>

<!--
The pack is the ad. The certification is the proof, but it is not legible and there is no ask.
-->""")

    write_slide("s14", base.frontmatter(
        "annex", eyebrow="Annex F · Method and sources",
        title="Three creatives, 54 parameters, one direction",
        foot="Pilot method. Full codebook and row-level evidence in the workbook.",
        back="2",
    ), """<div class="row grow" style="gap:16px; align-items:stretch">
<div class="grow" style="background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px">
<h3>What we read</h3>
<ul class="bullets">
<li>Three creatives: one exact-product ad per brand.</li>
<li>54 parameters: 29 business, 25 style.</li>
<li>Measured text, colour, faces and duration where the tools could measure them.</li>
<li>Public signals only: days running, versions, likes and comments.</li>
</ul>
</div>
<div class="grow" style="background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px">
<h3>What it can and cannot say</h3>
<ul class="bullets">
<li>A pilot sample: direction, not a market rule.</li>
<li>Two rivals, one creative each; no YouTube for Third Wave.</li>
<li>No Google Ads transparency for Third Wave.</li>
<li>Confidence: low. Use it to choose the next test, not to settle the category.</li>
</ul>
</div>
</div>

<table class="t" style="margin-top:10px"><tbody>
<tr><th>Creative</th><th>Brand</th><th>Format</th><th>Signal</th></tr>
<tr><td class="k">C0-1</td><td>Blue Tokai</td><td>Feed static</td><td>59 days, 3 versions</td></tr>
<tr><td class="k">C1-1</td><td>Third Wave</td><td>Page reel</td><td>10.56 s, organic</td></tr>
<tr><td class="k">C2-1</td><td>Araku</td><td>Feed static</td><td>94 days</td></tr>
</tbody></table>

<div class="band"><p><b>Confidence:</b> low. Read this as a hypothesis for the next test, not a category law.</p></div>

<!--
Say what the sample is and what it is not. The deck is a pilot; the next benchmark adds creatives per brand.
-->""")

    print(base.assemble(DECK))


if __name__ == "__main__":
    build()
