"""Compose notebook operations over streams of entry IDs."""

import os
import re
import sys
from collections.abc import Callable, Iterable
from pathlib import Path

from .entries import Catalog, Entry

Predicate = Callable[[Entry], bool]


def predicate(clause: str) -> Predicate:
    match = re.fullmatch(r"(~?)([\w-]+):([^|]+(?:\|[^|]+)*)", clause)
    if not match:
        raise ValueError(f"invalid predicate: {clause!r}")
    negate, key, alternatives = match.groups()
    choices = set(alternatives.split("|"))

    def matches(entry: Entry) -> bool:
        field = entry.fields.get(key, [])
        present = field in choices if isinstance(field, str) else bool(choices.intersection(field))
        return present != bool(negate)

    return matches


def incoming() -> bool:
    return not (sys.stdin.isatty() or os.path.samestat(os.fstat(0), os.stat(os.devnull)))


def select(root: Path, args: list[str], *, allow_all: bool = True) -> tuple[list[Entry], int]:
    # Drain a pipe before scanning. An upstream add may still be publishing.
    shorthand = bool(args) and "-" not in args
    ids: list[str] | None
    if shorthand:
        ids = args
    elif args == ["-"] or (not args and incoming()):
        ids = sys.stdin.read().splitlines()
    elif args or not allow_all:
        raise ValueError("expected IDs or a selection on stdin")
    else:
        ids = None

    catalog = Catalog.scan(root)
    result: list[Entry] = []
    if ids is None:
        result.extend(catalog.entries.values())
    else:
        for value in ids:
            try:
                result.append(catalog.resolve(value, shorthand=shorthand))
            except ValueError as exc:
                catalog.errors.append(str(exc))
    for error in catalog.errors:
        print(f"nb: {error}", file=sys.stderr)
    return result, int(bool(catalog.errors))


def emit_ids(entries: Iterable[Entry]) -> None:
    for entry in entries:
        print(entry.id)


def search(root: Path, args: list[str]) -> int:
    if args[:1] == ["--"]:
        args = args[1:]
    if not args or not args[0] or args[1:] not in ([], ["-"]):
        raise ValueError("usage: nb search [--] TEXT [-]")
    text = args[0].casefold()
    entries, status = select(root, args[1:])
    emit_ids(entry for entry in entries if text in entry.body.casefold())
    return status


def find(root: Path, args: list[str]) -> int:
    filters = [predicate(arg) for arg in args if arg != "-"]
    entries, status = select(root, [arg for arg in args if arg == "-"])
    emit_ids(entry for entry in entries if all(test(entry) for test in filters))
    return status


def timeline(root: Path, args: list[str]) -> int:
    entries, status = select(root, args)
    emit_ids(sorted(entries, key=lambda item: (item.recorded, item.id)))
    return status


def show(root: Path, args: list[str]) -> int:
    entries, status = select(root, args, allow_all=False)
    separator = b""
    for entry in entries:
        sys.stdout.buffer.write(separator + entry.document.encode("utf-8"))
        separator = b"\n" if entry.document.endswith("\n") else b"\n\n"
    return status
