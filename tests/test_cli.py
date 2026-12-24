from pathlib import Path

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
