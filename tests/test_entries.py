import re

from support import NotebookTest

from nb.entries import Catalog, Entry, new_id


class ReaderTest(NotebookTest):
    def test_handwritten(self) -> None:
        (self.root / "README.md").write_text("not an entry")
        p = self.write(
            "a.md",
            "nb-32",
            extra="""slug: water
occurred: 2024-01-05T15:00:00Z
subjects: [physics]
references: [nb-x9]
supersedes: [nb-7x4p9km2w3fa]
chapter: 007
approved: yes
""",
        )
        catalog = Catalog.scan(self.root)
        self.assertEqual(catalog.errors, [])
        entry = catalog.resolve("nb-32")
        self.assertEqual(entry.fields["approved"], "yes")
        self.assertEqual(entry.fields["chapter"], "007")
        self.assertEqual(entry.fields["occurred"], "2024-01-05T15:00:00Z")
        self.assertEqual(entry.document, p.read_text())
        p.write_text(p.read_text().replace("water", "ice"))
        p.rename(p.with_name("renamed.md"))
        self.assertEqual(Catalog.scan(self.root).resolve(entry.id).fields["slug"], "ice")

    def test_lookup(self) -> None:
        for name in ("abc", "abcd", "abck"):
            self.write(name + ".md", "nb-" + name)
        catalog = Catalog.scan(self.root)
        self.assertEqual(catalog.resolve("abc", shorthand=True).id, "nb-abc")
        self.assertEqual(catalog.resolve("nb-abc", shorthand=True).id, "nb-abc")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            catalog.resolve("ab", shorthand=True)
        with self.assertRaises(ValueError):
            catalog.resolve("abc")
        self.write("other.md", "nb-xyzz")
        self.assertEqual(Catalog.scan(self.root).resolve("x", shorthand=True).id, "nb-xyzz")
        self.assertRegex(new_id(), re.compile(r"^nb-[a-z2-7]{12}$"))

    def test_invalid(self) -> None:
        for extra in [
            "custom: {a: b}",
            "list: [[3]]",
            "id: nb-other",
            "x: [",
            "occurred: 2000-01-01",
            "references: [ab]",
            "subjects: ocean",
        ]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                Entry.read(
                    f"---\nid: nb-x\ntype: meeting\nrecorded: 2020-01-01T00:00:00Z\n{extra}\n---\n"
                )
        for key in ["id", "type", "recorded"]:
            data = {"id": "nb-example", "type": "meeting", "recorded": "2025-01-01T09:00:00Z"}
            del data[key]
            with self.assertRaises(ValueError):
                Entry.read("---\n" + "".join(f"{k}: {v}\n" for k, v in data.items()) + "---\n")

    def test_partial_scan(self) -> None:
        self.write("one.md", "nb-aa")
        self.write("two.md", "nb-aa", date="2025-03-06T12:00:00Z")
        self.write("three.md", "nb-good")
        self.write("bad.md", "no")
        path = self.write("wrong.md", "nb-z")
        path.write_text(path.read_text().replace("03-05", "03-06"))
        catalog = Catalog.scan(self.root)
        self.assertEqual(list(catalog.entries), ["nb-good"])
        for name in ["one.md", "two.md", "bad.md", "wrong.md"]:
            self.assertIn(name, " ".join(catalog.errors))

    def test_misfiled_duplicate_does_not_resolve(self) -> None:
        original = self.write("item.md", "nb-qq")
        wrong = self.write("wrong.md", "nb-test", date="2025-03-06T00:00:00Z")
        wrong.write_bytes(original.read_bytes())
        catalog = Catalog.scan(self.root)
        self.assertNotIn("nb-qq", catalog.entries)
        self.assertIn("duplicate ID nb-qq", " ".join(catalog.errors))

    def test_skip_symlinks(self) -> None:
        self.write("valid.md", "nb-one")
        (self.root / "2026").symlink_to(self.root / "2025")
        self.assertEqual(self.nb("find", code=1), b"nb-one\n")
        self.assertIn("2026", self.err)
        self.nb("add", "meeting", data=b"sample", code=2)
        self.assertEqual(len(list(self.root.rglob("*.md"))), 1)

    def test_invalid_date_does_not_release_id(self) -> None:
        self.write("valid.md", "nb-shared")
        broken = self.write("broken.md", "nb-shared")
        broken.write_text(broken.read_text().replace("2025-03-05T12:00:00+00:00", "yesterday"))
        self.assertEqual(self.nb("find", code=1), b"")
        self.assertIn("valid.md", self.err)
        self.assertIn("broken.md", self.err)
