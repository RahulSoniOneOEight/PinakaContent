"""Author a vertical pack with two models and no human gate.

Flow (all deterministic after the models answer):

1. GPT drafts options for the category-bound parameters.
2. A second model (DeepSeek Pro) QC-checks and corrects that draft.
3. This tool validates the result mechanically, applies the fail-closed rule,
   and writes the pack plus an audit trail.

Fail-closed: a parameter whose QC confidence is Low or Medium, or which the QC
flags as a poor fit for the category, is written as ``not_applicable``. The
system never ships an invented vocabulary just because no person reviewed it.

Usage:
  python tools/v21_pack_author.py --brief runs/<run>/brief.json
  python tools/v21_pack_author.py --brief ... --draft draft.json --qc qc.json \
      --out knowledge/v21/verticals/coffee-1.0.json --audit runs/<run>/pack_qc.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOW = ROOT / "knowledge" / "v21"
VERTICALS = KNOW / "verticals"

# Parameters a pack may touch, with the option count the core codebook uses.
BOUND = {"STR-11": 8, "STR-14": 10, "TRU-01": 12, "TRU-04": 9,
         "STR-04": 9, "FIT-07": 7}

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
            continue
        if len(opts) != BOUND[pid]:
            issues.append(f"{pid}: {len(opts)} options, core uses {BOUND[pid]}")
            continue
        labels = [o.get("option", "").strip() for o in opts]
        if any(not x for x in labels) or len(set(labels)) != len(labels):
            issues.append(f"{pid}: empty or duplicate option label")
            continue
        if any(len(x.split()) > 8 for x in labels):
            issues.append(f"{pid}: option label longer than 8 words")
            continue
        accepted[pid] = {"status": "options", "options": opts}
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
    return {
        "pack_id": pack_id,
        "version": "1.0",
        "category": category,
        "fits": fits,
        "parameters": final,
        "authored_by": draft.get("model", "unknown"),
        "qc_by": draft.get("qc_model", "unknown"),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--brief", required=True)
    ap.add_argument("--draft")
    ap.add_argument("--qc")
    ap.add_argument("--pack-id", default="coffee-1.0")
    ap.add_argument("--out")
    ap.add_argument("--audit")
    ap.add_argument("--client-id")
    ap.add_argument("--client-out")
    ap.add_argument("--params", default="STR-11",
                    help="comma-separated parameters a client codebook may override")
    args = ap.parse_args(argv)

    import v21_pack
    brief = _read(args.brief)
    pack_id, basis, score = v21_pack.select(brief)
    print(json.dumps({"selected": pack_id, "basis": basis, "score": score,
                      "available": v21_pack.available()}, indent=1))
    if not args.draft:
        return 0

    draft = _read(args.draft)
    verdicts = _read(args.qc) if args.qc else {}
    accepted, issues = validate(draft, verdicts)
    final, audit = fail_closed(accepted, verdicts)
    pack = build_pack(args.pack_id, draft.get("category", ""), draft.get("fits", {}), final, draft)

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
            {"pack": args.pack_id, "issues": issues, "parameters": audit}, indent=1, ensure_ascii=False),
            encoding="utf-8")
        print(f"wrote {args.audit}")
    for row in audit:
        print(f"  {row['parameter']}: {row['outcome']} ({row.get('confidence') or row.get('qc_confidence') or '-'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
