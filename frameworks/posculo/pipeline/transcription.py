"""Read a numbered book without rewriting or normalizing the source XML."""

import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from validation import ROOT, read, sha256

sys.path.insert(0, str(ROOT / "references/posculo-edition"))
import latin
from reading import ID, events, tag, tokens

TEI = "{http://www.tei-c.org/ns/1.0}"
SUPPORTED = set(
    "body div head pb lg l lb hi note ex abbr expan choice orig reg sic "
    "corr add del unclear gap fw app lem rdg ref".split()
)


@dataclass
class References:
    """Index the physical evidence separately from the browser's verse model."""

    ids: set[str] = field(default_factory=set)
    verses: dict[str, int] = field(default_factory=dict)
    pages: dict[str, str] = field(default_factory=dict)
    line_pages: dict[str, str] = field(default_factory=dict)
    headings: set[str] = field(default_factory=set)
    facs: list[str] = field(default_factory=list)
    lines: list[dict] = field(default_factory=list)


def plain(element: ET.Element) -> str:
    text = "\n" if tag(element) == "lb" else element.text or ""
    return text + "".join(plain(child) + (child.tail or "") for child in element)


def tokenize(line: ET.Element, source: str, n: int, book: int | None = None) -> list[dict]:
    if book is None:
        book = read("edition.json")["book"]
    result = tokens(line)
    for i, token in enumerate(result, 1):
        token.update(id=f"{source}-b{book}-v{n:03}-t{i:02}", tei=line.get(ID))
    latin.annotate(result)
    return result


def physical_lines(
    element: ET.Element, page: str, key: str, role: str, verse: int | None = None
) -> list[dict]:
    """Break a verse, heading or marginal note into segments at lb and pb.

    A leading lb names the following line. With no lb, only the segment is
    known, even when the page image actually contains several printed lines.
    """
    lines = []
    current = key
    text = []

    def flush() -> None:
        content = " ".join("".join(text).split())
        if content:
            lines.append(
                dict(
                    tei_key=current,
                    folio=page,
                    verse=verse or "",
                    role=role,
                    part=len(lines) + 1,
                    text=content,
                )
            )
        text.clear()

    # Read the content of this heading/note while still suppressing nested notes.
    container = ET.Element("segment")
    container.text = element.text
    container.extend(element)
    for value, _ in events(container):
        if isinstance(value, str):
            text.append(value)
            continue
        flush()
        if tag(value) == "pb":
            page = value.get("n")
        # Notes and headings use their own key and a part number in the CSV.
        current = value.get(ID, key) if tag(value) == "lb" and role == "verse" else key
    flush()
    return lines


def parse_book(path: Path, book: int) -> tuple[ET.Element, References]:
    root = ET.parse(path).getroot()
    if root.tag != TEI + "TEI" or root.find(TEI + "teiHeader") is None:
        raise ValueError(f"{path}: expected a TEI document and teiHeader")
    refs = References()
    for element in root.iter():
        if ID in element.attrib:
            key = element.get(ID)
            if not key or key in refs.ids:
                raise ValueError(f"{path}: empty or duplicate xml:id {key!r}")
            refs.ids.add(key)
    divisions = root.findall(f"./{TEI}text/{TEI}body//{TEI}div[@type='book'][@n='{book}']")
    if len(divisions) != 1:
        raise ValueError(f"{path}: expected exactly one div type='book' n='{book}'")
    return divisions[0], refs


def transcribe(witness: dict, path: Path, book: int, report: dict) -> References:
    division, refs = parse_book(path, book)
    report["sha256"] = sha256(path)
    report["unsupported"] = sorted({tag(e) for e in division.iter()} - SUPPORTED)
    verses = witness["verses"] = {}
    headings = witness["head"] = []
    page = None
    page_at = {}
    for element in division.iter():
        refs.facs.extend(element.get("facs", "").split())
        if tag(element) == "pb":
            page = element.get("n")
            if page not in witness["sequence"]:
                raise ValueError(f"Unregistered page {page!r} in {path}")
            if element.get(ID):
                refs.pages[element.get(ID)] = page
        if tag(element) == "lb" and element.get(ID):
            refs.line_pages[element.get(ID)] = page
        page_at[element] = page

    for element in division.iter():
        page = page_at[element]
        if tag(element) == "head":
            headings.append(dict(text=plain(element).strip(), rend=element.get("rend", "")))
            key = element.get(ID, f"head:{len(headings)}")
            refs.headings.update({key, f"head:{len(headings)}"})
            refs.lines.extend(physical_lines(element, page, key, "heading"))
        if tag(element) != "l":
            continue
        key = element.get(ID)
        if not key or not element.get("n", "").isdecimal():
            raise ValueError(f"{path}: each verse needs xml:id and a numeric n")
        n = int(element.get("n"))
        if n in verses:
            raise ValueError(f"{path}: duplicate verse {book}.{n}")
        if page is None:
            raise ValueError(f"{key}: missing preceding numbered pb")
        for child in element.iter():
            if child.get(ID):
                refs.verses[child.get(ID)] = n
        refs.lines.extend(physical_lines(element, page, key, "verse", n))
        notes = []
        for i, note in enumerate(element.iterfind(".//{*}note"), 1):
            note_id = note.get(ID, f"{key}/note:{i}")
            refs.verses[note_id] = n
            notes.append(
                dict(
                    id=note_id,
                    text=plain(note),
                    rend=note.get("rend", ""),
                    place=note.get("place"),
                    marker=note.get("n"),
                )
            )
            refs.lines.extend(physical_lines(note, page_at[note], note_id, "note", n))
        pages = [page] + [pb.get("n") for pb in element.iterfind(".//{*}pb")]
        verses[n] = dict(
            n=n,
            id=key,
            rend=element.get("rend", ""),
            notes=notes,
            xml=ET.tostring(element, encoding="unicode"),
            pages=pages,
            tokens=tokenize(element, witness["id"], n, book),
        )
    if not verses:
        raise ValueError(f"{path}: no numbered verses for book {book}")
    report["verses"] = len(verses)
    report["unknown"] = sorted(
        {
            t["text"]
            for v in verses.values()
            for t in v["tokens"]
            if t.get("analysis", {}).get("basis") == "review"
        }
    )
    return refs
