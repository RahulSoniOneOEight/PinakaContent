"""Vocabulary discovery: propose category/business parameters from fetched data.

The v2.1 spine (69 parameters) is fixed, but six parameters carry category
vocabulary (see `docs/report/V21_VOCABULARY_DISCOVERY.md`). Today that vocabulary
is authored before a run. This module produces a **proposal** from the data a run
already collected — the matrix labels, brief, creatives and saved measures — and
maps it into the draft + independent-QC shapes that `v21_pack_author.py` already
consumes. It is deterministic and read-only: it never mutates a pack or codebook,
and it never calls a model.

Pipeline:

    propose(run)               -> proposal.json (research + observed evidence)
    reconcile(research, prop.) -> merge Pass-1 research with observed labels
    map_to_draft(proposal)     -> (pack_draft, qc_input) for v21_pack_author.py
    aggregate(matrix, vocab)   -> proposed new options from "Other (specify)" labels

Research-only options are off by default in `map_to_draft`; they enter only with
`include_research_only=True` (the human approval checkbox) and ship provisional.
Every proposed option is a hypothesis: small samples stay Directional, and a
proposal with no approval falls back to `n/a (not in pack)` at build time.
"""
from __future__ import annotations

import json
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOW = ROOT / "knowledge" / "v21"

# The six category-bound parameters and the core option count each assumes.
BOUND = ("STR-11", "STR-04", "TRU-01", "TRU-04", "FIT-07", "STR-14")

# Labels that mean "nothing was observed here", never vocabulary.
PLACEHOLDERS = {"", "None", "Not visible", "Not checked"}
PLACEHOLDER_PREFIXES = ("n/a ", "n/a(")


def _is_placeholder(value):
    if not isinstance(value, str):
        return True
    text = value.strip()
    if text in PLACEHOLDERS:
        return True
    return any(text.lower().startswith(p) for p in PLACEHOLDER_PREFIXES)


def load_core_options():
    """{param_id: set(option labels)} from the fixed core codebook."""
    out = {}
    for o in json.loads((KNOW / "options.json").read_text(encoding="utf-8")):
        out.setdefault(o["id"], set()).add(o["option"])
    return out


def load_matrix(matrix_path):
    return json.loads(Path(matrix_path).read_text(encoding="utf-8"))


def _labels_by_param(matrix):
    """{param_id: {creative_id: label}} for the bound parameters only."""
    out = {}
    for p in matrix.get("parameters", []):
        if p["id"] in BOUND:
            out[p["id"]] = p.get("labels", {})
    return out


def _observed(param_id, labels, core, focal_ids):
    """Split observed labels into (proposed, kept_from_core), with evidence.

    Returns (proposed, kept) where each is a list of
    {"option", "evidence": [cids], "confidence"}.
    """
    by_option = {}
    for cid, value in labels.items():
        if _is_placeholder(value):
            continue
        by_option.setdefault(value.strip(), []).append(cid)
    proposed, kept = [], []
    for option, cids in sorted(by_option.items(), key=lambda kv: -len(kv[1])):
        n = len(cids)
        confidence = "medium" if n >= 2 else "low"
        if len(focal_ids) >= 3 and n >= len(focal_ids):
            confidence = "high"
        entry = {"option": option, "evidence": sorted(cids), "confidence": confidence,
                 "observed": True, "research_only": False}
        (kept if option in core.get(param_id, set()) else proposed).append(entry)
    return proposed, kept


def _focal_rival_ids(matrix):
    brand = matrix.get("brand")
    focal = [c["id"] for c in matrix["creatives"] if c.get("brand") == brand]
    rivals = [c["id"] for c in matrix["creatives"] if c.get("brand") != brand]
    return focal, rivals


def _confidence_label(n_creatives, n_rivals):
    from v21_rules import sample_confidence
    return sample_confidence(n_creatives, n_rivals)


