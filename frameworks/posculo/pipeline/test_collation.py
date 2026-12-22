"""Computational invariants and guards on editorial decisions."""

import itertools
import unittest
import xml.etree.ElementTree as ET

from build import compare
from collate import align, collate, manual_columns
from transcription import latin, parse_book, tokenize
from validation import SRC


def line(text: str, witness: str = "sample") -> list[dict]:
    return tokenize(ET.fromstring(f"<l>{text}</l>"), witness, 1)


def empty_review() -> dict:
    return dict(alignments={}, loci={}, links=[], equivalences={})


class Collation(unittest.TestCase):
    def test_all_permutations(self):
        """Use the original sample even if the active book or registry grows."""
        sample = {}
        for key in ("bergamo", "berlin", "bergantini_1740", "ellissen_1857"):
            division, _ = parse_book(SRC / f"tei/{key}.xml", 2)
            sample[key] = {
                int(e.get("n")): tokenize(e, key, int(e.get("n")), book=2)
                for e in division.iterfind(".//{*}l")
            }
        expected = {}
        for order in itertools.permutations(sample):
            for number in range(1, 25):
                with self.subTest(order=order, verse=number):
                    lines = {key: sample[key][number] for key in order}
                    places = list(collate(number, lines, empty_review(), book=2))
                    result = (
                        places,
                        {s: [t.get("locus") for t in group] for s, group in lines.items()},
                    )
                    self.assertEqual(expected.setdefault(number, result), result)
                    if number == 22:
                        self.assertEqual(
                            [(p["id"], p["category"]) for p in places],
                            [
                                ("b2-v022-c02", "text"),
                                ("b2-v022-c03", "punct"),
                                ("b2-v022-c05", "punct"),
                            ],
                        )
                        for group in lines.values():
                            self.assertTrue(
                                all("locus" not in t for t in group if t["text"] == "fidei")
                            )
        self.assertEqual(sum(len(places) for places, _ in expected.values()), 57)

    def test_tied_comma_in_both_directions(self):
        for first, second in itertools.permutations(["a , b", "a b ,"]):
            columns = align(align([], "one", line(first)), "two", line(second))
            shared = [col["one"][0]["text"] for col in columns if len(col) == 2]
            self.assertEqual(shared, ["a", "b"])

    def test_anchors_bind_support_context_and_manual_plan(self):
        review = empty_review()
        lines = {"a": line("abc d", "a"), "b": line("xyz d", "b")}
        anchors = {}
        (place,) = collate(1, lines, review, anchors=anchors)
        review["loci"][place["id"]] = dict(forms=["abc", "xyz"], status="reviewed")
        with self.assertRaisesRegex(ValueError, "anchor"):
            list(collate(1, lines, review))
        review["anchors"] = anchors
        self.assertEqual(next(collate(1, lines, review))["status"], "reviewed")
        for changed in (
            {"a": line("xyz d", "a"), "b": line("abc d", "b")},
            {**lines, "a": line("abc e", "a")},
        ):
            with self.assertRaisesRegex(ValueError, "anchor"):
                list(collate(1, changed, review))
        review["alignments"]["1"] = [{"a": 1, "b": 1}] * 2
        self.assertEqual(next(collate(1, lines, review))["status"], "reviewed")
        with self.assertRaisesRegex(ValueError, "anchor"):
            list(collate(1, changed, review))
        for plan in [[{}], [{"a": 3}], [{"missing": 1}], [{"a": True}], [{"a": 1, "b": 1}]]:
            with self.assertRaises(ValueError):
                manual_columns(lines, plan)

    def test_orphan_decisions_and_links_fail(self):
        witnesses = {s: {"verses": {1: dict(tokens=line(s, s), xml=s)}} for s in ("a", "b")}
        for changes in (
            dict(alignments={"8": []}),
            dict(loci={"missing": {}}),
            dict(links=[{"ids": ["missing"]}]),
            dict(links=[{"ids": ["b7-v001-c01"]}]),
        ):
            with self.assertRaisesRegex(ValueError, "Stale"):
                compare(witnesses, 7, empty_review() | changes, {"a": {}, "b": {}})

    def test_aliases_and_senses(self):
        for spelling in ("vexi", "uexi", "Uēxi", "uexique"):
            analysis = latin.analyze(spelling)
            self.assertEqual(analysis["basis"], "review")
            self.assertIsNone(analysis["suggested_meaning"])
            self.assertEqual(analysis["candidates"], latin.analyze("vexi")["candidates"])
            self.assertTrue(analysis["logeion"].endswith("/veho"))
        self.assertEqual(latin.analyze("parent", "omnia")["basis"], "context cue")
        self.assertEqual(latin.analyze("parent", "omniabc")["basis"], "glossary order")
        self.assertEqual(latin.analyze("terrasque")["enclitic"], "que")

    def test_choices_styles_and_nonbreaking_lines(self):
        tokens = line(
            "a<choice><abbr>c</abbr><expan>bc</expan></choice>"
            "<del>z</del> <app><rdg>z</rdg><lem>d</lem></app> "
            "<choice><sic>e</sic><corr>z</corr></choice> "
            'f<lb break="no"/><ex>g</ex><ref type="footnote">z</ref> <gap/>'
        )
        self.assertEqual([t["text"] for t in tokens], ["abc", "d", "e", "fg", "□"])
        self.assertEqual(tokens[0]["abbr"], [1, 2])
        self.assertEqual(tokens[3]["abbr"], [1])
        self.assertEqual(tokens[-1]["kind"], "gap")
        self.assertEqual(line("<choice><abbr>x</abbr></choice>")[0]["text"], "x")
