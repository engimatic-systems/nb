"""Run the published example against the installed CLI in an empty directory."""

import shutil
import subprocess
from pathlib import Path

from support import BASE_PATH, NB, NotebookTest


class RecoveryTest(NotebookTest):
    def test_readme(self) -> None:
        readme = (Path(__file__).parents[1] / "README.md").read_text()
        section = readme.split("## Recover a conversation", 1)[1]
        script = section.split("```sh\n", 1)[1].split("\n```", 1)[0]
        bash = shutil.which("bash") or "/bin/bash"
        env = dict(self.env, PATH=f"{NB.parent}:{BASE_PATH}", TMPDIR=str(self.home))
        result = subprocess.run(
            [bash, "-euo", "pipefail", "-c", script],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            cwd=self.home,
            env=env,
            timeout=20,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        output = result.stdout.decode()
        self.assertIn("Lab notes, page 8", output)
        self.assertIn("Service bulletin, page 3", output)
        self.assertLess(output.index("type: meeting"), output.index("type: correction"))
        self.assertIn("supersedes: [" + output.split("id: ")[1].splitlines()[0] + "]", output)
        self.assertEqual(list(self.root.iterdir()), [])
