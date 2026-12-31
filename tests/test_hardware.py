import unittest
from unittest.mock import patch
import subprocess
import hardware

class HardwareTests(unittest.TestCase):
    @patch("hardware.platform.system", return_value="Linux")
    def test_unsupported(self, system):
        self.assertEqual(hardware.hardware_inventory(), {"status": "unsupported"})

    @patch("hardware.platform.system", return_value="Windows")
    @patch("hardware.subprocess.run")
    def test_success(self, run, system):
        run.return_value.stdout = '{"cpu":[],"gpu":[],"ram_bytes":16384}'
        self.assertEqual(hardware.hardware_inventory()["ram_bytes"], 16384)

    @patch("hardware.platform.system", return_value="Windows")
    @patch("hardware.subprocess.run", side_effect=subprocess.TimeoutExpired("powershell", 20))
    def test_timeout(self, run, system):
        self.assertEqual(hardware.hardware_inventory(), {"status": "unavailable"})

    @patch("hardware.platform.system", return_value="Windows")
    @patch("hardware.subprocess.run")
    def test_invalid_json(self, run, system):
        run.return_value.stdout = "invalid"
        self.assertEqual(hardware.hardware_inventory(), {"status": "unavailable"})
