import unittest

from envkeys import scan_keys


class ScanKeysTests(unittest.TestCase):
  def test_recognizes_common_declarations(self):
    keys, duplicates = scan_keys([
      "# comment\n",
      "\n",
      " API_URL=https://example.test\n",
      "\texport TOKEN = opaque\n",
      "not a declaration\n",
      "PORT=8080 # value remains opaque\n",
    ])

    self.assertEqual(["API_URL", "TOKEN", "PORT"], keys)
    self.assertEqual({}, duplicates)

  def test_preserves_order_and_reports_duplicate_lines(self):
    keys, duplicates = scan_keys([
      "TOKEN=first\n",
      "MODE=dev\n",
      "TOKEN=second\n",
      "MODE=prod\n",
      "OTHER=value\n",
    ])

    self.assertEqual(["TOKEN", "MODE", "OTHER"], keys)
    self.assertEqual({"TOKEN": [1, 3], "MODE": [2, 4]}, duplicates)
