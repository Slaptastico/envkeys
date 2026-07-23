"""Compare dotenv files by key without exposing their values."""

import re
from collections.abc import Iterable


_ASSIGNMENT = re.compile(r"^[ \t]*(?:export[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)[ \t]*=")


def scan_keys(lines: Iterable[str]) -> tuple[list[str], dict[str, list[int]]]:
  """Return keys in declaration order and line numbers for duplicates."""
  keys: list[str] = []
  occurrences: dict[str, list[int]] = {}

  for line_number, line in enumerate(lines, start=1):
    match = _ASSIGNMENT.match(line)
    if not match:
      continue

    key = match.group(1)
    if key not in occurrences:
      keys.append(key)
      occurrences[key] = []
    occurrences[key].append(line_number)

  duplicates = {key: line_numbers for key, line_numbers in occurrences.items() if len(line_numbers) > 1}
  return keys, duplicates
