import pytest
from prompt_toolkit.completion import CompleteEvent
from prompt_toolkit.document import Document

from xmyshell.completer import ShellCompleter


NAME = "xmyshell_test_identifier_9f3a"
PREFIX = NAME[:-4]


@pytest.fixture
def completer(shell_context):
    return ShellCompleter(shell_context)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("${foo", "foo"),
        ("echo ${foo", "foo"),
        ('echo "${foo', "foo"),
        ("${foo} ${bar", "bar"),
        ("echo { ${foo", "foo"),
        ("echo $${foo", "foo"),
        ('echo ${ {"a": 1', '"a": 1'),
        ("echo ${foo({1: 2", "1: 2"),
        ("echo ${{", ""),
    ],
)
def test_finds_open_expression_content(completer, source, expected):
    assert completer._braces_content(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        "echo {",
        "echo {foo",
        "echo {{",
        "awk '{print $1",
        r"echo \${foo",
        r"echo \\${foo",
        "echo ${foo} {",
        "echo ${{'a': 1}}",
        "echo }",
    ],
)
def test_ignores_literal_and_escaped_braces(completer, source):
    assert completer._braces_content(source) is None


def completion_texts(completer, text):
    document = Document(text)
    return [c.text for c in completer._get_completions(document, CompleteEvent())]


@pytest.mark.parametrize(
    "source",
    [
        f"echo ${{{PREFIX}",
        f'echo "${{{PREFIX}',
        f"echo ${{{NAME}}} ${{{PREFIX}",
        f"echo {{ ${{{PREFIX}",
        f"echo $${{{PREFIX}",
    ],
)
def test_completion_routes_to_python_inside_expression(
    completer,
    shell_context,
    source,
):
    shell_context.namespace[NAME] = object()

    assert NAME in completion_texts(completer, source)


@pytest.mark.parametrize(
    "source",
    [
        f"echo {PREFIX}",
        f"echo {{{PREFIX}",
        f"echo {{{{{PREFIX}",
        f"echo $${{{NAME}}} {{{PREFIX}",
        f"echo \\${{{PREFIX}",
    ],
)
def test_completion_does_not_use_python_outside_expression(
    completer,
    shell_context,
    source,
):
    shell_context.namespace[NAME] = object()

    assert NAME not in completion_texts(completer, source)
