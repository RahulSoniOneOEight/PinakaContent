"""Pass 1: category/business research intake for v2.1 vocabulary discovery.

Search + short LLM research is done by the agent (for example ChatGPT with web
search) and saved as `category_research.json` in the run folder. This module
validates that intake, builds a deterministic scaffold when no research has been
supplied yet, and hands the research to `v21_discovery.propose` (Pass 2 ->
`proposal.json`). It never calls a model or the network.

Flow:

    pipeline.py <run> research
        1. load or scaffold runs/<run>/category_research.json
        2. if v21_matrix.json exists, reconcile research with observed ads
           -> runs/<run>/proposal.json
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOUND = ("STR-11", "STR-04", "TRU-01", "TRU-04", "FIT-07", "STR-14")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def scaffold(brief, competitors=None, run_name="run"):
    """Deterministic Pass-1 scaffold when the agent supplied no research yet.

    Only brief-supplied entry points/jobs become STR-11 candidates; no option is
    invented. Parameters with no research stay empty and are marked
    not_applicable by the author until observed or researched.
    """
    product = str(brief.get("product_type") or brief.get("product") or "").strip()
    brand = str(brief.get("brand") or "").strip()
    cep, seen = [], set()
    for m in list(brief.get("entry_points") or []) + list(brief.get("jobs") or []):
        m = str(m).strip() if m else ""
        if m and m not in seen:
            seen.add(m)
            cep.append({"option": m, "explainer": "from the brief", "source": "brief.json"})
    comps = (competitors or {}).get("competitors") or []
    return {
        "version": 1,
        "run": run_name,
        "product_type": product,
        "research_model": "scaffold (no external research supplied)",
        "queries": [],
        "sources": [],
        "parameters": {pid: {"candidate_options": [], "not_applicable": False}
                       for pid in BOUND if pid != "STR-11"},
        "client": {"STR-11": {"candidate_options": cep, "brand": brand}},
        "job_fit": {},
        "assets": [],
        "competitors": [c.get("name") for c in comps if isinstance(c, dict) and c.get("name")],
    }


def validate_research(data):
    """Mechanical checks on a supplied research file. Returns a list of issues."""
    from validate import schema_errors
    issues = list(schema_errors(data, "v21_research"))
    params = data.get("parameters") or {}
    for pid in params:
        if pid not in BOUND:
            issues.append(f"parameters.{pid}: not a category-bound parameter")

    def _check(prefix, options):
        seen = set()
        for i, opt in enumerate(options or []):
            label = str(opt.get("option") or "").strip()
            if not label:
                issues.append(f"{prefix}[{i}]: empty option")
                continue
            if len(label.split()) > 8:
                issues.append(f"{prefix}[{i}]: option longer than 8 words")
            if label in seen:
                issues.append(f"{prefix}[{i}]: duplicate option {label!r}")
            seen.add(label)

    for pid, spec in params.items():
        _check(pid, spec.get("candidate_options"))
        relabel = spec.get("relabel")
        if relabel is not None:
            if not isinstance(relabel, dict) or any(
                    not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip()
                    for k, v in relabel.items()):
                issues.append(f"{pid}: relabel must map non-empty labels to non-empty labels")
    _check("client.STR-11", (((data.get("client") or {}).get("STR-11")) or {}).get("candidate_options"))
    return issues


def count_candidates(data):
    n = sum(len((spec or {}).get("candidate_options") or []) for spec in (data.get("parameters") or {}).values())
    n += len((((data.get("client") or {}).get("STR-11")) or {}).get("candidate_options") or [])
    return n


def ingest(run, path=None, write=True):
    """Load supplied research or scaffold one. Returns (data, path, created)."""
    run = Path(run)
    research_path = Path(path) if path else run / "category_research.json"
    if research_path.is_file():
        data = _read(research_path)
        issues = validate_research(data)
        if issues:
            raise ValueError("category_research invalid: " + "; ".join(issues[:6]))
        return data, research_path, False
    brief_path = run / "brief.json"
    brief = _read(brief_path) if brief_path.is_file() else {}
    comp_path = run / "competitors.json"
    competitors = _read(comp_path) if comp_path.is_file() else {}
    data = scaffold(brief, competitors, run.name)
    if write:
        run.mkdir(parents=True, exist_ok=True)
        research_path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n",
                                 encoding="utf-8")
    return data, research_path, True
