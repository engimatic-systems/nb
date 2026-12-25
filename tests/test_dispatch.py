from support import NB, NotebookTest


class DispatchTest(NotebookTest):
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
        self.write("one.md", "nb-abc")
        self.assertEqual(self.nb("super", "find"), b"nb-abc\n")
        plugin.rename(self.home / "nb-extra")
        self.nb("super", "extra", code=2)
        self.assertIn("unknown word", self.err)
