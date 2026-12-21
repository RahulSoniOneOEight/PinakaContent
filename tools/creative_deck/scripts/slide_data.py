#!/usr/bin/env python3
"""Print the facts one slide needs, already chosen and formatted, from deck-data.json.

Usage:
  python slide_data.py deck-data.json SLIDE [--creative ID] [--ads-dir public/ads]

SLIDE is one of: cover glance annotated-ad choices grid roadmap offer
                 facts scorecard fogg flags rivals profile-picks ad-profile

Every number a slide shows should come from this output (or from deck-data.json directly).
Selection rules live here so that two agents given the same sheets produce the same deck.
The slide skill decides wording within its limits; it never changes a number.
"""
import argparse, json, os, re, sys

GATES = ["Stop", "Get", "Trust", "Remember", "Act", "Fit"]
SHORT = {}


def sample_confidence(n_creatives, n_rivals):
    """Canonical rule lives in tools/v21_rules.py: a 3-ad pilot is Directional."""
    return "Directional" if (n_rivals < 3 or n_creatives < 6) else "Established"


def pct(v):
    return "–" if v is None else f"{round(v * 100)}%"


def pts(v):
    if v is None:
        return "–"
    n = round(v * 100)
    return "±0 pts" if n == 0 else f"{'+' if n > 0 else '−'}{abs(n)} pt{'s' if abs(n) != 1 else ''}"


def of(n, m):
    return f"{int(n)} of {int(m)}"


