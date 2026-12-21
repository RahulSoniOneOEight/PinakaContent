"""Validate supplied draft and independent-review outputs into a vertical pack.

Intended authoring flow (model calls happen outside this script):

1. GPT drafts options for the category-bound parameters.
2. A second model (DeepSeek Pro) QC-checks and corrects that draft.
3. This tool validates the result mechanically, applies the fail-closed rule,
   and writes the pack plus an audit trail. It does not call either model.

Fail-closed: low-confidence or poor-fit parameters become ``not_applicable``;
medium-confidence accepted options are marked provisional.

Research-driven auto-authoring (`--auto`): reads runs/<run>/proposal.json
(produced by `pipeline.py <run> research`), applies mechanical validation +
evidence-derived confidence, and writes the pack + client codebook only after
the human approval checkbox (`--human-approved` or approval.json). It calls no
independent model; research-only options are off by default and ship provisional
when approved.

Usage:
  python tools/v21_pack_author.py --brief runs/<run>/brief.json
  python tools/v21_pack_author.py --brief ... --draft draft.json --qc qc.json \
      --out knowledge/v21/verticals/coffee-1.0.json --audit runs/<run>/pack_qc.json
  python tools/v21_pack_author.py --auto --run runs/<run> [--human-approved]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOW = ROOT / "knowledge" / "v21"
VERTICALS = KNOW / "verticals"

# Parameters a pack may touch. `CORE_COUNTS` is the core codebook's count;
# `BOUND` is the accepted range. A count inside the range but different from
# core needs a written `count_rationale`; outside the range is rejected.
CORE_COUNTS = {"STR-11": 8, "STR-14": 10, "TRU-01": 12, "TRU-04": 9,
               "STR-04": 9, "FIT-07": 7}
# Upper bound = the template Codebook's row capacity for that parameter; a pack
# cannot carry more options than the template can display without a template
# change. Fewer options are allowed (with a count_rationale when != core).
BOUND = {pid: (lo, CORE_COUNTS[pid]) for pid, lo in
         {"STR-11": 6, "STR-14": 6, "TRU-01": 8, "TRU-04": 6, "STR-04": 6, "FIT-07": 5}.items()}

LOW_CONFIDENCE = {"low", "medium"}


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(draft, qc_verdicts):
    """Mechanical checks no model can skip past. Returns (accepted, issues)."""
    issues = []
    accepted = {}
    for pid, spec in (draft.get("parameters") or {}).items():
        if pid not in BOUND:
            issues.append(f"{pid}: not a category-bound parameter")
            continue
        opts = spec.get("options") or []
        if spec.get("status") == "not_applicable":
            accepted[pid] = {"status": "not_applicable", "reason": spec.get("reason", "")}
            if spec.get("display_name"):
                accepted[pid]["display_name"] = spec["display_name"]
            continue
        lo, hi = BOUND[pid]
        if not (lo <= len(opts) <= hi):
            issues.append(f"{pid}: {len(opts)} options, outside range {lo}-{hi}")
            continue
        if len(opts) != CORE_COUNTS[pid] and not (spec.get("count_rationale") or "").strip():
            issues.append(
                f"{pid}: {len(opts)} options differs from core {CORE_COUNTS[pid]}; "
                "a count_rationale is required")
            continue
        labels = [o.get("option", "").strip() for o in opts]
        if any(not x for x in labels) or len(set(labels)) != len(labels):
            issues.append(f"{pid}: empty or duplicate option label")
            continue
        if any(len(x.split()) > 8 for x in labels):
            issues.append(f"{pid}: option label longer than 8 words")
            continue
        accepted[pid] = {"status": "options", "options": opts}
        if spec.get("count_rationale"):
            accepted[pid]["count_rationale"] = spec["count_rationale"]
        if spec.get("provisional"):
            accepted[pid]["provisional"] = True
        if spec.get("relabel"):
            accepted[pid]["relabel"] = dict(spec["relabel"])
    return accepted, issues


def fail_closed(accepted, qc_verdicts):
    """Drop any parameter the QC could not clear. Returns (final, audit rows)."""
    final, audit = {}, []
    for pid, spec in accepted.items():
        verdict = (qc_verdicts or {}).get(pid) or {}
        confidence = str(verdict.get("confidence", "")).lower()
        # "equivalent": False means the QC found no genuine mapping for the category.
        no_equivalent = verdict.get("equivalent") is False
        flagged = bool(verdict.get("flag")) or no_equivalent
        if spec["status"] == "not_applicable":
            audit.append({"parameter": pid, "outcome": "not_applicable_in_pack",
                          "reason": spec.get("reason") or "draft reported no equivalent",
                          "qc_confidence": confidence or None})
            final[pid] = spec
            continue
        if flagged or confidence == "low":
            audit.append({"parameter": pid, "outcome": "not_applicable_in_pack",
                          "reason": verdict.get("note") or "QC did not clear its confidence bar",
                          "qc_confidence": confidence or None})
            final[pid] = {"status": "not_applicable",
                          "reason": verdict.get("note") or "QC did not clear confidence"}
        elif confidence in LOW_CONFIDENCE:      # medium: ships, marked provisional
            audit.append({"parameter": pid, "outcome": "accepted_provisional",
                          "reason": verdict.get("note") or "QC accepted with a reservation",
                          "qc_confidence": confidence})
            final[pid] = {**spec, "provisional": True}
        else:
            audit.append({"parameter": pid, "outcome": "accepted",
                          "reason": verdict.get("note") or "QC accepted the draft",
                          "qc_confidence": confidence or None})
            final[pid] = spec
    return final, audit


def build_pack(pack_id, category, fits, final, draft):
    pack = {
        "pack_id": pack_id,
        "version": "1.0",
        "category": category,
        "fits": fits,
        "parameters": final,
        "authored_by": draft.get("model", "unknown"),
        "qc_by": draft.get("qc_model", "unknown"),
    }
    if draft.get("job_fit"):
        pack["job_fit"] = draft["job_fit"]
    return pack


def preflight(brief, run):
    """What must be authored before a run starts. Blockers first, then warnings."""
    import v21_pack
    blockers, warnings, info = [], [], []
    pack_id, basis, score = v21_pack.select(brief)
    if pack_id is None:
        blockers.append(
            "no vertical pack fits product_type "
            f"{brief.get('product_type')!r}; run `pipeline.py {run} research` then "
            f"`v21_pack_author.py --auto --run {run} --human-approved` to author one")
    else:
        info.append(f"vertical pack: {pack_id} ({basis}, score {score})")
    audit_path = run / "auto_author_audit.json"
    if audit_path.is_file():
        try:
            info.append(f"auto-author audit: {_read(audit_path).get('status')}")
        except (OSError, json.JSONDecodeError):
            pass

    cfg_path = run / "v21_config.json"
    cfg = {}
    if cfg_path.is_file():
        cfg = _read(cfg_path)
    client_path = cfg.get("client_pack")
    if not client_path:
        if cfg.get("pack") and cfg["pack"] != v21_pack.DEFAULT_PACK:
            blockers.append("client codebook required for STR-11 when a non-default pack is pinned")
        else:
            warnings.append("no client_pack declared: legacy CEP uses the category default")
    else:
        target = Path(client_path)
        if not target.is_absolute():
            target = run / target
        if not target.is_file():
            blockers.append(f"client codebook missing: {target}")
        else:
            try:
                v21_pack.require_client(cfg, run)
            except (ValueError, FileNotFoundError) as exc:
                blockers.append(str(exc))
            else:
                client = v21_pack.load_client(target)
                info.append(f"client codebook: {target.name} "
                            f"({len(client.data.get('parameters') or {})} override(s), "
                            f"brief {client.data.get('brief_hash')})")

    if not (run / "creatives.json").is_file():
        warnings.append("creatives.json not found yet ? collection has not run")
    if cfg.get("brand_assets"):
        from v21_strategy import load_assets
        target = Path(cfg["brand_assets"])
        target = target if target.is_absolute() else run / target
        matrix_path = run / cfg.get("matrix", "v21_matrix.json")
        if not target.is_file():
            blockers.append(f"brand-asset inventory missing: {target}")
        elif matrix_path.is_file():
            try:
                items = load_assets(target, _read(matrix_path))
                info.append(f"brand-asset candidates: {len(items)} sourced; recognition untested")
            except (ValueError, KeyError) as exc:
                blockers.append(str(exc))
    else:
        warnings.append("no sourced brand-asset inventory: tab will not claim distinctive assets")

    for line in info:
        print("OK   ", line)
    for line in blockers:
        print("BLOCK", line)
    for line in warnings:
        print("WARN ", line)
    return 1 if blockers else 0


def _slug(text):
    import re
    return re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-") or "category"


def approval_status(run):
    path = Path(run) / "approval.json"
    if not path.is_file():
        return {}
    try:
        return _read(path)
    except (OSError, json.JSONDecodeError):
        return {}


def auto_author(run, proposal_path=None, human_approved=False, pack_out=None,
                client_out=None, client_id=None, pack_id=None, audit_path=None,
                approval=None):
    """Research-driven auto-authoring: mechanical validation + human checkbox.

    Research is the prior; observed ads decide what is real. With
    `human_approved` (the checkbox) research-only options enter as provisional;
    without it they are excluded. The pack and client codebook are written only
    when approved and the mechanical checks pass. No independent model is called.
    """
    import hashlib
    import v21_discovery
    import v21_pack
    run = Path(run)
    if approval is None:
        approval = approval_status(run)
    approved = bool(human_approved or approval.get("approved") is True)
    proposal_path = Path(proposal_path) if proposal_path else run / "proposal.json"
    if not proposal_path.is_file():
        raise FileNotFoundError(
            f"proposal missing: {proposal_path}; run `pipeline.py {run} research` first")
    proposal = _read(proposal_path)
    draft, verdicts = v21_discovery.map_to_draft(proposal, include_research_only=approved)
    accepted, issues = validate(draft, verdicts)
    final, audit_rows = fail_closed(accepted, verdicts)
    product = proposal.get("product_type") or draft.get("category") or "category"
    pid = pack_id or proposal.get("vertical", {}).get("pack_id") or f"{_slug(product)}-1.0"
    brief_path = run / "brief.json"
    brief = _read(brief_path) if brief_path.is_file() else {}
    brand = brief.get("brand") or (proposal.get("vertical") or {}).get("brand") or product
    cid = client_id or _slug(brand)
    research_only_included = approved and any(
        "human-approved research-only" in (verdicts.get(k) or {}).get("note", "")
        for k in verdicts)
    created = []
    status = "blocked" if issues else ("written" if approved else "awaiting_approval")
    if approved and not issues:
        pack = build_pack(pid, draft.get("category", ""), draft.get("fits", {}), final, draft)
        pack["authored_by"] = draft.get("model", "discovery")
        pack["qc_by"] = "human-approved (no independent model)"
        pack_path = Path(pack_out) if pack_out else VERTICALS / f"{pid}.json"
        pack_path.write_text(json.dumps(pack, indent=1, ensure_ascii=False) + "\n",
                             encoding="utf-8")
        created.append(str(pack_path))
        cep = final.get("STR-11")
        if cep and cep.get("status") == "options":
            spec = {**cep, "justification": (verdicts.get("STR-11") or {}).get("note")
                    or "client brief requires its own options"}
            client = {"pack_id": f"{cid}-cep-1.0", "version": "1.0",
                      "derived_from": str(brief_path) if brief_path.is_file() else str(run),
                      "parameters": {"STR-11": spec}}
            if brief_path.is_file():
                client["brief_hash"] = hashlib.sha256(brief_path.read_bytes()).hexdigest()[:16]
            problems = v21_pack.client_problems(v21_pack.Pack(client))
            if problems:
                raise ValueError("client codebook rejected: " + "; ".join(problems))
            cpath = Path(client_out) if client_out else KNOW / "clients" / f"{cid}-cep-1.0.json"
            cpath.write_text(json.dumps(client, indent=1, ensure_ascii=False) + "\n",
                             encoding="utf-8")
            created.append(str(cpath))
    audit = {"pack": pid, "status": status, "human_approved": approved,
             "independent_model": None, "research_only_included": research_only_included,
             "issues": issues, "parameters": audit_rows}
    audit_file = Path(audit_path) if audit_path else run / "auto_author_audit.json"
    audit_file.parent.mkdir(parents=True, exist_ok=True)
    audit_file.write_text(json.dumps(audit, indent=1, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    return {"pack_id": pid, "client_id": cid, "status": status, "issues": issues,
            "created": created, "audit_rows": audit_rows, "audit_file": str(audit_file),
            "human_approved": approved, "research_only_included": research_only_included}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--brief")
    ap.add_argument("--draft")
    ap.add_argument("--qc")
    ap.add_argument("--pack-id", default=None)
    ap.add_argument("--out")
    ap.add_argument("--audit")
    ap.add_argument("--client-id")
    ap.add_argument("--client-out")
    ap.add_argument("--run", help="run folder, for preflight / auto-author")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--auto", action="store_true",
                    help="research-driven auto-authoring from proposal.json")
    ap.add_argument("--proposal", help="path to proposal.json (default: <run>/proposal.json)")
    ap.add_argument("--human-approved", action="store_true",
                    help="human approval checkbox; includes research-only options as provisional")
    ap.add_argument("--approval", help="path to approval.json ({approved: true})")
    ap.add_argument("--params", default="STR-11",
                    help="comma-separated parameters a client codebook may override")
    args = ap.parse_args(argv)

    import v21_pack
    if args.auto:
        proposal_path = Path(args.proposal) if args.proposal else None
        run = Path(args.run) if args.run else (
            proposal_path.parent if proposal_path else
            (Path(args.brief).parent if args.brief else Path.cwd()))
        approval = _read(args.approval) if args.approval else None
        try:
            res = auto_author(run, proposal_path=proposal_path,
                              human_approved=args.human_approved,
                              pack_out=args.out, client_out=args.client_out,
                              client_id=args.client_id, pack_id=args.pack_id,
                              audit_path=args.audit, approval=approval)
        except (OSError, ValueError, KeyError) as exc:
            print(f"BLOCKED {exc}")
            return 1
        print(json.dumps(res, ensure_ascii=False, indent=1))
        if res["status"] == "written":
            return 0
        return 2 if res["status"] == "awaiting_approval" else 1
    if not args.brief:
        ap.error("--brief is required unless --auto is used")
    brief = _read(args.brief)
    if args.preflight:
        return preflight(brief, Path(args.run) if args.run else Path(args.brief).parent)
    pack_id, basis, score = v21_pack.select(brief)
    print(json.dumps({"selected": pack_id, "basis": basis, "score": score,
                      "available": v21_pack.available()}, indent=1))
    if not args.draft:
        return 0

    pack_id = args.pack_id or "coffee-1.0"
    draft = _read(args.draft)
    verdicts = _read(args.qc) if args.qc else {}
    accepted, issues = validate(draft, verdicts)
    final, audit = fail_closed(accepted, verdicts)
    pack = build_pack(pack_id, draft.get("category", ""), draft.get("fits", {}), final, draft)

    if args.client_out:
        import hashlib
        wanted = [p.strip() for p in args.params.split(",") if p.strip()]
        spec = {}
        for pid in wanted:
            entry = final.get(pid)
            if not entry:
                continue
            note = (verdicts.get(pid) or {}).get("note") or ""
            spec[pid] = {**entry, "justification": note or "client brief requires its own options"}
        client = {"pack_id": f"{args.client_id or 'client'}-cep-1.0", "version": "1.0",
                  "derived_from": str(args.brief),
                  "brief_hash": hashlib.sha256(Path(args.brief).read_bytes()).hexdigest()[:16],
                  "parameters": spec}
        import v21_pack
        problems = v21_pack.client_problems(v21_pack.Pack(client))
        if problems:
            raise SystemExit("client codebook rejected: " + "; ".join(problems))
        Path(args.client_out).write_text(json.dumps(client, indent=1, ensure_ascii=False),
                                         encoding="utf-8")
        print(f"wrote {args.client_out}")
    if args.out:
        Path(args.out).write_text(json.dumps(pack, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {args.out}")
    if args.audit:
        Path(args.audit).write_text(json.dumps(
            {"pack": pack_id, "issues": issues, "parameters": audit}, indent=1, ensure_ascii=False),
            encoding="utf-8")
        print(f"wrote {args.audit}")
    for row in audit:
        print(f"  {row['parameter']}: {row['outcome']} ({row.get('confidence') or row.get('qc_confidence') or '-'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
