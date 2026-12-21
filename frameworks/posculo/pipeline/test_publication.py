"""Reproduce the Pages tree twice and check the same inputs as the reader."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from validation import OUT, ROOT, SRC, sha256

sys.path.insert(0, str(ROOT))
from publish import OFFLINE, PROJECT_PAGES, PageLinks, check_site, prepare, versioned_links


class Publication(unittest.TestCase):
    def test_project_and_asset_versions_follow_file_contents(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            prepare(site)
            links = versioned_links(site, OFFLINE)
            for page in site.glob("*.html"):
                parser = PageLinks()
                parser.feed(page.read_text(encoding="utf-8"))
                lang = "it" if page.name == "index.html" else page.name[:2]
                self.assertIn(links[f"{lang}-progetto.html"], parser.links)
                self.assertIn(links["css/edition.css"], parser.links)
                if page.name not in PROJECT_PAGES:
                    self.assertFalse(parser.downloads)
            # Change only a temporary copy. Check that the other language is stable.
            before = versioned_links(site, site)
            (site / "it-progetto.html").write_text("revised", encoding="utf-8")
            after = versioned_links(site, site)
            self.assertNotEqual(before["it-progetto.html"], after["it-progetto.html"])
            self.assertEqual(before["en-progetto.html"], after["en-progetto.html"])

    def test_reproducibility_and_integrity(self):
        edition = json.loads((OUT / "edition.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            first, second = [Path(directory) / name for name in ("first", "second")]
            prepare(first)
            prepare(second)

            def digests(site):
                return {p.relative_to(site): sha256(p) for p in site.rglob("*") if p.is_file()}

            self.assertEqual(digests(first), digests(second))
            self.assertTrue((first / ".nojekyll").is_file())
            self.assertEqual(
                len(list(first.glob("*.html"))), 2 * (3 + 2 * len(edition["witnesses"]))
            )
            for witness in edition["witnesses"].values():
                path = witness["tei"]
                self.assertEqual((first / path).read_bytes(), (SRC / path).read_bytes())
            (first / path).write_bytes(b"corrupted copy")
            with self.assertRaisesRegex(ValueError, "TEI download"):
                check_site(first, edition)
            (second / "index.html").write_text('<a href="../outside.html">bad</a>')
            with self.assertRaisesRegex(ValueError, "link"):
                check_site(second, edition)
