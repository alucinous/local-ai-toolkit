import unittest
from unittest.mock import patch
import advisor

class AdvisorTests(unittest.TestCase):
    @patch("advisor.shutil.which", return_value=None)
    def test_missing(self, which):
        self.assertEqual(advisor.vram_inventory()["status"], "unavailable")

    @patch("advisor.shutil.which", return_value="nvidia-smi")
    @patch("advisor.subprocess.run")
    def test_parse(self, run, which):
        run.return_value.stdout = "GPU A, 8192, 7000\nGPU B, 4096, 3000"
        data = advisor.vram_inventory()
        self.assertEqual(len(data["gpus"]), 2)
        self.assertEqual(advisor.recommend(data)["candidate_parameter_billions"], [3])

    def test_unknown(self):
        self.assertIsNone(advisor.recommend({"status":"unavailable","gpus":[]})["free_mib"])

    def test_threshold(self):
        data = {"status":"ok","gpus":[{"free_mib":8192}]}
        self.assertEqual(advisor.recommend(data)["candidate_parameter_billions"], [3,7])

    @patch("advisor.shutil.which", return_value="nvidia-smi")
    @patch("advisor.subprocess.run")
    def test_bad_gpu_rows_fail_closed(self, run, which):
        for row in (" ,100,10","GPU,100,101","GPU,-1,0","GPU,100,N/A",
                    "GPU,2147483648,1","GPU,100"):
            with self.subTest(row=row):
                run.return_value.stdout = row
                self.assertEqual(advisor.vram_inventory(),{"status":"unavailable","gpus":[]})
