# Change Log


## [0.3.2] 2026-12-30
### Changed
- Refreshed the built-in prompt themes with new color palettes and more
  compact layouts, and updated their completion menu styles.


## [0.3.1] 2026-12-28
### Fixed
- Malformed prompt markup (such as an unclosed `<style>` tag) or an invalid
  `prompt_style` no longer terminates the shell. The problem is reported as a
  warning, and the affected prompt part falls back to plain text or the
  default style.


## [0.3.0] 2026-12-25
### Changed
- Inline Python now expands only `${expr}`. Plain braces are passed through
  literally, and the old `{{` / `}}` escapes no longer apply.
- Write `\${...}` to pass a literal `${...}` to the underlying shell.
- Shell state and command execution now use an explicit `ShellContext`;
  expression, command and source helpers receive it instead of relying on
  process-wide state.
- Errors from config loading, inline expressions, `pyexec`, `print`, `import`,
  `alias` and `source` now print a Python traceback with source file, line
  number and the failing source line. Internal xmyshell wrapper frames are
  omitted, and `last_traceback` uses the same readable format.

### Fixed
- A `$` at the end of a command no longer raises `IndexError` during expansion.
- Empty `${}` is preserved as written instead of losing its `$`.
- Prompt themes, Python completion and help text now use the `${expr}` syntax.
- Importing xmyshell or running `pytest` from a source checkout no longer fails
  when package metadata is missing; the version falls back to `pyproject.toml`.
- Config scripts can pass the session's `context` to `load_theme`; the bundled
  stubs now declare `context`, `shell_completer` and the modules exposed in the
  namespace.


## [0.2.29] 2026-12-16
### Fixed
- Python completion inside `{}` now receives only the expression after the
  unclosed `{` instead of the whole command line. Typing `echo "{foo.` (quoted
  argument), `pip install {cat("req` or any command name before the brace no
  longer sends the completer down the shell-string/path branch, which returned
  nothing.
- Clear the buffer selection state when submitting a command, so a previously
  active selection is not carried into the next prompt.


## [0.2.28] 2026-11-22
### Improved
- Every completer now supports the same fuzzy matching as path completion:
  prefix matches are listed first, then case-insensitive substring matches.
  This covers commands, aliases, subcommands, flags, environment variables,
  modules, Python names and attributes.
- Route all completers through shared fuzzy-matching and completion helpers, so
  the matching and highlighting logic lives in one place.
- The matched part of a completion is highlighted in bold underline.


## [0.2.27] 2026-11-21
### Improved
- Define `getcwd()` once per platform at import time instead of checking the
  platform on every call.

### Fixed
- Restore case-sensitive path prefix matching. Prefix matches rank before fuzzy
  matches again, so typing `readme` no longer promotes `README.md` over an exact
  `readme` match; only the fuzzy substring fallback ignores case.
- Completion now treats `ls`, `cp`, `echo`, `grep`, `find`, `mkdir` and `rm` as
  external programs instead of shell builtins.
- Add missing type declarations for `ans`, `shell_prompt`, `shell_rprompt`,
  `prompt_placeholder` and `prompt_style` to the bundled stubs.


## [0.2.26] 2026-11-20
### Improved
- Path completion is now case-insensitive: typing `readme` also completes
  `README.md` and `ReadMe.md`, and vice versa.
- Faster path completion: entries already matched by prefix are looked up in a set
  instead of rescanning the list, so long directories no longer cost an extra pass.

### Fixed
- Fix path completion for paths that use backslashes on Windows, e.g.
  `C:\Users\me\sub`. The tokenizer treated `\` as an escape character and
  dropped every separator, so such paths completed to nothing. Quoted paths
  containing a space, such as `"dir with space/sub`, still complete.


## [0.2.25] 2026-11-20
### Improved
- Faster startup: `prompt_toolkit` is imported lazily, so `--version`, `--help` and
  `import xmyshell` no longer load it (~500ms -> ~135ms).
- Read the version from package metadata instead of importing `importlib.metadata`.
- Scan `PATH` with `os.scandir` and defer the scan to the first completion request;
  cache the command list for 30s instead of 3s.
- Print the welcome message before loading `prompt_toolkit`.
- Load `commands.json`, `json` and `pkgutil` only when completion needs them.

### Fixed
- Fix type checker warnings in `completer`.


## [0.2.24] 2026-11-08
### Added
- Add completions for a few programs.

