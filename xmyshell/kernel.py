import os
import sys
import re
import runpy
import subprocess
import signal
import shlex
import io
import linecache
import pkgutil
from collections.abc import Generator, Sequence
from contextlib import contextmanager, redirect_stdout
from dataclasses import dataclass
from io import StringIO
from .environment import ShellContext, SHELL_CMD
from .expressions import EscapedExpression, Expansion, scan_expressions
from .utils import pywarning, pyerror, getcwd, format_traceback
from .meta import HELP_MESSAGE


def _compile_user_code(source: str, filename: str, mode: str):
    """Compile command text and make its source available to tracebacks."""
    linecache.cache[filename] = (
        len(source),
        None,
        source.splitlines(keepends=True),
        filename,
    )
    return compile(source, filename, mode)


def _reload(context: ShellContext) -> None:
    # lazy import
    from .init import xmyshell_reload
    xmyshell_reload(context)

def _reset_sigint():
    signal.signal(signal.SIGINT, signal.SIG_DFL)

_kwargs_preexec = {}
if os.name == "posix":
    _kwargs_preexec["preexec_fn"] = _reset_sigint

@contextmanager
def _no_interrupt():
    old = signal.signal(signal.SIGINT, signal.SIG_IGN)
    yield
    signal.signal(signal.SIGINT, old)

def _run(
    cmd_line: list[str] | str,
    context: ShellContext,
    **kwargs,
) -> subprocess.CompletedProcess:
    # Block SIGINT in the parent while the child runs, so that a Ctrl-C
    # delivered to the console/process group is handled solely by the child.
    #
    # Without this, subprocess.run() would catch the KeyboardInterrupt
    # raised in the parent, wait briefly, and then send SIGKILL to the
    # child -- which is not what a shell should do. Here the parent stays
    # silent, the child receives SIGINT as usual, and the caller's
    # KeyboardInterrupt handler only fires for Ctrl-C at the prompt.
    #
    # Must run on the main thread: signal.signal() is not allowed elsewhere.
    with _no_interrupt():
        if isinstance(cmd_line, list):
            return subprocess.run(cmd_line, **_kwargs_preexec, **kwargs)
        else:
            return subprocess.run(
                context.namespace.get("SHELL_CMD", SHELL_CMD) + [cmd_line],
                **_kwargs_preexec,
                **kwargs,
            )

def xmyshell_source(path: str, context: ShellContext) -> None:
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        # runpy also supports directories and zip files. They cannot share the
        # caller's globals, so retain its isolated-namespace behavior for them.
        updated = runpy.run_path(
            path,
            init_globals=context.namespace,
            run_name="__main__",
        )
        context.namespace.clear()
        context.namespace.update(updated)
        return

    with io.open_code(os.path.abspath(path)) as file:
        code = pkgutil.read_code(file)
        if code is None:
            file.seek(0)
            code = compile(file.read(), path, "exec")

    # Execute in the session's actual namespace, not a temporary copy. This
    # keeps functions defined by the script bound to the same globals that
    # later commands update.
    namespace = context.namespace
    previous = namespace.copy()
    previous_argv0 = sys.argv[0]
    try:
        namespace.update(
            __name__="__main__",
            __file__=path,
            __cached__=None,
            __loader__=None,
            __package__="",
            __spec__=None,
            __doc__=None,
        )
        sys.argv[0] = path
        exec(code, namespace, namespace)
    except BaseException:
        namespace.clear()
        namespace.update(previous)
        raise
    finally:
        sys.argv[0] = previous_argv0


def pyeval(cmd_line: str, context: ShellContext) -> str:
    if not isinstance(cmd_line, str):
        return ""

    namespace = context.namespace
    result = []
    cursor = 0

    for token in scan_expressions(cmd_line):
        if isinstance(token, EscapedExpression):
            result.append(cmd_line[cursor:token.start])
            result.append('${')
            cursor = token.end
            continue

        assert isinstance(token, Expansion)
        if not token.closed:
            # Leave the '$' in the output and let later expressions still be
            # found inside the unterminated text.
            result.append(cmd_line[cursor:token.start + 1])
            cursor = token.start + 1
            continue

        expr = token.body.strip()
        if not expr:
            # Keep an empty expansion as written instead of eating the '$'.
            result.append(cmd_line[cursor:token.end])
            cursor = token.end
            continue

        result.append(cmd_line[cursor:token.start])
        try:
            code = _compile_user_code(
                f"({expr})", "<xmyshell expression>", "eval"
            )
            val = eval(code, namespace, namespace)
            if not isinstance(
                val, (str, bytes, bytearray, memoryview)
            ) and isinstance(val, (Sequence, Generator)):
                val = shlex.join(str(ele) for ele in val)
            result.append(str(val).replace("\n", " ") if val is not None else '')
        except Exception as e:
            pywarning(
                f"An error occurred when unfolding {expr!r}; "
                "using the original string instead",
                e,
            )
            result.append(cmd_line[token.start:token.end])
        cursor = token.end

    result.append(cmd_line[cursor:])

    return ''.join(result)


