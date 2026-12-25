import os
import sys

from xmyshell.kernel import xmyshell


def _filter(pattern: str) -> str:
    if os.name == "nt":
        return f"findstr {pattern}"
    return f"grep {pattern}"


def test_pipeline_without_capture_prints_filtered_output(capsys, shell_context):
    assert xmyshell(f'print "b\\na" |> {_filter("b")}', shell_context) == 0

    assert capsys.readouterr().out == "b\n"


def test_pipeline_feeds_pyexec_print_output_to_filter(capsys, shell_context):
    assert xmyshell(
        f'pyexec print("b\\na") |> {_filter("b")}',
        shell_context,
    ) == 0

    assert capsys.readouterr().out == "b\n"


def test_pipeline_returns_filter_exit_code(capsys, shell_context):
    assert xmyshell(
        f'print "a" |> {_filter("missing")}',
        shell_context,
    ) == 1

    assert capsys.readouterr().out == ""


def test_unsupported_pipeline_source_restores_stdout(capsys, shell_context):
    original_stdout = sys.stdout

    assert xmyshell(f"echo hello |> {_filter('hello')}", shell_context) == -1

    assert sys.stdout is original_stdout
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "cannot be used in a pipeline with '|>'" in captured.err


def test_capture_includes_output_printed_by_pyexec(capsys, shell_context):
    assert xmyshell(
        'pyexec print("from pyexec") => captured',
        shell_context,
    ) == 0

    assert capsys.readouterr().out == ""
    assert shell_context.namespace["captured"] == "from pyexec"
