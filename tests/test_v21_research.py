import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import v21_discovery as disc  # noqa: E402
import v21_pack_author as author  # noqa: E402
import v21_research as research  # noqa: E402
from v21_pack import Pack, client_problems  # noqa: E402
from validate import schema_errors  # noqa: E402
import pipeline  # noqa: E402


def _opt(n, prefix="obs", research_only=False):
    return [{"option": f"{prefix}{i}", "explainer": "", "evidence": [] if research_only else ["C0-1"],
             "confidence": "low" if research_only else "medium", "observed": not research_only,
             "research_only": research_only} for i in range(n)]


def _proposal(str11=8, str04=9, tr1=12, tr4=9, f7=7, str14=10, extra=None, sample="Directional"):
    extra = extra or {}

    def spec(pid, n):
        return {"proposed_options": _opt(n, f"{pid}-o") + _opt(extra.get(pid, 0), f"{pid}-r", True),
                "kept_from_core": [], "not_applicable": False}

    return {
        "version": 1, "run": "test", "product_type": "widget",
        "sample": {"focal": 1, "rivals": 2, "confidence": sample},
        "vertical": {
            "pack_id": None, "category": "widget",
            "fits": {"product_types": ["widget"], "keywords": [], "excludes": []},
            "parameters": {
                "STR-14": spec("STR-14", str14), "TRU-01": spec("TRU-01", tr1),
                "TRU-04": spec("TRU-04", tr4), "STR-04": spec("STR-04", str04),
                "FIT-07": spec("FIT-07", f7),
            },
            "job_fit": {},
        },
        "client": {"STR-11": {**spec("STR-11", str11), "count": str11}},
        "assets": [],
        "unapproved_fallback": True,
        "proposed_new_core_options": [],
    }


class ResearchTests(unittest.TestCase):
    def test_scaffold_uses_brief_entry_points_and_validates_schema(self):
        data = research.scaffold(
            {"brand": "Acme", "product_type": "widget",
             "entry_points": ["Gift for a friend", "Desk upgrade"], "jobs": ["Stocking filler"]},
            {"competitors": [{"name": "RivalCo"}]}, "acme")
        self.assertEqual([o["option"] for o in data["client"]["STR-11"]["candidate_options"]],
                         ["Gift for a friend", "Desk upgrade", "Stocking filler"])
        self.assertEqual(schema_errors(data, "v21_research"), [])
        self.assertEqual(research.count_candidates(data), 3)

    def test_validate_research_rejects_unknown_param_and_long_label(self):
        data = research.scaffold({"product_type": "widget"}, {}, "acme")
        data["parameters"]["STR-99"] = {"candidate_options": []}
        data["parameters"]["STR-04"] = {"candidate_options": [
            {"option": "this label is far too long to fit the eight word limit"}]}
        issues = research.validate_research(data)
        self.assertTrue(any("not a category-bound parameter" in i for i in issues))
        self.assertTrue(any("longer than 8 words" in i for i in issues))


