#!/usr/bin/env python3
"""Read Sheet 1 (Parameters and Scores) and Sheet 2 (Insights and Strategy)
and write one deck-data.json that every slide skill reads.

Usage:
  python extract.py SHEET1.xlsx SHEET2.xlsx --out deck-data.json [--focal "Brand"]

The focal brand defaults to the brand of the first creative in Sheet 1 › Creatives.
Columns are found by header text, never by fixed letters, so a new brand set works.
Numbers are kept raw (0–1 shares); slide skills format them.
"""
import argparse, json, re, sys
import openpyxl


def load(path):
    return (openpyxl.load_workbook(path, data_only=True),
            openpyxl.load_workbook(path, data_only=False))


def rows(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]


def clean(v):
    if v is None:
        return None
    if isinstance(v, str):
        v = v.strip()
        if v in ("", "–", "-"):
            return None
    return v


def num(v):
    v = clean(v)
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def find_row(rs, first, start=0):
    """Index of the first row at/after start whose first non-empty cell == first."""
    for i in range(start, len(rs)):
        cells = [c for c in rs[i] if c not in (None, "")]
        if cells and str(cells[0]).strip() == first:
            return i
    return None


def header_map(row):
    return {str(c).strip(): j for j, c in enumerate(row) if c not in (None, "")}


def col(h, *names, contains=None):
    for n in names:
        if n in h:
            return h[n]
    if contains:
        for k, j in h.items():
            if contains.lower() in k.lower():
                return j
    return None


