import subprocess

from support import NB, NotebookTest


class SelectionTest(NotebookTest):
    def setUp(self) -> None:
        super().setUp()
        shared = "slug: light\nsubjects: [lab, optics]\n"
        self.a = self.write(
            "a.md",
            "nb-sun",
            date="2025-03-05T10:00:00-06:00",
            extra=shared + "chapter: 007\n",
            body="光",
        )
        self.b = self.write("b.md", "nb-star", date="2025-03-05T16:00:00Z", extra=shared)
        self.c = self.write("c.md", "nb-moon", date="2025-03-05T19:00:00+08:00")
        self.all = b"nb-sun\nnb-star\nnb-moon\n"

    def test_search_body(self) -> None:
        self.write("d.md", "nb-lab", body="Die Straße. [Optics] --help\n")
        self.assertEqual(self.nb("search", "STRASSE. [optics]"), b"nb-lab\n")
        self.assertEqual(self.nb("search", "光"), b"nb-sun\n")
        self.assertEqual(self.nb("search", "optics"), b"nb-lab\n")
        self.assertEqual(self.nb("search", ".*"), b"")
        self.assertEqual(self.nb("search", "--", "--help"), b"nb-lab\n")
        for args in ([], [""], ["two", "words"], ["--"]):
            self.nb("search", *args, code=2)

    def test_search_selection(self) -> None:
        ids = b"nb-moon\nnb-star\nnb-sun\nnb-moon\n"
        matches = self.nb("search", "# note", data=ids)
        self.assertEqual(matches, b"nb-moon\nnb-star\nnb-moon\n")
        self.assertEqual(self.nb("find", "subjects:lab", data=matches), b"nb-star\n")
        self.assertEqual(self.nb("search", "note", data=b""), b"")
        self.assertEqual(self.nb("search", "note", "-"), b"")
        self.assertEqual(self.nb("search", "note", data=b"bad\nnb-moon\n", code=1), b"nb-moon\n")

    def test_filter(self) -> None:
        self.assertEqual(self.nb("find"), self.all)
        self.assertEqual(self.nb("find", "slug:light"), b"nb-sun\nnb-star\n")
        self.assertEqual(self.nb("find", "chapter:007"), b"nb-sun\n")
        self.assertEqual(self.nb("find", "subjects:glass|optics", "~chapter:007"), b"nb-star\n")
        self.assertEqual(self.nb("find", "~subjects:lab|fire"), b"nb-moon\n")
        self.assertEqual(self.nb("find", "type:missing"), b"")
        self.nb("find", "type:a||b", code=2)
        self.nb("find", "type:", code=2)

    def test_composition(self) -> None:
        ids = b"nb-star\nnb-moon\nnb-star\nnb-sun\n"
        self.assertEqual(self.nb("find", data=ids), ids)
        for data in (None, ids):
            direct = self.nb("find", "subjects:lab", "type:meeting", data=data)
            first = self.nb("find", "subjects:lab", data=data)
            self.assertEqual(direct, self.nb("find", "type:meeting", data=first))
        self.assertEqual(direct, b"nb-star\nnb-star\nnb-sun\n")

    def test_timeline(self) -> None:
        expected = b"nb-moon\nnb-star\nnb-sun\n"
        self.assertEqual(self.nb("timeline"), expected)
        self.assertEqual(self.nb("timeline", data=self.all), expected)
        self.assertEqual(self.nb("timeline", "su", "st", "su"), b"nb-star\nnb-sun\nnb-sun\n")

    def test_empty(self) -> None:
        for word in ("find", "timeline", "show"):
            self.assertEqual(self.nb(word, data=b""), b"")
            self.assertEqual(self.nb(word, "-"), b"")
        self.assertEqual(self.nb("find", "-", "type:meeting"), b"")
        self.nb("show", code=2)

    def test_show(self) -> None:
        self.b.write_bytes(self.b.read_bytes().replace(b"\n", b"\r\n"))
        a, b = self.a.read_bytes(), self.b.read_bytes()
        self.assertEqual(self.nb("show", "nb-st"), b)
        self.assertEqual(self.nb("show", "su", "st", "su"), a + b"\n\n" + b + b"\n" + a)
        self.assertEqual(self.nb("show", data=b"nb-sun\n"), a)
        self.nb("show", "s", code=1)
        self.assertIn("ambiguous", self.err)
        self.nb("show", data=b"nb-su\n", code=1)

    def test_redirected_file(self) -> None:
        ids = self.home / "selection"
        ids.write_bytes(b"nb-sun\n")
        with ids.open("rb") as stream:
            result = subprocess.run(
                [NB, "find"], stdin=stream, env=self.env, capture_output=True, check=True
            )
        self.assertEqual(result.stdout, b"nb-sun\n")

    def test_partial_results(self) -> None:
        self.write("dup.md", "nb-sun")
        self.write("more.md", "nb-sunny")
        self.write("error.md", "wrong")
        self.assertEqual(self.nb("find", code=1), b"nb-star\nnb-moon\nnb-sunny\n")
        for name in ("a.md", "dup.md", "error.md"):
            self.assertIn(name, self.err)
        self.assertEqual(self.nb("show", "nb-sun", code=1), b"")
        self.assertEqual(self.nb("find", data=b"nb-bad\nnb-moon\n", code=1), b"nb-moon\n")

    def test_add_to_show_pipeline(self) -> None:
        with subprocess.Popen(
            [NB, "add", "reading"], env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE
        ) as writer:
            assert writer.stdin and writer.stdout
            with subprocess.Popen(
                [NB, "show"], env=self.env, stdin=writer.stdout, stdout=subprocess.PIPE
            ) as reader:
                writer.stdout.close()
                writer.stdin.write(b"read after publication")
                writer.stdin.close()
                result, _ = reader.communicate(timeout=10)
                self.assertEqual(writer.wait(timeout=10), 0)
                self.assertEqual(reader.returncode, 0)
                self.assertTrue(result.endswith(b"read after publication"))
