from copy import deepcopy
from typing import TypedDict
from .environment import ShellContext

__all__ = [
    "load_theme",
    "XmyShellTheme",
    "THEME_DEFAULT",
    "THEME_LIGHT",
    "THEME_NORD",
    "THEME_CATPPUCCIN",
    "THEME_POWERLINE",
    "THEME_MINIMAL",
    "THEME_EMPTY",
    "THEME_CLASSIC"
]


class XmyShellTheme(TypedDict, total=False):
    shell_prompt: str
    shell_rprompt: str
    prompt_placeholder: str
    prompt_style: dict[str, str]


THEME_DEFAULT: XmyShellTheme = {
    "shell_prompt": (
        "<style fg='#8293ad'>╭─ </style>"
        "<style fg='#adc5f4'>${getlogin()}@${socket.gethostname()}</style>"
        "<style fg='#8293ad'> · </style>"
        "<style fg='#91e6cb'><b>${getcwd().replace(HOME_DIR, '~')}</b></style>"
        "<style fg='#8293ad'> · ${exec_duration // 1_000_000}ms</style>"
        "${'<style fg=\"#ff9eae\"> · exit ' + str(exit_code) + '</style>' if exit_code else ''}"
        "\n<style fg='#8293ad'>╰─</style>"
        "<style fg='#91e6cb'><b>❯</b></style> "
    ),
    "shell_rprompt": (
        "<style fg='#8293ad'>${datetime.now().strftime('%H:%M:%S')}</style>"
    ),
    "prompt_style": {
        "completion-menu": "bg:#202a38",
        "completion-menu.completion": "bg:#202a38 fg:#e4ebf6",
        "completion-menu.completion.current": "bg:#354e68 fg:#f4f8ff bold",
        "completion-highlight": "fg:#91e6cb bold",
        "completion-menu.meta.completion": "bg:#202a38 fg:#a5b5cd",
        "completion-menu.meta.completion.current": "bg:#354e68 fg:#c9dbf2",
    },
}


THEME_LIGHT: XmyShellTheme = {
    "shell_prompt": (
        "<style fg='#8d442e'>● </style>"
        "<style fg='#25443c'><b>${getcwd().replace(HOME_DIR, '~')}</b></style>"
        "${'<style fg=\"#9b302f\"> · exit ' + str(exit_code) + '</style>' if exit_code else ''}"
        "<style fg='#8d442e'> → </style>"
    ),
    "shell_rprompt": (
        "<style fg='#6b5c53'>${getlogin()}@${socket.gethostname()}"
        " · ${exec_duration // 1_000_000}ms · ${datetime.now().strftime('%H:%M')}</style>"
    ),
    "prompt_style": {
        "completion-menu": "bg:#faf3e9",
        "completion-menu.completion": "bg:#faf3e9 fg:#302b26",
        "completion-menu.completion.current": "bg:#efdbcc fg:#542d21 bold",
        "completion-highlight": "fg:#8d442e bold",
        "completion-menu.meta.completion": "bg:#faf3e9 fg:#6b5c53",
        "completion-menu.meta.completion.current": "bg:#efdbcc fg:#654436",
    },
}


THEME_NORD: XmyShellTheme = {
    "shell_prompt": (
        "<style fg='#81a1c1'>[ ${getlogin()}@${socket.gethostname()} ]</style>"
        "<style fg='#88c0d0'> ── </style>"
        "<style fg='#eceff4'><b>${getcwd().replace(HOME_DIR, '~')}</b></style>"
        "${'<style fg=\"#ebcb8b\"> !' + str(exit_code) + '</style>' if exit_code else ''}"
        "<style fg='#88c0d0'> » </style>"
    ),
    "shell_rprompt": "",
    "prompt_style": {
        "completion-menu": "bg:#2e3440",
        "completion-menu.completion": "bg:#2e3440 fg:#d8dee9",
        "completion-menu.completion.current": "bg:#45546b fg:#eceff4 bold",
        "completion-highlight": "fg:#ebcb8b bold",
        "completion-menu.meta.completion": "bg:#2e3440 fg:#a5bdd6",
        "completion-menu.meta.completion.current": "bg:#45546b fg:#d8dee9",
    },
}


