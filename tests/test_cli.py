"""Tests for the student-helpdesk command-line interface."""

import json
from pathlib import Path

import pytest

from student_helpdesk import __version__, cli
from student_helpdesk.core import config as config_module
from student_helpdesk.providers.llm import LLMError, LLMReply

HANDBOOK = Path(__file__).resolve().parents[1] / "data" / "handbook"


@pytest.fixture(autouse=True)
def use_test_settings(monkeypatch, settings):
    """Every command reads the settings through get_settings(); point it at the temp folder."""
    monkeypatch.setattr(cli, "get_settings", lambda: settings)


class _FakeLLM:
    def chat(self, messages):
        return LLMReply(text="Week 3.", tokens_in=5, tokens_out=2)


class _DownLLM:
    def chat(self, messages):
        raise LLMError("The assistant is not available right now. Please try again later.")


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_a_command_is_required(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main([])
    assert exit_info.value.code == 2


def test_ingest_then_list_and_again_is_not_duplicated(capsys):
    path = str(HANDBOOK / "housing.txt")
    assert cli.main(["ingest", path]) == 0
    assert "added" in capsys.readouterr().out
    assert cli.main(["ingest", path]) == 0
    assert "already" in capsys.readouterr().out

    assert cli.main(["documents", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 1 and rows[0]["name"] == "housing.txt" and rows[0]["chunks"] >= 1


def test_ingest_json_output(capsys):
    assert cli.main(["ingest", "--json", str(HANDBOOK / "library_and_labs.md")]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result[0]["created"] is True and result[0]["warnings"] == []


def test_ingest_refuses_a_bad_file_and_exits_1(tmp_path, capsys):
    bad = tmp_path / "notes.txt"
    bad.write_bytes(b"MZ\x90\x00\x03")  # an executable renamed to .txt
    assert cli.main(["ingest", str(bad)]) == 1
    assert "not a text file" in capsys.readouterr().err


def test_ingest_missing_file_exits_1(tmp_path, capsys):
    assert cli.main(["ingest", str(tmp_path / "nope.md")]) == 1
    assert "cannot read" in capsys.readouterr().err


def test_ingest_keeps_going_after_one_bad_file(tmp_path, capsys):
    bad = tmp_path / "x.exe"
    bad.write_bytes(b"MZ")
    code = cli.main(["ingest", str(bad), str(HANDBOOK / "housing.txt")])
    assert code == 1  # one failed...
    assert "added" in capsys.readouterr().out  # ...but the good one was still added


def test_documents_when_empty(capsys):
    assert cli.main(["documents"]) == 0
    assert "No documents yet" in capsys.readouterr().out


def test_ask_prints_the_answer_and_sources(monkeypatch, capsys):
    cli.main(["ingest", str(HANDBOOK / "registration_and_fees.md")])
    capsys.readouterr()
    monkeypatch.setattr("student_helpdesk.container.OpenAICompatibleLLM", lambda s: _FakeLLM())
    assert cli.main(["ask", "When is the last day to drop?"]) == 0
    out = capsys.readouterr().out
    assert "Week 3." in out and "registration_and_fees.md" in out


def test_ask_json(monkeypatch, capsys):
    monkeypatch.setattr("student_helpdesk.container.OpenAICompatibleLLM", lambda s: _FakeLLM())
    assert cli.main(["ask", "--json", "anything at all"]) == 0
    assert json.loads(capsys.readouterr().out)["answer"] == "Week 3."


def test_ask_when_the_model_is_down_exits_1_with_a_clear_message(monkeypatch, capsys):
    monkeypatch.setattr("student_helpdesk.container.OpenAICompatibleLLM", lambda s: _DownLLM())
    assert cli.main(["ask", "anything at all"]) == 1
    err = capsys.readouterr().err
    assert "not available" in err and "Traceback" not in err


def test_missing_settings_are_named_but_never_shown(monkeypatch, capsys):
    monkeypatch.undo()  # use the real get_settings, with no .env and no variables
    for name in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(
        config_module.Settings,
        "model_config",
        {**config_module.Settings.model_config, "env_file": None},
    )
    config_module.get_settings.cache_clear()
    try:
        assert cli.main(["documents"]) == 1
    finally:
        config_module.get_settings.cache_clear()
    err = capsys.readouterr().err
    assert "LLM_API_KEY" in err and "Configuration error" in err


def test_stdout_is_only_the_result_when_run_for_real(tmp_path):
    """Run the real command in a subprocess: --json must print JSON and nothing else on stdout."""
    import os
    import subprocess
    import sys

    env = {
        **os.environ,
        "LLM_BASE_URL": "http://127.0.0.1:9/v1",
        "LLM_API_KEY": "x",
        "LLM_MODEL": "m",
        "UPLOAD_DIR": str(tmp_path / "uploads"),
    }
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "student_helpdesk.cli",
            "ingest",
            "--json",
            str(HANDBOOK / "housing.txt"),
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout)[0]["name"] == "housing.txt"
