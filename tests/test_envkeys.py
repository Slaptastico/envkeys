import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from envkeys import main, scan_keys


SCRIPT_PATH = Path(__file__).parents[1] / "envkeys.py"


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


class MainTests(unittest.TestCase):
  def test_matching_files_return_success(self):
    with tempfile.TemporaryDirectory() as directory:
      reference = Path(directory) / "reference.env"
      candidate = Path(directory) / "candidate.env"
      reference.write_text("API_URL=reference\nTOKEN=reference\n", encoding="utf-8")
      candidate.write_text("TOKEN=candidate\nAPI_URL=candidate\n", encoding="utf-8")
      output = io.StringIO()

      with redirect_stdout(output):
        result = main([str(reference), str(candidate)])

    self.assertEqual(0, result)
    self.assertEqual("Key sets match.\n", output.getvalue())

  def test_matching_files_accept_utf8_byte_order_mark(self):
    with tempfile.TemporaryDirectory() as directory:
      reference = Path(directory) / "reference.env"
      candidate = Path(directory) / "candidate.env"
      reference.write_bytes(b"\xef\xbb\xbfAPI_URL=opaque\n")
      candidate.write_text("API_URL=opaque\n", encoding="utf-8")
      output = io.StringIO()

      with redirect_stdout(output):
        result = main([str(reference), str(candidate)])

    self.assertEqual(0, result)
    self.assertEqual("Key sets match.\n", output.getvalue())

  def test_findings_report_keys_without_values(self):
    with tempfile.TemporaryDirectory() as directory:
      reference = Path(directory) / "reference.env"
      candidate = Path(directory) / "candidate.env"
      reference.write_text(
        "ZETA=secret\n"
        "ALPHA=secret\n"
        "TOKEN=secret\n"
        "MODE=secret\n"
        "TOKEN=secret\n"
        "MODE=secret\n",
        encoding="utf-8",
      )
      candidate.write_text(
        "BETA=secret\n"
        "DEBUG=secret\n"
        "CACHE=secret\n"
        "DEBUG=secret\n"
        "CACHE=secret\n",
        encoding="utf-8",
      )
      output = io.StringIO()

      with redirect_stdout(output):
        result = main([str(reference), str(candidate)])

    text = output.getvalue()
    self.assertEqual(1, result)
    self.assertEqual(
      f"Missing from {candidate}:\n"
      "  ZETA\n"
      "  ALPHA\n"
      "  TOKEN\n"
      "  MODE\n"
      f"Only in {candidate}:\n"
      "  BETA\n"
      "  DEBUG\n"
      "  CACHE\n"
      f"Duplicate keys in {reference}:\n"
      "  TOKEN (lines 3, 5)\n"
      "  MODE (lines 4, 6)\n"
      f"Duplicate keys in {candidate}:\n"
      "  DEBUG (lines 2, 4)\n"
      "  CACHE (lines 3, 5)\n",
      text,
    )
    self.assertNotIn("secret", text)

  def test_missing_file_returns_read_error(self):
    with tempfile.TemporaryDirectory() as directory:
      reference = Path(directory) / "reference.env"
      candidate = Path(directory) / "missing.env"
      reference.write_text("API_URL=value\n", encoding="utf-8")
      errors = io.StringIO()

      with redirect_stderr(errors):
        result = main([str(reference), str(candidate)])

    self.assertEqual(2, result)
    self.assertIn("cannot read", errors.getvalue())
    self.assertIn("missing.env", errors.getvalue())

  def test_invalid_utf8_returns_read_error_without_values(self):
    with tempfile.TemporaryDirectory() as directory:
      reference = Path(directory) / "reference.env"
      candidate = Path(directory) / "candidate.env"
      reference.write_bytes(b"API_URL=\xffsecret\n")
      errors = io.StringIO()

      with redirect_stderr(errors):
        result = main([str(reference), str(candidate)])

    self.assertEqual(2, result)
    self.assertIn("not valid UTF-8", errors.getvalue())
    self.assertNotIn("secret", errors.getvalue())


class CommandContractTests(unittest.TestCase):
  def run_envkeys(self, reference, candidate):
    return subprocess.run(
      [sys.executable, str(SCRIPT_PATH), str(reference), str(candidate)],
      capture_output=True,
      encoding="utf-8",
      check=False,
    )

  def test_matching_files_preserve_success_output_and_privacy(self):
    reference_value = "SUBPROCESS_REFERENCE_MATCH_VALUE"
    candidate_value = "SUBPROCESS_CANDIDATE_MATCH_VALUE"

    with tempfile.TemporaryDirectory() as directory:
      reference = Path(directory) / "reference.env"
      candidate = Path(directory) / "candidate.env"
      reference.write_text(f"API_URL={reference_value}\n", encoding="utf-8")
      candidate.write_text(f"API_URL={candidate_value}\n", encoding="utf-8")
      result = self.run_envkeys(reference, candidate)

    self.assertEqual(0, result.returncode)
    self.assertEqual("Key sets match.\n", result.stdout)
    self.assertEqual("", result.stderr)
    for value in (reference_value, candidate_value):
      self.assertNotIn(value, result.stdout)
      self.assertNotIn(value, result.stderr)

  def test_findings_preserve_key_path_output_and_privacy(self):
    reference_value = "SUBPROCESS_REFERENCE_FINDING_VALUE"
    candidate_value = "SUBPROCESS_CANDIDATE_FINDING_VALUE"

    with tempfile.TemporaryDirectory() as directory:
      reference = Path(directory) / "reference.env"
      candidate = Path(directory) / "candidate.env"
      reference.write_text(f"EXPECTED_KEY={reference_value}\n", encoding="utf-8")
      candidate.write_text(f"UNEXPECTED_KEY={candidate_value}\n", encoding="utf-8")
      result = self.run_envkeys(reference, candidate)

    self.assertEqual(1, result.returncode)
    self.assertIn(f"Missing from {candidate}:", result.stdout)
    self.assertIn("  EXPECTED_KEY\n", result.stdout)
    self.assertIn(f"Only in {candidate}:", result.stdout)
    self.assertIn("  UNEXPECTED_KEY\n", result.stdout)
    self.assertEqual("", result.stderr)
    for value in (reference_value, candidate_value):
      self.assertNotIn(value, result.stdout)
      self.assertNotIn(value, result.stderr)

  def test_invalid_utf8_fixture_preserves_read_error_and_privacy(self):
    reference_value = "SUBPROCESS_REFERENCE_READ_ERROR_VALUE"
    invalid_value = "SUBPROCESS_INVALID_READ_ERROR_VALUE"

    with tempfile.TemporaryDirectory() as directory:
      reference = Path(directory) / "reference.env"
      candidate = Path(directory) / "invalid.env"
      reference.write_text(f"API_URL={reference_value}\n", encoding="utf-8")
      candidate.write_bytes(b"API_URL=\xff" + invalid_value.encode("ascii") + b"\n")
      result = self.run_envkeys(reference, candidate)

    self.assertEqual(2, result.returncode)
    self.assertEqual("", result.stdout)
    self.assertIn(f"envkeys: {candidate} is not valid UTF-8", result.stderr)
    for value in (reference_value, invalid_value):
      self.assertNotIn(value, result.stdout)
      self.assertNotIn(value, result.stderr)
