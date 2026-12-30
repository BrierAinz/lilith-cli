"""Tests for ResumeCommand and the _list_saved_conversations /
_load_conversation helpers it depends on.

Item 17 of the audit (deleg_d9685cd6): there was no test_resume_command.py
even though /resume is one of the discoverable slash commands. The
previous surface tests only verified the constructor name.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from lilith_cli.repl import _list_saved_conversations, _load_conversation


# ── helpers ──────────────────────────────────────────────────────────


def _write_conv(dirpath: Path, name: str, messages: list[dict], *, model: str = "test") -> Path:
    """Drop a conversation file matching the conv_*.json glob."""
    fpath = dirpath / f"conv_{name}.json"
    fpath.write_text(
        json.dumps(
            {
                "timestamp": "2026-07-18T12:00:00+00:00",
                "model": model,
                "provider": "test",
                "messages": messages,
                "project_root": str(Path.cwd()),
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return fpath


# ── _list_saved_conversations ────────────────────────────────────────


def test_list_conversations_empty_when_dir_missing(monkeypatch, tmp_path):
    """If ~/.yggdrasil/conversations/ doesn't exist, return [] cleanly."""
    # Point _CONVERSATIONS_DIR at a non-existent subdir.
    fake = tmp_path / "does-not-exist"
    with patch("lilith_cli.repl._CONVERSATIONS_DIR", fake):
        assert _list_saved_conversations() == []


def test_list_conversations_returns_sorted_metadata(monkeypatch, tmp_path):
    _write_conv(tmp_path, "first", [{"role": "user", "content": "hola"}])
    _write_conv(tmp_path, "second", [{"role": "user", "content": "chau"}], model="gpt-x")

    with patch("lilith_cli.repl._CONVERSATIONS_DIR", tmp_path):
        items = _list_saved_conversations()

    assert len(items) == 2
    # Sorted by glob reverse (alphabetical desc), so "second" first.
    assert items[0]["name"] == "conv_second"
    assert items[0]["model"] == "gpt-x"
    assert items[0]["preview"] == "chau"
    assert items[1]["preview"] == "hola"


def test_list_conversations_surfaces_corruption(monkeypatch, tmp_path, capsys):
    """A broken conv_*.json must NOT be silently dropped: it must print a
    yellow warning with the file name and the underlying exception so
    the user can rename/delete it (audit item 5)."""
    good = _write_conv(tmp_path, "good", [{"role": "user", "content": "ok"}])
    bad = tmp_path / "conv_broken.json"
    bad.write_text("this is { not json", encoding="utf-8")

    with patch("lilith_cli.repl._CONVERSATIONS_DIR", tmp_path):
        items = _list_saved_conversations()

    assert len(items) == 1
    assert items[0]["file"] == good
    out = capsys.readouterr().out
    assert "conv_broken.json" in out
    assert "No pude leer" in out


def test_list_conversations_skips_non_conv_files(monkeypatch, tmp_path):
    """Only conv_*.json files are picked up; arbitrary .json files are ignored."""
    _write_conv(tmp_path, "real", [{"role": "user", "content": "x"}])
    (tmp_path / "notes.json").write_text("{}", encoding="utf-8")

    with patch("lilith_cli.repl._CONVERSATIONS_DIR", tmp_path):
        items = _list_saved_conversations()

    assert [i["name"] for i in items] == ["conv_real"]


# ── _load_conversation ───────────────────────────────────────────────


def test_load_conversation_returns_data(tmp_path):
    fpath = _write_conv(tmp_path, "x", [{"role": "user", "content": "hi"}])
    data = _load_conversation(fpath)
    assert isinstance(data, dict)
    assert data["model"] == "test"


def test_load_conversation_missing_file(tmp_path, capsys):
    result = _load_conversation(tmp_path / "nope.json")
    assert result is None
    out = capsys.readouterr().out
    assert "no encontrado" in out.lower()
    assert "nope.json" in out


def test_load_conversation_bad_json_includes_line_col(tmp_path, capsys):
    """JSONDecodeError surfaces line/column to help the user fix or delete
    the file (audit item 6)."""
    fpath = tmp_path / "conv_bad.json"
    fpath.write_text('{"messages": [\n  {"role": "user"\n}', encoding="utf-8")
    assert _load_conversation(fpath) is None
    out = capsys.readouterr().out
    assert "conv_bad.json" in out
    assert "JSON" in out or "json" in out
    assert "/resume" in out  # hint to recover


# ── ResumeCommand surface ────────────────────────────────────────────


def test_resume_command_metadata():
    from lilith_cli.commands import ResumeCommand

    class _Cfg:
        model = "t"
        provider = "t"

    class _S:
        config = _Cfg()

    cmd = ResumeCommand(_S())
    assert cmd.name == "resume"
    assert "load" in cmd.aliases
    assert cmd.description  # non-empty


@pytest.mark.asyncio
@pytest.mark.parametrize("snapshot", [None, {"version": 1, "entries": [
    {"tool": "vor_delegate", "call_id": "saved", "request_id": "a" * 32}]}])
