from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from xmyshell.stubs import context

from xmyshell.themes import THEME_MINIMAL, load_theme

load_theme(THEME_MINIMAL, context)
