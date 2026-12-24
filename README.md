# punchlist

A small job-site punch list for the command line.

```
punchlist add Kitchen "Patch drywall" --due 2027-01-05
punchlist done 1
punchlist list
punchlist list --open
punchlist list --room kitchen
punchlist summary
punchlist late --today 2027-01-06
punchlist export out.csv
```

Use `punchlist list --open` to show only unfinished items, or `--room ROOM` to filter by room (case-insensitive and ignoring surrounding spaces). Both options can be combined. `punchlist summary` shows open and done counts for each room. `add --due YYYY-MM-DD` sets an item's due date; `punchlist late` lists open items whose due date is before today (or before `--today YYYY-MM-DD`), oldest due date first.

Items are kept in `punchlist.json`; use `--file` for another file.

Run the tests with `uv run pytest`.
