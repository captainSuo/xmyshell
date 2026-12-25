import os
import sys


_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))


def truncate(s: str, n: int) -> str:
    return s[:n] + "..." if len(s) > n else s


def _is_internal_frame(filename: str) -> bool:
    """Return whether a traceback frame belongs to xmyshell's implementation."""
    try:
        return os.path.commonpath(
            (os.path.abspath(filename), _PACKAGE_DIR)
        ) == _PACKAGE_DIR
    except ValueError:
        # Different drives on Windows cannot have a common path.
        return False


def _trim_internal_frames(tb, seen: set[int]) -> None:
    """Drop the leading xmyshell frames from a TracebackException tree.

    Once a user frame is reached, later frames are kept even when they are in
    xmyshell: they describe code the user explicitly called, such as load_theme.
    """
    if id(tb) in seen:
        return
    seen.add(id(tb))

    frames = tb.stack
    first_user_frame = 0
    while (
        first_user_frame < len(frames)
        and _is_internal_frame(frames[first_user_frame].filename)
    ):
        first_user_frame += 1
    if first_user_frame:
        del frames[:first_user_frame]

    nested = [tb.__cause__, tb.__context__]
    if tb.exceptions is not None:
        nested.extend(tb.exceptions)
    for exception in nested:
        if exception is not None:
            _trim_internal_frames(exception, seen)


def format_traceback(exc: BaseException) -> str:
    """Format an exception as a Python traceback without wrapper frames."""
    import traceback

    tb = traceback.TracebackException.from_exception(exc)
    _trim_internal_frames(tb, set())
    return "".join(tb.format())


def pyerror(msg: str, exc: BaseException | None = None) -> None:
    sys.stderr.write(f"Error: {msg}\n")
    if exc is not None:
        sys.stderr.write(format_traceback(exc))


def pywarning(msg: str, exc: BaseException | None = None) -> None:
    sys.stderr.write(f"Warning: {msg}\n")
    if exc is not None:
        sys.stderr.write(format_traceback(exc))


def getlogin() -> str:
    try:
        return os.getlogin()
    except OSError:
        try:
            import pwd
            return pwd.getpwuid(os.getuid()).pw_name  # pyright: ignore
        except Exception:
            return os.environ.get("USER", os.environ.get("USERNAME", "unknown"))

if os.name == "nt":
    def getcwd() -> str:
        return os.getcwd().replace('\\', '/')
else:
    def getcwd() -> str:
        return os.getcwd()

HOME_DIR = os.path.expanduser("~").replace('\\', '/')

def xmyshell_cat(file_path: str) -> str:
    file_path = os.path.expanduser(file_path)
    with open(file_path, "r") as f:
        return f.read()