### Fixed
- Fix a few bugs in subcommand completer.


## [0.2.23] 2026-11-07 Features
### Added
- Use `cd -` to return to the last used directory.
- Accept generator expression s without parenthsis. e.g. echo {f'file{i}' for i in range(5)}
- Remove trailing '\n' in the result of output capture.

### Fixed
- Fix the bug that `<Enter>` does not work in `reverse-i-search`.


## [0.2.22] 2026-11-07 Fix
### Fixed
- Fix the bugs in completing paths with spaces.


## [0.2.21] 2026-11-02
### Fixed
- Give shell-defined functions a live global namespace

### Added
- Keyboard shortcut to insert tab.


## [0.2.20] 2026-11-02 Feature
### Added
- Multiline input enabled.


## [0.2.19] 2026-10-24 Improvement
### Improved
- Colorful help message.


## [0.2.18] 2026-10-05 Feature
### Added
- Built-in variable `ans`: The result from last print command.


## [0.2.17] 2026-10-03 Improvement
### Removed
- Lexer.

### Note
- Since our lexer is buggy, we will no longer maintain it.


## [0.2.16] 2026-09-27 Improvement
### Improved
- Better lexer.

### Removed
- Remove `fix_first_word`


## [0.2.15] 2026-09-24 Improvement
### Improved
- Better completer.


## [0.2.14] 2026-09-23 Improvement
### Improved
- Better completer.


## [0.2.13] 2026-09-22 Emergency Fix
### Fix
- `cd` now works correctly.


## [0.2.12] 2026-09-22 Improvements & Features (buggy)
### Improved
- Change the strategy of quote completion.
- Better completer for paths.
- Better highlights.

### Added
- **Built-in variable** `WELCOME_MESSAGE`: Toggle whether to show welcome message when staring.
- **Built-in variable** `SHELL_CMD`: Shell command line prefix, defaults to `["cmd", "/c"]` on Windows and `["bin/sh", "-c"]` on other OS.


## [0.2.11] 2026-09-20 Features
### Added
- Add stubs file for xmyshell runtime.
- Add traceback infomation for `print` command.


## [0.2.10] 2026-09-20 Fix
### Fixed
- "Block SIGINT in the parent while the child runs" now works properly.


## [0.2.9] 2026-09-20 Improvement
### Improved
- Block SIGINT in the parent while the child runs.


## [0.2.8] 2026-09-19 Improvement
### Improved
- Sort path completions.


## [0.2.7] 2026-09-19 Improvement
### Improved
- Also complete when there is only one match.
- Complete path in Python strings.


## [0.2.6] 2026-09-19 New Feature
### Added
- Undo and redo.


## [0.2.5] 2026-09-19 Improvement
### Improved
- Replace '\n' with space when expanding expressions.


## [0.2.4] 2026-09-18 Bug fixs
### Fixed
- Fix `alias` and `unalias`.


## [0.2.3] 2026-09-18 Bug fixs
### Fixed
- Remove all aliases when reload.


## [0.2.2] 2026-09-18 Bug fixs
### Fixed
- Completer now completes `unalias`.


## [0.2.1] 2026-09-18 New Features
### Added
- `unalias` command and function.
- Alias completer.


## [0.2.0] 2026-09-18 Bug fixs & New Features
### Fixed
- Fix update

### Improved
- Automaticlly unpack Sequence objects in expansion.

### Added
- Built-in `cat(f)` function as a shortcut for `open(f).read()`.
- Built-in `alias(altname, target)` function, same as `alias` command.
- Built-in `PROFILE` variable as a shortcut to the path of config file.
- `alias` command for command aliases. eg. `alias ll='ls -l'`


## [0.1.4] 2026-09-17 Bug fixs & Features
### Fixed
- Fix update on Linux

### Added
(feat) Add --update flag to executable


## [0.1.3] 2026-09-17 Features
### Improved
- Support slash paths on Windows.
- Set `__name__` to `"__main__"` when running Python scripts.

### Added
- Add the `xmyshell.update` module, accessible via the `update <version>` command (version optional).


## [0.1.2] 2026-09-11 Minor feature improvement

### Improved
- `source` and `import` commands now can import modules from current working directory.
- Completes built-in modules for the import command.


## [0.1.1] 2026-09-10 Minor bug-fixes

### Improved
- More subcommands completion.
- Addjust built-in themes.

### Fixed
- Fix on auto bracket pairing.
- Paths ending with '.' now will also be completed.
