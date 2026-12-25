import os
import sys
import socket
import time
from datetime import datetime
from typing import Any
from collections.abc import Mapping
from .utils import getcwd, getlogin, HOME_DIR, xmyshell_cat

class LocalSpace(dict):
    def __init__(self, readonly):
        super().__init__()
        self._readonly = readonly

    def __missing__(self, key):
        if key in self._readonly:
            return self._readonly[key]
        raise KeyError(key)


class ShellContext:
    """State owned by one XmyShell session.

    Everything that evaluates user code or relies on user-defined names must
    receive this object explicitly; there is no process-wide active shell.
    """

    def __init__(self) -> None:
        self.namespace: dict[str, Any] = LocalSpace(os.environ)
        self.aliases: dict[str, str] = {}
        self.reset()

    def reset(self) -> None:
        self.aliases.clear()
        self.namespace.clear()
        self.namespace.update(_initial_namespace())
        self.namespace["context"] = self
        self.namespace["alias"] = self.alias
        self.namespace["unalias"] = self.unalias

    def alias(self, altname: str, target: str) -> None:
        self.aliases[str(altname)] = str(target)

    def unalias(self, altname: str) -> None:
        self.aliases.pop(altname, None)

    def update_namespace(self, values: Mapping[str, object]) -> None:
        self.namespace.update(values)


init_environ: dict[str, str] = dict(os.environ)
SHELL_CMD = ["cmd", "/c"] if os.name == "nt" else ["/bin/sh", "-c"]


def _initial_namespace() -> dict[str, Any]:
    return {
        "__builtins__": __builtins__,
        "os": os,
        "sys": sys,
        "time": time,
        "datetime": datetime,
        "socket": socket,
        "getlogin": getlogin,
        "getcwd": getcwd,
        "dirname": os.path.dirname,
        "basename": os.path.basename,
        "cat": xmyshell_cat,
        "SHOW_WELCOME": True,
        "SHELL_CMD": list(SHELL_CMD),
        "HOME_DIR": HOME_DIR,
        "PROFILE": f"{HOME_DIR}/.xmyshell/config.py",
        "exit_code": 0,
        "exec_duration": 0,
        "last_error": None,
        "last_traceback": None,
        "ans": None,
        "shell_prompt": "",
        "shell_rprompt": "",
        "prompt_placeholder": "",
        "prompt_style": {},
    }
