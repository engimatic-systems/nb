"""Serialize notebook writers and publish complete files without overwriting."""

import fcntl
import os
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import yaml

from .commits import auto_commit, commit
from .entries import COLLECTIONS, FIELD, Catalog, Entry, Fields, new_id, parse


def arguments(args: list[str]) -> tuple[Fields, str | None]:
    if not args or args[0].startswith("-"):
        raise ValueError("usage: nb add TYPE [FIELD:VALUE ...] [-m TEXT] or nb add --stdin")
    fields: Fields = {"type": args[0]}
    message = None
    rest = iter(args[1:])
    for arg in rest:
        if arg in ("-m", "--message"):
            if message is not None:
                raise ValueError("supply only one message")
            message = next(rest, None)
            if not message:
                raise ValueError(f"{arg} requires a message")
            continue
        key, sep, value = arg.partition(":")
        if not sep or not FIELD.fullmatch(key):
            raise ValueError(f"invalid field argument: {arg!r}")
        if key not in fields:
            fields[key] = [value] if key in COLLECTIONS else value
        else:
            previous = fields[key]
            if isinstance(previous, str):
                fields[key] = [previous, value]
            else:
                previous.append(value)
    return fields, message


def format_header(fields: Fields) -> str:
    # PyYAML's auto style inlines scalar lists, but would also inline a
    # scalar-only header. Always keep one field per line.
    has_lists = any(isinstance(value, list) for value in fields.values())
    return yaml.safe_dump(
        fields, sort_keys=False, allow_unicode=True, default_flow_style=None if has_lists else False
    )


def publish(root: Path, entry: Entry) -> Path:
    directory = root
    for component in entry.folder.parts:
        directory /= component
        if directory.is_symlink():
            raise ValueError(f"refusing symlink: {directory}")
        directory.mkdir(exist_ok=True)
    # Readers scan only *.md. A hard link makes the complete contents
    # visible at once and fails if that name was already taken.
    with tempfile.NamedTemporaryFile(dir=directory) as temp:
        temp.write(entry.document.encode("utf-8"))
        temp.flush()
        os.fsync(temp.fileno())
        stem = f"{entry.recorded:%H%M%S}-{entry.id}"
        target = directory / f"{stem}.md"
        suffix = 0
        while True:
            try:
                os.link(temp.name, target)
                return target
            except FileExistsError:
                suffix += 1
                target = directory / f"{stem}-{suffix}.md"


def write(root: Path, fields: Fields, body: str, original: str | None = None) -> str:
    # One lock across all dates, including imports of the same ID into
    # different folders. No permanent lock file or index is required.
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        catalog = Catalog.scan(root)
        if catalog.errors:
            raise ValueError("cannot verify notebook identities:\n" + "\n".join(catalog.errors))
        complete = "recorded" in fields and "id" in fields
        if "id" not in fields:
            identity = new_id()
            while identity in catalog.entries:
                identity = new_id()
            fields["id"] = identity
        fields.setdefault("recorded", datetime.now(UTC).isoformat())
        if original is not None and complete:
            document = original
        else:
            document = f"---\n{format_header(fields)}---\n{body}"
        entry = Entry.read(document)
        if entry.id in catalog.entries:
            raise ValueError(f"duplicate ID {entry.id}")
        committing = auto_commit(root)
        path = publish(root, entry)
        if committing:
            commit(root, path, entry.id)
        return entry.id
    finally:
        os.close(fd)


def add(root: Path, args: list[str]) -> int:
    original = None
    if args == ["--stdin"]:
        original = sys.stdin.buffer.read().decode("utf-8")
        fields, body = parse(original)
    else:
        fields, message = arguments(args)
        body = message if message is not None else sys.stdin.buffer.read().decode("utf-8")
    print(write(root, fields, body, original))
    return 0
