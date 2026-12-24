import csv
import datetime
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


def test_add_persists_due_date_and_defaults_to_none(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    assert main(["--file", path, "add", "Kitchen", "Patch drywall", "--due", "2027-01-05"]) == 0
    main(["--file", path, "add", "Bath", "Set toilet"])
    capsys.readouterr()

    items = json.loads(Path(path).read_text(encoding="utf-8"))
    assert items[0]["due"] == "2027-01-05"
    assert items[1]["due"] is None


def test_add_rejects_invalid_due_date_without_writing(tmp_path, capsys):
    path = tmp_path / "items.json"
    main(["--file", str(path), "add", "Kitchen", "Existing"])
    before = path.read_text(encoding="utf-8")
    capsys.readouterr()

    assert main(["--file", str(path), "add", "Kitchen", "Patch drywall", "--due", "2027-02-30"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Not a date: 2027-02-30\n"
    assert path.read_text(encoding="utf-8") == before


def test_late_lists_open_items_before_today_in_due_order(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Later", "--due", "2027-01-05"])
    main(["--file", path, "add", "Bath", "Old", "--due", "2027-01-01"])
    main(["--file", path, "add", "Office", "Today", "--due", "2027-01-06"])
    main(["--file", path, "add", "Hall", "Undated"])
    main(["--file", path, "done", "3"])
    capsys.readouterr()

    assert main(["--file", path, "late", "--today", "2027-01-06"]) == 0
    assert capsys.readouterr().out == (
        "2 Bath - Old (due 2027-01-01)\n"
        "1 Kitchen - Later (due 2027-01-05)\n"
    )


def test_late_excludes_item_due_today(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Today", "--due", "2027-01-06"])
    capsys.readouterr()

    assert main(["--file", path, "late", "--today", "2027-01-06"]) == 0
    assert capsys.readouterr().out == "Nothing is late\n"


def test_late_without_today_uses_current_date(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    due = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    main(["--file", path, "add", "Kitchen", "Yesterday", "--due", due])
    capsys.readouterr()

    assert main(["--file", path, "late"]) == 0
    assert capsys.readouterr().out == f"1 Kitchen - Yesterday (due {due})\n"


def test_late_empty_prints_message_and_legacy_items_work(tmp_path, capsys):
    path = tmp_path / "items.json"
    path.write_text(json.dumps([{"id": 1, "room": "Kitchen", "task": "Old", "done": False}]))

    assert main(["--file", str(path), "late", "--today", "2027-01-06"]) == 0
    assert capsys.readouterr().out == "Nothing is late\n"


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


def test_search_matches_task_text_case_insensitively_in_id_order(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Set tile"])
    main(["--file", path, "add", "Bath", "Grout TILES"])
    main(["--file", path, "add", "Office", "Patch drywall"])
    main(["--file", path, "add", "Tile Room", "Patch drywall"])
    capsys.readouterr()

    assert main(["--file", path, "search", "Tile"]) == 0
    assert capsys.readouterr().out == (
        "[ ] 1 Kitchen - Set tile\n"
        "[ ] 2 Bath - Grout TILES\n"
    )


def test_search_includes_done_items_and_reports_no_matches(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Replace tile"])
    main(["--file", path, "done", "1"])
    capsys.readouterr()

    assert main(["--file", path, "search", "TILE"]) == 0
    assert capsys.readouterr().out == "[x] 1 Kitchen - Replace tile\n"

    assert main(["--file", path, "search", "zzz"]) == 0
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


def test_remove_one_item_preserves_remaining_ids(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    main(["--file", path, "add", "Bath", "Set toilet"])
    main(["--file", path, "add", "Office", "Paint walls"])
    capsys.readouterr()

    assert main(["--file", path, "remove", "3"]) == 0
    assert capsys.readouterr().out == "Removed 3: Office - Paint walls\n"
    assert [item["id"] for item in json.loads(Path(path).read_text())] == [1, 2]


def test_remove_missing_item_reports_error_and_preserves_file(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    before = Path(path).read_text(encoding="utf-8")
    capsys.readouterr()

    assert main(["--file", path, "remove", "9"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "No item 9\n"
    assert Path(path).read_text(encoding="utf-8") == before


def test_remove_done_removes_finished_items_and_preserves_open_ids(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Kitchen", "Patch drywall"])
    main(["--file", path, "add", "Bath", "Set toilet"])
    main(["--file", path, "add", "Office", "Paint walls"])
    main(["--file", path, "done", "1"])
    main(["--file", path, "done", "3"])
    capsys.readouterr()

    assert main(["--file", path, "remove", "--done"]) == 0
    assert capsys.readouterr().out == "Removed 2 finished items\n"
    assert json.loads(Path(path).read_text(encoding="utf-8")) == [
        {"id": 2, "room": "Bath", "task": "Set toilet", "done": False, "due": None}
    ]


def test_remove_done_with_no_finished_items_is_successful(tmp_path, capsys):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Bath", "Set toilet"])
    capsys.readouterr()

    assert main(["--file", path, "remove", "--done"]) == 0
    assert capsys.readouterr().out == "Removed 0 finished items\n"


@pytest.mark.parametrize("argv", [["remove"], ["remove", "3", "--done"]])
def test_remove_requires_exactly_one_selector(tmp_path, capsys, argv):
    path = str(tmp_path / "items.json")
    main(["--file", path, "add", "Bath", "Set toilet"])
    before = Path(path).read_text(encoding="utf-8")
    capsys.readouterr()

    with pytest.raises(SystemExit) as error:
        main(["--file", path, *argv])
    assert error.value.code == 2
    assert "usage:" in capsys.readouterr().err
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
    [
        ("add", ["Kitchen", "Patch drywall"]),
        ("list", []),
        ("search", ["tile"]),
        ("done", ["1"]),
        ("export", ["out.csv"]),
    ],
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
