"""List possible TEI–PAGE correspondences on stdout. Never write a source CSV."""

import argparse
import csv
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from collections.abc import Iterator

from pages import PageIndex, apply_links, index_pages
from transcription import transcribe
from validation import SRC, read, validate_registry


def normalized(text: str) -> str:
    return " ".join(text.casefold().split())


def unlinked(lines: list[dict], pages: dict) -> Iterator[dict]:
    """Reserve reviewed lines first, including notes, split headings and overrides."""
    used = Counter()
    for page, data in pages.items():
        for zone in data["zones"]:
            if zone["role"] == "initial":
                continue
            if zone["role"] == "heading":
                key = "head" if zone["tei"] == "head" else zone["tei"]
            elif zone["role"] in ("note", "footnote"):
                key = zone["target"]
            else:
                key = zone["tei"]
            used[page, key] += 1
    for line in lines:
        key = line["folio"], line["tei_key"]
        if line["role"] == "heading" and not used[key]:
            key = line["folio"], "head"
        if used[key]:
            used[key] -= 1
        else:
            yield line


def proposals(lines: list[dict], pages: dict, index: PageIndex) -> Iterator[dict]:
    """Exact text gives a candidate, never approval. Order alone is weak evidence."""
    taken = {(page, zone["id"]) for page, data in pages.items() for zone in data["zones"]}
    remaining = list(unlinked(lines, pages))
    for page in pages:
        segments = [line for line in remaining if line["folio"] == page]
        available = {
            pid: text
            for (label, pid), text in index.text.items()
            if label == page and (page, pid) not in taken
        }
        counts = Counter(normalized(line["text"]) for line in segments)
        for i, line in enumerate(segments):
            text = normalized(line["text"])
            matches = [pid for pid, candidate in available.items() if normalized(candidate) == text]
            if len(matches) == 1 and counts[text] == 1:
                reason = "unique text"
            elif matches:
                reason = "repeated text"
            elif len(available) == len(segments) and not any(available.values()):
                matches = [list(available)[i]]
                reason = "XML order only"
            else:
                reason = "no reliable match"
            yield dict(
                **line,
                page_id=matches[0] if reason in {"unique text", "XML order only"} else "",
                candidates=" ".join(matches or available),
                status="review",
                reason=reason,
            )


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("witness")
    args = cli.parse_args()
    config = read("edition.json")
    registry = read(config["registry"])
    validate_registry(config, registry)
    witness = next((w for w in registry if w["id"] == args.witness), None)
    if not witness:
        cli.error(f"Unknown witness {args.witness}")
    report = {"files": []}
    refs = transcribe(witness, SRC / witness["tei"], config["book"], report)
    index = index_pages(witness, SRC, report)
    alignment = SRC / witness["alignment"]
    if alignment.exists():
        apply_links(witness, refs, index, alignment, report, config["book"])
    writer = csv.DictWriter(
        sys.stdout,
        fieldnames=[
            "tei_key",
            "page_id",
            "folio",
            "verse",
            "role",
            "part",
            "text",
            "candidates",
            "status",
            "reason",
        ],
    )
    writer.writeheader()
    writer.writerows(proposals(refs.lines, witness["pages"], index))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, ET.ParseError, zipfile.BadZipFile) as exc:
        sys.exit(f"Cannot propose alignments: {exc}")
