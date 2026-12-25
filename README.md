# nb — nota bene

A chronological notebook made of ordinary Markdown files.

After [installing](#install), start in a fresh directory. To keep notes
on a separate Git branch, follow the [Git guide](docs/git.md) instead.

```sh
mkdir notebook
nb add note -m 'The Terraform plan showed a replacement.'
nb search 'terraform plan' < /dev/null | nb timeline | nb show
```

`add` supplies the ID and recording time. You can find the note again
by any phrase in its body. Use `nb help WORD` for examples of each built-in.
See [Using nb with an agent](docs/agents.md) for a standing instruction
and the optional [`$nb` skill](skills/nb/SKILL.md).

## Install

Use Python 3.11 or later on macOS or Linux. From this directory, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
export PATH="$PWD/.venv/bin:$PATH"
nb --help
```

Alternatively, run `uv tool install .` for a user installation.
For development and testing see [AGENTS.md](AGENTS.md).

An explicit NB_DIR names an existing directory. Otherwise nb chooses the
nearest notebook/ directory from the current directory upward. A missing
store is an error. Built-in help works anywhere.

When using a notebook from another project, set `NB_DIR` for every
stage of the pipeline. A subshell keeps that choice local.

```sh
(
  export NB_DIR="$HOME/notes/notebook"
  nb search calibration < /dev/null | nb timeline | nb show
)
```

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

`recorded` is when the account entered the notebook. `occurred` is when
the event happened. Omit it if the time is unknown. A later correction
in `2025/03/06/update.md` keeps the first account citable.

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

* `nb add TYPE [FIELD:VALUE ...] [-m TEXT]` reads a UTF-8 Markdown body
  from stdin by default. With `-m` or `--message` it takes the literal
  argument as the body and leaves stdin alone. Command arguments can
  appear in process listings and shell history. Repeat a
  custom field to create a list. Known collections remain lists even with
  one argument. `nb add --stdin` imports a complete document. Both supply
  missing IDs and recording times and print one full ID on success.
  Generated headers use inline lists such as `subjects: [optics, '?']`.
  Long lists can wrap. Both inline and block lists are readable. Imports
  with an ID and recording time preserve the original document byte for byte.
* `nb search 'red lamp'` matches a literal phrase anywhere in the Markdown
  body, ignoring case. The YAML header is excluded. Pipe through another
  search to require two phrases anywhere in the same note. Use
  `nb search -- --help` to match the literal text `--help`.
* `nb find 'subjects:optics|glass' '~chapter:007'` requires every clause
  to match. Alternatives match a scalar or any list member. Negation
  includes missing fields. Without predicates it preserves the selection.
* `nb timeline` sorts by the instant recorded, oldest first, then full ID.
  A superseded entry remains visible.
* `nb show` outputs the original documents with a blank line between
  them. It needs an explicit selection. Arguments to show and timeline
  prefer exact IDs, then unique prefixes, with or without nb-.

With a terminal or `/dev/null`, `search`, `find` and `timeline` start from
the whole notebook in relative path order. A pipe or redirected file
supplies a selection, one full ID per line.
Use `-` to force stdin even on a terminal or /dev/null. An empty selection
stays empty. Filtering preserves order and repetitions. For example:

```sh
nb find subjects:optics < /dev/null | nb find type:meeting | nb timeline | tail -n 5 | nb show
```

Diagnostics go to stderr. Status 1 signals incomplete results, including
malformed or conflicting entries. Status 2 signals an invalid command or
failed operation. Use pipefail to notice errors in earlier stages.

Writes use a directory lock and atomic hard links on a local POSIX
filesystem. Writers using nb serialize across dates and never overwrite
an entry. Resolve scan errors before adding entries. Editors and external
plugins must coordinate their own writes.

## Optional Git commits

By default `nb add` needs only a directory. To commit every new note
in a linked `notebook/` worktree, put `commit_branch = "notebook"` in
`.nb.toml` alongside that directory. Set the value to the expected branch.
See [Git setup and recovery](docs/git.md) for an example.

For both forms of `add`, nb verifies the worktree belongs to the parent
repository and is on that branch. It holds the writer lock through the
commit and prints the ID only on success. Other staged changes stay
staged. If a commit fails after publication, stderr gives the saved
path and ID. Recover that file as described in the
[store guide](docs/git.md#automatic-commits-and-recovery).
Backups and pushes are separate operations.
