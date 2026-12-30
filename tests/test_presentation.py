import pytest
from prompt_toolkit import HTML
from prompt_toolkit.formatted_text import FormattedText

from xmyshell import themes
from xmyshell.kernel import pyeval
from xmyshell.meta import HELP_MESSAGE
from xmyshell.presentation import build_prompt


THEME_NAMES = [name for name in themes.__all__ if name.startswith("THEME_")]


@pytest.mark.parametrize("theme_name", THEME_NAMES)
@pytest.mark.parametrize("key", ["shell_prompt", "shell_rprompt"])
def test_every_theme_prompt_is_fully_expanded(theme_name, key, shell_context):
    rendered = pyeval(getattr(themes, theme_name)[key], shell_context)

    assert "{" not in rendered
    assert "}" not in rendered


@pytest.mark.parametrize("theme_name", THEME_NAMES)
@pytest.mark.parametrize("exit_code", [0, 7])
def test_every_theme_builds_markup_and_style(theme_name, exit_code, shell_context):
    themes.load_theme(getattr(themes, theme_name), shell_context)
    shell_context.namespace["exit_code"] = exit_code

    parts = build_prompt(shell_context.namespace, shell_context)

    assert isinstance(parts.prompt, HTML)
    assert isinstance(parts.rprompt, HTML)
    assert parts.style is not None


def test_help_describes_new_syntax_and_escape():
    assert "${expression}" in HELP_MESSAGE
    assert "${expr}" in HELP_MESSAGE
    assert r"\${...}" in HELP_MESSAGE
    assert "Use {expression}" not in HELP_MESSAGE
    assert "Escape braces as" not in HELP_MESSAGE


def test_help_example_is_valid(shell_context):
    example = 'mkdir ${" ".join(f"test{i}" for i in range(3))}'

    assert example in HELP_MESSAGE
    assert pyeval(example, shell_context) == "mkdir test0 test1 test2"


def test_built_prompt_parses_valid_theme_markup(shell_context):
    shell_context.namespace["shell_prompt"] = "<b>${name}</b>"
    shell_context.namespace["name"] = "Ada"

    parts = build_prompt(shell_context.namespace, shell_context)

    assert isinstance(parts.prompt, HTML)
    assert parts.prompt.formatted_text == FormattedText([("class:b", "Ada")])


@pytest.mark.parametrize(
    ("key", "attribute"),
    [
        ("shell_prompt", "prompt"),
        ("shell_rprompt", "rprompt"),
        ("prompt_placeholder", "placeholder"),
    ],
)
def test_malformed_prompt_markup_falls_back_to_plain_text(
    key, attribute, capsys, shell_context
):
    broken = "<style fg='ansired'>unclosed"
    shell_context.namespace[key] = broken

    parts = build_prompt(shell_context.namespace, shell_context)

    assert getattr(parts, attribute) == FormattedText([("", broken)])
    warning = capsys.readouterr().err
    assert key in warning
    assert "Invalid prompt markup" in warning


def test_malformed_markup_from_an_expression_falls_back_to_plain_text(
    capsys, shell_context
):
    shell_context.namespace["prompt_text"] = "<style fg='ansired'>unclosed"
    shell_context.namespace["shell_prompt"] = "${prompt_text}"

    parts = build_prompt(shell_context.namespace, shell_context)

    assert parts.prompt == FormattedText(
        [("", "<style fg='ansired'>unclosed")]
    )
    assert "Invalid prompt markup in shell_prompt" in capsys.readouterr().err


def test_invalid_prompt_style_falls_back_to_the_default(
    capsys, shell_context
):
    shell_context.namespace["prompt_style"] = {"prompt": "fg:not-a-color"}

    parts = build_prompt(shell_context.namespace, shell_context)

    assert parts.style is None
    warning = capsys.readouterr().err
    assert "Invalid prompt_style" in warning
    assert "ValueError" in warning


@pytest.mark.parametrize("key", ["shell_prompt", "shell_rprompt"])
def test_non_string_prompt_value_is_ignored(key, capsys, shell_context):
    shell_context.namespace[key] = 42

    parts = build_prompt(shell_context.namespace, shell_context)

    assert getattr(parts, "prompt" if key == "shell_prompt" else "rprompt") == (
        FormattedText([("", "")])
    )
    assert f"{key} must be a string" in capsys.readouterr().err
