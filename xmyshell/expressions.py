"""Scanning for inline Python expansions in command text.

The evaluator and the Python completer must agree on where an expression
starts, where its body is, and which braces belong to it.  Keeping that logic
here avoids having two subtly different scanners drift apart.

Scanning is intentionally lexical: it knows about ``\\${`` escapes and brace
depth, but not about Python string literals.  This matches the historical
behaviour of inline evaluation.
"""

from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Expansion:
    """A ``${...}`` expression found in the input text.

    ``start`` and ``end`` delimit the source text of the candidate, with
    ``end`` exclusive.  For a closed expression the body is the text between
    the outer braces.  For an unclosed expression, ``body`` starts after the
    innermost unmatched ``{`` so the completer can target the active edit
    position.  ``end`` is always ``len(text)`` for an unclosed expression.
    """

    start: int
    end: int
    closed: bool
    body: str


@dataclass(frozen=True, slots=True)
class EscapedExpression:
    """An escaped ``\\${`` opener.

    The backslash is not part of the expansion: the evaluator replaces this
    source span with the literal text ``${``.
    """

    start: int
    end: int


def scan_expressions(text: str) -> Iterator[Expansion | EscapedExpression]:
    """Yield expressions and escapes in the order they occur in ``text``.

    Closed expressions are yielded once and consumed as a whole, so their
    body is not scanned again.  An unclosed ``${`` is yielded as an unclosed
    :class:`Expansion` and scanning resumes one character later; this lets a
    nested, properly closed expression inside it still be found, matching the
    evaluator's fallback behaviour.
    """

    i = 0
    n = len(text)
    while i < n:
        if text.startswith(r"\${", i):
            yield EscapedExpression(i, i + 3)
            i += 3
            continue

        if not text.startswith("${", i):
            i += 1
            continue

        # Braces still open while trying to match this expression.  The first
        # entry is the expression's own opening brace.
        open_braces = [i + 1]
        j = i + 2
        while j < n and open_braces:
            ch = text[j]
            if ch == "{":
                open_braces.append(j)
            elif ch == "}":
                open_braces.pop()
            j += 1

        if not open_braces:
            yield Expansion(
                start=i,
                end=j,
                closed=True,
                body=text[i + 2 : j - 1],
            )
            i = j
            continue

        # The expression is unterminated.  The innermost unmatched brace is
        # the edit position the Python completer needs.
        yield Expansion(
            start=i,
            end=n,
            closed=False,
            body=text[open_braces[-1] + 1 :],
        )
        i += 1


def open_expression(text: str) -> Expansion | None:
    """Return the innermost unclosed expression at the end of ``text``, if any.

    Escaped openers and literal braces do not count.
    """

    unclosed: Expansion | None = None
    for token in scan_expressions(text):
        if isinstance(token, Expansion) and not token.closed:
            unclosed = token
    return unclosed
