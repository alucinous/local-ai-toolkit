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

    @patch("hardware.platform.system", return_value="Windows")
    @patch("hardware.subprocess.run")
    def test_validates_shape_and_drops_unknown_fields(self, run, system):
        import json
        valid = {"cpu":[{"Name":"Synthetic CPU","NumberOfCores":4,
                         "NumberOfLogicalProcessors":8,"serial":"private"}],
                 "gpu":[{"Name":"Synthetic GPU","secret":"private"}],
                 "ram_bytes":16*1024**3}
        run.return_value.stdout = json.dumps(valid)
        result = hardware.hardware_inventory()
        self.assertEqual(result["status"],"ok")
        self.assertNotIn("private",str(result))
        for key,value in (("ram_bytes",True),("ram_bytes",0),("gpu",{}),
                          ("cpu",[{"Name":"x","NumberOfCores":True}]),
                          ("gpu",[{"Name":"bad\nname"}])):
            with self.subTest(key=key,value=value):
                run.return_value.stdout = json.dumps({**valid,key:value})
                self.assertEqual(hardware.hardware_inventory(),{"status":"unavailable"})