def _job_fit_from(matrix):
    """Propose funnel-stage guardrails from coded Funnel job (STR-03) labels."""
    labels = {p["id"]: p.get("labels", {}) for p in matrix["parameters"] if p["id"] == "STR-03"}
    per_stage = {}
    for cid, value in labels.get("STR-03", {}).items():
        if _is_placeholder(value):
            continue
        per_stage.setdefault(value, []).append(cid)

    templates = {
        "Awareness": ("Introduce the need and the brand with a clear reason to care",
                      "Unsupported claim; no context for the product"),
        "Consideration": ("Name the use case and support the benefit with checkable evidence",
                          "Vague promise; no proof"),
        "Conversion": ("Show the product, a direct ask and a named route to buy",
                       "No buy route; offer with unreadable terms"),
        "Full funnel": ("Introduce, prove, then close with a named next step",
                        "Category story without a next step"),
    }
    out = {}
    for stage, (must, flag) in templates.items():
        evidence = per_stage.get(stage, [])
        out[stage] = {"must_haves": [must], "red_flags": [flag],
                      "evidence": sorted(evidence)}
    return out


def _assets_from(measures, matrix, creatives):
    """Candidate brand-asset cues from saved measures and coded REM-01 labels."""
    assets = []
    brands = OrderedDict()
    for c in creatives:
        brands.setdefault(c.get("brand"), []).append(c["id"])
    rem = next((p["labels"] for p in matrix["parameters"] if p["id"] == "REM-01"), {})
    for c in creatives:
        cid = c["id"]
        if c.get("brand") != matrix.get("brand"):
            continue  # only the focal brand's assets are candidates
        pack = measures.get(cid, {}).get("frames_with_pack", 0) if measures else 0
        cue = rem.get(cid, "")
        if pack <= 0 and _is_placeholder(cue):
            continue
        how = ("pack sighting (measure.py)" if pack > 0 else f"coded cue: {cue}")
        assets.append({
            "name": f"{matrix.get('brand')} pack / logo (unidentified)",
            "how": how,
            "observed_creatives": [cid],
            "checked_creatives": [c["id"] for c in creatives],
            "source_creative": cid,
            "evidence": f"{how} in ad {cid}; no recognition test",
            "confidence": "low",
        })
    return assets


def _load_measures(run):
    out = {}
    media = Path(run) / "media"
    if not media.is_dir():
        return out
    for mf in media.glob("*/measures.json"):
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        cid = mf.parent.name  # media/<cid>/measures.json
        summary = data.get("summary", {}) if isinstance(data, dict) else {}
        out[cid] = summary
    return out


def _research_candidates(research, pid):
    """Candidate options for a parameter from a Pass-1 research dict."""
    if not research:
        return []
    if pid == "STR-11":
        spec = ((research.get("client") or {}).get("STR-11")) or {}
        if spec.get("candidate_options"):
            return spec["candidate_options"]
    return (((research.get("parameters") or {}).get(pid)) or {}).get("candidate_options") or []


