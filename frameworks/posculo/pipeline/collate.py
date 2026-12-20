"""Progressive global alignment of transcribed verses, with explicit review anchors."""

import hashlib
import json
import re
from collections import defaultdict
from collections.abc import Iterator

from validation import read

Column = dict[str, list[dict]]
FOLD = str.maketrans({"v": "u", "j": "i", "æ": "ae", "œ": "oe", "&": "et", "ſ": "s"})


def fold(text: str) -> str:
    """A comparison key only. Never substitute this string into the reading."""
    return text.casefold().translate(FOLD)


def score(left: dict, right: dict) -> int:
    if left["kind"] != right["kind"]:
        return -6
    first, second = fold(left["text"]), fold(right["text"])
    if first == second:
        return 6
    return 1 if first[:3] == second[:3] else -1


def joined(columns: list[Column], tokens: list[dict]) -> bool:
    """Require the complete split/join to be attested by one witness."""
    new = fold("".join(token["text"] for token in tokens))
    for source in columns[-1]:
        if all(source in column for column in columns):
            old = "".join(t["text"] for column in columns for t in column[source])
            if old.isalpha() and fold(old) == new:
                return True
    return False


def align(columns: list[Column], source: str, tokens: list[dict]) -> list[Column]:
    """Align the next sequence against the profile and trace the best path back."""
    # Each cell holds (score, number of exact word matches) and the winning step.
    # Comparing both values prevents a comma winning a tie with 'fidei' in II.22.
    table = {(0, 0): ((0, 0), (0, 0))}
    for i in range(len(columns) + 1):
        for j in range(len(tokens) + 1):
            if not (i or j):
                continue
            choices = []

            def offer(rows: int, words: int, weight: int, exact: bool = False) -> None:
                total, matches = table[i - rows, j - words][0]
                choices.append(((total + weight, matches + int(exact)), (rows, words)))

            if i and j:
                token = tokens[j - 1]
                weight = max(
                    score(other, token) for group in columns[i - 1].values() for other in group
                )
                offer(1, 1, weight, weight == 6 and token["kind"] == "word")
                for rows, words in ((1, 2), (2, 1), (1, 3), (3, 1)):
                    if (
                        i >= rows
                        and j >= words
                        and joined(columns[i - rows : i], tokens[j - words : j])
                    ):
                        offer(rows, words, 7)
            if i:
                offer(1, 0, -2)
            if j:
                offer(0, 1, -2)
            # max retains the first move offered on a complete tie.
            table[i, j] = max(choices, key=lambda choice: choice[0])

    result = []
    i, j = len(columns), len(tokens)
    while i or j:
        rows, words = table[i, j][1]
        column = defaultdict(list)
        for previous in columns[i - rows : i]:
            for witness, group in previous.items():
                column[witness].extend(group)
        if words:
            column[source] = tokens[j - words : j]
        result.append(dict(column))
        i -= rows
        j -= words
    return result[::-1]


def automatic(lines: Column) -> list[Column]:
    """Use a reproducible order of strings, independent of registry and sigla."""

    def sequence(source: str) -> tuple:
        return tuple((t["kind"], fold(t["text"]), t["text"]) for t in lines[source])

    columns = []
    for source in sorted(lines, key=lambda key: (sequence(key), key)):
        columns = align(columns, source, lines[source])
    return columns


def manual_columns(lines: Column, counts: list[dict]) -> list[Column]:
    """A manual plan must consume each witness exactly once, in order."""
    offsets = defaultdict(int)
    columns = []
    for row in counts:
        column = {}
        for source, count in row.items():
            if source not in lines or type(count) is not int or count < 0:
                raise ValueError(f"Invalid manual alignment count: {row}")
            if count:
                start = offsets[source]
                offsets[source] += count
                column[source] = lines[source][start : offsets[source]]
        if not column:
            raise ValueError("Empty column in manual alignment")
        columns.append(column)
    if any(offsets[key] != len(tokens) for key, tokens in lines.items()):
        raise ValueError("Manual alignment does not consume exactly the transcribed tokens")
    return columns


