# envkeys

`envkeys` compares dotenv files by key without printing their values. It catches configuration drift between a reference file such as `.env.example` and a candidate such as `.env`.

## Usage

```console
python envkeys.py .env.example .env
```

The reference defines the expected keys. The candidate is checked for missing and extra keys, and both files are checked for duplicate declarations.

```text
Missing from .env:
  DATABASE_URL
Only in .env:
  DEBUG
Duplicate keys in .env:
  API_TOKEN (lines 3, 8)
```

`envkeys` prints key names and file paths, but never the values on the right side of an assignment.

## Supported syntax

The scanner recognizes one-line declarations whose key matches the ASCII pattern `[A-Za-z_][A-Za-z0-9_]*`:

```dotenv
NAME=value
export OTHER_NAME=value
```

Files are read as UTF-8. Blank lines, comments, and unrecognized lines are ignored. Key matching is case-sensitive. Values are treated as opaque text and are never evaluated.

## Exit codes

- `0`: Key sets match and neither file contains duplicates
- `1`: Missing, extra, or duplicate keys were found
- `2`: Arguments were invalid or a file could not be read

## Tests

```console
python -m unittest
```