class ReconcileTests(unittest.TestCase):
    def test_reconcile_three_buckets(self):
        proposal = {
            "version": 1, "run": "test", "product_type": "widget",
            "sample": {"focal": 1, "rivals": 2, "confidence": "Directional"},
            "vertical": {"pack_id": None, "category": "widget", "fits": {},
                         "parameters": {"STR-04": {
                             "proposed_options": _opt(1, "obs") + [{
                                 "option": "Observed Only", "evidence": ["C1-1"],
                                 "confidence": "low", "observed": True, "research_only": False}],
                             "kept_from_core": [], "not_applicable": False}},
                         "job_fit": {}},
            "client": {"STR-11": {"proposed_options": [], "kept_from_core": [], "count": 0}},
            "assets": [], "unapproved_fallback": True, "proposed_new_core_options": [],
        }
        research_data = {
            "parameters": {"STR-04": {"candidate_options": [
                {"option": "obs0", "explainer": "ea", "source": "https://x"},
                {"option": "Research Only", "explainer": "eb", "source": "https://y"}],
                "relabel": {"Dermat / expert": "Vet / nutrition expert"}}},
            "client": {"STR-11": {"candidate_options": [
                {"option": "Morning first cup", "explainer": "wake up", "source": "https://z"}]}},
            "STR-14_placeholder": None,
        }
        research_data["parameters"]["STR-14"] = {
            "candidate_options": [], "not_applicable": True,
            "display_name": "Persona need", "reason": "no skin concern in pet food"}
        out = disc.reconcile(research_data, proposal)
        by = {e["option"]: e for e in out["vertical"]["parameters"]["STR-04"]["proposed_options"]}
        self.assertTrue(by["obs0"]["observed"])
        self.assertFalse(by["obs0"]["research_only"])
        self.assertEqual(by["obs0"]["explainer"], "ea")
        self.assertEqual(by["obs0"]["source"], "https://x")
        self.assertFalse(by["Research Only"]["observed"])
        self.assertTrue(by["Research Only"]["research_only"])
        self.assertEqual(by["Research Only"]["evidence"], [])
        self.assertEqual(by["Research Only"]["confidence"], "low")
        self.assertTrue(by["Observed Only"]["observed"])
        new_opts = [x["option"] for x in out["proposed_new_core_options"]]
        self.assertIn("Observed Only", new_opts)
        self.assertNotIn("obs0", new_opts)
        cep = out["client"]["STR-11"]["proposed_options"]
        self.assertEqual(cep[0]["option"], "Morning first cup")
        self.assertTrue(cep[0]["research_only"])
        self.assertTrue(out["vertical"]["parameters"]["STR-14"]["not_applicable"])
        self.assertEqual(out["vertical"]["parameters"]["STR-14"].get("display_name"), "Persona need")
        self.assertEqual(out["vertical"]["parameters"]["STR-14"].get("reason"), "no skin concern in pet food")
        self.assertTrue(out["research_applied"])
        self.assertEqual(out["vertical"]["parameters"]["STR-04"]["relabel"],
                         {"Dermat / expert": "Vet / nutrition expert"})
        full = _proposal()
        full["vertical"]["parameters"]["STR-04"]["relabel"] = {
            "Dermat / expert": "Vet / nutrition expert"}
        draft, _ = disc.map_to_draft(full)
        self.assertEqual(draft["parameters"]["STR-04"]["relabel"],
                         {"Dermat / expert": "Vet / nutrition expert"})

    def test_map_to_draft_excludes_research_only_by_default(self):
        proposal = _proposal(str04=8, extra={"STR-04": 2})
        draft, qc = disc.map_to_draft(proposal)
        opts = draft["parameters"]["STR-04"]["options"]
        self.assertEqual(len(opts), 8)
        self.assertFalse(any(o["option"].endswith("-r0") for o in opts))
        self.assertEqual(qc["STR-04"]["confidence"], "medium")

        draft2, qc2 = disc.map_to_draft(proposal, include_research_only=True)
        self.assertEqual(len(draft2["parameters"]["STR-04"]["options"]), 10)
        self.assertIn("human-approved research-only", qc2["STR-04"]["note"])

    def test_map_to_draft_drops_param_with_only_research_only_options(self):
        proposal = _proposal(tr4=0, extra={"TRU-04": 8})
        draft, qc = disc.map_to_draft(proposal)
        self.assertEqual(draft["parameters"]["TRU-04"]["status"], "not_applicable")
        self.assertIn("research-only excluded", draft["parameters"]["TRU-04"]["reason"])
        draft2, _ = disc.map_to_draft(proposal, include_research_only=True)
        self.assertEqual(draft2["parameters"]["TRU-04"]["status"], "options")
        self.assertEqual(len(draft2["parameters"]["TRU-04"]["options"]), 8)


