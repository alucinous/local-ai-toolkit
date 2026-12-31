import unittest
from unittest.mock import patch
import toolkit

class InventoryTests(unittest.TestCase):
    @patch("toolkit.shutil.which", return_value=None)
    def test_missing_tools(self, mock_which):
        result = toolkit.inventory()
        self.assertEqual(set(result["tools"]), set(toolkit.TOOLS))
        self.assertFalse(any(result["tools"].values()))

    @patch("toolkit.shutil.which", return_value="mock-path")
    def test_found_tools(self, mock_which):
        self.assertTrue(all(toolkit.inventory()["tools"].values()))

    def test_disk_free(self):
        self.assertGreaterEqual(toolkit.inventory()["disk_free_bytes"], 0)

if __name__ == "__main__":
    unittest.main()
