# envkeys

`envkeys` is a small Python command-line tool for comparing dotenv files by variable name without printing their values.

## Initial scope

The first version will:

- Compare a reference file with a candidate file
- Report missing, extra, and duplicate keys
- Recognize common `NAME=value` and `export NAME=value` declarations
- Keep values out of its output

It will use the Python standard library and treat dotenv values as opaque.
