"""Compare dotenv files by key without exposing their values."""

import argparse
import re
import sys


_ASSIGNMENT = re.compile(r"^[ \t]*(?:export[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)[ \t]*=")


def scan_keys(lines):
  """Return keys in declaration order and line numbers for duplicates."""
  occurrences = {}

  for line_number, line in enumerate(lines, start=1):
    match = _ASSIGNMENT.match(line)
    if not match:
      continue

    key = match.group(1)
    occurrences.setdefault(key, []).append(line_number)

  duplicates = {key: line_numbers for key, line_numbers in occurrences.items() if len(line_numbers) > 1}
  return list(occurrences), duplicates


def main(argv=None):
  parser = argparse.ArgumentParser(description="Compare dotenv files without printing their values.")
  parser.add_argument("reference", help="file that defines the expected keys")
  parser.add_argument("candidate", help="file to compare with the reference")
  args = parser.parse_args(argv)

  reference = args.reference
  candidate = args.candidate
  scans = []

  for path in (reference, candidate):
    try:
      with open(path, encoding="utf-8-sig") as lines:
        scans.append(scan_keys(lines))
    except OSError as error:
      print(f"envkeys: cannot read {path}: {error.strerror or error}", file=sys.stderr)
      return 2
    except UnicodeDecodeError:
      print(f"envkeys: {path} is not valid UTF-8", file=sys.stderr)
      return 2

  (reference_keys, reference_duplicates), (candidate_keys, candidate_duplicates) = scans
  missing = [key for key in reference_keys if key not in candidate_keys]
  extra = [key for key in candidate_keys if key not in reference_keys]

  if not missing and not extra and not reference_duplicates and not candidate_duplicates:
    print("Key sets match.")
    return 0

  if missing:
    print(f"Missing from {candidate}:")
    for key in missing:
      print(f"  {key}")

  if extra:
    print(f"Only in {candidate}:")
    for key in extra:
      print(f"  {key}")

  for path, duplicates in ((reference, reference_duplicates), (candidate, candidate_duplicates)):
    if duplicates:
      print(f"Duplicate keys in {path}:")
      for key, line_numbers in duplicates.items():
        print(f"  {key} (lines {', '.join(str(number) for number in line_numbers)})")

  return 1


if __name__ == "__main__":
  raise SystemExit(main())
