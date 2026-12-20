"""Temporary, invented fixtures exercise growth without touching the edition."""

import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import validation
from build import build, compare, verse_ranges
from pages import PageIndex, index_pages, page_label
from propose import proposals
from transcription import transcribe
from validation import validate_registry, validate_schema, verify_sources

HEADER = """<teiHeader><fileDesc>
    <titleStmt><title>Fixture</title></titleStmt>
    <publicationStmt><p>Fixture</p></publicationStmt>
    <sourceDesc><p>Fixture</p></sourceDesc>
</fileDesc></teiHeader>"""
XML = f"""<TEI xmlns="http://www.tei-c.org/ns/1.0">{HEADER}<text><body>
<div type="book" n="3"><pb n="1" xml:id="p1"/><head>Title</head>
<l n="31" xml:id="v31"><lb xml:id="line1"/>aa<lb xml:id="line2"/>bb
<pb n="10" xml:id="p10"/>cc<note place="margin">dd<lb/>ee</note></l>
<l n="33" xml:id="v33">ff</l></div></body></text></TEI>"""

CSV = """tei_key,page_id,folio,pb_id,verse_id,role,highlight_source,highlight_points
head:1,h,1,p1,,heading,,
line1,a,1,p1,v31,verse,manual,"1,1 9,1 8,9"
line2,b,1,p1,v31,verse,,
v31,c,10,p10,v31,verse,,
v31/note:1,d,10,p10,v31,note,,
v31/note:1,e,10,p10,v31,note,,
v33,f,10,p10,v33,verse,,
"""


def page(image: str, letters: str) -> str:
    lines = "".join(
        f'<TextLine id="{char}"><Coords points="0,0 1,0 0,1"/>'
        f"<TextEquiv><Unicode>{char * 2}</Unicode></TextEquiv></TextLine>"
        for char in letters
    )
    return (
        f'<PcGts><Page imageFilename="{image}" imageWidth="10" imageHeight="10">'
        f'<TextRegion id="region">{lines}</TextRegion></Page></PcGts>'
    )


