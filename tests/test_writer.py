import subprocess
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from support import NB, NotebookTest

from nb.entries import Catalog, Entry
from nb.writer import write


class WriterTest(NotebookTest):
    def test_message(self) -> None:
        text = "first: 光\n\n$PATH | 'quote'\n"
        identity = self.nb("add", "note", "subjects:lab", "-m", text, "subjects:glass")
        self.assertEqual(self.nb("find", "subjects:lab", "subjects:glass"), identity)
        self.assertEqual(Entry.read(self.nb("show", data=identity).decode()).body, text)
        other = self.nb("add", "note", "--message", "--help", data=b"ignored")
        self.assertEqual(Entry.read(self.nb("show", data=other).decode()).body, "--help")

    def test_add(self) -> None:
        identity = self.nb(
            "add",
            "meeting",
            "subjects:light",
            "chapter:007",
            "vote:yes",
            "vote:no",
            "recorded:2025-08-01T23:30:00-07:00",
            "occurred:2025-05-03T01:00:00Z",
            data=b"hello\r\n---\n",
        )
        self.assertRegex(identity, rb"^nb-[a-z2-7]{12}\n$")
        self.assertEqual(self.nb("find", "vote:no", "chapter:007"), identity)
        entry = Catalog.scan(self.root).resolve(identity.decode().strip())
        self.assertEqual(entry.fields["subjects"], ["light"])
        self.assertEqual(entry.fields["vote"], ["yes", "no"])
        self.assertEqual(entry.fields["chapter"], "007")
        self.assertIn("\nsubjects: [light]\n", entry.document)
        self.assertIn("\nvote: ['yes', 'no']\n", entry.document)
        self.assertEqual(str(entry.folder), "2025/08/01")
        self.assertTrue(entry.document.endswith("hello\r\n---\n"))

    def test_inline_lists(self) -> None:
        identity = self.nb("add", "note", "subjects:like", "subjects:this", "subjects:?")
        doc = self.nb("show", data=identity)
        self.assertIn(b"\nsubjects: [like, this, '?']\n", doc)
        self.assertEqual(self.nb("find", "subjects:?"), identity)
        partial = b"---\ntype: note\nsubjects:\n- blue\n- green\n---\ntext"
        generated = self.nb("add", "--stdin", data=partial)
        self.assertIn(b"\nsubjects: [blue, green]\n", self.nb("show", data=generated))

    def test_scalar_header_stays_multiline(self) -> None:
        identity = self.nb("add", "note", "chapter:007")
        self.assertTrue(self.nb("show", data=identity).startswith(b"---\ntype: note\nchapter:"))

    def test_import(self) -> None:
        doc = (
            b"---\r\nid: nb-xy9\r\ntype: note\r\nrecorded: 2024-03-01T00:00:00Z\r\n"
            b"subjects:\r\n- optics\r\n---\r\n# Heading"
        )
        self.assertEqual(self.nb("add", "--stdin", data=doc), b"nb-xy9\n")
        self.assertEqual(self.nb("show", "xy9"), doc)
        self.nb("add", "--stdin", data=doc + b"changed", code=2)
        self.assertIn("duplicate", self.err)
        self.assertEqual(self.nb("show", "xy9"), doc)
        generated = self.nb("add", "--stdin", data=b"---\ntype: note\nflag: yes\n---\ntext")
        self.assertEqual(self.nb("find", "flag:yes"), generated)
        self.assertEqual(
            self.nb("add", "--stdin", data=b"---\ntype: note\nid: nb-a\n---\n"), b"nb-a\n"
        )

    def test_invalid(self) -> None:
        for doc in (
            b"no header",
            b"---\n[]\n---\n",
            b"---\nsubjects: [test]\n---\n",
            b"---\ntype: meeting\nid: bad\n---\n",
            b"---\ntype: note\nfield: [a, [b]]\n---\n",
        ):
            self.nb("add", "--stdin", data=doc, code=2)
        for args in (
            ["meeting", "bad"],
            ["meeting", "recorded:yesterday"],
            ["--stdin", "x"],
            ["meeting", "type:other"],
            ["note", "-m"],
            ["note", "-m", ""],
            ["note", "-m", "first", "--message", "second"],
            ["--stdin", "-m", "mixed"],
            ["note", "references:wrong"],
            [],
        ):
            self.nb("add", *args, data=b"text", code=2)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_collisions(self) -> None:
        when = "2025-03-05T12:00:00+00:00"
        path = self.write("120000-nb-new.md", "nb-old")
        original = path.read_bytes()
        with patch("nb.writer.new_id", side_effect=["nb-old", "nb-new"]):
            self.assertEqual(
                write(self.root, {"type": "meeting", "recorded": when}, "body"), "nb-new"
            )
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(len(Catalog.scan(self.root).entries), 2)

    def test_concurrent(self) -> None:
        barrier = Barrier(3)

        def run(doc: bytes) -> subprocess.CompletedProcess[bytes]:
            barrier.wait(timeout=10)
            return subprocess.run(
                [NB, "add", "--stdin"],
                env=self.env,
                input=doc,
                capture_output=True,
                check=False,
                timeout=10,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            for same in (False, True):
                docs = []
                for n in (1, 2):
                    header = "---\ntype: meeting\n"
                    if same:
                        header += "id: nb-shared\n"
                    day = n if same else 1
                    docs.append(
                        f"{header}recorded: 2025-01-0{day}T12:00:00Z\n---\n# Same\n".encode()
                        + bytes([64 + n]) * 65536
                    )
                running = [pool.submit(run, doc) for doc in docs]
                barrier.wait(timeout=10)
                while not all(f.done() for f in running):
                    for path in self.root.rglob("*.md"):
                        entry = Entry.read(path.read_text())
                        self.assertTrue(entry.document.endswith(("A" * 65536, "B" * 65536)))
                results = [f.result() for f in running]
                self.assertEqual(
                    sorted(r.returncode for r in results), [0, 2] if same else [0, 0], results
                )
                if same:
                    winner = next(i for i, r in enumerate(results) if r.returncode == 0)
                    self.assertEqual(self.nb("show", "nb-shared"), docs[winner])
                    self.assertIn(b"duplicate", results[1 - winner].stderr)
                else:
                    self.assertNotEqual(results[0].stdout, results[1].stdout)
        self.assertEqual(len(Catalog.scan(self.root).entries), 3)
