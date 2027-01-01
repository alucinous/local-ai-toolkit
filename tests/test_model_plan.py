import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import toolkit
from model_plan import nemotron_plan

class ModelPlanTests(unittest.TestCase):
    def test_16_gib_recommends_small_model_not_30b_or_super(self):
        plan=nemotron_plan({"status":"ok","ram_bytes":16*1024**3},100*1024**3)
        rows={row["tag"]:row for row in plan["local_candidates"]}
        self.assertEqual(rows["nemotron-3-nano:4b"]["cpu_ram_assessment"],"candidate for local trial")
        self.assertIn("not recommended",rows["nemotron-3-nano:30b"]["cpu_ram_assessment"])
        self.assertIn("not recommended",rows["nemotron-3-super:120b"]["cpu_ram_assessment"])
        self.assertFalse(plan["ultra"]["local_ollama_tag_verified"])
        self.assertFalse(plan["ultra"]["billing_or_trial_eligibility_verified"])

    def test_unknown_ram_or_insufficient_current_drive(self):
        plan=nemotron_plan({"status":"unavailable"},10)
        self.assertTrue(all(row["cpu_ram_assessment"]=="ram unknown" for row in plan["local_candidates"]))
        self.assertTrue(all(row["current_drive_disk_assessment"]=="below advertised weights" for row in plan["local_candidates"]))
        self.assertIsNone(nemotron_plan({"status":"ok","ram_bytes":True},None)["installed_ram_bytes"])

    @patch("toolkit.inventory",return_value={"disk_free_bytes":100})
    @patch("toolkit.hardware_inventory",return_value={"status":"unsupported"})
    @patch("toolkit.readiness_report")
    @patch("toolkit.installed_models")
    def test_cli_no_services(self, models, readiness, hardware, inventory):
        with patch("sys.argv",["toolkit.py","--nemotron-plan","--json"]),redirect_stdout(io.StringIO()) as out:
            toolkit.main()
        self.assertIn("nemotron_plan",json.loads(out.getvalue()))
        hardware.assert_called_once()
        readiness.assert_not_called()
        models.assert_not_called()
