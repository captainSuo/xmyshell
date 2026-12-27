import io
import re
import sys
from pathlib import Path

import pytest

from xmyshell import init
from xmyshell.init import _load_core
from xmyshell.kernel import pyeval, xmyshell


FIXTURES = Path(__file__).with_name("fixtures")


def test_config_error_shows_the_config_line_and_source(capsys, monkeypatch, shell_context):
    home = FIXTURES / "error_home"
    config = home / ".xmyshell" / "config.py"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))

    _load_core(shell_context)

    error = capsys.readouterr().err
    assert "Warning: An error occurred when loading config" in error
    assert (
        f'File "{config.as_posix()}", line 2, in <module>'
        in error.replace("\\", "/")
    )
    assert 'raise RuntimeError("config failed")' in error
    assert "RuntimeError: config failed" in error
    assert str(Path(init.__file__)) not in error


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        (
            "pyexec value = 1\nraise ValueError('pyexec failed')",
            [
                'File "<xmyshell pyexec>", line 2, in <module>',
                "raise ValueError('pyexec failed')",
                "ValueError: pyexec failed",
            ],
        ),
        (
            "print 1 / 0",
            [
                'File "<xmyshell print>", line 1, in <module>',
                "1 / 0",
                "ZeroDivisionError: division by zero",
            ],
        ),
        (
            "import no_such_module_for_traceback_test",
            [
                'File "<xmyshell import>", line 1, in <module>',
                "import no_such_module_for_traceback_test",
                "ModuleNotFoundError: No module named 'no_such_module_for_traceback_test'",
            ],
        ),
        (
            "alias bad=missing_name",
            [
                'File "<xmyshell alias>", line 1, in <module>',
                "missing_name",
                "NameError: name 'missing_name' is not defined",
            ],
        ),
    ],
)
def test_command_errors_show_tracebacks(
    capsys, shell_context, command, expected
):
    assert xmyshell(command, shell_context) == -1

    error = capsys.readouterr().err
    assert "Traceback (most recent call last):" in error
    for fragment in expected:
        assert fragment in error
    assert str(Path(__file__)) not in error


def test_pyexec_and_print_keep_the_formatted_traceback(capsys, shell_context):
    assert xmyshell("pyexec raise KeyError('pyexec error')", shell_context) == -1
    pyexec_traceback = shell_context.namespace["last_traceback"]

    assert '<xmyshell pyexec>", line 1' in pyexec_traceback
    assert "KeyError: 'pyexec error'" in pyexec_traceback
    assert pyexec_traceback in capsys.readouterr().err

    assert xmyshell("print missing_name", shell_context) == -1
    print_traceback = shell_context.namespace["last_traceback"]

    assert '<xmyshell print>", line 1' in print_traceback
    assert "NameError: name 'missing_name' is not defined" in print_traceback
    assert print_traceback in capsys.readouterr().err


def test_inline_expression_warning_shows_the_expression(capsys, shell_context):
    source = "echo ${missing_name}"

    assert pyeval(source, shell_context) == source

    error = capsys.readouterr().err
    assert "Traceback (most recent call last):" in error
    assert 'File "<xmyshell expression>", line 1, in <module>' in error
    assert "(missing_name)" in error
    assert "NameError: name 'missing_name' is not defined" in error


def test_source_error_shows_the_script_file_and_line(capsys, shell_context):
    script = FIXTURES / "failing_source.py"

    assert xmyshell(f"source {script}", shell_context) == -1

    error = capsys.readouterr().err
    assert f'File "{script}", line 2, in <module>' in error
    assert 'raise RuntimeError("source failed")' in error
    assert "RuntimeError: source failed" in error


def test_traceback_drops_wrapper_frames_but_keeps_called_library_frames(
    capsys, shell_context
):
    assert xmyshell(
        "pyexec raise ValueError('outer') from KeyError('inner')",
        shell_context,
    ) == -1

    error = capsys.readouterr().err
    assert "KeyError: 'inner'" in error
    assert "The above exception was the direct cause" in error
    assert '<xmyshell pyexec>", line 1, in <module>' in error
    assert "ValueError: outer" in error


def test_plain_traceback_has_title_and_source_gutter(capsys, shell_context):
    assert xmyshell("print a", shell_context) == -1

    error = capsys.readouterr().err
    assert "NameError  Traceback (most recent call last):\n" in error
    assert "--> 1 a\n" in error
    assert "NameError: name 'a' is not defined" in error
    assert "\x1b[" not in error


class _Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


def test_terminal_highlights_only_the_failing_span(monkeypatch, shell_context):
    terminal = _Terminal()
    monkeypatch.setattr(sys, "stderr", terminal)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")

    assert xmyshell('print ("你好", missing_name)', shell_context) == -1

    error = terminal.getvalue()
    assert "\x1b[1;91mNameError\x1b[0m" in error
    assert "\x1b[92m--> 1 \x1b[0m" in error
    assert '("你好", \x1b[30;103mmissing_name\x1b[0m)' in error
    plain = re.sub(r"\x1b\[[0-9;]*m", "", error)
    assert plain == "Error: print failed\n" + shell_context.namespace["last_traceback"]


@pytest.mark.parametrize(("no_color", "term"), [("1", "xterm"), ("", "dumb")])
def test_terminal_can_disable_color(monkeypatch, shell_context, no_color, term):
    terminal = _Terminal()
    monkeypatch.setattr(sys, "stderr", terminal)
    monkeypatch.setenv("NO_COLOR", no_color)
    monkeypatch.setenv("TERM", term)

    assert xmyshell("print a", shell_context) == -1

    assert "--> 1 a" in terminal.getvalue()
    assert "\x1b[" not in terminal.getvalue()


def test_syntax_error_keeps_native_source_marker(capsys, shell_context):
    assert xmyshell("print (", shell_context) == -1

    error = capsys.readouterr().err
    assert 'File "<xmyshell print>", line 1' in error
    assert "    (\n    ^" in error
    assert "SyntaxError:" in error


def test_exception_group_keeps_children_and_notes(capsys, shell_context):
    command = (
        "pyexec error = ValueError('child error')\n"
        "error.add_note('child note')\n"
        "raise ExceptionGroup('outer error', [error])"
    )
    assert xmyshell(command, shell_context) == -1

    error = capsys.readouterr().err
    assert "Exception Group Traceback" in error
    assert "--> 3 raise ExceptionGroup" in error
    assert "ExceptionGroup: outer error" in error
    assert "ValueError: child error" in error
    assert "child note" in error
