"""Command reference available without a notebook."""

HELP = """nb — nota bene

  nb add note -m 'The Terraform plan showed a replacement.'
  nb search 'terraform plan' | nb timeline | nb show

Usage: nb [super] WORD [ARG ...]
       nb help [WORD]

  add TYPE [-m TEXT]           Save Markdown from TEXT or stdin and print its ID
  add --stdin                  Import Markdown with YAML frontmatter
  search TEXT                  Match a phrase in the Markdown body
  find [[~]FIELD:A|B ...]      Match fields in the header
  timeline [ID ...]            Order IDs by recording time, oldest first
  show [ID ...]                Print complete documents in selection order

Pipes carry full IDs, one per line. Use < /dev/null to start from all notes.
Set NB_DIR or work in a project with a notebook/ directory.

Use nb help WORD for built-in examples. An executable nb-WORD on PATH
takes precedence unless you use nb super WORD."""

SELECTION = """Read full IDs from a pipe or file, keeping an empty selection empty.
With a terminal or /dev/null, start from the whole notebook. Use - to
force an ID stream on stdin."""

WORD_HELP = {
    "add": """Usage: nb add TYPE [FIELD:VALUE ...] [-m TEXT]
       nb add --stdin

  nb add note -m 'The Terraform plan showed a replacement.'
  nb add note subjects:optics -m 'Only the red lamp needs replacing.'
  nb add note < thought.md
  nb add meeting subjects:optics subjects:lab < summary.md | nb show
  nb add --stdin < entry.md

Use -m or --message for a literal body, otherwise supply Markdown on stdin.
Repeat a field to make a list. Command arguments can appear in process lists.
With --stdin, read a document with YAML frontmatter including type.
nb supplies missing IDs and recording times and prints the new ID.
If the project sets commit_branch in .nb.toml, success includes a local
commit of just the new note. Otherwise add writes the file alone.""",
    "search": f"""Usage: nb search [--] TEXT [-]

  nb search 'terraform plan' | nb timeline | nb show
  nb search terraform | nb search review | nb show

Print IDs whose Markdown body contains the literal text, ignoring case.
Quote a phrase to search for it as a unit. Use -- before a literal --help.
{SELECTION}""",
    "find": f"""Usage: nb find [[~]FIELD:A|B ...] [-]

  nb find subjects:optics type:meeting | nb timeline | nb show
  nb find 'subjects:optics|glass' '~type:meeting' | nb search lamp | nb show

Print IDs matching every clause. Values match a whole field or list item
exactly. Quote | for alternatives and ~ to exclude matches. With no
clauses, print all selected IDs.
{SELECTION}""",
    "timeline": f"""Usage: nb timeline [ID ... | -]

  nb timeline | tail -n 5 | nb show
  nb search calibration | nb timeline | nb show

Print IDs in recording order, oldest first. Break ties by full ID.
Arguments may be unique ID prefixes with or without nb-.
{SELECTION}""",
    "show": """Usage: nb show ID ...
       nb show [-]

  nb show nb-k3wa nb-s4jx
  nb search calibration | nb timeline | nb show

Print complete Markdown documents in the given order, including headers.
Pass IDs or unique prefixes with or without nb- as arguments, or pipe
full IDs, one per line. Use - to read IDs from the terminal.""",
}
