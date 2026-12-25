import os

import pytest

from xmyshell.environment import ShellContext


@pytest.fixture(autouse=True)
def shell_context():
    """Give each test an isolated shell context, working directory and environment."""
    cwd = os.getcwd()
    environ = os.environ.copy()
    context = ShellContext()
    try:
        yield context
    finally:
        os.chdir(cwd)
        os.environ.clear()
        os.environ.update(environ)