class Sources(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for folder in ("images", "tei", "pagexml", "alignment"):
            (self.root / folder).mkdir()
        self.xml = self.root / "tei/sample.xml"
        self.xml.write_text(XML)
        self.links = self.root / "alignment/map.csv"
        self.links.write_text(CSV)
        self.witness = dict(
            id="sample",
            label="Fixture",
            category="other",
            sequence=["1", "10"],
            tei="tei/sample.xml",
            pagexml="pagexml",
            images="images",
            alignment="alignment/map.csv",
            pageImages={"1": "scan.png"},
        )
        for name in ("scan.png", "10.png"):
            (self.root / "images" / name).write_bytes(b"fixture")
        self.first = self.root / "pagexml/first.xml"
        self.first.write_text(page("scan.png", "hab"))
        with zipfile.ZipFile(self.root / "pagexml/new.zip", "w") as archive:
            archive.writestr("folder/10.xml", page("10.png", "cdef"))

    def test_schema_including_invalid_header(self):
        validate_schema([self.xml])
        self.xml.write_text(XML.replace(HEADER, ""))
        with self.assertRaisesRegex(ValueError, "schema validation failed"):
            validate_schema([self.xml])

    def test_registry_and_identifiers(self):
        for registry in [
            [],
            [self.witness] * 2,
            [dict(self.witness, id="")],
            [dict(self.witness, sequence=["1", "1"])],
        ]:
            with self.assertRaises(ValueError):
                validate_registry({"book": 3, "label": "III"}, registry)
        for invalid in [
            XML.replace('xml:id="v33"', ""),
            XML.replace("v33", "v31"),
            XML.replace('n="33"', 'n="31"'),
            XML.replace("teiHeader", "invalid"),
        ]:
            self.xml.write_text(invalid)
            with self.assertRaises(ValueError):
                build(self.witness, 3, self.root)

    def test_dynamic_book_coverage_and_partial_witnesses(self):
        witnesses, report = {}, {}
        for key in ["a", "b", "c", "d", "e"]:
            witnesses[key], report[key] = build(dict(self.witness, id=key), 3, self.root)
        self.assertEqual(witnesses["a"]["verses"][31]["pages"], ["1", "10"])
        self.assertEqual(report["a"]["unlinkedSegments"], [])
        self.assertEqual(witnesses["a"]["pages"]["1"]["zones"][1]["points"], "1,1 9,1 8,9")
        witnesses["b"]["verses"][33]["tokens"][0]["text"] = "yy"
        del witnesses["c"]["verses"][33]
        witnesses["d"]["verses"][33]["tokens"] = []
        witnesses["e"]["untranscribed"] = [33]
        review = dict(loci={}, alignments={}, links=[])
        places, numbers = compare(witnesses, 3, review, report)
        self.assertEqual(verse_ranges(numbers), "31, 33")
        self.assertEqual(verse_ranges([31, 32, 33, 37]), "31–33, 37")
        readings = places["b3-v033-c01"]["readings"]
        self.assertEqual([list(r["support"]) for r in readings], [["a"], ["b"]])
        for key in ("c", "d", "e"):
            self.assertEqual(report[key]["missingVerses"], [33])

    def test_whole_verse_placeholder_cannot_supply_omissions(self):
        full, _ = build(self.witness, 3, self.root)
        self.xml.write_text(XML.replace(">ff</l>", "><gap/></l>"))
        partial, _ = build(dict(self.witness, id="partial"), 3, self.root)
        witnesses = {"sample": full, "partial": partial}
        report = {"sample": {}, "partial": {}}
        places, _ = compare(witnesses, 3, dict(loci={}, alignments={}, links=[]), report)
        self.assertEqual(places, {})
        self.assertEqual(report["partial"]["missingVerses"], [33])

    def test_bad_page_ids_and_links(self):
        self.assertEqual(page_label({"sequence": ["1", "10"]}, "folio-10.jpg"), "10")
        for invalid in [
            CSV.replace("line1,a", "line1,b"),
            CSV.replace("line1,a", "absent,a"),
            CSV.replace(",p1,v31", ",p10,v31"),
            CSV.replace("line2,b", "line2,missing"),
            CSV.replace("line1,a", "line1,"),
            CSV.replace("v33,f", "v31,f"),
            CSV.replace("v31,c,10", "line1,c,10"),
        ]:
            self.links.write_text(invalid)
            with self.assertRaises(ValueError):
                build(self.witness, 3, self.root)
        self.links.write_text(CSV)
        for invalid in [page("scan.png", "haa"), page("scan.png", "hab").replace('id="a"', "")]:
            self.first.write_text(invalid)
            with self.assertRaisesRegex(ValueError, "PAGE ID"):
                build(self.witness, 3, self.root)

    def test_proposals_never_change_overrides(self):
        self.links.write_text("\n".join(CSV.splitlines()[:3]) + "\n")
        witness, report = build(self.witness, 3, self.root)
        self.assertTrue(report["missingMappings"])
        self.assertEqual(report["overrides"], [["a", "manual"]])
        refs = transcribe(self.witness, self.xml, 3, {})
        index = index_pages(self.witness, self.root, {"files": []})
        rows = list(proposals(refs.lines, witness["pages"], index))
        self.assertEqual([r["page_id"] for r in rows], list("bcdef"))
        self.assertEqual([r["role"] for r in rows], ["verse", "verse", "note", "note", "verse"])
        self.assertTrue(all(r["status"] == "review" for r in rows))
        self.assertEqual(self.links.read_text(), "\n".join(CSV.splitlines()[:3]) + "\n")
        for values in [["bb", "bb"], ["", ""], ["other"]]:
            index = PageIndex(text={("1", str(i)): v for i, v in enumerate(values)})
            row = next(proposals([refs.lines[2]], {"1": {"zones": []}}, index))
            self.assertEqual(row["page_id"], "")
            self.assertEqual(row["status"], "review")

    def test_checksum_guard_does_not_accept_new_or_changed_sources(self):
        tree = self.root / "sources"
        tree.mkdir()
        (tree / "sample").write_bytes(b"original")
        for subdir in ["app/tests", "editorial"]:
            (self.root / subdir).mkdir(parents=True)
        manifest = self.root / "app/tests/original.sha256"
        manifest.write_text(validation.sha256(tree / "sample") + "  sources/sample\n")
        original = manifest.read_bytes()
        (self.root / "editorial/auxiliary.sha256").write_text("")
        with patch.multiple(validation, APP=self.root, ROOT=self.root, SRC=tree):
            verify_sources()
            (tree / "sample").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed source"):
                verify_sources()
            (tree / "extra").touch()
            with self.assertRaisesRegex(ValueError, "Unrecorded"):
                verify_sources()
        self.assertEqual(manifest.read_bytes(), original)
