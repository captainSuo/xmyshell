import pytest

from xmyshell.kernel import pyeval


@pytest.fixture(autouse=True)
def shell_variables(shell_context):
    shell_context.namespace.update(foo="bar")


@pytest.mark.parametrize(
    "text",
    [
        "echo {1 + 1}",
        "echo {{x}}",
        "echo {0..4}",
        "echo }",
        "awk '{print $1}'",
        "echo $HOME",
        "echo $ {foo}",
        r"echo \$foo",
        r"echo C:\temp\file",
    ],
)
def test_plain_braces_are_left_untouched(text, shell_context):
    assert pyeval(text, shell_context) == text


@pytest.mark.parametrize("text", ["$", "echo $", "echo ${}", "echo ${   }"])
def test_trailing_dollar_and_empty_expansion_are_preserved(text, shell_context):
    assert pyeval(text, shell_context) == text


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("echo ${1 + 1}", "echo 2"),
        ("echo ${1+1}", "echo 2"),
        ("echo pre${foo}post", "echo prebarpost"),
        ("echo ${foo}-${foo}", "echo bar-bar"),
        ("echo ${'a' + 'b'}", "echo ab"),
        ("echo ${'$'}", "echo $"),
        ("echo ${None}", "echo "),
        ("echo ${1 + 1}ms", "echo 2ms"),
        ("echo ${{'a': 1}['a']}", "echo 1"),
        ('echo ${{"a": 1}}', "echo {'a': 1}"),
        ("echo ${foo} ${bar", "echo bar ${bar"),
        # An unterminated outer expression falls back to literal text, so a
        # nested expression can still be evaluated.
        ("echo ${foo ${1 + 1}", "echo ${foo 2"),
    ],
)
def test_expressions_are_expanded(source, expected, shell_context):
    assert pyeval(source, shell_context) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("echo ${[1, 'two words']}", "echo 1 'two words'"),
        ("echo ${ (i for i in range(3)) }", "echo 0 1 2"),
    ],
)
def test_iterable_is_expanded_into_shell_arguments(source, expected, shell_context):
    assert pyeval(source, shell_context) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (r"\${foo}", "${foo}"),
        (r"echo \${HOME}", "echo ${HOME}"),
        (r"echo \${foo} ${foo}", "echo ${foo} bar"),
        ("echo $${foo}", "echo $bar"),
        # The first backslash is literal; the second one escapes.
        (r"echo \\${foo}", r"echo \${foo}"),
        (r"echo ${foo \${bar}", "echo ${foo ${bar}"),
    ],
)
def test_backslash_escapes_a_literal_expansion(source, expected, shell_context):
    assert pyeval(source, shell_context) == expected


@pytest.mark.parametrize(
    "source",
    [
        "echo ${foo",
        "echo ${{'a': 1}",
    ],
)
def test_unclosed_expressions_are_left_untouched(source, shell_context):
    assert pyeval(source, shell_context) == source


def test_evaluation_error_warns_and_keeps_original_text(capsys, shell_context):
    source = "echo ${ {'a': missing_name} }"

    result = pyeval(source, shell_context)
    captured = capsys.readouterr()

    assert result == source
    assert "missing_name" in captured.err
    assert "NameError" in captured.err


def test_non_string_input_returns_empty_string(shell_context):
    assert pyeval(None, shell_context) == ""