class Deck:
    def __init__(self, D, ads_dir=None):
        self.D = D; self.m = D["meta"]; self.focal = self.m["focal"]
        self.fids = self.m["focal_ids"]; self.rids = self.m["rival_ids"]
        self.ads_dir = ads_dir
        self.cre = {c["id"]: c for c in D["creatives"]}
        self.stage = {s["name"]: s for s in D["stages"]}
        self.flag = {f["flag"]: f for f in D["flags"]}

    # ---------- helpers ----------
    def img(self, cid):
        if not self.ads_dir:
            return f"/ads/{cid}.jpg"
        for ext in ("jpg", "jpeg", "png", "webp"):
            if os.path.exists(os.path.join(self.ads_dir, f"{cid}.{ext}")):
                return f"/ads/{cid}.{ext}"
        return None

    def scores(self, cid):
        return {SHORT.get(g, g): self.stage[g]["per_creative"].get(cid) for g in GATES if g in self.stage}

    def fixes(self, cid):
        return [f for f in self.D["fixlist"] if f["creative"] == cid]

    def fix(self, cid, pid):
        return next((f for f in self.fixes(cid) if f["id"] == pid), None)

    def label(self, cid, pid):
        return (self.D["matrix"].get(pid) or {}).get("values", {}).get(cid)

    def evidence(self, cid, pid):
        for e in self.D["evidence"]:
            if pid in [x.strip() for x in (e["v2_ids"] or "").split(",")]:
                return e["per_creative"].get(cid)
        return None

    def flag_line(self, f):
        """Flags are written as problems; report the positive share for rivals."""
        return {"flag": f["flag"], "focal_flagged": of(f["focal_n"], f["n_focal"]),
                "rivals_flagged": of(f["rival_n"], f["n_rival"]),
                "focal_do": of(f["n_focal"] - f["focal_n"], f["n_focal"]),
                "rivals_do": of(f["n_rival"] - f["rival_n"], f["n_rival"])}

    def land(self, param, option):
        for l in self.D.get("landscape", []):
            if l["param"] == param and l["option"] == option:
                return l
        return None

    # ---------- slides ----------
    def cover(self):
        g = self.glance()
        return {"client": self.focal, "n_focal": self.m["n_focal"], "n_rival": self.m["n_rival"],
                "rival_exact": self.m["rival_exact"],
                "confidence": sample_confidence(self.m["n_focal"] + self.m["n_rival"], self.m["n_rival"]),
                "trio": [c for c in g["cards"] if c["tone"] == "good"][:1] + [c for c in g["cards"] if c["tone"] == "bad"][:2],
                "hero_image_candidates": [c for c in self.fids if self.img(c)],
                "decisions_slide": "roadmap"}

    def glance(self):
        cards = []
        # 1-2: flags that hit every focal ad and that most rivals avoid
        for f in sorted(self.D["flags"], key=lambda f: (-(f["focal_n"] / f["n_focal"]), f["rival_n"])):
            if f["focal_n"] == f["n_focal"] and f["rival_n"] <= f["n_rival"] / 2:
                fl = self.flag_line(f)
                cards.append({"tone": "bad", "big": fl["focal_do"], "fact": f"{f['flag']}: {fl['focal_flagged']} {self.focal} ads; rivals that avoid it: {fl['rivals_do']}", "link": "a-flags", "label": "Red flags"})
        # worst stage gap
        worst = min((s for s in self.D["stages"] if s["name"] in GATES and s["gap"] is not None), key=lambda s: s["gap"])
        cards.append({"tone": "bad", "big": pct(worst["per_brand"].get(self.focal)), "fact": f"{worst['name']} stage: {pct(worst['per_brand'].get(self.focal))} of benchmark vs {pct(worst['rivals'])} for rivals ({pts(worst['gap'])})", "link": "a-scorecard", "label": "Scorecard"})
        # fogg weakest part
        fg = self.D.get("fogg")
        if fg:
            parts = {k: v["per_brand"].get(self.focal) for k, v in fg["parts"].items()}
            wk = min(parts, key=lambda k: parts[k] if parts[k] is not None else 9)
            cards.append({"tone": "bad", "big": pct(parts[wk]), "fact": f"Fogg: {wk} is the weakest part ({', '.join(f'{k} {pct(v)}' for k, v in parts.items())})", "link": "a-fogg", "label": "Fogg model"})
        # best stage gap = the good-news card
        best = max((s for s in self.D["stages"] if s["name"] in GATES and s["gap"] is not None), key=lambda s: s["gap"])
        cards.append({"tone": "good", "big": pts(best["gap"]), "fact": f"{best['name']} stage: {pct(best['per_brand'].get(self.focal))} vs {pct(best['rivals'])} for rivals", "link": "a-scorecard", "label": "Scorecard"})
        bad = [c for c in cards if c["tone"] == "bad"][:4]
        good = [c for c in cards if c["tone"] == "good"][:1]
        # Always ship five cards. If the strict gap rules produce fewer than four
        # gaps, fill the row with the next-best stages as additional strengths.
        if len(bad) + len(good) < 5:
            used = {c["fact"] for c in bad + good}
            for s in sorted(
                (s for s in self.D["stages"] if s["name"] in GATES and s["gap"] is not None),
                key=lambda s: -s["gap"],
            ):
                if len(bad) + len(good) >= 5:
                    break
                fact = f"{s['name']} stage: {pct(s['per_brand'].get(self.focal))} vs {pct(s['rivals'])} for rivals"
                if fact in used:
                    continue
                good.append({"tone": "good", "big": pts(s["gap"]), "fact": fact, "link": "a-scorecard", "label": "Scorecard"})
                used.add(fact)
        return {"cards": bad + good[: 5 - len(bad)], "basis": f"{self.m['n_focal']} {self.focal} ads and {self.m['n_rival']} rival ads"}

    def annotated_ad(self, cid=None):
        cands = [c for c in self.fids if self.img(c)] or self.fids
        if not cid:
            # the focal ad that shows the most of the deck's pattern: most High-impact Fix/Improve, then lowest Overall
            cid = max(cands, key=lambda c: (sum(1 for f in self.fixes(c) if f["status"] in ("Fix", "Improve") and f["impact"] == "High"), -(self.stage["Overall"]["per_creative"].get(c) or 0)))
        pts_ = []
        for f in sorted(self.fixes(cid), key=lambda f: ({"Fix": 0, "Improve": 1}.get(f["status"], 9), {"High": 0, "Med": 1, "Low": 2}.get(f["impact"], 3))):
            if f["status"] in ("Fix", "Improve"):
                pts_.append({"kind": "gap", "param": f["param"], "id": f["id"], "label": f["label"], "status": f["status"], "impact": f["impact"], "evidence": self.evidence(cid, f["id"])})
        strengths = [{"kind": "keep", "param": f["param"], "id": f["id"], "label": f["label"], "evidence": self.evidence(cid, f["id"])}
                     for f in self.fixes(cid) if f["status"] == "OK" and f["impact"] == "High"]
        c = self.cre[cid]
        return {"creative": cid, "brand": c["brand"], "format": c["format"], "placement": c["placement"], "link": c["link"], "image": self.img(cid),
                "gaps": pts_[:8], "strengths": strengths[:4], "rival_compare": [self.flag_line(f) for f in self.D["flags"] if f["per_creative"].get(cid)]}

    def choices(self):
        out = []
        for l in self.D.get("landscape", []):
            if l["play"] and l["play"].startswith("Foxtale-only".replace("Foxtale", self.focal)) or (l["play"] or "").endswith("-only"):
                out.append({"source": f"Landscape · {l['param']}", "kind": "focal_only", "fact": f"Only {self.focal} uses {l['param']} '{l['option']}' ({int(l['focal_n'] or 0)} of {self.m['n_focal']}; rivals 0)", "so_what": l["so_what"]})
            if l["play"] in ("Not observed", "Untapped") and l["param"] in ("Core promise", "Buying moment", "Hook tactic", "Messenger"):
                out.append({"source": f"Landscape · {l['param']}", "kind": "white_space",
                            "fact": f"No ad in this sample uses {l['param']} '{l['option']}'",
                            "so_what": "Hypothesis to test; no demand or opportunity is established"})
        for mo in self.D.get("moments", []):
            if mo["priority"] and ("observed" in mo["priority"].lower()
                                   or mo["priority"].startswith("Repeated")) and any(
                    (v or 0) > 0 for v in (mo.get("per_brand") or {}).values()):
                f_n = int((mo.get("per_brand") or {}).get(self.focal) or 0)
                r_n = sum(int(v or 0) for b, v in (mo.get("per_brand") or {}).items() if b != self.focal)
                out.append({"source": "Moments map (CEP)", "kind": "moment",
                            "fact": f"{mo['moment']}: observed in {f_n} of {self.m['n_focal']} focal and {r_n} of {self.m['n_rival']} rival ads; fit not assessed",
                            "so_what": mo["priority"]})
        for p in self.D.get("persuasion", []):
            fn = p["per_brand"].get(self.focal) or 0
            top = max(((b, v) for b, v in p["per_brand"].items() if b != self.focal), key=lambda x: x[1] or 0, default=(None, 0))
            if fn == 0 and (top[1] or 0) >= 2:
                out.append({"source": f"Persuasion levers · {p['principle']}", "kind": "lever_gap", "fact": f"{top[0]} uses {p['principle'].lower()} in {int(top[1])} ads; {self.focal} in 0", "so_what": p["rule"]})
        for a in self.D.get("brand_assets", []):
            if (a["focal_n"] or 0) > 0 and a["per_brand"] and all(
                    v == 0 for v in a["per_brand"].values()):
                out.append({"source": "Brand assets", "kind": "asset_test",
                            "fact": f"{a['asset']}: observed in {int(a['focal_n'])} {self.focal} ad(s), not observed in checked rivals",
                            "so_what": "Candidate cue; test unbranded recognition before scaling"})
        mix = self.D.get("mix", {})
        if mix:
            v = mix.get("Verdict", {}).get(self.focal)
            share = next((r.get(self.focal) for k, r in mix.items() if k.startswith("Brand-building share")), None)
            allv = mix.get("Verdict", {}).get("all")
            out.append({"source": "Brand vs sales mix", "kind": "park", "fact": f"Brand-building share: {pct(share)} of {self.focal} ads; verdict: {v} (whole set: {allv})", "so_what": "Usually a deliberate not-now card"})
        return {"candidates": out, "pick": "6 cards: up to 5 from different sources (one per source), plus the brand-mix card as 'park'"}

    def grid(self):
        acts = self.D.get("actions", [])
        q = {"double_down": [], "fix": [], "test": [], "stop": []}
        for a in sorted(acts, key=lambda a: -(a["ice"] or 0)):
            t = (a["type"] or "").lower()
            k = "double_down" if t in ("protect", "scale") else "fix" if t == "fix" else "test" if t == "test" else None
            if k:
                q[k].append({"n": a["n"], "action": a["action"], "why": a["why"], "applies": a["applies"], "ice": a["ice"], "effort": a["effort"]})
        for e in self.D.get("errc", []):
            if e["move"] == "ELIMINATE":
                q["stop"].append({"action": e["what"], "why": e["evidence"], "where": e["where"]})
        for f in self.D["flags"]:
            if f["focal_n"] and f["focal_n"] < f["n_focal"]:
                ads = [c for c in self.fids if f["per_creative"].get(c)]
                q["stop"].append({"action": f["flag"], "why": "flagged in " + ", ".join(ads), "where": "Scorecard C"})
        strengths = [p for p in self.D["params"] if (p["verdict"] or "").startswith("Ahead")]
        return {**q, "strengths_ahead": [{"param": p["name"], "focal": round(p["focal"], 2), "rivals": round(p["rivals"], 2)} for p in strengths], "pick": "3 items per box, highest ICE first"}

    def roadmap(self):
        acts = sorted(self.D.get("actions", []), key=lambda a: ({"Core 70%": 0, "Iterate 20%": 1, "Explore 10%": 2}.get(a["bucket"], 3), -(a["ice"] or 0)))
        phase = {"Core 70%": ("p", "Prove · W1–4"), "Iterate 20%": ("s", "Scale · W5–8"), "Explore 10%": ("c", "Compound · W9–12")}
        return {"phases": [{"label": "Prove · W1–4", "from": 1, "to": 4, "tone": "p"}, {"label": "Scale · W5–8", "from": 5, "to": 8, "tone": "s"}, {"label": "Compound · W9–12", "from": 9, "to": 12, "tone": "c"}],
                "actions": [{"n": a["n"], "bucket": a["bucket"], "tone": phase.get(a["bucket"], ("p", ""))[0], "action": a["action"], "kpi": a["kpi"], "type": a["type"], "effort": a["effort"], "owner": a["owner"]} for a in acts],
                "pick": "First row is always 'Check claims, rights and buy link' W1–2; then up to 8 actions, Core in W1–4, Iterate in W5–8, Explore in W9–12"}

    def offer(self):
        return {"n_params": len(self.D["matrix"]), "n_ads": len(self.D["creatives"]), "n_brands": len(self.m["brands"]),
                "n_actions": len(self.D.get("actions", [])), "n_insights": len(self.D.get("insights", []))}

    def facts(self):
        out = []
        for cid in self.fids:
            keep = [f for f in self.fixes(cid) if f["status"] == "OK" and f["impact"] == "High"]
            fx = sorted([f for f in self.fixes(cid) if f["status"] in ("Fix", "Improve")], key=lambda f: ({"Fix": 0, "Improve": 1}[f["status"]], {"High": 0, "Med": 1, "Low": 2}.get(f["impact"], 3)))
            c = self.cre[cid]
            out.append({"creative": cid, "title": f"{cid} · {c['placement'].split('(')[0].strip() if c['placement'] else c['format']}", "link": c["link"], "image": self.img(cid),
                        "scores": self.scores(cid), "keep_candidates": [f"{f['param']}: {f['label']}" for f in keep[:4]],
                        "fix_candidates": [f"{f['param']}: {f['label']}" for f in fx[:4]]})
        return {"ads": out}

    def scorecard(self):
        rows = []
        for s in self.D["stages"]:
            rows.append({"stage": s["name"], **{b: pct(s["per_brand"].get(b)) for b in self.m["brands"]}, "rivals": pct(s["rivals"]), "gap": pts(s["gap"]),
                         "gap_class": "hi" if (s["gap"] or 0) <= -0.05 else "ok" if (s["gap"] or 0) >= 0.05 else ""})
        groups = {}
        for p in self.D["params"]:
            v = (p["verdict"] or "").split(" — ")[0].split(",")[0]
            groups.setdefault(v, []).append(p["name"])
        return {"brands": self.m["brands"], "rows": rows, "verdict_groups": groups, "n_checks": len(self.D["params"])}

    def fogg(self):
        fg = self.D["fogg"]
        feeds = {}
        for c in fg["checks"]:
            feeds.setdefault(c["part"], []).append(c["check"])
        rows = []
        for part, v in fg["parts"].items():
            rows.append({"part": part, "fed_by": ", ".join(feeds.get(part, [])), **{b: pct(v["per_brand"].get(b)) for b in self.m["brands"]}})
        return {"brands": self.m["brands"], "rows": rows, "fix_first": {b: fg["fix_first"].get(b) for b in self.m["brands"]}}

    def flags(self):
        fl = sorted([f for f in self.D["flags"] if f["focal_n"] > 0], key=lambda f: (-f["focal_n"], f["rival_n"]))
        # Watch items: below-benchmark (score 1) checks that are not yet red flags —
        # backup content so this slide is never blank.
        watch = []
        for fix in self.D.get("fixlist", []):
            if fix.get("creative") in self.fids and fix.get("status") in ("Improve", "Fix"):
                watch.append({"param": fix.get("param"), "label": fix.get("label"),
                              "fix": (fix.get("fix") or "")})
        watch = watch[:4]
        return {"columns": self.fids, "rows": [{"flag": f["flag"], **{c: ("Yes" if f["per_creative"].get(c) else "–") for c in self.fids}, "rivals": of(f["rival_n"], f["n_rival"])} for f in fl],
                "dropped": [f["flag"] for f in self.D["flags"] if f["focal_n"] == 0],
                "watch": watch}

    def rivals(self):
        chips = []
        for f in self.D["flags"]:
            if f["focal_n"] == f["n_focal"] and f["rival_n"] < f["n_rival"] / 2:
                fl = self.flag_line(f); chips.append({"n": fl["rivals_do"], "text": f"avoid: {f['flag'].lower()}", "us": fl["focal_do"], "source": "Scorecard C"})
        for p in self.D.get("persuasion", []):
            fn = p["per_brand"].get(self.focal) or 0
            rn = sum(1 for c in self.rids if p["per_creative"].get(c))
            if fn == 0 and rn >= 3:
                chips.append({"n": of(rn, len(self.rids)), "text": f"use {p['principle'].lower()}", "us": "0", "source": "Persuasion levers"})
        for l in self.D.get("landscape", []):
            if (l["play"] or "").startswith("Category norm") and "missing" in (l["play"] or "").lower():
                chips.append({"n": of(l["rival_n"], l["rival_coded"]), "text": f"{l['param']}: {l['option']}", "us": str(int(l["focal_n"] or 0)), "source": "Landscape"})
        none = [l for l in self.D.get("landscape", []) if (l["focal_n"] or 0) == 0 and (l["rival_n"] or 0) == 0 and l["param"] in ("Urgency", "Funnel job")]
        picks = []
        for b in self.m["rivals"]:
            ids = [c for c in self.rids if self.cre[c]["brand"] == b and self.img(c)]
            if ids:
                picks.append(max(ids, key=lambda c: self.stage["Overall"]["per_creative"].get(c) or 0))
        exact = [c for c in self.rids if (self.cre[c]["match"] or "").lower().startswith("exact") and self.img(c) and c not in picks]
        return {"chips": chips, "nobody_does": [f"{l['param']}: {l['option']}" for l in none],
                "rival_cards": [{"creative": c, "brand": self.cre[c]["brand"], "link": self.cre[c]["link"], "image": self.img(c), "overall": pct(self.stage["Overall"]["per_creative"].get(c)),
                                 "buy_path": self.label(c, "ACT-03"), "trust": self.label(c, "TRU-01"), "hook": self.label(c, "STP-03"), "offer": self.label(c, "ACT-01")} for c in (picks + exact)[:4]],
                "confidence_note": f"{self.m['rival_exact']} of {self.m['n_rival']} rival ads are exact product matches"}

    def profile_picks(self):
        """Four ads for Annexes 3–6, by the rules in cd-a3-ad-profile."""
        ov = lambda c: self.stage["Overall"]["per_creative"].get(c) or 0
        st = lambda c, g: self.stage[g]["per_creative"].get(c) or 0
        nfix = lambda c: sum(1 for f in self.fixes(c) if f["status"] == "Fix")
        vid = lambda c: (self.cre[c]["format"] or "").lower() == "video"
        has = lambda c: self.img(c) is not None
        slide3 = self.annotated_ad()["creative"]
        f = [c for c in self.fids if has(c)]
        nflag = lambda c: sum(1 for x in self.D["flags"] if x["per_creative"].get(c))
        a = max(f, key=lambda c: (st(c, "Stop"), nflag(c), vid(c)))
        rest = [c for c in f if c != a and c != slide3] or [c for c in f if c != a]
        b = max(rest, key=lambda c: (nfix(c), -ov(c))) if rest else None
        r = [c for c in self.rids if has(c)]
        exact = [c for c in r if (self.cre[c]["match"] or "").lower().startswith("exact")] or r
        ra = max(exact, key=lambda c: (vid(c), ov(c)))
        hook = {self.label(c, "STP-03") for c in self.fids}
        same = [c for c in r if c != ra and self.label(c, "STP-03") in hook] or [c for c in r if c != ra]
        rb = max(same, key=lambda c: (st(c, "Act"), ov(c)))
        return {"annex_3": a, "annex_4": b, "annex_5": ra, "annex_6": rb,
                "why": {"annex_3": "focal, best Stop score; tie → most red flags", "annex_4": "focal, most Fix checks (not the slide-3 ad)",
                        "annex_5": "exact-match rival, video preferred, best Overall", "annex_6": "rival sharing our hook tactic, best Act"}}

    def ad_profile(self, cid):
        rows = [("Hook", "STP-02", "STP-01"), ("Promise", "GET-01", "STR-04"), ("Proof", "TRU-01", "TRU-01"), ("Pack", "REM-03", "GET-04"),
                ("Ask", "ACT-04", "ACT-04"), ("Buy route", "ACT-03", "ACT-03"), ("Sound-off", "GET-06", "GET-06"), ("Brand", "REM-02", "REM-02")]
        out = []
        for k, score_id, label_id in rows:
            f = self.fix(cid, score_id)
            sc = f["score"] if f else None
            tone, word = ("t", "n/a") if sc is None else ("g", "Strong") if sc >= 2 else ("m", "Partial") if sc >= 1 else ("b", "Gap")
            out.append({"k": k, "label": self.label(cid, label_id), "score_label": f["label"] if f else None, "score": sc, "tone": tone[-1] if tone != "t" else "m", "s": word,
                        "evidence": self.evidence(cid, score_id), "fix": (f or {}).get("fix")})
        c = self.cre[cid]
        return {"creative": cid, "brand": c["brand"], "focal": c["brand"] == self.focal, "format": c["format"], "placement": c["placement"], "match": c["match"],
                "duration": self.label(cid, "FIT-04"), "audience": self.label(cid, "STR-12"), "link": c["link"], "image": self.img(cid),
                "rows": out, "scores": self.scores(cid), "overall": pct(self.stage["Overall"]["per_creative"].get(cid)),
                "flags": [f["flag"] for f in self.D["flags"] if f["per_creative"].get(cid)],
                "only_in_set": [i["text"] for i in self.D.get("insights", []) if i["kind"] == "focal_only" and cid in (i["ads"] or "")]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data"); ap.add_argument("slide")
    ap.add_argument("--creative"); ap.add_argument("--ads-dir")
    a = ap.parse_args()
    d = Deck(json.load(open(a.data)), a.ads_dir)
    fn = {"cover": d.cover, "glance": d.glance, "annotated-ad": lambda: d.annotated_ad(a.creative), "choices": d.choices, "grid": d.grid,
          "roadmap": d.roadmap, "offer": d.offer, "facts": d.facts, "scorecard": d.scorecard, "fogg": d.fogg, "flags": d.flags,
          "rivals": d.rivals, "profile-picks": d.profile_picks, "ad-profile": lambda: d.ad_profile(a.creative)}.get(a.slide)
    if not fn:
        sys.exit(f"unknown slide '{a.slide}'")
    if a.slide == "ad-profile" and not a.creative:
        sys.exit("ad-profile needs --creative ID")
    print(json.dumps(fn(), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
