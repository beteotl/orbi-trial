"""Punch list items kept in one JSON file."""

import csv
import json
from pathlib import Path


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, items: list[dict]) -> None:
    path.write_text(json.dumps(items, indent=2) + "\n", encoding="utf-8")


def add(path: Path, room: str, task: str) -> dict:
    items = load(path)
    item = {
        "id": max((i["id"] for i in items), default=0) + 1,
        "room": room,
        "task": task,
        "done": False,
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
