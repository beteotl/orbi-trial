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
