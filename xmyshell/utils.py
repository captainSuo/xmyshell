import os
import sys
import traceback
import linecache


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


def _paint(text: str, code: str, color: bool) -> str:
    return f"\033[{code}m{text}\033[0m" if color else text


def _highlight_source(frame: traceback.FrameSummary, source: str) -> str:
    """Highlight a single-line PEP 657 range (whose offsets are UTF-8 bytes)."""
    start, end = frame.colno, frame.end_colno
    if start is None or end is None or not 0 <= start < end or frame.lineno is None:
        return source

    original = linecache.getline(frame.filename, frame.lineno)
    if original.strip() != source:
        return source

    raw = original.encode("utf-8", errors="surrogatepass")
    if end > len(raw):
        return source
    indent = len(original) - len(original.lstrip())
    left = max(0, len(raw[:start].decode("utf-8", errors="replace")) - indent)
    right = len(raw[:end].decode("utf-8", errors="replace")) - indent
    if left >= min(right, len(source)):
        return source
    return source[:left] + _paint(source[left:right], "30;103", True) + source[right:]


class _DiagnosticStack(traceback.StackSummary):
    def __init__(self, frames: traceback.StackSummary, color: bool) -> None:
        super().__init__(frames)
        self.color = color

    def format_frame_summary(
        self, frame_summary: traceback.FrameSummary, **_kwargs: object
    ) -> str:
        # Newer Python versions pass colorize here; apply our palette instead.
        formatted = super().format_frame_summary(frame_summary)
        if formatted is None:
            return ""

        location, _, body = formatted.partition("\n")
        location = _paint(location, "36", self.color) + "\n"
        source, newline, markers = body.partition("\n")
        # Keep the native layout for multiline spans or tab-sensitive alignment.
        frame = frame_summary
        if (
            not source
            or source != f"    {frame.line}"
            or "\t" in source
            or frame.end_lineno not in (None, frame.lineno)
        ):
            return location + body

        leader = f"--> {frame.lineno} "
        code = source[4:]
        if self.color and frame.end_lineno == frame.lineno:
            code = _highlight_source(frame, code)
        # Keep Python's own fine-grained markers aligned with the new gutter.
        aligned = "".join(
            " " * len(leader) + line[4:]
            for line in markers.splitlines(keepends=True)
        )
        return location + _paint(leader, "92", self.color) + code + newline + aligned


def _trim_internal_frames(
    tb: traceback.TracebackException, seen: set[int], color: bool
) -> None:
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
    tb.stack = _DiagnosticStack(frames, color)

    nested = [tb.__cause__, tb.__context__]
    if tb.exceptions is not None:
        nested.extend(tb.exceptions)
    for exception in nested:
        if exception is not None:
            _trim_internal_frames(exception, seen, color)


def format_traceback(exc: BaseException, *, color: bool = False) -> str:
    """Format an exception without wrapper frames; default to reusable plain text."""
    tb = traceback.TracebackException.from_exception(exc)
    _trim_internal_frames(tb, set(), color)
    parts = list(tb.format())
    exc_type = type(exc)
    name = exc_type.__qualname__
    module = exc_type.__module__
    if module not in ("builtins", "__main__"):
        name = f"{module if isinstance(module, str) else '<unknown>'}.{name}"
    title = _paint(name, "1;91", color)
    if parts and parts[0] == "Traceback (most recent call last):\n" and not (
        tb.__cause__ or (tb.__context__ and not tb.__suppress_context__)
    ):
        parts[0] = f"{title}  {parts[0]}"
    if color:
        for i, part in enumerate(parts):
            if part.startswith((name + ":", name + "\n")):
                parts[i] = title + part[len(name):]
    return "".join(parts)


def _write_diagnostic(label: str, code: str, msg: str, exc: BaseException | None) -> None:
    stream = sys.stderr
    color = (
        getattr(stream, "isatty", lambda: False)()
        and not os.environ.get("NO_COLOR")
        and os.environ.get("TERM") != "dumb"
    )
    stream.write(f"{_paint(label, code, color)}: {msg}\n")
    if exc is not None:
        stream.write(format_traceback(exc, color=color))


def pyerror(msg: str, exc: BaseException | None = None) -> None:
    _write_diagnostic("Error", "1;91", msg, exc)


def pywarning(msg: str, exc: BaseException | None = None) -> None:
    _write_diagnostic("Warning", "1;93", msg, exc)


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
