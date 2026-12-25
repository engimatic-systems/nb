# nb

A chronological research notebook made of ordinary Markdown files.
Install with Python 3.11 or later on macOS or Linux. From this directory:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
export PATH="$PWD/.venv/bin:$PATH"
nb --help
```

In Metamono, `mise run nb:install` installs the CLI as a uv tool.
For development, install `python -m pip install -e '.[dev]'` in a virtual
environment with its bin directory on PATH. Run `python -m unittest discover -s tests`,
`mypy src tests` and `ruff check`. Tests use temporary directories.

An explicit NB_DIR names an existing directory. Otherwise nb chooses the
nearest notebook/ directory from the current directory upward. A missing
store is an error. Help works anywhere.

An executable nb-WORD on PATH takes precedence over the built-in WORD.
It receives the remaining arguments, the original standard streams, an
absolute NB_DIR and the dispatcher path NB_SCRIPT. Its exit status is the
command's exit status. Use `nb super WORD` to bypass the plugin.

## Handwriting entries

Place each UTF-8 document in YYYY/MM/DD/ by the date of `recorded` in
its written offset. A root README is ignored. For example, save this
meeting as `2025/03/05/lab.md`.

```markdown
---
id: nb-k3wa
type: meeting
recorded: "2025-03-05T11:00:00-05:00"
occurred: "2025-03-03T14:00:00-05:00"
subjects: [optics, calibration]
chapter: 007
---
# Calibration
We understood that both lamps need replacing. Lab notes, page 8.
```

A later correction in `2025/03/06/update.md` keeps the first account citable.

```markdown
---
id: nb-s4jx
type: correction
recorded: "2025-03-06T16:00:00Z"
subjects: [optics]
supersedes: [nb-k3wa]
---
Only the red lamp needs replacing. Service bulletin, page 3.
```

Use `references` to add evidence and `supersedes` for a replacement.
Both take lists of full IDs, including unresolved ones. Keep subjects,
participants and tickets as lists too. Other fields may contain a scalar
or list of scalars. Values are text, including 007 and yes. Use a single
nonempty type and offset-aware timestamps. The optional slug can change
or be shared. Cite by ID. New IDs use twelve random lowercase base32
characters after nb-. Existing lowercase alphanumeric IDs up to that
length are accepted. Duplicate IDs exclude all conflicting files.

## Recover a conversation

Run this example in Bash with the installed nb on PATH. It uses two
temporary directories. A meeting and its correction survive a Markdown-only
copy and a rename without a Git repository or index.

```sh
set -euo pipefail
scratch=$(mktemp -d)
export NB_DIR="$scratch/first"
mkdir "$NB_DIR" "$scratch/restored"
meeting=$(nb add meeting subjects:optics subjects:calibration \
    recorded:2025-03-05T11:00:00-05:00 occurred:2025-03-03T14:00:00-05:00 <<'BODY'
# Calibration
We understood that both lamps need replacing. Lab notes, page 8.
BODY
)
nb add --stdin > "$scratch/correction-id" <<DOC
---
id: nb-s4jx
type: correction
recorded: "2025-03-06T16:00:00Z"
subjects: [optics]
supersedes: [$meeting]
---
Only the red lamp needs replacing. Service bulletin, page 3.
DOC

history_of_optics() {
    nb find subjects:optics < /dev/null | nb timeline | nb show
}
history_of_optics > "$scratch/before"
for day in 05 06; do
    mkdir -p "$scratch/restored/2025/03/$day"
    cp "$NB_DIR/2025/03/$day/"*.md "$scratch/restored/2025/03/$day/"
done
export NB_DIR="$scratch/restored"
mv "$NB_DIR/2025/03/05/"*.md "$NB_DIR/2025/03/05/renamed.md"
history_of_optics > "$scratch/after"
cmp "$scratch/before" "$scratch/after"
cat "$scratch/after"
```

## Composing the words

* `nb add TYPE FIELD:VALUE ...` reads a UTF-8 Markdown body. Repeat a
  custom field to create a list. Known collections remain lists even with
  one argument. `nb add --stdin` imports a complete document. Both supply
  missing IDs and recording times and print one full ID on success.
  Generated headers use inline lists such as `subjects: [optics, '?']`.
  Long lists can wrap. Both inline and block lists are readable. Imports
  with an ID and recording time preserve the original document byte for byte.
* `nb find 'subjects:optics|glass' '~chapter:007'` requires every clause
  to match. Alternatives match a scalar or any list member. Negation
  includes missing fields. Without predicates it preserves the selection.
* `nb timeline` sorts by the instant recorded, oldest first, then full ID.
  A superseded entry remains visible. Both find and timeline default to
  the whole notebook on a terminal or /dev/null. Initial find order is
  relative path order.
* `nb show` outputs the original documents with a blank line between
  them. It needs an explicit selection. Arguments to show and timeline
  prefer exact IDs, then unique prefixes, with or without nb-.

A pipe or redirected file supplies a selection, one full ID per line.
Use `-` to force stdin even on a terminal or /dev/null. An empty selection
stays empty. Filtering preserves order and repetitions. For example:

```sh
nb find subjects:optics | nb find type:meeting | nb timeline | tail -n 5 | nb show
```

Diagnostics go to stderr. Status 1 signals incomplete results, including
malformed or conflicting entries. Status 2 signals an invalid command or
failed operation. Use pipefail to notice errors in earlier stages.

Writes use a directory lock and atomic hard links on a local POSIX
filesystem. Writers using nb serialize across dates and never overwrite
an entry. Resolve scan errors before adding entries. Editors and external
plugins must coordinate their own writes. Nothing commits files to Git.