def reconcile(research, proposal):
    """Merge Pass-1 research candidates with Pass-2 observed labels.

    Three buckets per parameter:
      research + observed  -> evidence-backed proposed option
      research only        -> research_only=True, confidence low, no evidence
      observed only        -> kept as observed and surfaced in
                              proposed_new_core_options for the next revision
    """
    import copy
    out = copy.deepcopy(proposal)
    new_core = []
    for pid in BOUND:
        if pid == "STR-11":
            spec = out.setdefault("client", {}).setdefault(
                "STR-11", {"proposed_options": [], "kept_from_core": [], "count": 0})
        else:
            spec = out.setdefault("vertical", {}).setdefault("parameters", {}).setdefault(
                pid, {"proposed_options": [], "kept_from_core": [],
                      "not_applicable": False, "count_rationale": None})
        observed = [e for e in (spec.get("proposed_options") or [])
                    if not (isinstance(e, dict) and e.get("research_only"))]
        kept = spec.get("kept_from_core") or []
        kept_labels = {e.get("option") for e in kept}
        obs_by = {e["option"]: e for e in observed if e.get("option")}
        merged, seen = [], set()
        for c in _research_candidates(research, pid):
            option = str(c.get("option") or "").strip()
            if not option or option in seen or option in kept_labels:
                continue
            seen.add(option)
            if option in obs_by:
                o = obs_by[option]
                merged.append({**o, "explainer": c.get("explainer") or o.get("explainer") or "",
                               "source": c.get("source"), "observed": True,
                               "research_only": False})
            else:
                merged.append({"option": option, "explainer": c.get("explainer") or "",
                               "evidence": [], "confidence": "low",
                               "source": c.get("source"), "observed": False,
                               "research_only": True})
        for e in observed:
            if e.get("option") in seen:
                continue
            seen.add(e.get("option"))
            merged.append({**e, "observed": True, "research_only": False})
            new_core.append({"pid": pid, "option": e["option"],
                             "count": len(e.get("evidence") or []),
                             "evidence": e.get("evidence") or []})
        spec["proposed_options"] = merged
        spec["not_applicable"] = not merged and not kept
        if pid == "STR-11":
            spec["count"] = len(merged) + len(kept)

    # job_fit: research supplies category-specific guardrails; observed evidence stays.
    for stage, entry in ((research or {}).get("job_fit") or {}).items():
        cur = out.setdefault("vertical", {}).setdefault("job_fit", {}).setdefault(stage, {})
        for key in ("must_haves", "red_flags", "justification", "audience", "readiness"):
            if entry.get(key):
                cur[key] = entry[key]
        if entry.get("source"):
            cur["source"] = entry["source"]

    # assets: research names candidates; measured/observed sightings stay as evidence.
    research_assets = (research or {}).get("assets") or []
    if research_assets:
        observed_assets = out.get("assets") or []
        focal_obs = [a["source_creative"] for a in observed_assets if a.get("source_creative")]
        checked = observed_assets[0]["checked_creatives"] if observed_assets else []
        merged_assets, used = [], set()
        for ra in research_assets:
            seen_ids = [cid for cid in (ra.get("observed_creatives") or []) if cid]
            obs_ids = seen_ids or focal_obs
            source = obs_ids[0] if obs_ids else ""
            used.add(source)
            merged_assets.append({
                "name": ra.get("name") or "candidate asset",
                "how": ra.get("how") or "",
                "evidence": ra.get("evidence") or "research candidate; no recognition test",
                "observed_creatives": obs_ids,
                "checked_creatives": ra.get("checked_creatives") or checked,
                "source_creative": source,
                "source": ra.get("source"),
                "confidence": "low",
                "research_only": not bool(seen_ids),
            })
        for a in observed_assets:
            if a.get("source_creative") not in used:
                merged_assets.append(a)
        out["assets"] = merged_assets

    # relabel / display_name / reason travel with the pack from research.
    rparams = (research or {}).get("parameters") or {}
    for pid, spec in (out.get("vertical") or {}).get("parameters", {}).items():
        rp = rparams.get(pid) or {}
        if rp.get("relabel"):
            spec["relabel"] = dict(rp["relabel"])
        if rp.get("display_name"):
            spec["display_name"] = rp["display_name"]
        if rp.get("reason"):
            spec["reason"] = rp["reason"]

    out["proposed_new_core_options"] = new_core
    out["research_applied"] = True
    return out


