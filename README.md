# punchlist

A small job-site punch list for the command line.

```
punchlist add Kitchen "Patch drywall" --due 2027-01-05
punchlist done 1
punchlist remove 3
punchlist remove --done
punchlist late --today 2027-01-06
punchlist list
punchlist list --open
punchlist list --room kitchen
punchlist summary
punchlist export out.csv
```

Use `--due YYYY-MM-DD` with `punchlist add` to record a deadline. `punchlist late --today YYYY-MM-DD` shows unfinished items due before that day; omit `--today` to use the current date. `punchlist list --open` shows only unfinished items, or use `--room ROOM` to filter by room (case-insensitive and ignoring surrounding spaces). Both options can be combined. `punchlist summary` shows open and done counts for each room.

Items are kept in `punchlist.json`; use `--file` for another file.

Run the tests with `uv run pytest`.
