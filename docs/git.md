# A notebook on a local Git branch

Plain [nb](../README.md) works with a directory alone. For automatic
commits, use a linked worktree named `notebook/` on a separate branch
in the same repository. Run the commands below from the project root.

## Create a new store

Use Git with `git worktree add --orphan` support and a configured
author identity. Start in an existing repository with no `notebook/`,
no branch named `notebook` and no `.nb.toml`. If a notebook already
exists, see [Restore or attach](#restore-or-attach).

```sh
(
  set -eu
  umask 077
  test ! -e notebook
  test ! -e .nb.toml
  git worktree add --orphan -b notebook notebook
  printf '%s\n' '/notebook/' >> "$(git rev-parse --git-path info/exclude)"
  printf '%s\n' 'commit_branch = "notebook"' > .nb.toml
)
```

Keep `NB_DIR` unset for normal project discovery. The first
`nb add note -m '…'` creates the first commit. The [agent guide](agents.md)
covers everyday use.

## Automatic commits and recovery

`.nb.toml` enables automatic commits for this checkout's
linked `notebook/` worktree. Each commit includes only the new file,
even if other changes are staged. Removing `commit_branch` restores
plain file writes. Other stores opt in independently.

If Git fails **after** the file was saved, `nb` exits nonzero and reports
its ID and path on stderr. Keep that file. Running `nb add` again could
create a duplicate. Fix the Git error and check `git -C notebook status`.
If the file still needs a commit, use its path relative to `notebook/`
in the following commands.

```sh
git -C notebook add -- PATH
git -C notebook commit --only -m "Save notebook entry" -- PATH
```

## Retention and access

Keep notes and safe source references local until you explicitly decide
what to archive or remove. No automatic expiry, push, sync or off-device
backup is configured. Keep raw transcripts, personal records, credentials
and restricted incident evidence out of the notebook. Leave originals
in their approved source systems or protected storage outside Git and
viewer roots.

The two branches share Git objects. A local viewer may
serve ignored Markdown by direct path. Neither the branch nor the ignore
rule provides confidentiality. Check content before adding it. Deleting an
entry later does not erase history or earlier bundles. Review the access
boundary before sharing the repository, a mirror or a backup.

## Back up committed entries

Backup is separate maintenance. Use a private local bundle to protect
against loss of the checkout on this machine. It cannot recover a lost disk.
Choose an approved, independently protected destination before transferring
a copy elsewhere. Each snapshot includes only history reachable from the
notebook branch. Set `NB_BACKUP_DIR` to a private absolute path outside the checkout.
Keep the printed bundle path.

```sh
(
  set -eu
  umask 077
  test "$(git -C notebook branch --show-current)" = notebook
  test -z "$(git -C notebook status --porcelain)"
  destination="${NB_BACKUP_DIR:?Choose a private backup directory for this notebook}"
  mkdir -p "$destination"
  rev=$(git rev-parse refs/heads/notebook)
  bundle="$destination/$rev.bundle"
  if test ! -e "$bundle"; then
    git bundle create "$bundle" refs/heads/notebook
  fi
  git bundle verify "$bundle"
  test "$(git bundle list-heads "$bundle")" = "$rev refs/heads/notebook"
  printf '%s\n' "$bundle"
)
```

## Restore or attach

If the local branch already exists, check `git worktree list` first.
When it has no checkout and the path is absent, run
`(umask 077 && git worktree add notebook notebook)` from the project root.
Use `refs/heads/notebook` in revision arguments to avoid ambiguity
between the directory and branch.

For a new checkout missing both the branch and the directory, set
`bundle` to the absolute path printed above. Run this from the checkout
root. Stop and inspect conflicting history instead of overwriting it.

```sh
(
  set -eu
  umask 077
  test ! -e notebook
  if git show-ref --verify --quiet refs/heads/notebook; then exit 1; fi
  git bundle verify "$bundle"
  git fetch "$bundle" refs/heads/notebook:refs/heads/notebook
  git worktree add notebook notebook
  git -C notebook status --short --branch
  NB_DIR="$PWD/notebook" nb timeline < /dev/null
)
```

After attaching or restoring, check the parent project’s `.nb.toml` and
ignore settings separately. The bundle contains only the notebook branch.

For a recovery drill, use a disposable repository. Compare the full ID
stream, references and document bytes to the source. If only the Markdown
survives, point NB_DIR at the folder containing the dated tree and use
the same queries. No rebuild or registration is needed.
