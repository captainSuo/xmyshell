from pathlib import Path

import pytest

from xmyshell.environment import ShellContext
from xmyshell.kernel import pyeval, xmyshell, xmyshell_source
from xmyshell.themes import THEME_MINIMAL, load_theme


FIXTURES = Path(__file__).with_name("fixtures")


def test_contexts_have_independent_namespaces_and_aliases():
    first = ShellContext()
    second = ShellContext()

    assert xmyshell("pyexec value = 41", first) == 0
    assert xmyshell("alias say='echo hello'", first) == 0

    assert first.namespace["value"] == 41
    assert "value" not in second.namespace
    assert first.aliases == {"say": "echo hello"}
    assert second.aliases == {}

    assert xmyshell("pyexec value = value + 1", first) == 0
    assert first.namespace["value"] == 42
    assert "value" not in second.namespace

    assert xmyshell("say => captured", first) == 0
    assert first.namespace["captured"] == "hello"
    assert "captured" not in second.namespace


def test_namespace_alias_helpers_are_bound_to_their_context():
    first = ShellContext()
    second = ShellContext()

    first.namespace["alias"]("say", "echo first")
    second.namespace["alias"]("say", "echo second")

    assert first.aliases == {"say": "echo first"}
    assert second.aliases == {"say": "echo second"}

    first.namespace["unalias"]("say")

    assert first.aliases == {}
    assert second.aliases == {"say": "echo second"}


def test_load_theme_updates_only_the_given_context():
    first = ShellContext()
    second = ShellContext()

    load_theme(THEME_MINIMAL, first)

    assert first.namespace["shell_prompt"] == THEME_MINIMAL.get("shell_prompt")
    assert second.namespace["shell_prompt"] == ""
    assert (
        first.namespace["prompt_style"]
        is not THEME_MINIMAL.get("prompt_style")
    )
    assert first.namespace["prompt_style"] != second.namespace["prompt_style"]


def test_sourced_config_loads_theme_through_its_session_context():
    first = ShellContext()
    second = ShellContext()

    xmyshell_source(str(FIXTURES / "theme_config.py"), first)

    assert first.namespace["context"] is first
    assert first.namespace["shell_prompt"] == THEME_MINIMAL.get("shell_prompt")
    assert second.namespace["shell_prompt"] == ""


def test_pyexec_functions_keep_a_live_namespace(capsys, shell_context):
    assert xmyshell(
        "pyexec base = 1; read_base = lambda: base",
        shell_context,
    ) == 0

    assert xmyshell("pyexec base = 2", shell_context) == 0
    assert xmyshell("print read_base()", shell_context) == 0
    assert capsys.readouterr().out == "2\n"


def test_sourced_functions_keep_a_live_namespace(shell_context):
    xmyshell_source(str(FIXTURES / "context_source.py"), shell_context)

    assert shell_context.namespace["__name__"] == "__main__"
    assert shell_context.namespace["source_value"] == 1
    assert shell_context.namespace["read_source_value"]() == 1

    assert xmyshell("pyexec source_value = 2", shell_context) == 0
    assert shell_context.namespace["read_source_value"]() == 2


def test_failed_source_rolls_back_the_namespace(shell_context):
    before = shell_context.namespace.copy()

    with pytest.raises(RuntimeError, match="source failed"):
        xmyshell_source(str(FIXTURES / "failing_source.py"), shell_context)

    assert shell_context.namespace == before


def test_expressions_can_read_the_given_context():
    first = ShellContext()
    second = ShellContext()
    first.namespace["value"] = "first"
    second.namespace["value"] = "second"

    assert pyeval("${value}", first) == "first"
    assert pyeval("${value}", second) == "second"