async def test_slash_resume_restores_keys_and_clears_previous_session(tmp_path, monkeypatch, snapshot):
    from types import SimpleNamespace
    from lilith_cli.commands import ResumeCommand
    from lilith_cli import repl

    path = _write_conv(tmp_path, "saved", [{"role": "user", "content": "restored"}])
    data = json.loads(path.read_text())
    if snapshot is not None:
        data["delegation_requests"] = snapshot
    path.write_text(json.dumps(data))
    monkeypatch.setattr(repl, "_CONVERSATIONS_DIR", tmp_path)
    session = SimpleNamespace(history=[{"role": "user", "content": "before"}],
        _delegation_request_ids={("huginn_delegate", "old"): "b" * 32})
    await ResumeCommand(session).execute("1")
    assert session.history == data["messages"]
    assert session._delegation_request_ids == ({("vor_delegate", "saved"): "a" * 32} if snapshot else {})


@pytest.mark.asyncio
@pytest.mark.parametrize("extra", [{"delegation_requests": {"version": 1, "entries": [
    {"tool": "vor_delegate", "call_id": "saved", "request_id": "bad"}]}},
    {"progress": {"pending": [{"id": "unknown"}]}},
    {"usage": {"total_tokens": "bad"}}, {"per_model_usage": {"model": 5}},
    {"per_model_usage": {"model": {"cost": float("nan")}}}])
async def test_slash_resume_rejects_unsafe_restore_without_mutation(tmp_path, monkeypatch, extra):
    from types import SimpleNamespace
    from lilith_cli.commands import ResumeCommand
    from lilith_cli import repl

    path = _write_conv(tmp_path, "saved", [{"role": "user", "content": "restored"}])
    data = json.loads(path.read_text()) | extra
    path.write_text(json.dumps(data))
    monkeypatch.setattr(repl, "_CONVERSATIONS_DIR", tmp_path)
    session = SimpleNamespace(history=[{"role": "user", "content": "before"}],
        _delegation_request_ids={("huginn_delegate", "old"): "b" * 32})
    await ResumeCommand(session).execute("1")
    assert session.history[0]["content"] == "before"
    assert session._delegation_request_ids == {("huginn_delegate", "old"): "b" * 32}


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", ["other", "relative", "slash", "case", "trailing"])
async def test_resume_project_before_mutation(tmp_path, monkeypatch, variant):
    import os
    from types import SimpleNamespace
    from lilith_cli import repl
    from lilith_cli.commands import ResumeCommand
    from lilith_cli.work_session import restore_session

    root = tmp_path / "Project"
    root.mkdir()
    saved = {"other": str(tmp_path / "elsewhere"), "relative": ".",
             "slash": root.as_posix(), "case": str(root).swapcase(),
             "trailing": str(root) + os.sep}[variant]
    path = _write_conv(tmp_path, "saved", [{"role": "user", "content": "new"}])
    data = json.loads(path.read_text()) | {"project_root": saved}
    path.write_text(json.dumps(data))
    monkeypatch.setattr(repl, "_CONVERSATIONS_DIR", tmp_path)
    session = SimpleNamespace(history=[], _project_root=str(root), _conversation_name="before")
    before = vars(session).copy()
    await ResumeCommand(session).execute("1")
    if variant in ("other", "relative") or (variant == "case" and os.name != "nt"):
        assert vars(session) == before
        with pytest.raises(ValueError, match="proyecto"):
            restore_session(session, data, root)
        assert vars(session) == before
    else:
        assert session.history == data["messages"]
        assert session._conversation_name == path.name
        restore_session(session, data, root)


def test_project_path_semantics_on_both_platforms(monkeypatch):
    from pathlib import PurePosixPath, PureWindowsPath
    from lilith_cli import work_session

    for flavor, root, alternate, matches in [
        (PureWindowsPath, r"C:\Code\App", "c:/code/app/", True),
        (PurePosixPath, "/code/App", "/code/app/", False),
        (PurePosixPath, "/code/App", "/code/App/", True),
    ]:
        class ResolvedPath(flavor):
            def resolve(self):
                return self

        monkeypatch.setattr(work_session, "Path", ResolvedPath)
        assert work_session.same_project(root, alternate) is matches


def test_ide_save_and_resume_are_project_bound(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from lilith_cli.ide.app import LilithIDEApp
    from lilith_cli.ide.views import agent_view

    monkeypatch.setattr(agent_view, "CONFIG_DIR", tmp_path)
    session = SimpleNamespace(history=[{"role": "user", "content": "saved"}],
                              config=SimpleNamespace(model="test", provider="test"),
                              total_usage={})
    app = SimpleNamespace(session=session, root=tmp_path, notify=Mock(), query_one=Mock())
    agent_view.AgentMixin._auto_save_conversation(app)
    path, = (tmp_path / "conversations").glob("*.json")
    session.history = [{"role": "user", "content": "current"}]
    app.root = tmp_path / "other"
    LilithIDEApp._load_conversation(app, path)
    assert session.history[0]["content"] == "current"
    app.query_one.assert_not_called()
    app.root = tmp_path
    LilithIDEApp._load_conversation(app, path)
    assert session.history[0]["content"] == "saved"


def test_ide_notifies_when_directory_creation_fails(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from lilith_cli.ide.views import agent_view

    monkeypatch.setattr(agent_view, "CONFIG_DIR", tmp_path)
    (tmp_path / "conversations").touch()
    app = SimpleNamespace(session=SimpleNamespace(history=[{}]), root=tmp_path, notify=Mock())
    agent_view.AgentMixin._auto_save_conversation(app)
    assert app.notify.call_args.kwargs["severity"] == "warning"