def group_readings(column: Column, sources: list[str]) -> list[dict]:
    """Only sources transcribed at this verse may have a gap in this column."""
    readings = {}
    for source in sources:
        group = column.get(source, [])
        text = "".join((t["space"] if i else "") + t["text"] for i, t in enumerate(group))
        marks = [t["abbr"] for t in group if t["abbr"]]
        state = "present" if group else "omission"
        if any(t["kind"] == "gap" for t in group):
            state = "illegible"
        space = group[0]["space"] if group and group[0]["kind"] == "word" else ""
        key = (text, tuple(map(tuple, marks)), state, space)
        reading = readings.setdefault(
            key, dict(text=text, abbr=marks, state=state, space=space, support={})
        )
        reading["support"][source] = [t["id"] for t in group]
    return list(readings.values())


def category(column: Column, readings: list[dict]) -> str:
    """Mechanical display filters. 'text' is the residual comparison bucket."""
    forms = {r["text"] for r in readings}
    if all(t["kind"] == "punct" for group in column.values() for t in group):
        return "punct"
    if len(forms) == 1:
        return "abbr" if any(r["abbr"] != readings[0]["abbr"] for r in readings) else "space"
    if len({s.lower() for s in forms}) == 1:
        return "case"
    if len({fold(s) for s in forms}) == 1:
        return "graphic"
    if len({re.sub("ae|oe", "e", fold(s)) for s in forms}) == 1:
        return "orth"
    return "text"


def fingerprint(value: object) -> str:
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def require_anchor(review: dict, key: str, expected: str) -> None:
    if review.get("anchors", {}).get(key) != expected:
        raise ValueError(
            f"Stale or missing review anchor for {key}. Recheck witnesses and readings."
        )


def collate(
    n: int,
    lines: Column,
    review: dict,
    *,
    book: int | None = None,
    display_order: list[str] | None = None,
    anchors: dict | None = None,
    context: dict | None = None,
) -> Iterator[dict]:
    """Attach locus IDs to tokens. Editorial decisions require matching evidence."""
    if book is None:
        book = read("edition.json")["book"]
    verse = f"b{book}-v{n:03}"
    lines = {key: tokens for key, tokens in lines.items() if tokens}
    for tokens in lines.values():
        for token in tokens:
            token.pop("locus", None)
    # Bind even unchanged forms to their witness, exact location and neighbours.
    evidence = {
        key: [{k: v for k, v in t.items() if k != "analysis"} for t in tokens]
        for key, tokens in lines.items()
    }
    signature = fingerprint([verse, evidence, context])
    if anchors is not None:
        anchors[verse] = signature
    plans = review["alignments"]
    plan_key = verse if verse in plans else str(n)
    if plan_key in plans:
        require_anchor(review, verse, signature)
        columns = manual_columns(lines, plans[plan_key])
    else:
        columns = automatic(lines)

    sources = [s for s in (display_order or sorted(lines)) if s in lines]
    for i, column in enumerate(columns, 1):
        readings = group_readings(column, sources)
        if len(readings) < 2:
            continue
        pid = f"{verse}-c{i:02}"
        support = {s: [t["id"] for t in tokens] for s, tokens in column.items()}
        anchor = fingerprint([signature, pid, support])
        if anchors is not None:
            anchors[pid] = anchor
        edit = review["loci"].get(pid, {})
        if pid in review["loci"]:
            require_anchor(review, pid, anchor)
            if edit.get("forms") != sorted({r["text"] for r in readings}):
                raise ValueError(f"Stale editorial review {pid}")
        for tokens in column.values():
            for token in tokens:
                token["locus"] = pid
        yield dict(
            id=pid,
            verse=n,
            category=edit.get("category", category(column, readings)),
            status=edit.get("status", "unreviewed"),
            readings=readings,
        )
