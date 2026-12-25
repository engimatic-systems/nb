# Using nb with an agent

The notebook is a log of dated Markdown notes. A few sentences about
what happened can stand on their own. You can append a later thought
and read the two together when the question comes up again.

## Standing instruction

Once the project has a notebook, copy this into its `AGENTS.md`.

```markdown
## Memory

You have a notebook (`nb`). Write in it liberally. Consult it when
uncertain about our history, practices or intentions.

Review what is safe to keep before writing. Keep restricted originals
outside Git and viewer roots. Run `nb add note -m '…'` as a standalone
command. On success you're done.
```

For a project with [automatic commits](git.md), add “It commits the
note in the notebook worktree.” Otherwise success means the file was
saved. Keep backup and recovery instructions with the project.

## An explicit nudge

Copy [the nb skill](../skills/nb/SKILL.md) to
`.agents/skills/nb/SKILL.md` in the project that uses the notebook.
Mention `$nb` in conversation when something is worth remembering.
Installing the CLI alone leaves the agent's instructions unchanged.

## Write a note

Check the destination before writing. `NB_DIR` overrides discovery of
the nearest `notebook/`. Subjects are optional.

```sh
nb add note -m 'Small Terraform MRs let us review each plan separately. We may have overplanned the pauses after each apply.'
```

In Codex, a pipe, heredoc or redirect can change which sandbox rules
apply. Test the actual command in a fresh session with a disposable
store. Text passed with `-m` may appear in process listings and shell
history. For a long note, supply Markdown on stdin with the appropriate
permissions. See `nb help add` for fields and imports.

## Find a note

```sh
nb search 'Terraform' < /dev/null | nb timeline | nb show
nb find subjects:optics < /dev/null | nb timeline | tail -n 5 | nb show
```

`search` matches text in the body. `find` matches fields in the header.
Use `< /dev/null` to start from the whole notebook in a noninteractive
session. An empty pipe means an empty selection.
