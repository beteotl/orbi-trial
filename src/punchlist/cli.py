"""Command line for the punch list."""

import argparse
import datetime
import re
import sys
from pathlib import Path

from punchlist import store


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="punchlist")
    parser.add_argument("--file", type=Path, default=Path("punchlist.json"))
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add an item")
    add.add_argument("room")
    add.add_argument("task")
    add.add_argument("--due", help="deadline in YYYY-MM-DD format")
    list_command = commands.add_parser("list", help="show items")
    list_command.add_argument("--open", action="store_true", help="show only open items")
    list_command.add_argument("--room", help="show only items in a room")
    search = commands.add_parser("search", help="search item task text")
    search.add_argument("word")
    commands.add_parser("summary", help="summarize items by room")
    done = commands.add_parser("done", help="mark an item done")
    done.add_argument("id", type=int)
    remove = commands.add_parser("remove", help="remove items")
    selector = remove.add_mutually_exclusive_group(required=True)
    selector.add_argument("id", nargs="?", type=int)
    selector.add_argument("--done", action="store_true", help="remove all finished items")
    export = commands.add_parser("export", help="export items as CSV")
    export.add_argument("output", type=Path)
    late = commands.add_parser("late", help="show late items")
    late.add_argument("--today", help="consider items late before YYYY-MM-DD")
    return parser


def parse_date(value: str) -> datetime.date | None:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "add":
            if args.due is not None and parse_date(args.due) is None:
                print(f"Not a date: {args.due}", file=sys.stderr)
                return 1
            item = store.add(args.file, args.room, args.task, args.due)
            print(f"Added {item['id']}: {item['room']} - {item['task']}")
        elif args.command == "list":
            items = store.load(args.file)
            if args.open:
                items = [item for item in items if not item["done"]]
            if args.room is not None:
                room = args.room.strip().casefold()
                items = [
                    item for item in items if item["room"].strip().casefold() == room
                ]
            if not items and (args.open or args.room is not None):
                print("Nothing to show")
            else:
                for item in items:
                    mark = "x" if item["done"] else " "
                    print(f"[{mark}] {item['id']} {item['room']} - {item['task']}")
        elif args.command == "search":
            word = args.word.casefold()
            items = sorted(
                (item for item in store.load(args.file) if word in (item["room"] + " " + item["task"]).casefold()),
                key=lambda item: item["id"],
            )
            if not items:
                print("Nothing to show")
            else:
                for item in items:
                    mark = "x" if item["done"] else " "
                    print(f"[{mark}] {item['id']} {item['room']} - {item['task']}")
        elif args.command == "summary":
            rooms: dict[str, dict[str, int | str]] = {}
            for item in store.load(args.file):
                key = item["room"].strip().casefold()
                if key not in rooms:
                    rooms[key] = {"name": item["room"], "open": 0, "done": 0}
                status = "done" if item["done"] else "open"
                rooms[key][status] += 1
            for key in sorted(rooms):
                room = rooms[key]
                print(f"{room['name']}: {room['open']} open, {room['done']} done")
        elif args.command == "done":
            item = store.mark_done(args.file, args.id)
            if item is None:
                print(f"No item {args.id}", file=sys.stderr)
                return 1
            print(f"Done {item['id']}: {item['room']} - {item['task']}")
        elif args.command == "remove":
            if args.done:
                count = store.remove_done(args.file)
                print(f"Removed {count} finished items")
            else:
                item = store.remove(args.file, args.id)
                if item is None:
                    print(f"No item {args.id}", file=sys.stderr)
                    return 1
                print(f"Removed {item['id']}: {item['room']} - {item['task']}")
        elif args.command == "late":
            today = args.today if args.today is not None else datetime.date.today().isoformat()
            if parse_date(today) is None:
                print(f"Not a date: {today}", file=sys.stderr)
                return 1
            late_items = [
                item for item in store.load(args.file)
                if not item.get("done")
                and item.get("due") is not None
                and item["due"] < today
            ]
            late_items.sort(key=lambda item: (item["due"], item["id"]))
            if not late_items:
                print("Nothing is late")
            else:
                for item in late_items:
                    print(
                        f"{item['id']} {item['room']} - {item['task']} "
                        f"(due {item['due']})"
                    )
        elif args.command == "export":
            try:
                count = store.export_csv(args.file, args.output)
            except OSError:
                print(f"Cannot write {args.output}", file=sys.stderr)
                return 1
            print(f"Exported {count} items to {args.output}")
    except store.DamagedFileError:
        print(f"Cannot read {args.file}: the file is damaged", file=sys.stderr)
        return 1
    return 0
