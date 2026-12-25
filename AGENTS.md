# Developing nb

Read [README.md](README.md) for the command and file formats.
[Using nb with an agent](docs/agents.md) contains the guidance to give
a notebook user. The [skill](skills/nb/SKILL.md) is deliberately small.

Use disposable stores for development. Set `NB_DIR` to a fresh temporary
directory before testing writes. Use a disposable Git repository and
linked worktree for commit tests. Never use a real notebook as a fixture.

Keep words composable. Pipes carry full IDs, one per line. An empty
selection stays empty. Send diagnostics to stderr. The Markdown files
must remain usable on their own.

## Checks

Use Python 3.11 or newer, Git and Bash. From this checkout, run

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m unittest discover -s tests
mypy src tests
ruff check
ruff format --check
```

The recovery test runs the Bash example in the README against the
installed command. Keep that example and its heading in sync with the test.
