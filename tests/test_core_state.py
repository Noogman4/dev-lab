from pathlib import Path

import pytest

from netmon.core import state


def test_settings_are_central_and_runtime_state_uses_xdg_home(monkeypatch, tmp_path):
    config_home = tmp_path / "config-home"
    state_home = tmp_path / "state-home"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    monkeypatch.setenv("XDG_STATE_HOME", str(state_home))
    monkeypatch.setenv("XDG_DOCUMENTS_DIR", str(tmp_path / "docs"))

    assert state.get_netmon_config_dir() == str(tmp_path / "docs/NetMon/Config")
    assert state.get_netmon_state_dir() == str(state_home / "netmon")
    assert (tmp_path / "docs/NetMon/Config").is_dir()
    assert not (config_home / "netmon").exists()
    assert (state_home / "netmon").is_dir()


def test_xdg_documents_dir_wins_over_home_candidates(monkeypatch, tmp_path):
    docs_home = tmp_path / "xdg-docs"
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    (home / "Documents").mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_DOCUMENTS_DIR", str(docs_home))

    assert state.get_netmon_documents_dir() == str(docs_home / "NetMon")
    assert (docs_home / "NetMon").is_dir()


def test_documents_dir_prefers_dokumente_over_existing_english_directory(
    monkeypatch, tmp_path
):
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    (home / "Documents").mkdir(mode=0o700)
    (home / "Dokumente").mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_DOCUMENTS_DIR", raising=False)

    assert state.get_netmon_documents_dir() == str(home / "Dokumente" / "NetMon")


def test_documents_dir_uses_dokumente_when_documents_missing(monkeypatch, tmp_path):
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    (home / "Dokumente").mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_DOCUMENTS_DIR", raising=False)

    assert state.get_netmon_documents_dir() == str(home / "Dokumente" / "NetMon")


@pytest.mark.parametrize(
    "language,expected", [("C.UTF-8", "Documents"), ("de_DE.UTF-8", "Dokumente")]
)
def test_documents_dir_follows_system_language(
    monkeypatch, tmp_path, language, expected
):
    monkeypatch.setenv("LC_ALL", language)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_DOCUMENTS_DIR", raising=False)

    assert state.get_netmon_documents_dir() == str(home / expected / "NetMon")
    assert (home / expected / "NetMon").is_dir()


def test_documents_subdir_ignores_blank_parts(monkeypatch, tmp_path):
    docs_home = tmp_path / "docs"
    monkeypatch.setenv("XDG_DOCUMENTS_DIR", str(docs_home))

    result = state.get_netmon_documents_subdir("Logs", "", "  ", Path("Daily"))

    assert result == str(docs_home / "NetMon" / "Logs" / "Daily")
    assert (docs_home / "NetMon" / "Logs" / "Daily").is_dir()
