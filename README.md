# punchlist

A small job-site punch list for the command line.

```
punchlist add Kitchen "Patch drywall"
punchlist done 1
punchlist list
punchlist list --open
punchlist list --room kitchen
punchlist summary
punchlist export out.csv
```

Use `punchlist list --open` to show only unfinished items, or `--room ROOM` to filter by room (case-insensitive and ignoring surrounding spaces). Both options can be combined. `punchlist summary` shows open and done counts for each room.

Items are kept in `punchlist.json`; use `--file` for another file.

Run the tests with `uv run pytest`.
