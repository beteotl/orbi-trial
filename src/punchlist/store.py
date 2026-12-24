"""Punch list items kept in one JSON file."""

import csv
import json
import os
import tempfile
from pathlib import Path


class DamagedFileError(ValueError):
    """The punch list file is not a JSON list."""


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise DamagedFileError from error
    if not isinstance(items, list):
        raise DamagedFileError
    return items


def save(path: Path, items: list[dict]) -> None:
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, delete=False
        ) as temporary:
            temporary_path = temporary.name
            temporary.write(json.dumps(items, indent=2) + "\n")
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            Path(temporary_path).unlink(missing_ok=True)


def add(path: Path, room: str, task: str, due: str | None = None) -> dict:
    items = load(path)
    item = {
        "id": max((i["id"] for i in items), default=0) + 1,
        "room": room,
        "task": task,
        "done": False,
        "due": due,
    }
    items.append(item)
    save(path, items)
    return item


def mark_done(path: Path, item_id: int) -> dict | None:
    items = load(path)
    for item in items:
        if item["id"] == item_id:
            item["done"] = True
            save(path, items)
            return item
    return None


def remove(path: Path, item_id: int) -> dict | None:
    items = load(path)
    for index, item in enumerate(items):
        if item["id"] == item_id:
            removed = items.pop(index)
            save(path, items)
            return removed
    return None


def remove_done(path: Path) -> int:
    items = load(path)
    remaining = [item for item in items if not item["done"]]
    removed = len(items) - len(remaining)
    if removed:
        save(path, remaining)
    return removed


def export_csv(path: Path, output: Path) -> int:
    items = sorted(load(path), key=lambda item: item["id"])
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["id", "room", "task", "done"])
        for item in items:
            writer.writerow([
                item["id"],
                item["room"],
                item["task"],
                "yes" if item["done"] else "no",
            ])
    return len(items)
