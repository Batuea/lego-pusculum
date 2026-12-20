"""Read PAGE exports and apply reviewed CSV links. Never infer links at build time."""

import csv
import re
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from transcription import References, tag


@dataclass
class PageIndex:
    shapes: dict[tuple[str, str], dict] = field(default_factory=dict)
    text: dict[tuple[str, str], str] = field(default_factory=dict)
    filenames: dict[str, str] = field(default_factory=dict)


def page_files(folder: Path) -> Iterator[tuple[str, ET.Element]]:
    """Read XML and ZIP members in stable order, without extracting the archive."""
    for path in sorted(folder.rglob("*")):
        if any(part.startswith(".") for part in path.relative_to(folder).parts):
            continue
        if path.suffix.lower() == ".xml":
            yield str(path), ET.parse(path).getroot()
        elif path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                for member in sorted(archive.namelist()):
                    if member.lower().endswith(".xml"):
                        yield f"{path}!{member}", ET.fromstring(archive.read(member))


def page_label(witness: dict, image: str) -> str | None:
    """Prefer an explicit filename and never match page 1 inside page 10."""
    names = witness.get("pageImages", {})
    explicit = [p for p, name in names.items() if name == image]
    matches = explicit or [
        p
        for p in witness["sequence"]
        if p not in names and re.search(rf"(?<![^\W_]){re.escape(p)}(?![^\W_])", Path(image).stem)
    ]
    if len(matches) > 1:
        raise ValueError(f"{image}: ambiguous page label {matches}. Set pageImages.")
    return matches[0] if matches else None


def points(element: ET.Element, name: str) -> str:
    child = element.find("{*}" + name)
    return child.get("points", "") if child is not None else ""


def index_pages(witness: dict, src: Path, report: dict) -> PageIndex:
    index = PageIndex()
    pages = witness["pages"] = {}
    report["unusedExports"] = []
    for path, root in page_files(src / witness["pagexml"]):
        page = root.find("{*}Page")
        if page is None:
            continue
        image = Path(page.attrib["imageFilename"]).name
        label = page_label(witness, image)
        relative = str(Path(path).relative_to(src))
        if not label:
            report["unusedExports"].append(relative)
            continue
        if label in pages:
            raise ValueError(f"Multiple PAGE exports for {label}: {relative}")
        image_path = witness["images"] + "/" + image
        if not (src / image_path).is_file():
            raise ValueError(f"Missing image {image_path}")
        width, height = (int(page.attrib[attr]) for attr in ("imageWidth", "imageHeight"))
        if min(width, height) <= 0:
            raise ValueError(f"{path}: invalid image dimensions")
        report["files"].extend([relative, image_path])
        index.filenames[label] = Path(path.split("!")[-1]).name
        pages[label] = dict(image=image_path, width=width, height=height, zones=[])
        for element in page.iter():
            if tag(element) not in {"TextRegion", "TextLine"}:
                continue
            key = (label, element.get("id"))
            if not key[1] or key in index.shapes:
                raise ValueError(f"{path}: missing or duplicate PAGE ID {key[1]!r}")
            index.shapes[key] = dict(
                type=tag(element),
                custom=element.get("custom"),
                baseline=points(element, "Baseline"),
                original=points(element, "Coords"),
            )
            if tag(element) == "TextLine":
                index.text[key] = element.findtext("{*}TextEquiv/{*}Unicode", "")
    missing = set(witness["sequence"]) - pages.keys()
    if missing:
        raise ValueError(f"No PAGE export for {sorted(missing)}. Check sequence and pageImages.")
    witness["pages"] = {p: pages[p] for p in witness["sequence"]}
    report["regions"] = len(index.shapes) - len(index.text)
    return index


def resolve_target(row: dict, refs: References, verses: dict) -> tuple[str, int, str]:
    """Resolve the compact, verse-map and extended CSV formats to one target."""
    key = row.get("tei_key", "")
    role = row.get("role")
    if not role:
        role = "verse"
        if key in refs.headings:
            role = "heading"
        elif "/note:" in key:
            role = "note"
        elif "/initial:" in key:
            role = "initial"
    if role == "heading":
        if not refs.headings or (key and key not in refs.headings):
            raise ValueError(f"Unknown heading {key}")
        return role, 0, "head"
    if role not in {"note", "footnote", "verse", "initial"}:
        raise ValueError(f"Unknown role {role!r}")
    verse_id = row.get("verse_id")
    primary = key.split("/initial:")[0]
    number = row.get("verse") or refs.verses.get(verse_id or primary)
    if not number or int(number) not in verses:
        raise ValueError(f"Unknown verse {number!r} for {verse_id or key}")
    n = int(number)
    verse = verses[n]
    if (verse_id and verse_id != verse["id"]) or (key and refs.verses.get(primary) != n):
        raise ValueError(f"Conflicting TEI identifiers for {verse['id']}: {key}, {verse_id}")
    if role == "verse" and key and key != verse["id"] and key not in refs.line_pages:
        raise ValueError(f"Expected a verse or physical line ID, got {key}")
    if role in {"note", "footnote"}:
        matches = [note["id"] for note in verse["notes"] if not key or note["id"] == key]
        if len(matches) != 1:
            raise ValueError(f"Missing or ambiguous note {key!r} for {verse['id']}")
        return role, n, matches[0]
    return role, n, str(n)


