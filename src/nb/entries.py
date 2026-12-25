"""Read the dated Markdown tree. Files are authoritative on every scan."""

import re
import secrets
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import yaml
from yaml.nodes import MappingNode, ScalarNode, SequenceNode

Fields = dict[str, str | list[str]]
COLLECTIONS = {"subjects", "participants", "tickets", "references", "supersedes"}
FIELD = re.compile(r"[\w-]+")
# Previously assigned IDs (including the ADR examples) can contain digits 0–9.
ID = re.compile(r"nb-[a-z0-9]{1,12}")
ALPHABET = "abcdefghijklmnopqrstuvwxyz234567"
DOCUMENT = re.compile(r"\A---[ \t]*\r?\n(.*?)^---[ \t]*(?:\r?\n|\Z)", re.M | re.S)


def new_id() -> str:
    return "nb-" + "".join(secrets.choice(ALPHABET) for _ in range(12))


def parse(document: str) -> tuple[Fields, str]:
    header = DOCUMENT.match(document)
    if not header:
        raise ValueError("expected YAML frontmatter between --- lines")
    # Read the node tree directly. Never coerce scalars or discard duplicate keys.
    try:
        mapping = yaml.compose(header[1], Loader=yaml.BaseLoader)
    except (yaml.YAMLError, RecursionError) as exc:
        raise ValueError(f"invalid YAML: {exc}") from exc
    if not isinstance(mapping, MappingNode):
        raise ValueError("expected a frontmatter mapping")
    fields: Fields = {}
    for key, node in mapping.value:
        if not isinstance(key, ScalarNode) or not FIELD.fullmatch(key.value):
            raise ValueError("invalid field name")
        name = key.value
        if name in fields:
            raise ValueError(f"duplicate field {name}")
        if isinstance(node, ScalarNode):
            fields[name] = node.value
        elif isinstance(node, SequenceNode) and all(isinstance(v, ScalarNode) for v in node.value):
            fields[name] = [v.value for v in node.value]
        else:
            raise ValueError(f"{name} must be a scalar or list of scalars")
    return fields, document[header.end() :]


def scalar(fields: Fields, name: str) -> str:
    value = fields.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"expected a nonempty {name}")
    return value


def timestamp(fields: Fields, name: str) -> datetime:
    value = scalar(fields, name)
    try:
        instant = datetime.fromisoformat(value)
        if instant.tzinfo is not None:
            return instant
    except ValueError:
        pass
    raise ValueError(f"{name} needs an ISO timestamp with an offset")


@dataclass(frozen=True)
class Entry:
    id: str
    recorded: datetime
    fields: Fields
    document: str

    @classmethod
    def read(cls, document: str) -> "Entry":
        fields, _ = parse(document)
        return cls.validate(fields, document)

    @classmethod
    def validate(cls, fields: Fields, document: str) -> "Entry":
        identity = scalar(fields, "id")
        if not ID.fullmatch(identity):
            raise ValueError(f"invalid id: {identity!r}")
        scalar(fields, "type")
        if "occurred" in fields:
            timestamp(fields, "occurred")
        if "slug" in fields:
            scalar(fields, "slug")
        for name in COLLECTIONS.intersection(fields):
            items = fields[name]
            if not isinstance(items, list):
                raise ValueError(f"{name} must be a list")
            if name in ("references", "supersedes") and not all(ID.fullmatch(i) for i in items):
                raise ValueError(f"{name} requires full notebook IDs")
        return cls(identity, timestamp(fields, "recorded"), fields, document)

    @property
    def body(self) -> str:
        header = DOCUMENT.match(self.document)
        assert header is not None  # Already checked by parse.
        return self.document[header.end() :]

    @property
    def folder(self) -> Path:
        return Path(self.recorded.date().isoformat().replace("-", "/"))


def candidates(root: Path, errors: list[str]) -> Iterator[Path]:
    """Traverse only the date tree. A suppressed I/O error could hide a duplicate."""

    def walk(directory: Path, depth: int) -> Iterator[Path]:
        try:
            children = sorted(directory.iterdir())
        except OSError as exc:
            errors.append(f"{directory.relative_to(root)}: {exc}")
            return
        for child in children:
            if depth == 3:
                if child.name.endswith(".md"):
                    yield child
            elif re.fullmatch("[0-9]{4}" if depth == 0 else "[0-9]{2}", child.name):
                if child.is_symlink():
                    errors.append(f"{child.relative_to(root)}: refusing symlink")
                elif child.is_dir():
                    yield from walk(child, depth + 1)

    yield from walk(root, 0)


@dataclass
class Catalog:
    entries: dict[str, Entry]
    errors: list[str]
    duplicates: set[str]

    @classmethod
    def scan(cls, root: Path) -> "Catalog":
        entries: dict[str, Entry] = {}
        paths: dict[str, list[Path]] = defaultdict(list)
        errors: list[str] = []
        for path in candidates(root, errors):
            relative = path.relative_to(root)
            try:
                if path.is_symlink() or not path.is_file():
                    raise ValueError("expected an ordinary file in the notebook")
                document = path.read_bytes().decode("utf-8")
                fields, _ = parse(document)
                # A malformed date or type does not relinquish a claimed ID.
                identity = fields.get("id")
                if isinstance(identity, str) and ID.fullmatch(identity):
                    paths[identity].append(relative)
                entry = Entry.validate(fields, document)
                if relative.parent != entry.folder:
                    raise ValueError(f"recorded date belongs in {entry.folder}")
            except (OSError, ValueError) as exc:
                errors.append(f"{relative}: {exc}")
                continue
            entries[entry.id] = entry
        duplicates = set()
        for identity, files in paths.items():
            if len(files) > 1:
                duplicates.add(identity)
                entries.pop(identity, None)
                errors.append(f"duplicate ID {identity}: {', '.join(map(str, files))}")
        return cls(entries, errors, duplicates)

    def resolve(self, value: str, *, shorthand: bool = False) -> Entry:
        if shorthand:
            full = value if value.startswith("nb-") else "nb-" + value
            if full in self.entries:
                return self.entries[full]
            if any(key.startswith(full) for key in self.duplicates):
                raise ValueError(f"ambiguous prefix: {value}")
            if ID.fullmatch(full):
                matches = [item for key, item in self.entries.items() if key.startswith(full)]
                if len(matches) == 1:
                    return matches[0]
                if matches:
                    raise ValueError(f"ambiguous prefix: {value}")
        elif value in self.entries:
            return self.entries[value]
        raise ValueError(f"unknown notebook ID: {value!r}")