def xmyshell_raw_command(cmd_line: str, context: ShellContext) -> int | None:
    namespace = context.namespace
    args = cmd_line.split()
    if len(args) == 0: return 0
    command = args[0]
    match command:
        case "pyexec":
            code = cmd_line[len(command) :].strip()
            if not code:
                pyerror("pyexec: missing code")
                return -1
            try:
                exec(
                    _compile_user_code(code, "<xmyshell pyexec>", "exec"),
                    namespace,
                    namespace,
                )
                namespace["last_error"] = None
                return 0
            except Exception as e:
                namespace["last_error"] = e
                namespace["last_traceback"] = format_traceback(e)
                pyerror("pyexec failed", e)
                return -1

        case "export":
            code: str = cmd_line[len(command):].strip()
            if not code:
                pyerror("export: missing code")
                return -1
            try:
                export_source, export_target = code.split('=', 1)
                export_source = export_source.strip()
                os.environ[export_source] = pyeval(export_target, context)
                return 0
            except Exception as e:
                pyerror("export failed", e)
                return -1

        case "alias":
            code: str = cmd_line[len(command):].strip()
            if not code:
                pyerror("export: missing code")
                return -1
            try:
                altname, alias_target = code.split('=', 1)
                altname = altname.strip()
                context.alias(
                    altname,
                    eval(
                        _compile_user_code(
                            alias_target, "<xmyshell alias>", "eval"
                        ),
                        namespace,
                        {},
                    ),
                )
                return 0
            except Exception as e:
                pyerror("alias failed", e)
                return -1

        case "unalias":
            name: str = cmd_line[len(command):].strip()
            if not name:
                pyerror("export: missing name")
                return -1
            context.unalias(name)
            return 0

        case "print":
            expr = cmd_line[len(command):].strip()
            if not expr:
                pyerror("print: missing expression")
                return -1
            try:
                result = eval(
                    _compile_user_code(expr, "<xmyshell print>", "eval"),
                    namespace,
                    namespace,
                )
                print(result)
                namespace["last_error"] = None
                namespace["ans"] = result
                return 0
            except Exception as e:
                namespace["last_error"] = e
                namespace["last_traceback"] = format_traceback(e)
                pyerror("print failed", e)
                return -1

        case "reload":
            _reload(context)
            return 0

        case "update":
            returncode = _run(
                [sys.executable, "-m", "xmyshell.update"]
                + (args[1:] if len(args) > 1 else []),
                context,
            ).returncode
            return returncode

        case "help":
            print(HELP_MESSAGE)
            return 0

        case "clear":
            print("\033[2J\033[H", end="")
            return 0

        case "pwd":
            print(getcwd())
            return 0

        case "exit":
            sys.exit(0)

    if command.startswith("import") or command.startswith("from"):
        try:
            exec(
                _compile_user_code(cmd_line, "<xmyshell import>", "exec"),
                namespace,
                namespace,
            )
            return 0
        except Exception as e:
            pyerror("import failed", e)
            return -1


@dataclass(slots=True)
class _Pipeline:
    command: str
    target: str | None = None
    pipe_to: str | None = None
    piped_output: str | None = None
    returncode: int | None = None
    done: bool = False


def _parse_pipeline(cmd_line: str) -> _Pipeline | None:
    cmd_line = cmd_line.strip().replace("\\\n", "\t")
    if not cmd_line:
        return None

    target = None
    pipe_to = None
    if "=>" in cmd_line:
        cmd_line, target = (part.strip() for part in cmd_line.split("=>", 1))
    if "|>" in cmd_line:
        cmd_line, pipe_to = cmd_line.split("|>", 1)
    return _Pipeline(cmd_line, target or None, pipe_to or None)


def _finish_pipeline(
    pipeline: _Pipeline,
    context: ShellContext,
    returncode: int,
    output: str | None = None,
    *,
    store: bool = False,
) -> None:
    if store:
        assert pipeline.target is not None
        context.namespace[pipeline.target] = (output or "").rstrip("\n")
    elif output is not None:
        sys.stdout.write(output)
        sys.stdout.flush()
    pipeline.returncode = returncode
    pipeline.done = True