def apply_links(
    witness: dict, refs: References, index: PageIndex, path: Path, report: dict, book: int
) -> None:
    """Apply only explicit links. Malformed evidence is fatal, absent links are reported."""
    verses = witness["verses"]
    linked = set()
    seen = set()
    report.update(alignedLines=0, overrides=[])
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if "page_id" not in (rows.fieldnames or []):
            raise ValueError(f"{path}: missing page_id header")
        for row in rows:
            try:
                if None in row or None in row.values():
                    raise ValueError("CSV row length differs from its header")
                if row.get("book") and int(row["book"]) != book:
                    continue
                if row.get("status"):
                    raise ValueError("A proposal must be reviewed before entering the alignment")
                page_id = row["page_id"]
                page = row.get("folio") or row.get("page")
                if not page:
                    candidates = [p for p, pid in index.shapes if pid == page_id]
                    if len(candidates) != 1:
                        raise ValueError(f"Specify a folio for PAGE ID {page_id!r}")
                    page = candidates[0]
                pair = page, page_id
                if pair not in index.shapes or pair in seen:
                    raise ValueError(f"Unknown or duplicate PAGE link {pair}")
                seen.add(pair)
                if row.get("pb_id") and refs.pages.get(row["pb_id"]) != page:
                    raise ValueError(f"Page break {row['pb_id']} does not identify {page}")
                if row.get("page_xml") and row["page_xml"] != index.filenames[page]:
                    raise ValueError(f"Wrong PAGE file for {page}: {row['page_xml']}")
                role, n, target = resolve_target(row, refs, verses)
                key = row.get("tei_key")
                if key in refs.line_pages and refs.line_pages[key] != page:
                    raise ValueError(
                        f"Physical line {key} is on {refs.line_pages[key]}, not {page}"
                    )
                if role != "heading" and page not in verses[n]["pages"]:
                    raise ValueError(f"Page {page} is outside verse {n}")
                shape = index.shapes[pair]
                override = row.get("highlight_points") or row.get("points")
                polygon = override or shape["original"]
                origin = row.get("highlight_source") or "PAGE"
                if origin != "PAGE" and not override:
                    raise ValueError(f"Missing override coordinates for {page_id}")
                if len(polygon.split()) < 3 or not all(
                    re.fullmatch(r"-?\d+(?:\.\d+)?,-?\d+(?:\.\d+)?", p) for p in polygon.split()
                ):
                    raise ValueError(f"Invalid polygon for {page_id}")
                if origin != "PAGE":
                    report["overrides"].append([page_id, origin])
                if role == "verse":
                    linked.add((n, page))
                report["alignedLines"] += shape["type"] == "TextLine"
                tei = row.get("tei_key") or (verses[n]["id"] if n else "head")
                witness["pages"][page]["zones"].append(
                    dict(
                        **shape,
                        id=page_id,
                        target=target,
                        verse=n,
                        points=polygon,
                        role=role,
                        origin=origin,
                        tei=tei,
                    )
                )
            except (KeyError, ValueError, TypeError) as error:
                raise ValueError(f"{path}:{rows.line_num}: {error}") from error

    # PAGE identifiers are local to a page. An SVG lives in one HTML document.
    used_ids = set()
    for page in witness["sequence"]:
        for zone in witness["pages"][page]["zones"]:
            if zone["id"] in used_ids:
                zone["domId"] = f"{page}-{zone['id']}"
            used_ids.add(zone.get("domId", zone["id"]))

    valid_ids = refs.ids | {pid for _, pid in index.shapes}
    for ref in refs.facs:
        if ref.lstrip("#") not in valid_ids:
            raise ValueError(f"Unknown facs reference: {ref}")
    report["missingMappings"] = [
        [n, p] for n, v in verses.items() for p in v["pages"] if (n, p) not in linked
    ]