def propose(run, matrix=None, brief=None, creatives=None, research=None):
    """Produce a discovery proposal from a run's already-collected inputs."""
    run = Path(run)
    if matrix is None:
        matrix = load_matrix(run / "v21_matrix.json")
    if brief is None:
        brief_path = run / "brief.json"
        brief = json.loads(brief_path.read_text(encoding="utf-8")) if brief_path.is_file() else {}
    if creatives is None:
        creatives = matrix.get("creatives", [])
    if research is None:
        research_path = run / "category_research.json"
        if research_path.is_file():
            try:
                research = json.loads(research_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                research = None

    core = load_core_options()
    focal, rivals = _focal_rival_ids(matrix)
    labels_by_param = _labels_by_param(matrix)
    measures = _load_measures(run)

    # STR-11 (CEP) is a client concern; the other five belong to the vertical.
    vertical = {}
    for pid in BOUND:
        if pid == "STR-11":
            continue
        proposed, kept = _observed(pid, labels_by_param.get(pid, {}), core, focal)
        na = not proposed and not kept
        vertical[pid] = {
            "proposed_options": proposed,
            "kept_from_core": kept,
            "not_applicable": na,
            "count_rationale": None,
        }

    # Client CEP: observed moments + any brief-supplied entry points / jobs.
    cep_proposed, cep_kept = _observed("STR-11", labels_by_param.get("STR-11", {}), core, focal)
    brief_moments = [m for m in (brief.get("entry_points") or []) + (brief.get("jobs") or [])
                     if m and not _is_placeholder(m)]
    for m in brief_moments:
        if not any(e["option"] == m for e in cep_proposed + cep_kept):
            cep_proposed.append({"option": m, "evidence": [], "confidence": "low",
                                 "observed": False, "research_only": True,
                                 "source": "brief.json"})
    client = {
        "STR-11": {
            "proposed_options": cep_proposed,
            "kept_from_core": cep_kept,
            "count": len(cep_proposed) + len(cep_kept),
        }
    }

    product = str(brief.get("product_type") or brief.get("product") or "").strip()
    proposal = {
        "version": 1,
        "run": run.name,
        "product_type": product,
        "sample": {
            "focal": len(focal), "rivals": len(rivals),
            "confidence": _confidence_label(len(focal) + len(rivals), len(rivals)),
        },
        "vertical": {
            "pack_id": None,  # approval step names the new vertical
            "category": product,
            "fits": {
                "product_types": [product] if product else [],
                "keywords": [w for w in product.split() if len(w) > 3] if product else [],
                "excludes": [],
            },
            "parameters": vertical,
            "job_fit": _job_fit_from(matrix),
        },
        "client": client,
        "assets": _assets_from(measures, matrix, creatives),
        "unapproved_fallback": True,
        "proposed_new_core_options": [],
    }
    if research:
        proposal = reconcile(research, proposal)
    return proposal


def aggregate(matrix, vocab=None):
    """Surface labels that are not in the vocabulary as proposed new options.

    This is the "Other (specify)" escape hatch: a coded label that matches no
    option is a candidate for the next pack revision, not a silent miss.
    """
    core = load_core_options() if vocab is None else vocab
    out = []
    for pid in BOUND:
        labels = next((p.get("labels", {}) for p in matrix["parameters"] if p["id"] == pid), {})
        counts = Counter()
        evidence = {}
        for cid, value in labels.items():
            if _is_placeholder(value):
                continue
            value = value.strip()
            if value in core.get(pid, set()):
                continue
            counts[value] += 1
            evidence.setdefault(value, []).append(cid)
        for option, n in counts.most_common():
            out.append({"pid": pid, "option": option, "count": n,
                        "evidence": sorted(evidence[option])})
    return out


def _dedup_options(*entry_lists):
    """Merge proposal entries into unique option rows, preserving order."""
    seen, rows = set(), []
    for entries in entry_lists:
        for e in entries or []:
            option = e.get("option") if isinstance(e, dict) else e
            if not option or option in seen:
                continue
            seen.add(option)
            explainer = (e.get("explainer") if isinstance(e, dict) else "") or ""
            rows.append({"option": option, "explainer": explainer, "score": "?"})
    return rows


def _panel(spec, include_research_only):
    """Entries allowed into the draft. Research-only options are off by default."""
    proposed = spec.get("proposed_options") or []
    if not include_research_only:
        proposed = [e for e in proposed if not (isinstance(e, dict) and e.get("research_only"))]
    return proposed + (spec.get("kept_from_core") or []), proposed


def map_to_draft(proposal, include_research_only=False):
    """Turn a proposal into the (pack_draft, qc_input) shapes the author consumes.

    `v21_pack_author.validate(draft, qc)` then fail-closes each parameter, so the
    proposal is never shipped without passing the existing mechanical checks.
    STR-11 (CEP) is sourced from the client block as the vertical fallback.
    Research-only options are excluded unless `include_research_only` is set
    (the human approval checkbox); they then ship provisional, never silently.
    """
    from v21_pack_author import BOUND as RANGES, CORE_COUNTS

    vertical = proposal.get("vertical", {})
    client_cep = proposal.get("client", {}).get("STR-11", {})
    established = (proposal.get("sample") or {}).get("confidence") == "Established"
    core_explainers = {}
    for o in json.loads((KNOW / "options.json").read_text(encoding="utf-8")):
        core_explainers.setdefault((o["id"], o["option"]), o.get("explainer", ""))
    params = {}
    qc = {}
    for pid in BOUND:
        spec = client_cep if pid == "STR-11" else vertical.get("parameters", {}).get(pid, {})
        entries, _ = _panel(spec, include_research_only)
        unique = _dedup_options(entries)
        for row in unique:
            if not row.get("explainer"):
                row["explainer"] = core_explainers.get((pid, row["option"]), "")
        lo, hi = RANGES[pid]
        has_research_only = any(isinstance(e, dict) and e.get("research_only")
                                for e in (spec.get("proposed_options") or []))
        if spec.get("not_applicable") or not (lo <= len(unique) <= hi):
            if len(unique) > hi:
                reason = "more options than the template Codebook can hold"
            else:
                reason = spec.get("reason") or (
                    "insufficient observed options (research-only excluded)"
                    if has_research_only and not include_research_only
                    else "insufficient observed options")
            params[pid] = {"status": "not_applicable", "reason": reason}
            if spec.get("display_name"):
                params[pid]["display_name"] = spec["display_name"]
            qc[pid] = {"confidence": "low", "equivalent": False, "flag": True,
                       "note": reason}
            continue
        entry = {"status": "options", "options": unique}
        if len(unique) != CORE_COUNTS[pid]:
            entry["count_rationale"] = "observed in this sample; distinct count preserved"
        if spec.get("relabel"):
            entry["relabel"] = dict(spec["relabel"])
        if has_research_only and include_research_only:
            confidence, note = "medium", "human-approved research-only options included"
        elif established:
            confidence, note = "high", "observed in sample"
        else:
            confidence, note = "medium", "observed in Directional sample"
        params[pid] = entry
        qc[pid] = {"confidence": confidence, "equivalent": True, "flag": False, "note": note}

    draft = {
        "category": vertical.get("category") or proposal.get("product_type", ""),
        "fits": vertical.get("fits", {}),
        "parameters": params,
        "job_fit": vertical.get("job_fit", {}),
        "model": "research+observed" if proposal.get("research_applied") else "discovery",
        "qc_model": ("human-approval (no independent model)" if include_research_only
                     else "evidence-derived confidence"),
    }
    return draft, qc


def client_codebook(proposal, brief_path, client_id="client", include_research_only=False):
    """Build the client-codebook dict (STR-11) from a proposal, traceable to a brief."""
    import hashlib
    cep = proposal.get("client", {}).get("STR-11", {})
    proposed = cep.get("proposed_options") or []
    if not include_research_only:
        proposed = [e for e in proposed if not (isinstance(e, dict) and e.get("research_only"))]
    options = _dedup_options(proposed, cep.get("kept_from_core") or [])
    spec = {"status": "options", "options": options,
            "justification": "proposed from observed buying moments in the sample; review before scaling"}
    if len(options) != 8:
        spec["count_rationale"] = "observed in this sample; distinct count preserved"
    return {
        "pack_id": f"{client_id}-cep-1.0",
        "version": "1.0",
        "derived_from": str(brief_path),
        "brief_hash": hashlib.sha256(Path(brief_path).read_bytes()).hexdigest()[:16],
        "parameters": {"STR-11": spec},
    }


if __name__ == "__main__":
    import sys
    run = Path(sys.argv[1])
    if len(sys.argv) > 2 and sys.argv[2] == "--aggregate":
        print(json.dumps(aggregate(load_matrix(run / "v21_matrix.json")), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(propose(run), ensure_ascii=False, indent=1))
