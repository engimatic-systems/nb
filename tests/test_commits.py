"""Exercise stock nb add in a disposable project with a linked worktree."""

import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from support import NotebookTest

from nb.writer import write


class CommitTest(NotebookTest):
    def git(self, *args: str, root: Path | None = None) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=root or self.root,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def setUp(self) -> None:
        super().setUp()
        self.env.update(HOME=str(self.home), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="0")
        self.git("init", "-b", "main", root=self.home)
        self.git("config", "user.name", "Notebook Test", root=self.home)
        self.git("config", "user.email", "nb@example.invalid", root=self.home)
        self.git("commit", "--allow-empty", "-m", "base", root=self.home)
        self.git("worktree", "add", "-b", "notebook", "notebook", root=self.home)
        self.config = self.home / ".nb.toml"
        self.config.write_text('commit_branch = "notebook"\n')

    def test_commit_only_new_note(self) -> None:
        other = self.root / "other"
        other.write_text("staged")
        self.git("add", "other")
        other.write_text("unstaged")
        (self.root / "loose").touch()
        before = self.git("status", "--porcelain")
        main = self.git("rev-parse", "HEAD", root=self.home)
        del self.env["NB_DIR"]
        identity = self.nb("add", "note", "-m", "observation")
        self.assertRegex(identity, rb"^nb-[a-z2-7]{12}\n$")
        self.assertEqual(self.err, "")
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertEqual(self.git("show", ":other"), "staged")
        self.assertEqual(other.read_text(), "unstaged")
        self.assertEqual(self.git("rev-parse", "HEAD", root=self.home), main)
        path = self.git("diff", "--name-only", "HEAD^", "HEAD")
        self.assertTrue(path.endswith(identity.decode().strip() + ".md"))
        self.assertEqual(
            self.git("show", f"HEAD:{path}"), self.nb("show", data=identity).decode().strip()
        )

    def test_import_commits_actual_collision_path(self) -> None:
        original = self.write("120000-nb-new.md", "nb-old")
        body = b"---\ntype: note\nid: nb-new\nrecorded: 2025-03-05T12:00:00Z\n---\nimport"
        self.assertEqual(self.nb("add", "--stdin", data=body), b"nb-new\n")
        self.assertEqual(self.git("show", "HEAD:2025/03/05/120000-nb-new-1.md"), body.decode())
        self.assertEqual(self.git("ls-files", "--", str(original)), "")

    def test_no_opt_in(self) -> None:
        self.config.unlink()
        before = self.git("rev-parse", "HEAD")
        self.nb("add", "note", data=b"ordinary store")
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertIn("??", self.git("status", "--porcelain"))

    def test_wrong_branch_and_redirected_index_fail_before_writing(self) -> None:
        self.env["GIT_INDEX_FILE"] = str(self.home / "other-index")
        self.assertEqual(self.nb("add", "note", code=2), b"")
        self.assertIn("GIT_INDEX_FILE", self.err)
        del self.env["GIT_INDEX_FILE"]
        self.git("switch", "-c", "elsewhere")
        self.assertEqual(self.nb("add", "note", code=2), b"")
        self.assertIn("branch notebook", self.err)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_missing_worktree(self) -> None:
        self.git("worktree", "remove", "notebook", root=self.home)
        self.root.mkdir()
        self.nb("add", "note", code=2)
        self.assertIn("linked worktree", self.err)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_read_only_git_directory_stops_before_publication(self) -> None:
        with patch("nb.commits.os.access", return_value=False):
            with self.assertRaisesRegex(PermissionError, "no note added"):
                write(self.root, {"type": "note"}, "body")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_rejected_commit_keeps_note_for_recovery(self) -> None:
        hook = self.home / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\necho 'commit refused' >&2\nexit 1\n")
        hook.chmod(0o700)
        before = self.git("rev-parse", "HEAD")
        self.assertEqual(self.nb("add", "note", data=b"keep", code=2), b"")
        self.assertIn("commit refused", self.err)
        self.assertIn("Do not repeat", self.err)
        diagnostic = self.err
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        identity = self.nb("find").decode().strip()
        self.assertIn(identity, diagnostic)
        self.assertIn(str(self.root), diagnostic)
        self.assertIn(identity, self.git("status", "--porcelain"))
        self.assertTrue(self.nb("show", identity).endswith(b"keep"))

    def test_concurrent_commits(self) -> None:
        def add(n: int) -> bytes:
            return self.nb("add", "note", data=f"entry {n}".encode())

        with ThreadPoolExecutor(max_workers=3) as pool:
            ids = list(pool.map(add, range(3)))
        self.assertCountEqual(self.nb("find").splitlines(keepends=True), ids)
        self.assertEqual(self.git("rev-list", "--count", "main..HEAD"), "3")
        self.assertEqual(self.git("status", "--porcelain"), "")
