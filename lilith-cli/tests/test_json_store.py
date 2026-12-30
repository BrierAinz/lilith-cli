"""Regression tests for unreadable user data."""

import pytest

from lilith_cli import commands, extra_commands, notes_command


@pytest.mark.parametrize("module,name,attr,empty", [
    (commands, "feedback", "_FEEDBACK_PATH", []),
    (commands, "macros", "_MACROS_PATH", {}),
    (extra_commands, "aliases", "_ALIAS_FILE", {}),
    (extra_commands, "bookmarks", "_BOOKMARKS_PATH", {}),
    (extra_commands, "snippets", "_SNIPPETS_PATH", {}),
    (notes_command, "notes", "_NOTES_PATH", []),
])
@pytest.mark.parametrize("raw", [b"{broken", b"null", bytes([255])])
def test_bad_store_survives_save(module, name, attr, empty, raw, tmp_path, monkeypatch, capsys):
    path = tmp_path / "data.json"
    path.write_bytes(raw)
    monkeypatch.setattr(module, attr, path)
    assert getattr(module, "_load_" + name)() == empty
    assert "data.json" in capsys.readouterr().out
    with pytest.raises(OSError):
        getattr(module, "_save_" + name)(empty)
    assert path.read_bytes() == raw


def test_failed_replace_reports_error_and_keeps_data(tmp_path, monkeypatch, capsys):
    from pathlib import Path
    from lilith_cli.json_store import write_store

    path = tmp_path / "notes.json"
    path.write_text("[]")

    def deny(*args):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "replace", deny)
    with pytest.raises(OSError, match="denied"):
        write_store(path, [{"text": "new"}])
    assert "denied" in capsys.readouterr().out
    assert path.read_text() == "[]"
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("module,name,attr,raw", [
    (commands, "macros", "_MACROS_PATH", '{"bad": null}'),
    (notes_command, "notes", "_NOTES_PATH", '[{"missing": "text"}]'),
])
def test_filtered_entries_survive_next_save(module, name, attr, raw, tmp_path, monkeypatch):
    path = tmp_path / "partial.json"
    path.write_text(raw)
    monkeypatch.setattr(module, attr, path)
    entries = getattr(module, "_load_" + name)()
    with pytest.raises(OSError):
        getattr(module, "_save_" + name)(entries)
    assert path.read_text() == raw
