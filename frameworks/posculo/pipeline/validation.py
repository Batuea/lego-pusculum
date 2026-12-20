"""Read-only input checks. No build command writes an accepted digest."""

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[1]
SRC = ROOT / "sources"
OUT = APP / "public/data"
SCHEMA = Path(__file__).parent / "schema/tei_all.rng"


def unique_keys(items: list) -> dict:
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read(name: str):
    return json.loads(
        (APP / "editorial" / name).read_text(encoding="utf-8"), object_pairs_hook=unique_keys
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_sources() -> None:
    """Check all four source trees, including new files awaiting acceptance."""
    expected = {}
    for base, manifest in [
        (APP, APP / "app/tests/original.sha256"),
        (ROOT, APP / "editorial/auxiliary.sha256"),
    ]:
        for row in manifest.read_text(encoding="utf-8").splitlines():
            digest, name = row.split(maxsplit=1)
            path = (base / name).resolve()
            if path in expected or not path.is_relative_to(SRC):
                raise ValueError(f"Invalid or duplicate checksum path: {name}")
            expected[path] = digest
    actual = {
        p
        for p in SRC.rglob("*")
        if p.is_file() and not any(part.startswith(".") for part in p.relative_to(SRC).parts)
    }
    errors = [f"Unrecorded source: {p}" for p in sorted(actual - expected.keys())]
    for path, digest in expected.items():
        if not path.is_file() or sha256(path) != digest:
            errors.append(f"Missing or changed source: {path}")
    if errors:
        raise ValueError("\n".join(errors) + "\nReview the source changes against the evidence.")


def validate_schema(paths: list[Path], schema: Path = SCHEMA) -> None:
    """Validate locally against the pinned TEI P5 RELAX NG grammar."""
    if not shutil.which("xmllint"):
        raise ValueError("Install xmllint (libxml2) to validate TEI offline.")
    check = subprocess.run(
        ["xmllint", "--nonet", "--noout", "--relaxng", schema, *paths],
        capture_output=True,
        text=True,
        check=False,
    )
    if check.returncode:
        raise ValueError(f"TEI schema validation failed:\n{check.stderr.strip()}")


def validate_registry(config: dict, registry: list[dict]) -> None:
    if type(config["book"]) is not int or config["book"] < 1 or not config["label"]:
        raise ValueError("Set a positive numeric book and its display label in edition.json")
    if not registry:
        raise ValueError("The witness registry is empty")
    ids = set()
    for entry in registry:
        key = entry.get("id", "")
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*", key) or key in ids:
            raise ValueError(f"Missing, invalid or duplicate witness ID: {key!r}")
        ids.add(key)
        for field in ("label", "category", "tei", "images", "pagexml", "alignment", "sequence"):
            if not entry.get(field):
                raise ValueError(f"{key}: missing {field}")
        for field in ("tei", "images", "pagexml", "alignment"):
            path = Path(entry[field])
            if path.is_absolute() or ".." in path.parts or path.parts[0] != field:
                raise ValueError(f"{key}: expected a relative {field}/ path")
        sequence = entry["sequence"]
        if (
            not isinstance(sequence, list)
            or not all(isinstance(p, str) and p for p in sequence)
            or len(sequence) != len(set(sequence))
        ):
            raise ValueError(f"{key}: sequence must contain distinct page labels")
        images = entry.get("pageImages", {})
        if not isinstance(images, dict) or set(images) - set(sequence):
            raise ValueError(f"{key}: pageImages keys must occur in sequence")
        excluded = entry.get("untranscribed", [])
        if not isinstance(excluded, list) or not all(type(n) is int for n in excluded):
            raise ValueError(f"{key}: untranscribed must be a list of integer verse numbers")
