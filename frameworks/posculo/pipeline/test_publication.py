"""Reproduce the Pages tree twice and check the same inputs as the reader."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from validation import OUT, ROOT, SRC, sha256

sys.path.insert(0, str(ROOT))
from publish import check_site, prepare


class Publication(unittest.TestCase):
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
