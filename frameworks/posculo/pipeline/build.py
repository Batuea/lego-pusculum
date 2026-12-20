"""Compile one configured book from verified sources and explicit editorial decisions."""

import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from collate import collate, require_anchor
from pages import apply_links, index_pages
from propose import unlinked
from transcription import transcribe
from validation import (
    OUT,
    SRC,
    read,
    validate_registry,
    validate_schema,
    verify_sources,
)


def build(entry: dict, book: int, src: Path = SRC) -> tuple[dict, dict]:
    """Resolve one witness. A failure must never remove a witness from the collation."""
    witness = entry.copy()
    report = dict(
        files=[witness["tei"], witness["alignment"]],
        duplicates=[],
        unresolved=[],
        missing=[],
        mismatches=[],
    )
    refs = transcribe(witness, src / witness["tei"], book, report)
    index = index_pages(witness, src, report)
    apply_links(witness, refs, index, src / witness["alignment"], report, book)
    report["unlinkedSegments"] = list(unlinked(refs.lines, witness["pages"]))
    return witness, report


def verse_ranges(numbers: list[int]) -> str:
    """Summarise the union without implying coverage of gaps in the sequence."""
    groups = []
    for number in numbers:
        if not groups or groups[-1][-1] + 1 != number:
            groups.append([])
        groups[-1].append(number)
    return ", ".join(
        str(group[0]) if len(group) == 1 else f"{group[0]}–{group[-1]}" for group in groups
    )


def compare(witnesses: dict, book: int, review: dict, report: dict) -> tuple[dict, list[int]]:
    available = {}
    for key, witness in witnesses.items():
        excluded = set(witness.get("untranscribed", []))
        # A placeholder made entirely of gaps provides no basis for inferring
        # individual word omissions against the other witnesses.
        available[key] = {
            n
            for n, verse in witness["verses"].items()
            if n not in excluded and any(t["kind"] != "gap" for t in verse["tokens"])
        }
    numbers = sorted(set.union(*available.values()))
    if not numbers:
        raise ValueError("No transcribed verses available")
    for key, coverage in available.items():
        report[key]["missingVerses"] = sorted(set(numbers) - coverage)

    plans = review["alignments"]
    valid_plans = set()
    anchors = report["anchors"] = {}
    places = {}
    for number in numbers:
        verse_key = f"b{book}-v{number:03}"
        if str(number) in plans and verse_key in plans:
            raise ValueError(f"Duplicate alignment plans for {verse_key}")
        valid_plans.update((str(number), verse_key))
        verses = {
            key: w["verses"][number] for key, w in witnesses.items() if number in available[key]
        }
        lines = {key: verse["tokens"] for key, verse in verses.items()}
        context = {key: verse["xml"] for key, verse in verses.items()}
        for place in collate(
            number,
            lines,
            review,
            book=book,
            display_order=list(witnesses),
            anchors=anchors,
            context=context,
        ):
            places[place["id"]] = place
    stale = (plans.keys() - valid_plans) | (review["loci"].keys() - places.keys())
    for link in review["links"]:
        for pid in link["ids"]:
            if pid not in places:
                stale.add(pid)
            else:
                require_anchor(review, pid, anchors[pid])
    if stale:
        raise ValueError(f"Stale editorial decisions: {sorted(stale)}")
    report["stale"] = []
    report["unreviewed"] = [pid for pid, p in places.items() if p["status"] == "unreviewed"]
    report["conflicts"] = {pid: [r["text"] for r in p["readings"]] for pid, p in places.items()}
    return places, numbers


def compile_edition(
    config: dict, registry: list[dict], review: dict, src: Path = SRC
) -> tuple[dict, dict]:
    validate_registry(config, registry)
    validate_schema(sorted({src / w["tei"] for w in registry}))
    witnesses, report = {}, {}
    for entry in registry:
        key = entry["id"]
        try:
            witnesses[key], report[key] = build(entry, config["book"], src)
        except (ValueError, OSError, ET.ParseError, KeyError, zipfile.BadZipFile) as error:
            raise ValueError(f"{key}: {error}") from error
    places, numbers = compare(witnesses, config["book"], review, report)
    edition = dict(
        book=config["book"],
        label=config["label"],
        coverage=verse_ranges(numbers),
        witnesses=witnesses,
        places=places,
        links=review["links"],
        equivalences=review["equivalences"],
    )
    report["warnings"] = [
        f"{key}: {field} ({len(report[key][field])})"
        for key in witnesses
        for field in (
            "unknown",
            "missingVerses",
            "missingMappings",
            "unlinkedSegments",
            "unsupported",
            "unusedExports",
        )
        if report[key][field]
    ]
    return edition, report


def main() -> None:
    verify_sources()
    config = read("edition.json")
    edition, report = compile_edition(config, read(config["registry"]), read(config["review"]))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, value in [("validation", report), ("edition", edition)]:
        (OUT / f"{name}.json").write_text(
            json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    # A classic script loads from file:// as well as over HTTP. One copy serves
    # every witness and language, without a fetch or a server-side API.
    payload = json.dumps(edition, ensure_ascii=False, separators=(",", ":"))
    (OUT / "edition.js").write_text(f"window.posculoEdition = {payload};\n", encoding="utf-8")
    print(
        f"Book {edition['label']}, {edition['coverage']}: {len(edition['witnesses'])} witnesses, "
        f"{len(edition['places'])} loci, {len(report['unreviewed'])} awaiting review."
    )
    for warning in report["warnings"]:
        print(f"REVIEW {warning} — see public/data/validation.json")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Build failed: {error}")
