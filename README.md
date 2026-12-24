# punchlist

A small job-site punch list for the command line.

```
punchlist add Kitchen "Patch drywall"
punchlist done 1
punchlist list
punchlist export out.csv
```

Items are kept in `punchlist.json`; use `--file` for another file.

Run the tests with `uv run pytest`.