class AutoAuthorTests(unittest.TestCase):
    def _run(self, folder):
        run = Path(folder) / "acme"
        run.mkdir()
        (run / "brief.json").write_text(json.dumps(
            {"brand": "Acme", "product": "Widget", "product_type": "widget"}), encoding="utf-8")
        return run

    def test_auto_author_awaits_approval_then_writes_pack_and_client(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            run = self._run(folder)
            (run / "proposal.json").write_text(json.dumps(_proposal()), encoding="utf-8")
            pack_out = Path(folder) / "widget-1.0.json"
            client_out = Path(folder) / "acme-cep-1.0.json"
            res = author.auto_author(run, pack_out=pack_out, client_out=client_out)
            self.assertEqual(res["status"], "awaiting_approval")
            self.assertEqual(res["created"], [])
            self.assertFalse(pack_out.exists())
            self.assertFalse(client_out.exists())

            res2 = author.auto_author(run, human_approved=True,
                                      pack_out=pack_out, client_out=client_out)
            self.assertEqual(res2["status"], "written")
            self.assertTrue(pack_out.is_file())
            self.assertTrue(client_out.is_file())
            pack = json.loads(pack_out.read_text(encoding="utf-8"))
            self.assertEqual(pack["pack_id"], "widget-1.0")
            self.assertEqual(pack["qc_by"], "human-approved (no independent model)")
            Pack(pack)
            client = json.loads(client_out.read_text(encoding="utf-8"))
            self.assertEqual(client_problems(Pack(client)), [])
            audit = json.loads(Path(res2["audit_file"]).read_text(encoding="utf-8"))
            self.assertTrue(audit["human_approved"])

    def test_auto_author_research_only_options_ship_provisional_when_approved(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            run = self._run(folder)
            (run / "proposal.json").write_text(
                json.dumps(_proposal(str04=8, extra={"STR-04": 2})), encoding="utf-8")
            pack_out = Path(folder) / "widget-1.0.json"
            client_out = Path(folder) / "acme-cep-1.0.json"
            res = author.auto_author(run, human_approved=True,
                                     pack_out=pack_out, client_out=client_out)
            self.assertEqual(res["status"], "written")
            self.assertTrue(res["research_only_included"])
            pack = json.loads(pack_out.read_text(encoding="utf-8"))
            self.assertEqual(len(pack["parameters"]["STR-04"]["options"]), 10)
            self.assertTrue(pack["parameters"]["STR-04"].get("provisional"))

    def test_auto_author_approved_writes_client_codebook_with_research_only_cep(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            run = self._run(folder)
            (run / "proposal.json").write_text(
                json.dumps(_proposal(str11=2, extra={"STR-11": 6})), encoding="utf-8")
            pack_out = Path(folder) / "widget-1.0.json"
            client_out = Path(folder) / "acme-cep-1.0.json"
            res = author.auto_author(run, human_approved=True,
                                     pack_out=pack_out, client_out=client_out)
            self.assertEqual(res["status"], "written")
            client = json.loads(client_out.read_text(encoding="utf-8"))
            self.assertEqual(len(client["parameters"]["STR-11"]["options"]), 8)
            self.assertTrue(client["parameters"]["STR-11"].get("provisional"))
            self.assertEqual(client_problems(Pack(client)), [])

    def test_relabel_and_job_fit_survive_auto_author(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            run = self._run(folder)
            proposal = _proposal()
            proposal["vertical"]["parameters"]["TRU-01"]["relabel"] = {
                "Dermat / expert": "Vet / nutrition expert", "Dermat": "Vet"}
            proposal["vertical"]["job_fit"] = {
                "Conversion": {"must_haves": ["Named buy route"], "red_flags": ["No buy route"]}}
            (run / "proposal.json").write_text(json.dumps(proposal), encoding="utf-8")
            pack_out = Path(folder) / "widget-1.0.json"
            client_out = Path(folder) / "acme-cep-1.0.json"
            res = author.auto_author(run, human_approved=True,
                                     pack_out=pack_out, client_out=client_out)
            self.assertEqual(res["status"], "written")
            pack = json.loads(pack_out.read_text(encoding="utf-8"))
            self.assertEqual(pack["parameters"]["TRU-01"]["relabel"],
                             {"Dermat / expert": "Vet / nutrition expert", "Dermat": "Vet"})
            self.assertEqual(pack["job_fit"]["Conversion"]["must_haves"], ["Named buy route"])

    def test_validate_research_rejects_invalid_relabel(self):
        data = research.scaffold({"product_type": "widget"}, {}, "acme")
        data["parameters"]["TRU-01"] = {"candidate_options": [],
                                        "relabel": {"": "Vet"}}
        issues = research.validate_research(data)
        self.assertTrue(any("relabel" in i for i in issues))

    def test_auto_author_requires_proposal(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            run = self._run(folder)
            with self.assertRaises(FileNotFoundError):
                author.auto_author(run, human_approved=True)


class PipelineResearchTests(unittest.TestCase):
    def test_research_stage_scaffolds_and_reconciles_proposal(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder) / "acme"
            run.mkdir()
            (run / "brief.json").write_text(json.dumps(
                {"brand": "Acme", "product": "Widget", "product_type": "widget",
                 "entry_points": ["Gift for a friend"], "jobs": []}), encoding="utf-8")
            creatives = [{"id": "C0-1", "brand": "Acme"}, {"id": "C1-1", "brand": "RivalCo"},
                         {"id": "C2-1", "brand": "RivalCo"}]
            params = [{"id": pid, "name": pid, "type": "Choice", "pick": "One",
                       "labels": {"C0-1": "", "C1-1": "", "C2-1": ""}}
                      for pid in ("STR-11", "STR-04", "TRU-01", "TRU-04", "FIT-07",
                                  "STR-14", "STR-03", "REM-01")]
            (run / "v21_matrix.json").write_text(json.dumps(
                {"version": 1, "brand": "Acme", "product": "Widget",
                 "creatives": creatives, "parameters": params}), encoding="utf-8")
            self.assertEqual(pipeline.research_run(run), 0)
            self.assertTrue((run / "category_research.json").is_file())
            proposal = json.loads((run / "proposal.json").read_text(encoding="utf-8"))
            self.assertEqual(schema_errors(proposal, "v21_proposal"), [])
            cep = [o["option"] for o in proposal["client"]["STR-11"]["proposed_options"]]
            self.assertIn("Gift for a friend", cep)

    def test_research_rejects_invalid_supplied_file(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder) / "acme"
            run.mkdir()
            (run / "brief.json").write_text(json.dumps({"product_type": "widget"}), encoding="utf-8")
            (run / "category_research.json").write_text(json.dumps(
                {"version": 1, "run": "acme", "product_type": "widget",
                 "parameters": {"STR-99": {"candidate_options": []}}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                research.ingest(run)


if __name__ == "__main__":
    unittest.main()
