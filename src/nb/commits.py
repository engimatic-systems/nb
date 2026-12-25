"""Optional commits for a project's linked notebook/ worktree."""

import os
import subprocess
import tomllib
from pathlib import Path


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, stdin=subprocess.DEVNULL, capture_output=True)
    if result.returncode:
        detail = (result.stderr or result.stdout).decode(errors="replace").strip()
        raise ValueError(f"git {args[0]} failed: {detail}")
    return os.fsdecode(result.stdout).rstrip("\n")


def auto_commit(root: Path) -> bool:
    if root.name != "notebook":
        return False
    try:
        with (root.parent / ".nb.toml").open("rb") as config:
            settings = tomllib.load(config)
    except FileNotFoundError:
        return False
    if "commit_branch" not in settings:
        return False
    branch = settings["commit_branch"]
    if not isinstance(branch, str) or not branch:
        raise ValueError("expected a branch name for commit_branch in .nb.toml")

    for key in (
        "GIT_DIR",
        "GIT_COMMON_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_NAMESPACE",
    ):
        if key in os.environ:
            raise ValueError(f"unset {key} before adding to a Git notebook")

    paths = git(
        root,
        "rev-parse",
        "--path-format=absolute",
        "--show-toplevel",
        "--git-dir",
        "--git-common-dir",
    )
    top, private, common = map(Path, paths.splitlines())
    parent = git(root.parent, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if top != root or private == common or common != Path(parent):
        raise ValueError(f"expected {root} to be a linked worktree of its parent repository")
    if git(root, "symbolic-ref", "HEAD") != f"refs/heads/{branch}":
        raise ValueError(f"expected {root} on branch {branch}")
    # A sandbox may allow writing the note but deny changes to Git's index.
    for directory in (private, common / "objects"):
        if not os.access(directory, os.W_OK):
            raise PermissionError(
                f"cannot write {directory}, no note added. "
                "In Codex, run nb add note -m '...' as a standalone command "
                "or request permission for the original command."
            )
    for state in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply", "rebase-merge"):
        if (private / state).exists():
            raise ValueError(f"unfinished Git operation in {root} ({state})")
    return True


def commit(root: Path, path: Path, identity: str) -> None:
    relative = str(path.relative_to(root))
    try:
        # A file absent from disk can still be staged or pending deletion.
        if git(root, "ls-files", "--", relative) or git(
            root, "diff", "--cached", "--name-only", "--", relative
        ):
            raise ValueError("path already present in the index or HEAD")
        git(root, "add", "--intent-to-add", "--", relative)
        git(root, "commit", "--only", "-m", f"Add {identity}", "--", relative)
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"{identity} saved at {path}, commit failed: {exc}\n"
            "Check Git status and commit that file directly. Do not repeat nb add."
        ) from exc
