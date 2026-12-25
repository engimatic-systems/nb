from support import NB, NotebookTest


class DispatchTest(NotebookTest):
    def test_help_without_store(self) -> None:
        self.root.rmdir()
        overview = self.nb("help")
        self.assertIn(b"nota bene", overview)
        self.assertIn(b"nb add note -m", overview)
        for word in ("add", "search", "find", "timeline", "show"):
            with self.subTest(word=word):
                reference = self.nb("help", word)
                self.assertIn(f"Usage: nb {word}".encode(), reference)
                self.assertEqual(self.nb(word, "--help"), reference)
                self.assertEqual(self.nb("super", word, "-h"), reference)
        self.nb("help", "unknown", code=2)

    def test_discovery(self) -> None:
        plugin = self.home / "nb-where"
        plugin.write_text('#!/bin/sh\necho "$NB_DIR"\n')
        plugin.chmod(0o700)
        outer = self.root
        self.home = self.home / "inner" / "deep"
        self.home.mkdir(parents=True)
        inner = self.home.parent / "notebook"
        inner.mkdir()
        self.assertEqual(self.nb("where").decode().strip(), str(outer))
        del self.env["NB_DIR"]
        self.assertEqual(self.nb("where").decode().strip(), str(inner))
        inner.rmdir()
        self.assertEqual(self.nb("where").decode().strip(), str(outer))
        outer.rmdir()
        self.nb("where", code=2)
        self.assertIn("no notebook", self.err)
        self.assertIn(b"Usage:", self.nb("--help"))
        inner.mkdir()
        self.env["NB_DIR"] = str(outer)
        self.nb("where", code=2)
        self.assertIn("NB_DIR", self.err)

    def test_plugin(self) -> None:
        plugin = self.home / "nb-find"
        plugin.write_text("""#!/bin/sh
printf '%s\\n' "$NB_SCRIPT" "$NB_DIR" "$@"
cat
echo diagnostic >&2
exit 19
""")
        plugin.chmod(0o700)
        output = self.nb("find", "a b", "--flag", data=b"body", code=19)
        self.assertEqual(output, f"{NB.resolve()}\n{self.root}\na b\n--flag\nbody".encode())
        self.assertEqual(self.err, "diagnostic\n")
        self.assertTrue(self.nb("find", "--help", code=19).endswith(b"--help\n"))
        self.assertEqual(self.nb("help", "find"), self.nb("super", "find", "--help"))
        self.write("one.md", "nb-abc")
        self.assertEqual(self.nb("super", "find"), b"nb-abc\n")
        plugin.rename(self.home / "nb-extra")
        self.nb("super", "extra", code=2)
        self.assertIn("unknown word", self.err)
