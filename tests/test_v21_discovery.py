import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import v21_discovery as disc  # noqa: E402
from validate import schema_errors  # noqa: E402
from v21_pack_author import CORE_COUNTS, validate  # noqa: E402
from v21_pack import Pack, client_problems  # noqa: E402

PILOT = ROOT / "runs" / "blue-tokai-2026-11-29"


def _matrix(creatives=("C0-1", "C1-1", "C2-1"), brand="Brand"):
    params = []
    for pid in ("STR-11", "STR-14", "TRU-01", "TRU-04", "STR-04", "FIT-07",
                "STR-03", "REM-01"):
        params.append({"gate": "0 · Strategy", "id": pid, "name": pid,
                       "type": "Choice", "pick": "One",
                       "labels": {c: "" for c in creatives}})
    return {
        "version": 1, "brand": brand, "product": "Product",
        "creatives": [{"id": c, "brand": brand if c == "C0-1" else "Rival"}
                      for c in creatives],
        "parameters": params,
    }


def _proposal_with_counts(str11=8, str04=9, tr1=12, tr4=9, f7=7, str14=10):
    def opts(n):
        return [{"option": f"opt{i}", "explainer": "", "score": "?"} for i in range(n)]

    def proposed(n):
        return [{"option": f"opt{i}", "evidence": ["C0-1"], "confidence": "medium"}
                for i in range(n)]

    return {
        "version": 1, "run": "test", "product_type": "test product",
        "sample": {"focal": 1, "rivals": 2, "confidence": "Directional"},
        "vertical": {
            "pack_id": None, "category": "test product",
            "fits": {"product_types": ["test product"], "keywords": [], "excludes": []},
            "parameters": {
                "STR-14": {"proposed_options": proposed(str14), "kept_from_core": [],
                           "not_applicable": False},
                "TRU-01": {"proposed_options": proposed(tr1), "kept_from_core": [],
                           "not_applicable": False},
                "TRU-04": {"proposed_options": proposed(tr4), "kept_from_core": [],
                           "not_applicable": False},
                "STR-04": {"proposed_options": proposed(str04), "kept_from_core": [],
                           "not_applicable": False},
                "FIT-07": {"proposed_options": proposed(f7), "kept_from_core": [],
                           "not_applicable": False},
            },
            "job_fit": {},
        },
        "client": {"STR-11": {"proposed_options": proposed(str11), "kept_from_core": [],
                              "count": str11}},
        "assets": [],
        "unapproved_fallback": True,
        "proposed_new_core_options": [],
    }


class DiscoveryTests(unittest.TestCase):
    def test_observed_splits_core_from_proposed(self):
        labels = {"C0-1": "Fast results", "C1-1": "Value / deal", "C2-1": "Value / deal"}
        proposed, kept = disc._observed("STR-04", labels, {"STR-04": {"Fast results"}}, ["C0-1"])
        self.assertEqual([k["option"] for k in kept], ["Fast results"])
        self.assertEqual([p["option"] for p in proposed], ["Value / deal"])
        self.assertEqual(proposed[0]["evidence"], ["C1-1", "C2-1"])
        self.assertEqual(proposed[0]["confidence"], "medium")

    def test_aggregate_returns_non_vocab_labels_with_evidence(self):
        m = _matrix()
        for p in m["parameters"]:
            if p["id"] == "STR-04":
                p["labels"] = {"C0-1": "Value / deal", "C1-1": "Value / deal",
                               "C2-1": "Fast results"}
        found = disc.aggregate(m, vocab={"STR-04": {"Fast results"}})
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["option"], "Value / deal")
        self.assertEqual(found[0]["count"], 2)
        self.assertEqual(found[0]["evidence"], ["C0-1", "C1-1"])

    def test_placeholders_are_never_vocabulary(self):
        m = _matrix()
        for p in m["parameters"]:
            if p["id"] == "STR-04":
                p["labels"] = {"C0-1": "None", "C1-1": "n/a (image)", "C2-1": "Not visible"}
        self.assertEqual(disc.aggregate(m, vocab={"STR-04": set()}), [])

    def test_map_to_draft_roundtrips_through_author_validate(self):
        draft, qc = disc.map_to_draft(_proposal_with_counts())
        accepted, issues = validate(draft, qc)
        self.assertEqual(issues, [])
        self.assertEqual(set(accepted), set(CORE_COUNTS))

    def test_map_to_draft_marks_short_param_not_applicable(self):
        proposal = _proposal_with_counts(str04=3)  # 3 < range min 6
        draft, qc = disc.map_to_draft(proposal)
        self.assertEqual(draft["parameters"]["STR-04"]["status"], "not_applicable")
        self.assertTrue(qc["STR-04"]["flag"])

    def test_deviation_from_core_count_needs_rationale(self):
        draft = {"parameters": {"STR-04": {"status": "options",
                                           "options": [{"option": f"o{i}"} for i in range(8)]}}}
        accepted, issues = validate(draft, {})
        self.assertTrue(any("count_rationale" in i for i in issues))
        draft["parameters"]["STR-04"]["count_rationale"] = "new category needs 8"
        accepted, issues = validate(draft, {})
        self.assertEqual(issues, [])

    def test_more_options_than_template_capacity_is_rejected(self):
        draft = {"parameters": {"STR-04": {"status": "options", "count_rationale": "x",
                                           "options": [{"option": f"o{i}"} for i in range(10)]}}}
        accepted, issues = validate(draft, {})
        self.assertTrue(any("outside range" in i for i in issues))

    def test_client_str11_relaxed_to_range(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            brief = Path(folder) / "brief.json"
            brief.write_text(json.dumps({"product_type": "test"}), encoding="utf-8")
            codebook = disc.client_codebook(_proposal_with_counts(str11=7), brief, "client")
        self.assertEqual(client_problems(Pack(codebook)), [])
        # Without the rationale the deviation must be flagged.
        codebook["parameters"]["STR-11"]["count_rationale"] = None
        problems = client_problems(Pack(codebook))
        self.assertTrue(any("count_rationale" in p for p in problems))

    def test_schema_files_validate_shipped_packs_and_client(self):
        for rel, name in (("knowledge/v21/verticals/coffee-1.0.json", "v21_pack"),
                          ("knowledge/v21/verticals/beauty-1.0.json", "v21_pack"),
                          ("knowledge/v21/clients/blue-tokai-cep-1.0.json", "v21_client_pack")):
            data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            self.assertEqual(schema_errors(data, name), [], rel)

    @unittest.skipUnless(PILOT.is_dir(), "Blue Tokai pilot is not present")
    def test_propose_on_real_run_is_schema_valid_and_directional(self):
        proposal = disc.propose(PILOT)
        self.assertEqual(schema_errors(proposal, "v21_proposal"), [])
        self.assertEqual(proposal["sample"]["confidence"], "Directional")
        cep = [o["option"] for o in proposal["client"]["STR-11"]["proposed_options"]]
        self.assertIn("Morning first cup", cep)


if __name__ == "__main__":
    unittest.main()
