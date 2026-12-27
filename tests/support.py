"""Exercise the installed command with a private PATH and notebook."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE_PATH = os.environ.get("PATH") or "/usr/bin:/bin"
_LOCAL_NB = Path(sys.executable).parent / "nb"
NB = _LOCAL_NB if _LOCAL_NB.exists() else Path(shutil.which("nb") or _LOCAL_NB)


class NotebookTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.root = self.home / "notebook"
        self.root.mkdir()
        self.env = dict(os.environ, PATH=f"{self.home}:{BASE_PATH}", NB_DIR=str(self.root))

    def nb(self, *args: str, data: bytes | None = None, code: int = 0) -> bytes:
        result = subprocess.run(
            [NB, *args],
            input=data,
            stdin=subprocess.DEVNULL if data is None else None,
            env=self.env,
            cwd=self.home,
            capture_output=True,
            check=False,
            timeout=10,
        )
        self.err = result.stderr.decode()
        self.assertEqual(result.returncode, code, self.err)
        return result.stdout

    def write(
        self,
        name: str,
        identity: str,
        *,
        date: str = "2025-03-05T12:00:00+00:00",
        extra: str = "",
        body: str = "# Note\n",
    ) -> Path:
        path = self.root / date[:10].replace("-", "/") / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            f"---\nid: {identity}\ntype: meeting\nrecorded: {date}\n{extra}---\n{body}".encode()
        )
        return path
