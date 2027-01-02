"""Version and offline CLI contract checks."""
import subprocess
import sys
from pathlib import Path
import unittest
import toolkit

ROOT = Path(__file__).resolve().parents[1]

class ReleaseTests(unittest.TestCase):
    def test_version(self):
        result = subprocess.run([sys.executable, str(ROOT/"toolkit.py"), "--version"],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), f"Local AI Toolkit {toolkit.VERSION}")

    def test_default_cli_does_not_collect_optional_sections(self):
        import json
        result = subprocess.run([sys.executable, str(ROOT/"toolkit.py"), "--json"],
                                capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        self.assertEqual(set(data), {"os","architecture","python_version","disk_free_bytes","tools"})

    def test_synthetic_examples_are_comparable_without_inventing_model_additions(self):
        from comparison import compare_reports
        report = compare_reports(ROOT/"examples/before.json", ROOT/"examples/after.json")
        self.assertEqual(report["disk_free_delta_bytes"], -2_000_000_000)
        self.assertEqual(report["readiness"]["changes"]["docker"]["after"]["status"],"ready")
        self.assertIsNone(report["models"]["changes"])