def block(rs, start, stop_blank=True):
    out = []
    for r in rs[start:]:
        if all(c in (None, "") for c in r):
            if stop_blank:
                break
            continue
        out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet1"); ap.add_argument("sheet2")
    ap.add_argument("--out", default="deck-data.json")
    ap.add_argument("--focal")
    a = ap.parse_args()

    w1, f1 = load(a.sheet1)
    w2, _ = load(a.sheet2)
    D = {"warnings": []}

    # ---------- Creatives ----------
    ws = w1["Creatives"]; rs = rows(ws)
    hi = find_row(rs, "Creative"); h = header_map(rs[hi])
    link_col = col(h, "Original ad")
    fws = f1["Creatives"]
    creatives = []
    for i, r in enumerate(block(rs, hi + 1)):
        cid = clean(r[h["Creative"]])
        if not cid:
            continue
        cell = fws.cell(row=hi + 2 + i, column=link_col + 1) if link_col is not None else None
        link = cell.hyperlink.target if cell is not None and cell.hyperlink else None
        if link is None and cell is not None and isinstance(cell.value, str) and "HYPERLINK" in cell.value:
            m = re.search(r'HYPERLINK\("([^"]+)"', cell.value); link = m.group(1) if m else None
        creatives.append({
            "id": cid, "brand": clean(r[h["Brand"]]), "format": clean(r[col(h, "Format")]),
            "platform": clean(r[col(h, "Platform")]), "placement": clean(r[col(h, "Placement")]),
            "match": clean(r[col(h, "Product match")]), "date": str(clean(r[col(h, "Date seen")]) or "")[:10],
            "link": link, "why": clean(r[col(h, "Why selected")]),
        })
    ids = [c["id"] for c in creatives]
    brands = []
    for c in creatives:
        if c["brand"] not in brands:
            brands.append(c["brand"])
    focal = a.focal or brands[0]
    rivals = [b for b in brands if b != focal]
    fids = [c["id"] for c in creatives if c["brand"] == focal]
    rids = [c["id"] for c in creatives if c["brand"] != focal]
    D["meta"] = {
        "focal": focal, "rivals": rivals, "brands": brands,
        "focal_ids": fids, "rival_ids": rids, "n_focal": len(fids), "n_rival": len(rids),
        "rival_exact": sum(1 for c in creatives if c["brand"] != focal and (c["match"] or "").lower().startswith("exact")),
        "date_seen": max((c["date"] for c in creatives if c["date"]), default=""),
    }
    D["creatives"] = creatives

    def brand_key(name):
        """Map a short header ('Derma Co') to the full brand name ('The Derma Co')."""
        name = str(name).strip()
        for b in brands:
            if name == b or (len(name) >= 4 and b.endswith(name)):
                return b
        return name

    def id_cols(h):
        return {i: h[i] for i in ids if i in h}

    def brand_cols(h):
        out = {}
        for k, j in h.items():
            if k in ids:
                continue
            kb = re.sub(r"\s*\(\d+\)$", "", k)
            bk = brand_key(kb)
            if bk in brands:
                out[bk] = j
        return out

    # ---------- Scorecard A / B / C ----------
    rs = rows(w1["Scorecard"])
    ia = find_row(rs, "Gate"); h = header_map(rs[ia])
    ic, bc = id_cols(h), brand_cols(h)
    rc = col(h, contains="Rivals"); gc = col(h, contains="vs riv")
    stages = []
    for r in block(rs, ia + 1):
        g = clean(r[0])
        if not g or g.startswith("'"):
            continue
        stages.append({
            "gate": g, "name": re.sub(r"^\d+\s*·\s*", "", g), "question": clean(r[1]),
            "per_creative": {i: num(r[j]) for i, j in ic.items()},
            "per_brand": {b: num(r[j]) for b, j in bc.items()},
            "rivals": num(r[rc]) if rc is not None else None,
            "gap": num(r[gc]) if gc is not None else None,
        })
    D["stages"] = stages

    ib = find_row(rs, "Gate", ia + 1); h = header_map(rs[ib])
    fa = col(h, contains=f"{focal} avg") or col(h, contains="avg")
    ra = col(h, contains="Rivals avg")
    xa = None
    for k, j in h.items():
        if "avg" in k and j not in (fa, ra):
            xa = (k.replace(" avg", "").split(" (")[0], j)
    params = []
    for r in block(rs, ib + 1):
        if not clean(r[0]):
            continue
        params.append({
            "gate": clean(r[0]), "name": clean(r[1]), "id": clean(r[2]),
            "focal": num(r[fa]), "rivals": num(r[ra]),
            "benchmark_brand": xa[0] if xa else None, "benchmark_brand_avg": num(r[xa[1]]) if xa else None,
            "gap": num(r[col(h, "Gap")]), "verdict": clean(r[col(h, "Verdict")]),
            "fix": clean(r[col(h, contains="If it misses")]),
        })
    D["params"] = params

    ifl = find_row(rs, "Flag"); h = header_map(rs[ifl]); ic = id_cols(h)
    flags, per_ad = [], {}
    for r in block(rs, ifl + 1):
        name = clean(r[0])
        if not name:
            continue
        if name.lower().startswith("flags per ad"):
            per_ad = {i: num(r[j]) for i, j in ic.items()}
            continue
        hits = {i: bool(clean(r[j])) for i, j in ic.items()}
        flags.append({
            "flag": name, "rule": clean(r[1]), "per_creative": hits,
            "focal_n": sum(hits[i] for i in fids if i in hits), "rival_n": sum(hits[i] for i in rids if i in hits),
            "n_focal": len(fids), "n_rival": len(rids),
        })
    D["flags"] = flags; D["flags_per_ad"] = per_ad

    # ---------- Fix list ----------
    rs = rows(w1["Fix list"]); i0 = find_row(rs, "Creative"); h = header_map(rs[i0])
    D["fixlist"] = [{
        "creative": clean(r[h["Creative"]]), "brand": clean(r[h["Brand"]]), "gate": clean(r[h["Gate"]]),
        "id": clean(r[h["ID"]]), "param": clean(r[h["Parameter"]]), "label": clean(r[h["Current label"]]),
        "score": num(r[h["Score"]]), "status": clean(r[h["Status"]]), "impact": clean(r[h["Impact"]]),
        "fix": clean(r[col(h, contains="If it misses")]),
    } for r in block(rs, i0 + 1, stop_blank=False) if clean(r[h["Creative"]])]

    # ---------- Evidence ----------
    rs = rows(w1["Evidence"]); i0 = find_row(rs, "v1 ID"); h = header_map(rs[i0]); ic = id_cols(h)
    D["evidence"] = [{
        "v2_ids": clean(r[h["v2 ID(s)"]]), "params": clean(r[h["v2 parameter(s)"]]),
        "per_creative": {i: clean(r[j]) for i, j in ic.items()},
    } for r in block(rs, i0 + 1, stop_blank=False) if clean(r[h["v2 ID(s)"]])]

    # ---------- Matrix (labels) ----------
    rs = rows(w1["Matrix"]); ihc = find_row(rs, "Creative")
    hc = {str(c).strip(): j for j, c in enumerate(rs[ihc]) if c in ids}
    matrix = {}
    for r in rs[ihc + 1:]:
        pid = clean(r[1]) if len(r) > 1 else None
        if pid and re.match(r"^[A-Z]{3}-\d+", str(pid)):
            matrix[pid] = {"gate": clean(r[0]), "name": clean(r[2]), "type": clean(r[3]),
                           "values": {i: clean(r[j]) for i, j in hc.items()}}
    D["matrix"] = matrix

    # ---------- Sheet 2 ----------
    def tab(name):
        if name not in w2.sheetnames:
            D["warnings"].append(f"Sheet 2 has no '{name}' tab"); return None
        return rows(w2[name])

    rs = tab("Actionables")
    if rs:
        i0 = find_row(rs, "#"); h = header_map(rs[i0]); acts = []
        for r in block(rs, i0 + 1, stop_blank=False):
            if not clean(r[col(h, "Action")]):
                continue
            acts.append({
                "n": int(num(r[h["#"]]) or 0), "priority": clean(r[col(h, "Priority")]), "type": clean(r[col(h, "Type")]),
                "gate": clean(r[col(h, "Gate")]), "action": clean(r[col(h, "Action")]),
                "why": clean(r[col(h, contains="Why")]), "applies": clean(r[col(h, "Applies to")]),
                "impact": clean(r[col(h, "Impact")]), "effort": clean(r[col(h, "Effort")]),
                "ice": num(r[col(h, "ICE score")]), "rank": num(r[col(h, "Rank")]),
                "bucket": clean(r[col(h, contains="70/20/10")]), "kpi": clean(r[col(h, contains="KPI")]),
                "hypothesis": clean(r[col(h, contains="hypothesis")]), "owner": clean(r[col(h, "Owner")]),
                "status": clean(r[col(h, "Status")]),
            })
        D["actions"] = acts

    rs = tab("All insights")
    if rs:
        i0 = find_row(rs, "Gate"); h = header_map(rs[i0])
        D["insights"] = [{"gate": clean(r[0]), "text": clean(r[h["Insight"]]), "ads": clean(r[h["Ads"]]),
                          "kind": clean(r[h["Kind"]]), "rule": clean(r[h["Rule"]])}
                         for r in block(rs, i0 + 1, stop_blank=False) if clean(r[h["Insight"]])]

    rs = tab("Landscape")
    if rs:
        i0 = find_row(rs, "Gate"); h = header_map(rs[i0]); bc = brand_cols(h)
        fcol = col(h, contains=focal)
        D["landscape"] = [{
            "gate": clean(r[0]), "param": clean(r[1]), "option": clean(r[2]), "explainer": clean(r[3]),
            "focal_n": num(r[fcol]), "per_brand": {b: num(r[j]) for b, j in bc.items()},
            "rival_n": num(r[col(h, "Rivals total")]), "rival_coded": num(r[col(h, "Rival ads coded")]),
            "rival_share": num(r[col(h, "Rival share")]), "play": clean(r[col(h, "Play")]),
            "so_what": clean(r[col(h, contains="So what")]),
        } for r in block(rs, i0 + 1, stop_blank=False) if clean(r[2])]

    rs = tab("CEP map")
    if rs:
        i0 = find_row(rs, "Buying moment"); h = header_map(rs[i0]); bc = brand_cols(h)
        D["moments"] = [{
            "moment": clean(r[0]), "explainer": clean(r[1]), "per_brand": {b: num(r[j]) for b, j in bc.items()},
            "owner": clean(r[col(h, "Most observed in sample", "Current owner")]),
            "status": clean(r[col(h, "Focal observation", contains="status")]),
            "size": clean(r[col(h, contains="Size")]), "fit": clean(r[col(h, contains="Fit")]),
            "priority": clean(r[col(h, "Priority")]), "note": clean(r[col(h, "Note")]),
        } for r in block(rs, i0 + 1)]

    rs = tab("Brand assets")
    if rs:
        i0 = find_row(rs, "Asset"); h = header_map(rs[i0]); bc = brand_cols(h)
        fcol = col(h, contains=focal)
        D["brand_assets"] = [{
            "asset": clean(r[0]), "how": clean(r[1]), "focal_n": num(r[fcol]),
            "per_brand": {b: num(r[j]) for b, j in bc.items() if j != fcol},
            "quadrant": clean(r[col(h, contains="quadrant")]), "note": clean(r[col(h, "Note")]),
        } for r in block(rs, i0 + 1)]

    rs = tab("Fogg - why no action")
    if rs:
        i0 = find_row(rs, "Part"); h = header_map(rs[i0]); ic = id_cols(h)
        checks = [{"part": clean(r[0]), "check": clean(r[1]), "per_creative": {i: num(r[j]) for i, j in ic.items()}}
                  for r in block(rs, i0 + 1)]
        i1 = find_row(rs, "Part score"); h = header_map(rs[i1]); ic = id_cols(h); bc = brand_cols(h)
        parts, fix_first = {}, {}
        for r in block(rs, i1 + 1):
            k = clean(r[0])
            if k == "Fix first":
                fix_first = {**{i: clean(r[j]) for i, j in ic.items()}, **{b: clean(r[j]) for b, j in bc.items()}}
            elif k:
                parts[k] = {"per_creative": {i: num(r[j]) for i, j in ic.items()},
                            "per_brand": {b: num(r[j]) for b, j in bc.items()}}
        D["fogg"] = {"checks": checks, "parts": parts, "fix_first": fix_first}

    rs = tab("Persuasion levers")
    if rs:
        i0 = find_row(rs, "Principle"); h = header_map(rs[i0]); ic = id_cols(h); bc = brand_cols(h)
        D["persuasion"] = [{
            "principle": clean(r[0]), "rule": clean(r[1]),
            "per_creative": {i: bool(clean(r[j])) for i, j in ic.items()},
            "per_brand": {b: num(r[j]) for b, j in bc.items()},
        } for r in block(rs, i0 + 1) if clean(r[0]) and not str(r[0]).startswith("Levers per")]

    rs = tab("Brand vs sales mix")
    if rs:
        i0 = next(i for i, r in enumerate(rs) if any(str(c).strip() == focal for c in r if c))
        h = header_map(rs[i0]); bc = brand_cols(h); allc = col(h, contains="All")
        D["mix"] = {clean(r[0]): {**{b: (num(r[j]) if num(r[j]) is not None else clean(r[j])) for b, j in bc.items()},
                                  "all": (num(r[allc]) if num(r[allc]) is not None else clean(r[allc])) if allc is not None else None}
                    for r in block(rs, i0 + 1) if clean(r[0])}

    rs = tab("ERRC grid")
    if rs:
        i0 = find_row(rs, "Move"); h = header_map(rs[i0])
        D["errc"] = [{"move": clean(r[0]), "what": clean(r[1]), "evidence": clean(r[2]), "where": clean(r[3])}
                     for r in block(rs, i0 + 1) if clean(r[0])]

    rs = tab("Concept diversity")
    if rs:
        i0 = find_row(rs, "Creative"); h = header_map(rs[i0])
        concepts = {clean(r[0]): clean(r[1]) for r in block(rs, i0 + 1)}
        i1 = find_row(rs, "Dimension"); h = header_map(rs[i1]); bc = brand_cols(h)
        dims = {clean(r[0]): {b: num(r[j]) for b, j in bc.items()} for r in block(rs, i1 + 1) if clean(r[0])}
        D["diversity"] = {"concepts": concepts, "dimensions": dims}

    with open(a.out, "w") as f:
        json.dump(D, f, indent=1, ensure_ascii=False, default=str)
    n = {k: (len(v) if isinstance(v, (list, dict)) else 1) for k, v in D.items()}
    print(json.dumps({"out": a.out, "focal": focal, "counts": n, "warnings": D["warnings"]}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
