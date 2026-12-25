"""Dispatch independent words without consuming their input."""

import os
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from .help import HELP, WORD_HELP
from .selection import find, search, show, timeline
from .writer import add

Word = Callable[[Path, list[str]], int]
WORDS: dict[str, Word] = {
    "add": add,
    "search": search,
    "find": find,
    "timeline": timeline,
    "show": show,
}


def discover() -> Path:
    explicit = os.environ.get("NB_DIR")
    if explicit is not None:
        if not explicit or not Path(explicit).is_dir():
            raise ValueError(f"NB_DIR is not a directory: {explicit!r}")
        return Path(explicit).resolve()
    cwd = Path.cwd()
    for directory in (cwd, *cwd.parents):
        candidate = directory / "notebook"
        if candidate.is_dir():
            return candidate.resolve()
    raise ValueError("no notebook/ found in ancestors, set NB_DIR to an existing directory")


def dispatch(args: list[str]) -> int:
    builtin = args[:1] == ["super"]
    if builtin:
        args = args[1:]
    if args[:1] == ["help"] and len(args) > 1:
        if len(args) != 2:
            raise ValueError("usage: nb help [WORD]")
        builtin = True
        args = [args[1], "--help"]
    if not args or args[0] in ("help", "-h", "--help"):
        print(HELP)
        return 0
    name, *rest = args
    if not re.fullmatch(r"[\w-]+", name):
        raise ValueError(f"invalid word: {name}")
    plugin = None if builtin else shutil.which(f"nb-{name}")
    if plugin:
        os.execve(
            plugin,
            [plugin, *rest],
            dict(os.environ, NB_DIR=str(discover()), NB_SCRIPT=str(Path(sys.argv[0]).resolve())),
        )
    if name not in WORDS:
        raise ValueError(f"unknown word: {name}")
    if rest[:1] in (["--help"], ["-h"]):
        print(WORD_HELP[name])
        return 0
    return WORDS[name](discover(), rest)


def main() -> int:
    try:
        return dispatch(sys.argv[1:])
    except (OSError, ValueError) as exc:
        print(f"nb: {exc}", file=sys.stderr)
        return 2
