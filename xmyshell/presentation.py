"""Render user-configurable prompts without letting markup errors end the shell."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from prompt_toolkit import HTML
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.styles import Style

from .environment import ShellContext
from .kernel import pyeval
from .utils import pywarning


@dataclass(slots=True)
class PromptParts:
    prompt: HTML | FormattedText
    rprompt: HTML | FormattedText
    placeholder: HTML | FormattedText
    style: Style | None


def _plain(text: str) -> FormattedText:
    """Return text that prompt_toolkit will not interpret as HTML markup."""
    return FormattedText([("", text)])


def _render_markup(
    name: str, template: object, context: ShellContext
) -> HTML | FormattedText:
    if not isinstance(template, str):
        pywarning(f"{name} must be a string; ignoring it")
        return _plain("")

    try:
        rendered = pyeval(template, context)
    except Exception as e:
        pywarning(
            f"Could not render {name}; displaying the unexpanded value as plain text",
            e,
        )
        return _plain(template)

    try:
        return HTML(rendered)
    except Exception as e:
        # A typo in a theme should not terminate the interactive session.
        # Plain prompt_toolkit text displays the markup literally, so the
        # broken value is still visible and the prompt remains usable.
        pywarning(
            f"Invalid prompt markup in {name}; displaying it as plain text",
            e,
        )
        return _plain(rendered)


def _render_style(value: Any) -> Style | None:
    try:
        return Style.from_dict(value)
    except Exception as e:
        pywarning(
            "Invalid prompt_style; using the default style",
            e,
        )
        return None


def build_prompt(
    namespace: Mapping[str, Any], context: ShellContext
) -> PromptParts:
    """Build prompt_toolkit arguments, falling back when theme data is invalid."""
    return PromptParts(
        prompt=_render_markup(
            "shell_prompt", namespace.get("shell_prompt", ""), context
        ),
        rprompt=_render_markup(
            "shell_rprompt", namespace.get("shell_rprompt", ""), context
        ),
        placeholder=_render_markup(
            "prompt_placeholder",
            namespace.get("prompt_placeholder", ""),
            context,
        ),
        style=_render_style(namespace.get("prompt_style", {})),
    )
