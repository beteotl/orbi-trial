"""Command line for the punch list."""

import argparse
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
    commands.add_parser("list", help="show every item")
    done = commands.add_parser("done", help="mark an item done")
    done.add_argument("id", type=int)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "add":
        item = store.add(args.file, args.room, args.task)
        print(f"Added {item['id']}: {item['room']} - {item['task']}")
    elif args.command == "list":
        for item in store.load(args.file):
            mark = "x" if item["done"] else " "
            print(f"[{mark}] {item['id']} {item['room']} - {item['task']}")
    elif args.command == "done":
        item = store.mark_done(args.file, args.id)
        if item is None:
            print(f"No item {args.id}", file=sys.stderr)
            return 1
        print(f"Done {item['id']}: {item['room']} - {item['task']}")
    return 0
