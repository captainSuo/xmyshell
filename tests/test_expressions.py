from typing import cast

from xmyshell.expressions import (
    EscapedExpression,
    Expansion,
    open_expression,
    scan_expressions,
)


def test_plain_text_has_no_expressions():
    assert list(scan_expressions("echo {{literal}} {braces} $")) == []


def test_finds_closed_expression_and_body():
    tokens = list(scan_expressions("a ${1 + 2} b"))

    assert tokens == [Expansion(start=2, end=10, closed=True, body="1 + 2")]


def test_nested_braces_belong_to_the_same_expression():
    tokens = list(scan_expressions('${{"a": 1}}'))

    assert tokens == [
        Expansion(start=0, end=11, closed=True, body='{"a": 1}')
    ]


def test_finds_multiple_expressions_in_order():
    tokens = list(scan_expressions("${a}-${b}"))
    tokens = cast(list[Expansion], tokens)

    assert [token.body for token in tokens] == ["a", "b"]
    assert all(isinstance(token, Expansion) and token.closed for token in tokens)


def test_expression_bodies_are_not_scanned_again():
    tokens = list(scan_expressions("${ {'a': '${b}'} }"))

    assert len(tokens) == 1
    assert isinstance(tokens[0], Expansion)
    assert tokens[0].body == " {'a': '${b}'} "


def test_dollar_before_expression_is_literal_text():
    tokens = list(scan_expressions("$${foo}"))

    assert tokens == [Expansion(start=1, end=7, closed=True, body="foo")]


def test_empty_expression_is_reported_closed_with_empty_body():
    assert list(scan_expressions("${}")) == [
        Expansion(start=0, end=3, closed=True, body="")
    ]


def test_escaped_opener_is_reported_separately():
    assert list(scan_expressions(r"\${foo}")) == [
        EscapedExpression(start=0, end=3)
    ]


def test_only_the_second_backslash_escapes_the_opener():
    assert list(scan_expressions(r"\\${foo}")) == [
        EscapedExpression(start=1, end=4)
    ]


def test_unclosed_expression_reports_its_edit_position():
    source = 'echo ${ {"a": 1'

    assert list(scan_expressions(source)) == [
        Expansion(start=5, end=len(source), closed=False, body='"a": 1')
    ]


def test_unclosed_outer_expression_keeps_unmatched_content():
    source = "${foo ${bar}"

    assert list(scan_expressions(source)) == [
        Expansion(start=0, end=len(source), closed=False, body="foo ${bar}"),
        Expansion(start=6, end=len(source), closed=True, body="bar"),
    ]


def test_open_expression_returns_innermost_unclosed_candidate():
    assert cast(Expansion, open_expression("echo ${foo} ${bar")).body == "bar"
    assert cast(Expansion, open_expression('echo ${ {"a": 1')).body == '"a": 1'
    assert cast(Expansion, open_expression("${foo ${bar")).body == "bar"
    assert cast(Expansion, open_expression("${foo ${bar}")).body == "foo ${bar}"


def test_open_expression_ignores_literal_and_escaped_braces():
    for source in (
        "echo {foo",
        r"echo \${foo",
        "echo ${foo} {",
        "echo ${foo}",
    ):
        assert open_expression(source) is None
