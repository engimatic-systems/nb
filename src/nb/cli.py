"""Dispatch independent words without consuming their input."""

import os
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from .selection import find, show, timeline
from .writer import add

Word = Callable[[Path, list[str]], int]
WORDS: dict[str, Word] = {"add": add, "find": find, "timeline": timeline, "show": show}
HELP = """Usage: nb [super] WORD [ARG ...]
       nb help

  add TYPE [FIELD:VALUE ...]   Read Markdown from stdin and print its new ID
  add --stdin                  Import Markdown with YAML frontmatter
  find [[~]FIELD:A|B ...]      Filter IDs or search the notebook
  timeline [ID ...]            Order by recording time, then ID
  show ID ...                  Print complete documents in selection order

Use - to force selection from stdin. Pipes and files supply full IDs.
Set NB_DIR or work inside a project with a notebook/ directory.
An executable nb-WORD on PATH wins unless you use super."""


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
        print(HELP)
        return 0
    return WORDS[name](discover(), rest)


def main() -> int:
    try:
        return dispatch(sys.argv[1:])
    except (OSError, ValueError) as exc:
        print(f"nb: {exc}", file=sys.stderr)
        return 2
