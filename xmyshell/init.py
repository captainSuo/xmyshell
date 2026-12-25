import os
import sys
from .environment import ShellContext, init_environ
from .themes import load_theme, THEME_DEFAULT
from .utils import pywarning
from .kernel import xmyshell_source


def _load_core(context: ShellContext) -> None:
    """Namespace, theme and user config. No prompt_toolkit, no PATH scan."""
    if "" not in sys.path:
        sys.path.insert(0, "")

    context.reset()
    load_theme(THEME_DEFAULT, context)

    try:
        xmyshell_source("~/.xmyshell/config.py", context)
    except FileNotFoundError:
        pass
    except Exception as e:
        pywarning(
            f"An error occured when loading config from ~/.xmyshell/config.py"
            f"\n{type(e).__name__}: {e}"
        )


def xmyshell_init(context: ShellContext) -> None:
    os.makedirs(os.path.expanduser("~/.xmyshell/"), exist_ok=True)
    _load_core(context)


def xmyshell_init_completer(context: ShellContext) -> None:
    """Load the completer, i.e. the first part of the stack needing prompt_toolkit.

    Kept separate from `xmyshell_init()` so the caller can show the welcome
    message before paying for prompt_toolkit imports.
    """
    from .completer import completer_init
    completer_init(context)


def xmyshell_reload(context: ShellContext) -> None:
    os.environ.clear()
    os.environ.update(init_environ)
    _load_core(context)
    xmyshell_init_completer(context)
