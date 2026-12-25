import pytest

from xmyshell import themes
from xmyshell.kernel import pyeval
from xmyshell.meta import HELP_MESSAGE


THEME_NAMES = [name for name in themes.__all__ if name.startswith("THEME_")]


@pytest.mark.parametrize("theme_name", THEME_NAMES)
@pytest.mark.parametrize("key", ["shell_prompt", "shell_rprompt"])
def test_every_theme_prompt_is_fully_expanded(theme_name, key, shell_context):
    rendered = pyeval(getattr(themes, theme_name)[key], shell_context)

    assert "{" not in rendered
    assert "}" not in rendered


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
