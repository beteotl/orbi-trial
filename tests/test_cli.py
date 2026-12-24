import csv
import json
from pathlib import Path

import pytest

from punchlist.cli import main


def test_add_then_list(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    assert main(["--file", path, "add", "Kitchen", "Patch drywall"]) == 0
    assert main(["--file", path, "list"]) == 0
    out = capsys.readouterr().out
    assert "Added 1: Kitchen - Patch drywall" in out
    assert "[ ] 1 Kitchen - Patch drywall" in out


def test_ids_count_up(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    main(["--file", path, "add", "Bath", "Set toilet"])
    assert "Added 2: Bath - Set toilet" in capsys.readouterr().out


def test_list_filters_open_items_by_room_case_and_spaces(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    main(["--file", path, "add", "kitchen", "Install shelves"])
    main(["--file", path, "add", "Bath", "Set toilet"])
    main(["--file", path, "done", "1"])
    capsys.readouterr()

    assert main(["--file", path, "list", "--open"]) == 0
    assert capsys.readouterr().out == (
        "[ ] 2 kitchen - Install shelves\n"
        "[ ] 3 Bath - Set toilet\n"
    )

    assert main(["--file", path, "list", "--room", " KITCHEN "]) == 0
    assert capsys.readouterr().out == (
        "[x] 1 Kitchen - Patch drywall\n"
        "[ ] 2 kitchen - Install shelves\n"
    )

    assert main(["--file", path, "list", "--open", "--room", " KITCHEN "]) == 0
    assert capsys.readouterr().out == "[ ] 2 kitchen - Install shelves\n"


def test_list_filtered_empty_prints_message_but_plain_empty_list_is_silent(tmp_path, capsys):
    path = str(tmp_path / "items.json")

    assert main(["--file", path, "list"]) == 0
    assert capsys.readouterr().out == ""

    assert main(["--file", path, "list", "--open"]) == 0
    assert capsys.readouterr().out == "Nothing to show\n"


def test_summary_groups_case_variants_and_sorts_rooms(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    main(["--file", path, "add", "bath", "Set toilet"])
    main(["--file", path, "add", "kITCHen", "Install shelves"])
    main(["--file", path, "done", "1"])
    capsys.readouterr()

    assert main(["--file", path, "summary"]) == 0
    assert capsys.readouterr().out == (
        "bath: 1 open, 0 done\n"
        "Kitchen: 1 open, 1 done\n"
    )


def test_done_marks_item_persistently_and_leaves_others_unchanged(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    main(["--file", path, "add", "Bath", "Set toilet"])
    capsys.readouterr()

    assert main(["--file", path, "done", "1"]) == 0
    assert capsys.readouterr().out == "Done 1: Kitchen - Patch drywall\n"

    assert main(["--file", path, "list"]) == 0
    output = capsys.readouterr().out
    assert "[x] 1 Kitchen - Patch drywall" in output
    assert "[ ] 2 Bath - Set toilet" in output

    assert main(["--file", path, "list"]) == 0
    assert "[x] 1 Kitchen - Patch drywall" in capsys.readouterr().out


def test_done_missing_item_reports_error_and_preserves_file(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    capsys.readouterr()
    before = Path(path).read_text(encoding="utf-8")

    assert main(["--file", path, "done", "99"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "No item 99\n"
    assert Path(path).read_text(encoding="utf-8") == before


def test_export_writes_items_in_id_order_with_done_values(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    output = tmp_path / "out.csv"
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    main(["--file", path, "add", "Bath", "Set toilet"])
    main(["--file", path, "done", "1"])
    capsys.readouterr()

    assert main(["--file", path, "export", str(output)]) == 0
    assert output.read_text(encoding="utf-8").splitlines()[0] == "id,room,task,done"
    with output.open(newline="", encoding="utf-8") as file:
        assert list(csv.reader(file)) == [
            ["id", "room", "task", "done"],
            ["1", "Kitchen", "Patch drywall", "yes"],
            ["2", "Bath", "Set toilet", "no"],
        ]
    assert capsys.readouterr().out == f"Exported 2 items to {output}\n"


def test_export_preserves_commas_and_quotes_in_tasks(tmp_path):
    path = str(tmp_path / "items.json")
    output = tmp_path / "out.csv"
    task = 'Patch, then say "done"'
    main(["--file", path, "add", "Kitchen", task])

    assert main(["--file", path, "export", str(output)]) == 0
    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert rows[0]["task"] == task


def test_export_empty_list_writes_header(tmp_path, capsys):
    output = tmp_path / "out.csv"

    assert main(["export", str(output)]) == 0
    assert output.read_text(encoding="utf-8") == "id,room,task,done\n"
    assert capsys.readouterr().out == f"Exported 0 items to {output}\n"


def test_export_reports_unwritable_destination(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    output = tmp_path / "missing" / "out.csv"

    assert main(["--file", path, "export", str(output)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"Cannot write {output}\n"


@pytest.mark.parametrize(
    ("command", "extra"),
    [("add", ["Kitchen", "Patch drywall"]), ("list", []), ("done", ["1"]), ("export", ["out.csv"])],
)
def test_damaged_file_reports_plain_error_for_every_command(tmp_path, capsys, command, extra):
    path = tmp_path / "items.json"
    path.write_bytes(b'{"id":')

    assert main(["--file", str(path), command, *extra]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"Cannot read {path}: the file is damaged\n"
    assert path.read_bytes() == b'{"id":'
    if command == "export":
        assert not (tmp_path / "out.csv").exists()


def test_non_list_json_is_damaged(tmp_path, capsys):
    path = tmp_path / "items.json"
    path.write_text('{"items": []}', encoding="utf-8")

    assert main(["--file", str(path), "list"]) == 1
    assert capsys.readouterr().err == f"Cannot read {path}: the file is damaged\n"


def test_add_and_done_replace_with_complete_list_files(tmp_path):
    path = tmp_path / "items.json"

    assert main(["--file", str(path), "add", "Kitchen", "Patch drywall"]) == 0
    assert isinstance(json.loads(path.read_text(encoding="utf-8")), list)
    assert main(["--file", str(path), "done", "1"]) == 0
    assert json.loads(path.read_text(encoding="utf-8"))[0]["done"] is True


def test_add_with_due_saves_date_and_without_due_has_none(tmp_path, capsys):
    path = tmp_path / "items.json"
    assert main(["--file", str(path), "add", "Kitchen", "Patch drywall", "--due", "2027-01-05"]) == 0
    assert main(["--file", str(path), "add", "Bath", "Set toilet"]) == 0
    items = json.loads(path.read_text(encoding="utf-8"))
    assert items[0]["due"] == "2027-01-05"
    assert items[1].get("due") is None


def test_add_rejects_impossible_date_and_adds_nothing(tmp_path, capsys):
    path = tmp_path / "items.json"
    main(["--file", str(path), "add", "Kitchen", "Patch drywall"])
    capsys.readouterr()
    before = path.read_text(encoding="utf-8")

    assert main(["--file", str(path), "add", "Kitchen", "Mud", "--due", "2027-02-30"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Not a date: 2027-02-30\n"
    assert path.read_text(encoding="utf-8") == before


@pytest.mark.parametrize("value", ["2027-1-5", "20270105", "not-a-date", "2027-13-01", ""])
def test_add_rejects_non_iso_date_forms(tmp_path, capsys, value):
    path = tmp_path / "items.json"
    assert main(["--file", str(path), "add", "Kitchen", "Mud", "--due", value]) == 1
    assert capsys.readouterr().err == f"Not a date: {value}\n"
    assert not path.exists()


def test_late_lists_open_due_items_oldest_first(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall", "--due", "2027-01-05"])
    main(["--file", path, "add", "Bath", "Set toilet", "--due", "2027-01-03"])
    main(["--file", path, "add", "Hall", "Sand floor", "--due", "2027-01-06"])
    main(["--file", path, "add", "Bedroom", "Paint", "--due", "2027-01-02"])
    main(["--file", path, "add", "Kitchen", "No deadline"])
    main(["--file", path, "done", "4"])
    capsys.readouterr()

    assert main(["--file", path, "late", "--today", "2027-01-06"]) == 0
    assert capsys.readouterr().out == (
        "2 Bath - Set toilet (due 2027-01-03)\n"
        "1 Kitchen - Patch drywall (due 2027-01-05)\n"
    )


def test_late_defaults_to_current_day(tmp_path, capsys, monkeypatch):
    from datetime import date
    import punchlist.cli as cli

    class FixedDate(date):
        @classmethod
        def today(cls):
            return cls(2027, 1, 6)

    monkeypatch.setattr(cli, "date", FixedDate)
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall", "--due", "2027-01-05"])
    main(["--file", path, "add", "Hall", "Sand floor", "--due", "2027-01-06"])
    capsys.readouterr()

    assert main(["--file", path, "late"]) == 0
    assert capsys.readouterr().out == "1 Kitchen - Patch drywall (due 2027-01-05)\n"


def test_late_empty_prints_nothing_is_late(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Hall", "Sand floor", "--due", "2027-01-06"])
    capsys.readouterr()

    assert main(["--file", path, "late", "--today", "2027-01-06"]) == 0
    assert capsys.readouterr().out == "Nothing is late\n"


def test_late_rejects_bad_today(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    assert main(["--file", path, "late", "--today", "2027-02-30"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Not a date: 2027-02-30\n"


def test_old_list_file_without_due_still_works(tmp_path, capsys):
    path = tmp_path / "items.json"
    path.write_text(json.dumps([
        {"id": 1, "room": "Kitchen", "task": "Patch drywall", "done": False},
        {"id": 2, "room": "Bath", "task": "Set toilet", "done": True},
    ]), encoding="utf-8")

    assert main(["--file", str(path), "list"]) == 0
    assert "[ ] 1 Kitchen - Patch drywall" in capsys.readouterr().out

    assert main(["--file", str(path), "late", "--today", "2027-01-06"]) == 0
    assert capsys.readouterr().out == "Nothing is late\n"

    assert main(["--file", str(path), "add", "Hall", "Sand floor", "--due", "2027-01-01"]) == 0
    assert main(["--file", str(path), "late", "--today", "2027-01-06"]) == 0
    assert "3 Hall - Sand floor (due 2027-01-01)" in capsys.readouterr().out
