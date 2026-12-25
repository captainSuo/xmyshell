import os
from pathlib import Path

import pytest

from xmyshell.kernel import xmyshell


def test_print_command_prints_and_stores_answer(capsys, shell_context):
    assert xmyshell("print 1 + 1", shell_context) == 0

    assert capsys.readouterr().out == "2\n"
    assert shell_context.namespace["ans"] == 2


def test_pyexec_updates_persistent_namespace(shell_context):
    assert xmyshell("pyexec test_value = 40 + 2", shell_context) == 0
    assert shell_context.namespace["test_value"] == 42


def test_export_expands_only_dollar_braces(shell_context):
    assert xmyshell("export XMYSHELL_TEST_A=${1 + 1}", shell_context) == 0
    assert os.environ["XMYSHELL_TEST_A"] == "2"

    assert xmyshell("export XMYSHELL_TEST_B={1 + 1}", shell_context) == 0
    assert os.environ["XMYSHELL_TEST_B"] == "{1 + 1}"


def test_capture_output_from_builtin_print(capsys, shell_context):
    assert xmyshell("print 'hello world' => captured", shell_context) == 0

    assert capsys.readouterr().out == ""
    assert shell_context.namespace["captured"] == "hello world"


def test_external_command_capture_and_plain_braces(shell_context):
    assert xmyshell("echo hello => captured", shell_context) == 0
    assert shell_context.namespace["captured"] == "hello"

    assert xmyshell("echo {1 + 1} => captured_braces", shell_context) == 0
    assert shell_context.namespace["captured_braces"] == "{1 + 1}"


def test_pipeline_sends_python_output_to_shell_and_captures_it(capsys, shell_context):
    filter_command = "findstr b" if os.name == "nt" else "grep b"

    assert xmyshell(
        f'print "b\\na" |> {filter_command} => filtered_lines',
        shell_context,
    ) == 0

    assert capsys.readouterr().out == ""
    assert shell_context.namespace["filtered_lines"] == "b"


def test_alias_expands_and_unalias_removes_it(shell_context):
    assert xmyshell("alias say='echo hello'", shell_context) == 0
    assert shell_context.aliases["say"] == "echo hello"

    assert xmyshell("say => captured", shell_context) == 0
    assert shell_context.namespace["captured"] == "hello"

    assert xmyshell("unalias say", shell_context) == 0
    assert "say" not in shell_context.aliases


def test_cd_changes_working_directory_and_returns(
    tmp_path, monkeypatch, shell_context
):
    start = tmp_path / "start"
    target = start / "dir with spaces"
    target.mkdir(parents=True)
    monkeypatch.chdir(start)

    assert xmyshell('cd "dir with spaces"', shell_context) == 0
    assert Path.cwd().resolve() == target.resolve()

    assert xmyshell("cd ..", shell_context) == 0
    assert Path.cwd().resolve() == start.resolve()


@pytest.mark.parametrize(
    ("command", "message"),
    [
        ("cd missing-directory", "file not found"),
        ("cd first second", "too many arguments"),
    ],
)
def test_failed_cd_keeps_working_directory(
    command, message, tmp_path, monkeypatch, capsys, shell_context
):
    monkeypatch.chdir(tmp_path)
    before = Path.cwd()

    assert xmyshell(command, shell_context) == -1

    assert Path.cwd() == before
    assert message in capsys.readouterr().err
