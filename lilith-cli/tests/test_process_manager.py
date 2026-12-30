"""Tests for the background ProcessManager."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

from lilith_cli.process_manager import ProcessManager


@pytest.fixture
def tmp_manager(tmp_path: Path) -> ProcessManager:
    """Return a ProcessManager backed by a temporary directory."""
    return ProcessManager(state_dir=tmp_path / "processes")


def test_start_status_stop(tmp_manager: ProcessManager) -> None:
    """Start a sleeping Python process, verify status, then stop it."""
    manager = tmp_manager
    name = "test_sleep"
    # Use a short-lived process so tests are fast but long enough to inspect.
    # flush=True so stdout is written to the log file without buffering.
    command = "{} -c \"import time; print('started', flush=True); time.sleep(60)\"".format(sys.executable)

    pid = manager.start(name, command)
    assert pid is not None
    assert pid > 0

    # Allow process to print and manager to persist state.
    time.sleep(0.5)

    status = manager.status(name)
    assert status is not None
    assert status["name"] == name
    assert status["pid"] == pid
    assert status["alive"] is True
    assert status["log_file"] != ""
    assert status["command"] == command

    log = manager.get_log(name, lines=10)
    assert "started" in log

    stopped = manager.stop(name)
    assert stopped is True

    # Wait for termination.
    for _ in range(30):
        if not manager.status(name):
            break
        status = manager.status(name)
        if status and not status["alive"]:
            break
        time.sleep(0.1)

    # After stopping, the process should be gone and state cleaned up.
    assert manager.status(name) is None
    assert manager.stop(name) is False


def test_list_and_cleanup(tmp_manager: ProcessManager) -> None:
    """Verify list() returns started processes and cleanup removes dead ones."""
    manager = tmp_manager
    name = "test_list"
    command = "{} -c \"import time; time.sleep(30)\"".format(sys.executable)

    pid = manager.start(name, command)
    assert pid is not None

    processes = manager.list()
    assert any(p["name"] == name and p["alive"] for p in processes)

    manager.stop(name)

    # Stopping should remove the state file, so list() should be empty.
    assert manager.list() == []

    # Cleanup on an empty manager should be harmless.
    assert manager.cleanup() == []


def test_get_log_empty_for_missing(tmp_manager: ProcessManager) -> None:
    """get_log returns an empty string for unknown processes."""
    manager = tmp_manager
    assert manager.get_log("nonexistent", lines=10) == ""


@pytest.mark.parametrize("birth", [None, 0, True, "123", 122, 2**64])
def test_stop_requires_matching_windows_creation_time(tmp_manager, monkeypatch, birth):
    import ctypes
    from types import SimpleNamespace
    from unittest.mock import Mock
    from lilith_cli import process_manager as pm

    kernel = Mock()
    kernel.OpenProcess.return_value = 77
    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(kernel32=kernel), raising=False)
    monkeypatch.setattr(pm, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(pm, "_windows_birth", lambda handle: 123, raising=False)
    monkeypatch.setattr(tmp_manager, "_is_alive", lambda pid: True)
    tmp_manager._save_state("old", {"pid": 42, "birth": birth})
    assert not tmp_manager.stop("old")
    kernel.TerminateProcess.assert_not_called()
    assert tmp_manager._load_state("old") is not None


def test_posix_stop_checks_start_and_process_group(tmp_manager, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from lilith_cli import process_manager as pm

    kill = Mock()
    monkeypatch.setattr(pm, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setattr(pm, "os", SimpleNamespace(killpg=kill, getpgid=lambda pid: 42))
    monkeypatch.setattr(pm, "_posix_birth", lambda pid: "boot:9", raising=False)
    assert not tmp_manager._kill(42, "boot:8")
    assert not tmp_manager._kill(43, "boot:9")
    kill.assert_not_called()
    assert tmp_manager._kill(42, "boot:9")
    kill.assert_called_once_with(42, pm.signal.SIGTERM)
