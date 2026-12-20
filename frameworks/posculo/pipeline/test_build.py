"""Regression checks for the original passage and the selected build."""

import hashlib
import json
import unittest
import xml.etree.ElementTree as ET
from collections import Counter

from collate import collate
from transcription import latin, tokenize
from validation import APP, OUT, SRC, read, verify_sources


class Edition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = json.loads((OUT / "edition.json").read_text())
        cls.book = d["book"]
        cls.w = d["witnesses"]
        cls.p = d["places"]
        cls.report = json.loads((OUT / "validation.json").read_text())

    def test_integrity(self):
        for row in (APP / "app/tests/original.sha256").read_text().splitlines():
            sha, path = row.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((APP / path).read_bytes()).hexdigest(), sha)
        verify_sources()
        registry = read(read("edition.json")["registry"])
        self.assertEqual(list(self.w), [entry["id"] for entry in registry])
        for key, w in self.w.items():
            raw = latin.parse_tei(SRC / w["tei"])
            selected_ids = {verse["id"] for verse in w["verses"].values()}
            raw = [v for v in raw if v["id"] in selected_ids]
            self.assertEqual(len(raw), len(w["verses"]))
            for verse in raw:
                ts = w["verses"][str(int(verse["verse"]))]["tokens"]
                self.assertEqual(
                    [t["analysis"] for t in ts if t["kind"] == "word"], verse["tokens"]
                )
            for k in ("duplicates", "unresolved", "missing", "mismatches"):
                self.assertFalse(self.report[key][k])

    def test_glosses(self):
        for word, result in json.loads((APP / "app/tests/parser.json").read_text()).items():
            self.assertEqual(latin.analyze(word, "omnia parent"), result)
        self.assertEqual(latin.analyze("xxxzzz")["basis"], "review")
        self.assertEqual(len(latin.analyze("parent")["candidates"]), 2)

    def original_passage(self):
        if self.book != 2 or set(self.w) != {
            "bergamo",
            "berlin",
            "bergantini_1740",
            "ellissen_1857",
        }:
            self.skipTest("Original four-witness Book II regression")
        for key in self.w:
            self.assertTrue(set(map(str, range(1, 25))) <= self.w[key]["verses"].keys())
            self.assertFalse([n for n in self.report[key]["missingVerses"] if 1 <= n <= 24])
            self.assertFalse([n for n, _ in self.report[key]["missingMappings"] if 1 <= n <= 24])

    def test_variants(self):
        self.original_passage()
        for verse, forms in [
            (21, ["Arrius", "Impius"]),
            (22, ["commentus", "commentans"]),
            (24, ["Impius", "Arius"]),
        ]:
            matches = [
                p
                for p in self.p.values()
                if p["verse"] == verse and [r["text"] for r in p["readings"]] == forms
            ]
            self.assertEqual(len(matches), 1)
            first, second = matches[0]["readings"]
            if verse == 22:
                self.assertEqual(list(second["support"]), ["berlin"])
                self.assertEqual(
                    Counter(self.w[k]["category"] for k in first["support"]),
                    {"manuscripts": 1, "printed_editions": 2},
                )
            else:
                self.assertEqual(list(first["support"]), ["bergamo", "berlin"])
        for w in self.w.values():
            for t in w["verses"]["22"]["tokens"]:
                if t["text"] in ("Crimina", "fidei", "et", "acri"):
                    self.assertNotIn("locus", t)
        self.assertIn("Constantina polis", [r["text"] for r in self.p["b2-v019-c01"]["readings"]])

    def test_geometry(self):
        self.original_passage()

        def zones(s, n):
            return [
                p
                for p, d in self.w[s]["pages"].items()
                for z in d["zones"]
                if z["target"] == str(n)
            ]

        self.assertEqual(zones("bergamo", 1), ["10r"] * 3)
        self.assertEqual(zones("bergamo", 2), ["10r"] * 2)
        self.assertEqual(zones("berlin", 10), ["10r"])
        self.assertEqual(zones("berlin", 11), ["10v"])
        self.assertEqual(zones("bergantini_1740", 10), ["269", "270"])
        self.assertEqual(self.w["ellissen_1857"]["verses"]["9"]["rend"], "indented")
        self.assertTrue(self.w["bergamo"]["verses"]["1"]["tokens"][-1]["br"])
        self.assertEqual(len(self.report["berlin"]["overrides"]), 5)

    def test_synthetic(self):
        def line(s):
            return tokenize(ET.fromstring("<l>" + s + "</l>"), "x", 1)

        def compare(a, b):
            return list(collate(1, {"a": line(a), "b": line(b)}, {"alignments": {}, "loci": {}}))

        self.assertEqual(
            [
                t["text"]
                for t in line(
                    "<choice><orig>abc</orig><reg>xyz</reg></choice><note>abc</note> <fw>X</fw>"
                )
            ],
            ["abc"],
        )
        self.assertEqual(len(compare("a a b", "a x a b")), 1)
        self.assertEqual(len(compare("a bc", "a b c")), 1)
        self.assertEqual(len(compare("a et b", "a &amp; b")), 1)
        states = [r["state"] for p in compare("a <gap/> b", "a b") for r in p["readings"]]
        self.assertEqual(states, ["illegible", "omission"])
        self.assertEqual(list(collate(1, {"a": line("a b")}, {"alignments": {}, "loci": {}})), [])