def _run_raw_stage(pipeline: _Pipeline, context: ShellContext) -> None:
    captures_output = pipeline.target is not None or pipeline.pipe_to is not None
    if captures_output:
        # Capture Python-level output as data for the next stage. Unlike
        # swapping sys.stdout by hand, redirect_stdout restores it on every
        # exit path, including raw-command and filter errors.
        buffer = StringIO()
        with redirect_stdout(buffer):
            returncode = xmyshell_raw_command(pipeline.command, context)
        output = buffer.getvalue()
    else:
        returncode = xmyshell_raw_command(pipeline.command, context)
        output = None

    if returncode is None:
        if pipeline.pipe_to is not None:
            pyerror(f"'{pipeline.command}' cannot be used in a pipeline with '|>'")
            _finish_pipeline(pipeline, context, -1)
        return

    if pipeline.pipe_to is not None:
        pipeline.piped_output = output or ""
    else:
        _finish_pipeline(
            pipeline,
            context,
            returncode,
            output,
            store=pipeline.target is not None,
        )


def _run_filter_stage(pipeline: _Pipeline, context: ShellContext) -> None:
    if pipeline.done or pipeline.pipe_to is None:
        return

    result = _run(
        pipeline.pipe_to,
        context,
        env=os.environ,
        input=pipeline.piped_output or "",
        stdout=subprocess.PIPE,
        text=True,
    )
    _finish_pipeline(
        pipeline,
        context,
        result.returncode,
        result.stdout,
        store=pipeline.target is not None,
    )


def _run_standard_stage(pipeline: _Pipeline, context: ShellContext) -> None:
    if pipeline.done:
        return

    try:
        cmd_line = pyeval(pipeline.command, context).strip()
    except Exception as e:
        pyerror("expression expansion failed", e)
        _finish_pipeline(pipeline, context, -1)
        return

    if not cmd_line:
        _finish_pipeline(pipeline, context, 0)
        return

    args = cmd_line.split()
    args[0] = context.aliases.get(args[0], args[0])
    cmd_line = " ".join(args)
    args = cmd_line.split()
    command = args[0]

    match command:
        case "cd":
            splited = cmd_line.split(maxsplit=1)
            target_dir = "~" if len(splited) <= 1 else splited[1].strip()
            if target_dir == '-':
                target_dir = os.environ.get("OLDPWD", getcwd())
                print(target_dir)
            try:
                target_dir = os.path.expanduser(target_dir)
                # only works on Windows
                if os.name == "nt":
                    if target_dir.startswith("/"):
                        m = re.match(r"^/([a-zA-Z])(/.*)?$", target_dir)
                        if m:
                            drive = m.group(1).upper()
                            rest = m.group(2) or ""
                            target_dir = drive + ":" + rest
                    target_dir = target_dir.replace("\\", "/")
                _splited = shlex.split(target_dir)
                if len(_splited) > 1:
                    pyerror("too many arguments")
                    _finish_pipeline(pipeline, context, -1)
                    return
                os.environ["OLDPWD"] = getcwd()
                os.chdir(_splited[0])
                _finish_pipeline(pipeline, context, 0)
                return
            except FileNotFoundError:
                pyerror(f"file not found: {target_dir!r}")
            except NotADirectoryError:
                pyerror(f"not a directory: {target_dir!r}")
            except PermissionError:
                pyerror(f"permission denied: {target_dir!r}")
            except (OSError, ValueError):
                pyerror(f"wrong path format: {target_dir!r}")
            _finish_pipeline(pipeline, context, -1)
            return

        case "source":
            if len(args) < 2:
                pyerror("source: missing script")
                _finish_pipeline(pipeline, context, -1)
                return
            try:
                xmyshell_source(args[1], context)
                _finish_pipeline(pipeline, context, 0)
            except Exception as e:
                pyerror(f"source failed: {args[1]}", e)
                _finish_pipeline(pipeline, context, -1)
            return

    if pipeline.target is not None:
        result = _run(
            cmd_line, context, env=os.environ, capture_output=True, text=True
        )
        _finish_pipeline(
            pipeline,
            context,
            result.returncode,
            result.stdout,
            store=True,
        )
    else:
        result = _run(cmd_line, context, env=os.environ)
        _finish_pipeline(pipeline, context, result.returncode)


def _run_pipeline(pipeline: _Pipeline, context: ShellContext) -> int:
    """Run each stage in order until one finishes the pipeline."""
    for stage in (_run_raw_stage, _run_filter_stage, _run_standard_stage):
        stage(pipeline, context)
        if pipeline.done:
            break
    assert pipeline.returncode is not None
    return pipeline.returncode


def xmyshell(cmd_line: str, context: ShellContext) -> int:
    pipeline = _parse_pipeline(cmd_line)
    if pipeline is None:
        return 0
    return _run_pipeline(pipeline, context)
