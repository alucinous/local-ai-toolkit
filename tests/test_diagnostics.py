import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import json
import diagnostics

class DiagnosticsTests(unittest.TestCase):
    def test_cpu_unknown(self):
        self.assertEqual(diagnostics.cpu_guidance({})["status"], "unavailable")

    def test_cpu_budget(self):
        result = diagnostics.cpu_guidance({"status":"ok","ram_bytes":16*1024**3})
        self.assertEqual(result["candidate_parameter_billions"], [3,7])

    @patch("readiness.urllib.request.build_opener")
    def test_ollama_offline(self, opener):
        opener.return_value.open.side_effect = OSError()
        self.assertEqual(diagnostics.ollama_check()["status"], "unavailable")

    def test_export_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"report.json"
            diagnostics.export_report({"test": True}, path)
            self.assertEqual(json.loads(path.read_text()), {"test": True})
            with self.assertRaises(FileExistsError):
                diagnostics.export_report({}, path)

    def test_txt(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"report.txt"
            diagnostics.export_report({"test": True}, path)
            self.assertIn("test: true", path.read_text())

    def test_invalid_ram_never_generates_guidance(self):
        for ram in (True, -1, 0, 2**63, "1024"):
            self.assertEqual(diagnostics.cpu_guidance({"status":"ok","ram_bytes":ram}),
                             {"status":"unavailable"})