THEME_CATPPUCCIN: XmyShellTheme = {
    "shell_prompt": (
        "<style fg='#a6adc8'>${getlogin()}</style>"
        "<style fg='#f5c2e7'>@</style>"
        "<style fg='#a6adc8'>${socket.gethostname()}</style> "
        "<style fg='#cba6f7'><b>${getcwd().replace(HOME_DIR, '~')}</b></style>"
        "${'<style fg=\"#f38ba8\"> · exit ' + str(exit_code) + '</style>' if exit_code else ''}"
        "<style fg='#f5c2e7'><b> ✦ </b></style>"
    ),
    "shell_rprompt": "",
    "prompt_style": {
        "completion-menu": "bg:#1e1e2e",
        "completion-menu.completion": "bg:#1e1e2e fg:#cdd6f4",
        "completion-menu.completion.current": "bg:#4e3e63 fg:#f5e1f3 bold",
        "completion-highlight": "fg:#fab387 bold",
        "completion-menu.meta.completion": "bg:#1e1e2e fg:#cba6f7",
        "completion-menu.meta.completion.current": "bg:#4e3e63 fg:#e8c9f5",
    },
}


THEME_POWERLINE: XmyShellTheme = {
    "shell_prompt": (
        "<style bg='#bce66a' fg='#142418'><b> ${getlogin()} </b></style>"
        "<style bg='#406343' fg='#bce66a'></style>"
        "<style bg='#406343' fg='#f0f7df'> ${socket.gethostname()} </style>"
        "<style bg='#22382c' fg='#406343'></style>"
        "<style bg='#22382c' fg='#e1efc9'><b> ${getcwd().replace(HOME_DIR, '~')} </b></style>"
        "<style fg='#22382c'></style>"
        "${' <style fg=\"#ff9980\">!' + str(exit_code) + '</style>' if exit_code else ''}"
        "<style fg='#bce66a'> ❯ </style>"
    ),
    "shell_rprompt": (
        "<style fg='#22382c'></style>"
        "<style bg='#22382c' fg='#e1efc9'> ${datetime.now().strftime('%H:%M')} </style>"
    ),
    "prompt_style": {
        "completion-menu": "bg:#1b2b22",
        "completion-menu.completion": "bg:#1b2b22 fg:#e1efc9",
        "completion-menu.completion.current": "bg:#406343 fg:#f0f7df bold",
        "completion-highlight": "fg:#d9f788 bold",
        "completion-menu.meta.completion": "bg:#1b2b22 fg:#a7c59f",
        "completion-menu.meta.completion.current": "bg:#406343 fg:#e1efc9",
    },
}


THEME_MINIMAL: XmyShellTheme = {
    "shell_prompt": (
        "${getcwd().replace(HOME_DIR, '~')} <b>›</b> "
    ),
    "shell_rprompt": "",
    "prompt_style": {
        "completion-menu": "fg:default bg:default",
        "completion-menu.completion": "fg:default bg:default",
        "completion-menu.completion.current": "fg:default bg:default reverse",
        "completion-highlight": "bold underline",
        "completion-menu.meta.completion": "fg:default bg:default italic",
        "completion-menu.meta.completion.current": "fg:default bg:default italic reverse",
    },
}


THEME_EMPTY: XmyShellTheme = {
    "shell_prompt": "<style fg='ansigray'>$ </style>",
    "shell_rprompt": "",
    "prompt_style": {
        "completion-menu": "",
        "completion-menu.completion": "",
        "completion-menu.completion.current": "",
        "completion-highlight": "bold underline",
        "completion-menu.meta.completion": "",
        "completion-menu.meta.completion.current": "",
    },
}


THEME_CLASSIC: XmyShellTheme = {
    "shell_prompt": (
        "<style fg='#e5b46d'>${getlogin()}@${socket.gethostname()}:</style>"
        "<style fg='#ffe4b2'>${getcwd().replace(HOME_DIR, '~')}</style>"
        "<style fg='#ffc477'><b>$</b></style> "
    ),
    "shell_rprompt": (
        "<style fg='#bd9865'>[${datetime.now().strftime('%H:%M')}]</style>"
    ),
    "prompt_style": {
        "completion-menu": "bg:#261e16",
        "completion-menu.completion": "bg:#261e16 fg:#ffe4b2",
        "completion-menu.completion.current": "bg:#65401f fg:#fff1d2 bold",
        "completion-highlight": "fg:#ffc477 bold",
        "completion-menu.meta.completion": "bg:#261e16 fg:#c9a775",
        "completion-menu.meta.completion.current": "bg:#65401f fg:#ffdfaa",
    },
}


def load_theme(theme: XmyShellTheme, context: ShellContext) -> None:
    context.update_namespace(deepcopy(theme))
