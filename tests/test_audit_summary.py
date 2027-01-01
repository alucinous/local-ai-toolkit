import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from audit_summary import summarize_audit, _GOV, _BASIC, _EXTRA
import toolkit


def fixture(extended=False):
    names = _BASIC + (_EXTRA if extended else ())
    cases = [{"case":n,"status":"passed","elapsed_ms":100,"accounted_tokens":10,"reported_tokens_sum":10}
             for n in names]
    cases[5]["status"] = "mismatch"
    if extended:
        for row in cases:
            row.update(ollama_metrics={"total_duration":100000000,"load_duration":50000000,
                "prompt_eval_duration":20000000,"eval_duration":20000000,
                "prompt_eval_count":8,"eval_count":2},
                memory_before={"status":"ok","total_bytes":1000,"available_bytes":500},
                memory_after={"status":"ok","total_bytes":1000,"available_bytes":400})
        cases[5]["mismatch_kind"] = "expected_literal_absent"
    model = {"model":"fixture:1","status":"completed","cases":cases,
             "passed":len(names)-1,"total":len(names),"english_passed":3,"portuguese_passed":len(names)-4}
    if extended:
        model.update(structured_passed=3,structured_total=3,english_total=3,portuguese_total=9)
    data = {"schema_version":2 if extended else 1,"governance":{"passed":6,"total":6,
                "cases":[{"case":name,"status":"passed","elapsed_ms":1} for name in _GOV]},
            "models":[model],"requested_checks_passed":False,"raw_secret":"not included"}
    if extended:
        data["suite"]="extended-pt-json-v1"
    return data


class AuditSummaryTests(unittest.TestCase):
    def with_report(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"audit.json"
            path.write_text(json.dumps(data),encoding="utf-8")
            return summarize_audit(path)

    def test_original_schema_supported_without_live_requests(self):
        result=self.with_report(fixture())
        self.assertEqual(result["source_audit_schema"],1)
        model=result["models"][0]
        self.assertEqual((model["passed"],model["total"],model["reported_tokens_completed_cases"]),(5,6,60))
        self.assertEqual(model["failed_cases"],["pt_select_fact"])
        self.assertNotIn("not included",str(result))
        self.assertFalse(result["requested_checks_passed"])

    def test_extended_metrics_and_sample_counts(self):
        report=fixture(True)
        report["models"][0]["cases"][1]["ollama_metrics"]=None
        result=self.with_report(report)
        model=result["models"][0]
        self.assertEqual(model["provider_duration_ns"]["load_duration"],{"sum":550000000,"samples":11})
        self.assertEqual(model["provider_decode_tokens_per_second"],100)
        self.assertEqual(model["provider_decode_samples"],11)
        self.assertEqual(model["minimum_sampled_system_available_bytes"],400)
        self.assertEqual(model["memory_samples"],24)
        self.assertEqual(model["mismatch_categories"],{"pt_select_fact":"expected_literal_absent"})

    def test_reject_inconsistent_aggregates_and_types(self):
        for field,value in (("passed",6),("total",True),("english_passed",2)):
            report=fixture();report["models"][0][field]=value
            with self.assertRaises(ValueError):
                self.with_report(report)
        report=fixture();report["requested_checks_passed"]=True
        with self.assertRaises(ValueError):self.with_report(report)
        report=fixture(True);report["models"][0]["cases"][0]["ollama_metrics"]["eval_count"]=9
        with self.assertRaises(ValueError):self.with_report(report)
        report=fixture(True);report["models"][0]["cases"][0]["memory_after"]["available_bytes"]=1001
        with self.assertRaises(ValueError):self.with_report(report)

    def test_unavailable_and_governance_denial(self):
        report=fixture()
        report["models"]=[{"model":"fixture:1","status":"local model not confirmed","cases":[]}]
        self.assertFalse(self.with_report(report)["requested_checks_passed"])
        report["governance"]["cases"][0]["status"]="failed"
        report["governance"]["passed"]=5;report["models"]=[]
        self.assertEqual(self.with_report(report)["governance"]["passed"],5)

    def test_unknown_metrics_do_not_imply_speed(self):
        report=fixture(True)
        for case in report["models"][0]["cases"]:
            case["ollama_metrics"]=None
            case["memory_before"]=case["memory_after"]={"status":"unavailable"}
        model=self.with_report(report)["models"][0]
        self.assertIsNone(model["provider_decode_tokens_per_second"])
        self.assertEqual(model["provider_duration_ns"]["load_duration"]["samples"],0)
        self.assertIsNone(model["minimum_sampled_system_available_bytes"])

    @patch("toolkit.inventory")
    @patch("toolkit.summarize_audit",return_value={"requested_checks_passed":False})
    def test_cli_offline_no_inventory_and_no_live_combination(self, summary, inventory):
        with patch("sys.argv",["toolkit.py","--audit-summary","fixture.json","--json"]),redirect_stdout(io.StringIO()) as out:
            toolkit.main()
        self.assertEqual(json.loads(out.getvalue()),{"requested_checks_passed":False})
        inventory.assert_not_called()
        summary.assert_called_once_with("fixture.json")
        with patch("sys.argv",["toolkit.py","--audit-summary","fixture.json","--models"]), self.assertRaises(SystemExit):
            toolkit.main()
        inventory.assert_not_called()

class RoutingAdvisoryTests(unittest.TestCase):
    def test_partial_result_is_not_automatic_approval(self):
        report=fixture(True)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"audit.json"
            path.write_text(json.dumps(report),encoding="utf-8")
            result=summarize_audit(path)
        candidate=result["routing_advisory"]
        self.assertEqual(candidate["candidates"]["english_literal"],["fixture:1"])
        self.assertEqual(candidate["candidates"]["portuguese_cases"],[])
        self.assertEqual(candidate["candidates"]["strict_json"],["fixture:1"])
        self.assertFalse(candidate["automatic_configuration"])
        self.assertTrue(candidate["requires_human_review"])
        self.assertFalse(result["requested_checks_passed"])

    def test_baseline_no_json_claim_and_cloud_excluded(self):
        report=fixture()
        report["models"][0]["model"]="fixture:cloud"
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"audit.json"
            path.write_text(json.dumps(report),encoding="utf-8")
            result=summarize_audit(path)
        self.assertFalse(result["routing_advisory"]["json_group_tested"])
        self.assertTrue(all(not rows for rows in result["routing_advisory"]["candidates"].values()))
