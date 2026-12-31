import unittest
from unittest.mock import patch
import gui

class GuiTests(unittest.TestCase):
    @patch("gui.ollama_check")
    @patch("gui.vram_inventory", return_value={"status":"unavailable","gpus":[]})
    @patch("gui.hardware_inventory", return_value={"status":"unavailable"})
    @patch("gui.inventory", return_value={"os":"Windows"})
    def test_opt_in(self, inventory, hardware, vram, ollama):
        self.assertNotIn("ollama", gui.collect())
        ollama.assert_not_called()
        ollama.return_value = {"status":"ok"}
        self.assertEqual(gui.collect(True)["ollama"]["status"], "ok")
        ollama.assert_called_once()
