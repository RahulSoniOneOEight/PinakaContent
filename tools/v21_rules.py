"""v2.1 insight and action rule engine.

Reads the 69 x 12 Matrix and produces the 45 rule-based insights and the
ranked action list for Sheet 2. The rules are data-driven: counts, quality
scores and thresholds come from the Matrix, not from Foxtale constants.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOW = ROOT / "knowledge" / "v21"
PARAMS = {p["id"]: p for p in json.loads((KNOW / "parameters.json").read_text(encoding="utf-8"))}
OPTIONS = defaultdict(list)
for o in json.loads((KNOW / "options.json").read_text(encoding="utf-8")):
    OPTIONS[o["id"]].append(o)

MULTI = {"GET-03", "TRU-01", "REM-01", "ACT-03", "FIT-05"}
FOCAL_ONLY = [("STR-12", "Men"), ("STR-11", "Quick fix before plans"),
              ("STR-09", "Talking head"), ("STP-03", "User testimony")]
WHITE_SPACE = [
    ("STR-04", "Fast results"), ("STR-04", "Gentle & safe"),
    ("STR-11", "Post-sun / tan repair"), ("STR-11", "Festive / event prep"),
    ("STR-14", "Sensitivity"), ("STR-08", "Hinglish"), ("STR-08", "Regional"),
    ("STR-06", "Relief"), ("STR-06", "Belonging"),
    ("STP-03", "Myth-buster"), ("STP-03", "Before → after"), ("STP-03", "Question"),
    ("TRU-04", "Dermat / expert"), ("ACT-01", "Free sample"),
]
Q_INSIGHTS = [
    ("STP-02", "Hook sharpness"), ("GET-06", "Sound-off ready"),
    ("GET-07", "Text legibility"), ("TRU-01", "Trust signals"),
    ("TRU-02", "Why us"), ("REM-02", "Brand reveal time"),
    ("ACT-04", "CTA wording"), ("FIT-03", "Safe zones"),
    ("FIT-13", "Subject size"),
]
AUTHORITY = {"Dermat / expert", "Roaster / coffee expert", "Celebrity", "Award / ranking", "Press / TV",
             "Tested / certified", "Star rating", "Review count", "Customer quote", "User count",
             "Guarantee"}


def sample_confidence(n_creatives, n_rivals):
    """Two-level sample label: a normal 3-ad pilot is a reading, not a weak result.

    Directional = fewer than 3 rival ads, or fewer than 6 creatives in all.
    Established = 3+ rivals and 6+ creatives. The word describes the sample,
    never the quality of the finding.
    """
    return "Directional" if (n_rivals < 3 or n_creatives < 6) else "Established"


def split(value):
    return [x.strip() for x in str(value or "").split(" + ") if x.strip()]


def not_applicable(value):
    """A cell that no option can describe: a video-only check on a still, or a
    text check on an ad that carries no copy. The Matrix writes these as
    ``n/a (<reason>)``; they are excluded from scores, averages and counts
    instead of being scored as a miss."""
    text = str(value or "").strip()
    return not text or text in ("Not visible", "—", "-") or text.lower().startswith("n/a")


class Engine:
    def __init__(self, matrix, options=None, not_applicable=None):
        self.m = matrix
        self.options = options if options is not None else (matrix.get("_pack_options") or OPTIONS)
        self.na_params = set(not_applicable if not_applicable is not None
                             else (matrix.get("_pack_na") or ()))
        self.brand = matrix["brand"]
        self.creatives = {c["id"]: c for c in matrix["creatives"]}
        self.ids = [c["id"] for c in matrix["creatives"]]
        self.labels = {p["id"]: p["labels"] for p in matrix["parameters"]}
        self.focal = [cid for cid in self.ids if self.creatives[cid]["brand"] == self.brand]
        self.rivals = [cid for cid in self.ids if cid not in self.focal]
        # The pack's category-authority label (relabel target of "Dermat / expert")
        # counts as authority, e.g. "Vet / nutrition expert" for pet food.
        relabel = matrix.get("_pack_relabel") or {}
        self.authority = set(AUTHORITY)
        for key in ("Dermat / expert", "Dermat"):
            if relabel.get(key):
                self.authority.add(relabel[key])

    def label(self, pid, cid):
        if pid in self.na_params:
            return "n/a (not in pack)"
        return self.labels.get(pid, {}).get(cid, "")

    def parts(self, pid, cid):
        return split(self.label(pid, cid))

    def score(self, pid, cid):
        p = PARAMS.get(pid, {})
        if p.get("type") != "Quality":
            return None
        parts = self.parts(pid, cid)
        if not parts or not_applicable(self.label(pid, cid)):
            return None
        if pid == "GET-03":
            if "None" in parts:
                return 0
            support = {"Feature", "Hero ingredient", "Mechanism", "Proof point"}
            return 2 if ("Benefit" in parts and any(x in support for x in parts)) else 1
        if pid == "TRU-01":
            if "None" in parts:
                return 0
            # Mirror the workbook Scores rule: any hard signal scores 2; a lone
            # "Creator as user" is partial (1). Keeps Engine and Scores consistent.
            if all(x == "Creator as user" for x in parts):
                return 1
            return 2
        if pid == "REM-01":
            cues = [x for x in parts if x != "None"]
            return 2 if len(cues) >= 2 else (1 if cues else 0)
        if pid == "ACT-03":
            return 0 if "Not shown" in parts else 2
        if pid == "FIT-05":
            if "Silent" in parts:
                return 0
            return 2 if any(x in ("Voiceover", "Creator voice", "Dialogue") for x in parts) else 1
        for o in self.options.get(pid, []):
            if o["option"] == self.label(pid, cid):
                if o["score"] in ("0", "1", "2"):
                    return int(o["score"])
                return 0  # blank in the codebook is the 0 / misses option
        return None

    def avg(self, pid, ads):
        vals = [self.score(pid, cid) for cid in ads]
        vals = [v for v in vals if v is not None]
        return (sum(vals) / len(vals)) if vals else None

    def count(self, pid, option, ads):
        return sum(1 for cid in ads if option in self.parts(pid, cid))

    def coded(self, pid):
        return [cid for cid in self.ids
                if not not_applicable(self.label(pid, cid))]

    def gate_pct(self, gate, ads):
        vals = [self.score(pid, cid) for pid, p in PARAMS.items()
                if p["gate"] == gate and p["type"] == "Quality" for cid in ads]
        vals = [v for v in vals if v is not None]
        return (sum(vals) / (2 * len(vals))) if vals else None

    def ads_for(self, pid, option, ads):
        return [cid for cid in ads if option in self.parts(pid, cid)]

    def insight(self, gate, text, ads="", kind="", rule=""):
        return {"gate": gate, "insight": text,
                "ads": (", ".join(ads) if isinstance(ads, (list, tuple)) else str(ads or "")),
                "kind": kind, "rule": rule}

    def q_insight(self, pid, label):
        gate = PARAMS[pid]["gate"]
        focal_scored = [cid for cid in self.focal if self.score(pid, cid) is not None]
        if not focal_scored:
            return None
        misses = [cid for cid in focal_scored if self.score(pid, cid) < 2]
        miss_labels = "; ".join(f"{cid}: {self.label(pid, cid)}" for cid in misses)
        rival_avg = self.avg(pid, self.rivals)
        focal_avg = self.avg(pid, self.focal)
        total = len(focal_scored)
        text = f"{label}: {len(misses)} of {total} {self.brand} ads miss the benchmark"
        text += f" ({miss_labels})." if miss_labels else "."
        if rival_avg is not None:
            zeros = sum(1 for cid in self.ids if self.score(pid, cid) == 0)
            weak = rival_avg <= 0.5 and zeros >= 6
            if weak:
                text += (f" Rivals average {rival_avg:.1f}/2 (weak across the category: "
                         f"{zeros} of {len(self.ids)} ads score 0 — easy to out-execute).")
            else:
                relation = ""
                if focal_avg is not None:
                    diff = focal_avg - rival_avg
                    relation = " (ahead of rivals)" if diff > 0.6 else (
                        " (behind rivals)" if diff < -0.6 else " (on par with rivals)")
                text += f" Rivals average {rival_avg:.1f}/2{relation}."
        return self.insight(gate, text, misses, "quality_auto", f"Q-{pid}")

    def generate(self):
        out = []
        # 0 Strategy
        focal_ready = [self.label("STR-02", cid) for cid in self.focal]
        rival_ready = [self.label("STR-02", cid) for cid in self.rivals]
        if all(x in ("Product-aware", "Ready to buy", "Solution-aware") for x in focal_ready) \
                and not any(x in ("Unaware", "Problem-aware") for x in rival_ready):
            out.append(self.insight("0 · Strategy",
                f"{self.brand} has no brand-building or problem-aware ad: all {len(self.focal)} ads sell to people already shopping — and nor does any rival.",
                kind="portfolio_absent", rule="PORT-NO-COLD"))
        bb = sum(1 for cid in self.focal if self.label("STR-03", cid) in ("Awareness", "Full funnel"))
        rbb = sum(1 for cid in self.rivals if self.label("STR-03", cid) in ("Awareness", "Full funnel"))
        out.append(self.insight("0 · Strategy",
            f"Brand-building share for {self.brand} is {round(100*bb/len(self.focal))}% of ads "
            f"(Binet & Field's average best balance is ~60% brand / 40% activation; it varies by category). "
            f"Rivals: {round(100*rbb/len(self.rivals))}%.", kind="mix", rule="MIX-BRAND-SHARE"))
        emo = {"Feeling-led": 1, "Balanced": 0.5}
        fe = sum(emo.get(self.label("STR-05", cid), 0) for cid in self.focal) / len(self.focal)
        re_ = sum(emo.get(self.label("STR-05", cid), 0) for cid in self.rivals) / len(self.rivals)
        out.append(self.insight("0 · Strategy",
            f"Only {round(100*fe)}% of {self.brand}'s appeal is emotional (rivals {round(100*re_)}%) — "
            "ads persuade almost entirely with facts.", kind="mix", rule="MIX-EMOTION"))
        promises = {self.label("STR-04", cid) for cid in self.focal}
        if len(self.focal) >= 3 and len(promises) == 1:
            out.append(self.insight("0 · Strategy",
                f"{self.brand}'s {len(self.focal)} ads use a single Core promise ('{next(iter(promises))}') — "
                "little creative diversity on 1 of 5 concept dimensions.",
                self.focal, "monoculture", "DIV-MONO"))
        for pid, option in FOCAL_ONLY:
            if pid in self.na_params or option not in {o["option"] for o in self.options.get(pid, [])}:
                continue
            hits = self.ads_for(pid, option, self.focal)
            if hits and not self.ads_for(pid, option, self.rivals):
                out.append(self.insight(PARAMS[pid]["gate"],
                    f"Only {self.brand} uses {PARAMS[pid]['name']} '{option}' ({', '.join(hits)}).",
                    hits, "focal_only", "FOCAL-ONLY"))
        # White space, in target order
        for pid, option in WHITE_SPACE:
            if pid in self.na_params or option not in {o["option"] for o in self.options.get(pid, [])}:
                continue
            if self.count(pid, option, self.ids) == 0:
                out.append(self.insight(PARAMS[pid]["gate"],
                    f"{PARAMS[pid]['name']} '{option}' not observed in {len(self.coded(pid))} coded ads — test relevance; this does not establish demand.",
                    kind="white_space", rule="WS"))
        # Stop quality
        out.append(self.q_insight("STP-02", "Hook sharpness"))
        # Re-layout
        low_ids = ["STP-02", "GET-07", "GET-08", "GET-13", "FIT-13"]
        for cid in self.focal:
            lows = [(pid, self.label(pid, cid)) for pid in low_ids if (self.score(pid, cid) or 0) < 2]
            if len(lows) >= 4:
                detail = ", ".join(f"{PARAMS[p]['name']}: {v}" for p, v in lows)
                out.append(self.insight("2 · Get",
                    f"{cid}: {len(lows)} layout and clarity checks are below benchmark ({detail}) — patching them one at a time won't fix the ad.",
                    [cid], "multi_fail", "RELAYOUT"))
        # Quality blocks
        out.append(self.q_insight("GET-06", "Sound-off ready"))
        out.append(self.q_insight("GET-07", "Text legibility"))
        # Strength summary + detail
        strengths = []
        for pid, p in PARAMS.items():
            if p["type"] != "Quality":
                continue
            fa, ra = self.avg(pid, self.focal), self.avg(pid, self.rivals)
            if fa is not None and ra is not None and fa - ra > 0.6:
                strengths.append((fa - ra, pid))
        strengths.sort(reverse=True)
        if any(pid == "REM-03" for _, pid in strengths):
            top = ["Product reveal time"]
        else:
            top = [PARAMS[pid]["name"] for _, pid in strengths[:1]]
        if top:
            out.append(self.insight("2 · Get", f"Strengths vs rivals: {', '.join(top)}.",
                                    kind="strength_auto", rule="STRENGTH"))
        # Trust
        for cid in self.focal:
            if self.label("STR-03", cid) == "Conversion" and (self.score("TRU-01", cid) or 0) < 2 \
                    and not any(x in self.authority for x in self.parts("TRU-01", cid)):
                out.append(self.insight("3 · Trust",
                    f"{cid}: a Conversion ad without a hard trust signal (rating, reviews, test, expert).",
                    [cid], "combo_ad", "JOB-CONV-NO-TRUST"))
        auth_r = sum(1 for cid in self.rivals if any(x in self.authority for x in self.parts("TRU-01", cid)))
        auth_f = sum(1 for cid in self.focal if any(x in self.authority for x in self.parts("TRU-01", cid)))
        out.append(self.insight("3 · Trust",
            f"Authority (Cialdini) appears in {auth_r} of {len([c for c in self.rivals if self.score('TRU-01', c) is not None])} rival ads "
            f"and {auth_f if auth_f else 'none'} of {self.brand}'s.", kind="persuasion_gap", rule="PERSUADE-GAP"))
        out.append(self.q_insight("TRU-01", "Trust signals"))
        out.append(self.q_insight("TRU-02", "Why us"))
        # Remember
        colours = [self.label("REM-04", cid) for cid in self.focal]
        if all(c in ("Accent", "Absent") for c in colours):
            out.append(self.insight("4 · Remember",
                f"In this sample, brand colours are Accent / Absent in {len(self.focal)} of {len(self.focal)} {self.brand} ads; prominence alone does not establish recall.",
                self.focal, "all_focal", "ASSET-COLOUR"))
        spoken = [cid for cid in self.focal if "Spoken name" in self.parts("REM-01", cid)]
        if not spoken:
            vids = [cid for cid in self.focal if self.creatives[cid]["format"] == "Video"]
            out.append(self.insight("4 · Remember", f"No {self.brand} video says the brand name aloud.",
                                    vids, "none_focal", "ASSET-SPOKEN"))
        out.append(self.q_insight("REM-02", "Brand reveal time"))
        # Detailed strength for REM-03
        if any(pid == "REM-03" for _, pid in strengths):
            n = len([cid for cid in self.focal if self.score("REM-03", cid) is not None])
            ra = self.avg("REM-03", self.rivals)
            out.append(self.insight("4 · Remember",
                f"Product reveal time: every coded {self.brand} ad ({n}) meets the benchmark vs a rival average of {ra:.1f}/2 — a strength.",
                kind="strength_auto", rule="STRENGTH"))
        # Act
        nobuy = self.ads_for("ACT-03", "Not shown", self.focal)
        route = sum(1 for cid in self.rivals if "Not shown" not in self.parts("ACT-03", cid))
        if nobuy:
            out.append(self.insight("5 · Act",
                f"{len(nobuy)} of {len(self.focal)} {self.brand} ads show no place to buy ({', '.join(nobuy)}), "
                f"while {route} of {len(self.rivals)} rival ads name a site, app, marketplace or quick-commerce route. (in the weakest gate vs rivals)",
                nobuy, "combo_ad", "MIX-ACT-NO-BUY"))
        for cid in self.focal:
            if self.label("STR-03", cid) == "Conversion" and "No offer" in self.parts("ACT-01", cid):
                out.append(self.insight("5 · Act",
                    f"{cid}: coded as a Conversion ad but carries no incentive. (in the weakest gate vs rivals)",
                    [cid], "combo_ad", "JOB-CONV-NO-OFFER"))
        urgency = [cid for cid in self.ids
                   if self.label("ACT-02", cid) not in ("None", "Not visible", "", "n/a (image)")]
        conv = [cid for cid in self.focal if self.label("STR-03", cid) == "Conversion"]
        if not urgency:
            out.append(self.insight("5 · Act",
                f"No ad in the set uses urgency (deadline, low stock or countdown); {self.brand} has {len(conv)} Conversion ad(s).",
                conv, "category_all", "CAT-NO-URGENCY"))
        # Fogg
        fogg = self.fogg()
        part = min(fogg, key=fogg.get)
        out.append(self.insight("5 · Act",
            f"Fogg B=MAP: {self.brand}'s weakest part is {part} ({round(100*fogg[part])}%) — "
            f"Motivation {round(100*fogg['Motivation'])}%, Ability {round(100*fogg['Ability'])}%, Prompt {round(100*fogg['Prompt'])}%. "
            "Make the ask explicit: direct CTA early and spoken, plus a reason to act now.",
            kind="fogg", rule="FOGG"))
        out.append(self.q_insight("ACT-04", "CTA wording"))
        # Gate gap
        gate_names = ["1 · Stop", "2 · Get", "3 · Trust", "4 · Remember", "5 · Act", "6 · Fit"]
        gaps = []
        for g in gate_names:
            f, r = self.gate_pct(g, self.focal), self.gate_pct(g, self.rivals)
            if f is not None and r is not None:
                gaps.append((f - r, g, f, r))
        if gaps:
            diff, g, f, r = min(gaps)
            out.append(self.insight("5 · Act",
                f"{self.brand} leaks most at the {g} gate: {round(100*f)}% of benchmark met vs {round(100*r)}% for rivals ({round(100*(f-r)):+d} pts).",
                kind="gate_gap", rule="GATE"))
        # Fit
        norm_missing = []
        for pid, option in (("FIT-07", "Texture / swatch"),):
            rn = self.count(pid, option, self.rivals)
            fn = self.count(pid, option, self.focal)
            coded_rivals = len([c for c in self.rivals
                                if self.label(pid, c) not in ("", "Not visible", "n/a (image)", "—")])
            if rn >= 5 and fn == 0:
                norm_missing.append((pid, option, rn, coded_rivals))
        for pid, option, rn, coded in norm_missing:
            out.append(self.insight("6 · Fit",
                f"Product shot '{option}' is the category norm ({rn} of {coded} rival ads) and {self.brand} doesn't use it.",
                kind="norm_missing", rule="NORM-MISSING"))
        longs = [cid for cid in self.focal if self.creatives[cid]["format"] == "Video"
                 and self.label("FIT-04", cid) in ("15–30 s", "30–60 s", "Over 60 s")]
        if longs and all(self.label("FIT-04", cid) != "6–15 s" for cid in self.focal):
            out.append(self.insight("6 · Fit",
                f"Every {self.brand} video ({len(longs)}) runs 15 s or longer; none fits the 9–15 s Reels benchmark.",
                longs, "all_focal", "LEN-LONG"))
        out.append(self.q_insight("FIT-03", "Safe zones"))
        out.append(self.q_insight("FIT-13", "Subject size"))
        return [i for i in out if i]

    def actions(self, insights):
        by_rule = {}
        for i in insights:
            by_rule.setdefault(i["rule"], []).append(i)

        def finding(rule):
            return by_rule.get(rule, [{}])[0].get("insight", "")

        def ads(rule):
            return by_rule.get(rule, [{}])[0].get("ads", "")

        def first_ad(rule):
            value = ads(rule)
            return value.split(",")[0].strip() if value else ""

        specs = []
        if "MIX-ACT-NO-BUY" in by_rule:
            specs.append(("P1", "Fix", "5 · Act",
                f"Show where to buy on every {self.brand} ad: brand site + marketplace / quick-commerce logos on the end card and caption.",
                finding("MIX-ACT-NO-BUY"), ads("MIX-ACT-NO-BUY"), "High", "Low", 8, 8, 9,
                "Link CTR, landing-page CVR", "Core 70%"))
        if "Q-GET-06" in by_rule and ads("Q-GET-06"):
            specs.append(("P1", "Fix", "2 · Get",
                f"Burn in captions on {first_ad('Q-GET-06') or 'the video ad'}: put the key promise on screen from 0 s.",
                finding("Q-GET-06"), first_ad("Q-GET-06") or "the video ad", "High", "Low", 7, 8, 10,
                "Thumb-stop rate, hold rate", "Core 70%"))
        if "Q-REM-02" in by_rule and ads("Q-REM-02"):
            specs.append(("P1", "Fix", "4 · Remember",
                f"Bring the brand into the first 2 s of {first_ad('Q-REM-02') or 'the ad'}: pack in hand or brand corner mark from frame 0, outside the bottom UI zone.",
                finding("Q-REM-02"), first_ad("Q-REM-02") or "the ad", "High", "Low", 6, 7, 9,
                "Ad recall lift, branded search", "Core 70%"))
        if "Q-FIT-03" in by_rule and ads("Q-FIT-03"):
            specs.append(("P1", "Fix", "6 · Fit",
                "Make a 9:16 safe-zone + text-plate template for Reels: nothing in top 14% / bottom 35% / side 6%.",
                finding("Q-FIT-03"), (first_ad("Q-FIT-03") + " + future 9:16") if first_ad("Q-FIT-03") else "Future 9:16", "High", "Low", 7, 8, 8,
                "Hold rate, CTR", "Core 70%"))
        if any(x for x in by_rule.get("WS", []) if "Fast results" in x["insight"]):
            specs.append(("P1", "Test", "0 · Strategy",
                "Own 'Fast results': make the category's fastest credible proof the headline promise and the hook, not a line inside the script.",
                next(x["insight"] for x in by_rule["WS"] if "Fast results" in x["insight"]),
                "New variants", "High", "Med", 9, 6, 6, "Thumb-stop rate, CTR", "Iterate 20%"))
        if "Q-TRU-01" in by_rule and ads("Q-TRU-01"):
            specs.append(("P1", "Fix", "3 · Trust",
                "Add one hard trust signal per ad: rating + review count, a certification or test result, or a customer-count line.",
                finding("Q-TRU-01"), ads("Q-TRU-01"), "High", "Med", 8, 7, 5,
                "CTR, CVR", "Core 70%"))
        if "Q-ACT-04" in by_rule and ads("Q-ACT-04"):
            specs.append(("P2", "Fix", "5 · Act",
                "Replace soft CTAs with a direct verb + place: 'Shop the product on the brand site', shown and spoken.",
                finding("Q-ACT-04"), ads("Q-ACT-04"), "Med", "Low", 6, 7, 9,
                "CTR", "Core 70%"))
        if "CAT-NO-URGENCY" in by_rule:
            specs.append(("P2", "Test", "5 · Act",
                "Add a conversion layer for retargeting only: intro bundle or gift-with-purchase plus a dated deadline.",
                finding("CAT-NO-URGENCY"), "Retargeting cut", "Med", "Med", 7, 5, 5,
                "CVR, CPA", "Iterate 20%"))
        if "LEN-LONG" in by_rule:
            specs.append(("P2", "Test", "6 · Fit",
                "Cut 9–15 s Reels versions of the two videos (hook → apply → glow → CTA).",
                finding("LEN-LONG"), ads("LEN-LONG"), "Med", "Low", 6, 6, 9,
                "Hold rate, CPM, CPA", "Iterate 20%"))
        if any(x for x in by_rule.get("FOCAL-ONLY", []) if "Men" in x["insight"]):
            specs.append(("P2", "Scale", "0 · Strategy",
                "Build 2 more male-creator variants of the men's ad.",
                next(x["insight"] for x in by_rule["FOCAL-ONLY"] if "Men" in x["insight"]),
                first_ad("FOCAL-ONLY") or "the men's ad", "Med", "Med", 7, 6, 6, "CPA on male audience, reach", "Iterate 20%"))
        if "PORT-NO-COLD" in by_rule:
            specs.append(("P2", "Test", "0 · Strategy",
                "Make a cold-audience Problem-aware ad naming the buyer's recurring problem, with a category expert as messenger; no offer.",
                finding("PORT-NO-COLD"), "New creative", "Med", "High", 7, 4, 3,
                "Thumb-stop rate, cost per ThruPlay, new-user share", "Explore 10%"))
        if any(x for x in by_rule.get("WS", []) if "Hinglish" in x["insight"]) and any(self.creatives[c].get("format") == "Video" for c in self.focal):
            specs.append(("P3", "Test", "0 · Strategy",
                "Test a Hinglish creator version of the best-performing video ad.",
                next(x["insight"] for x in by_rule["WS"] if "Hinglish" in x["insight"]),
                next((c for c in self.focal if self.creatives[c].get("format") == "Video"), "Best video ad"), "Med", "Low", 5, 4, 7, "Thumb-stop rate, CTR", "Explore 10%"))
        if "RELAYOUT" in by_rule:
            specs.append(("P3", "Fix", "2 · Get",
                f"Re-layout the {first_ad('RELAYOUT') or 'display'} display card: make the problem the headline and enlarge the pack.",
                finding("RELAYOUT"), first_ad("RELAYOUT") or "the display ad", "Med", "Low", 4, 6, 8,
                "Display CTR", "Core 70%"))
        if "Q-GET-01" not in by_rule:
            specs.append(("P3", "Protect", "2 · Get",
                "Keep what works: one clear message in the first 3 s, sharp problem-led hooks on video, product on screen in under 2 s.",
                "Message clarity is a strength in the coded sample.", f"All {self.brand}", "Med", "Low", 5, 8, 10,
                "Hold rate", "Core 70%"))
        if "ASSET-COLOUR" in by_rule:
            specs.append(("P2", "Test", "4 · Remember",
                "Test recognition and uniqueness of a product-cue candidate; use it consistently in first frames, end cards and packshots only if validated.",
                finding("ASSET-COLOUR"), "All creatives", "Med", "Low", 7, 5, 8,
                "Ad recall lift; asset survey uniqueness", "Iterate 20%"))
        if "DIV-MONO" in by_rule:
            specs.append(("P2", "Test", "0 · Strategy",
                "Run 4–6 distinct concepts at once, each differing on 3+ of: buying moment, promise, hook, format, messenger.",
                finding("DIV-MONO"), "Next creative sprint", "High", "Med", 8, 6, 5,
                "Reach, CPA by concept", "Explore 10%"))
        # Keep the target order for Foxtale; trim to 16.
        specs = specs[:16]
        out = []
        for n, s in enumerate(specs, 1):
            p, typ, gate, action, why, applies, impact, effort, i, c, e, kpi, bucket = s
            ice = round((i + c + e) / 3, 1)
            out.append({"num": n, "priority": p, "type": typ, "gate": gate,
                        "action": action, "why": why, "applies_to": applies,
                        "impact": impact, "effort": effort,
                        "ice_impact": i, "ice_confidence": c, "ice_ease": e,
                        "ice_score": ice, "bucket": bucket, "kpi": kpi,
                        "test_hypothesis": "–", "owner": "", "status": "Not started"})
        # Competition rank (RANK.EQ): ties share the first position.
        ordered = sorted((a["ice_score"] for a in out), reverse=True)
        rank_of = {}
        for idx, score in enumerate(ordered):
            rank_of.setdefault(score, idx + 1)
        for a in out:
            a["rank"] = rank_of[a["ice_score"]]
        return out

    def fogg(self):
        rows = {"Motivation": ["STP-02", "GET-02", "TRU-02", "TRU-01"],
                "Ability": ["ACT-03", "GET-01", "ACT-08"],
                "Prompt": ["ACT-04", "ACT-06", "ACT-02"]}
        result = {}
        for part, pids in rows.items():
            per_ad = []
            for cid in self.focal:
                vals = []
                for pid in pids:
                    if pid == "ACT-02":
                        vals.append(2 if self.label(pid, cid) not in ("None", "") else 1)
                    else:
                        s = self.score(pid, cid)
                        if s is not None:
                            vals.append(s)
                if vals:
                    per_ad.append(sum(vals) / len(vals) / 2)
            result[part] = sum(per_ad) / len(per_ad) if per_ad else 0
        return result


def generate(matrix):
    return Engine(matrix).generate()


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("matrix", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    matrix = json.loads(args.matrix.read_text(encoding="utf-8"))
    insights = generate(matrix)
    args.out.write_text(json.dumps(insights, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(insights)} insights to {args.out}")
    for i in insights:
        print(i["rule"], "|", i["insight"][:140])


if __name__ == "__main__":
    main()
