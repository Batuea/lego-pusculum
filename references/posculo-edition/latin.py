"""Passage-specific Latin reading aid. All glosses are local, Logeion is a link.

python3 latin.py commentus "Crimina commentus fidei"
python3 latin.py --tei sources/tei/*.xml
"""

import argparse
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

import reading

HERE = Path(__file__).parent
Lexicon = dict[str, list[tuple[str, str, list[str]]]]


def norm(text: str) -> str:
    text = unicodedata.normalize("NFD", text.casefold()).replace("æ", "ae").replace("œ", "oe")
    return "".join(char for char in text if char.isalpha() or char == "&")


def url(lemma: str) -> str:
    return "https://logeion.uchicago.edu/" + quote(lemma, safe="")


def load_lexicon(*paths: Path) -> Lexicon:
    """Keep row and sense order as the tie-break for equal cue counts."""
    index: Lexicon = {}
    for path in paths:
        for number, row in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not row.strip() or row.startswith("#"):
                continue
            fields = row.split("\t")
            if len(fields) != 4 or not all(fields):
                raise ValueError(f"{path}:{number}: expected four tab-separated fields")
            forms, lemma, grammar, senses = fields
            for form in forms.split():
                index.setdefault(norm(form), []).append((lemma, grammar, senses.split("|")))
    return index


def fold(word: str) -> str:
    return word.replace("v", "u").replace("j", "i")


extra = HERE / "latin.lexicon.tsv"
index = load_lexicon(HERE / "glossary.tsv", *([extra] if extra.exists() else []))
aliases = {fold(key): key for key in index}
review = {fold(norm(word)) for word in (HERE / "review.txt").read_text(encoding="utf-8").split()}


def lookup(word: str) -> tuple[str | None, str | None]:
    for stem, suffix in [(word, None), (word.removesuffix("que"), "que")]:
        key = stem if stem in index else aliases.get(fold(stem))
        if key:
            return key, suffix
    return None, None


def analyze(form: str, context: str = "") -> dict:
    """Rank candidates by exact cues in the verse. A review flag overrides rank."""
    word = norm(form)
    cues = {norm(text) for text in re.findall(r"[^\W\d_]+|&", context)}
    key, enclitic = lookup(word)
    options = []
    for lemma, grammar, senses in index.get(key, []):
        for sense in senses:
            meaning, _, trigger = sense.partition("@")
            evidence = sorted(cues.intersection(trigger.split(",")))
            options.append(
                dict(
                    lemma=lemma,
                    morphology=grammar,
                    meaning=meaning,
                    matched_cues=evidence,
                    logeion=url(lemma),
                )
            )
    options.sort(key=lambda option: -len(option["matched_cues"]))
    best = options[0] if options else None
    # A spelling alias or an enclitic must never clear a flag on the base entry.
    uncertain = not best or fold(word) in review or fold(key) in review
    basis = "review"
    if not uncertain:
        basis = "context cue" if best["matched_cues"] else "glossary order"
    return dict(
        surface=form,
        lookup=key,
        enclitic=enclitic,
        enclitic_meaning="and" if enclitic else None,
        suggested_meaning=None if uncertain else best["meaning"],
        lemma=best["lemma"] if best else None,
        logeion=best["logeion"] if best else url(word),
        basis=basis,
        candidates=options,
    )


def annotate(tokens: list[dict]) -> None:
    context = "".join(token["space"] + token["text"] for token in tokens)
    for token in tokens:
        if token["kind"] == "word":
            token["analysis"] = analyze(token["text"], context)


def parse_tei(path: str | Path) -> list[dict]:
    verses = []
    for line in ET.parse(path).findall(".//{*}body//{*}l"):
        tokens = reading.tokens(line)
        annotate(tokens)
        verses.append(
            dict(
                id=line.get(reading.ID),
                verse=line.get("n"),
                tokens=[t["analysis"] for t in tokens if "analysis" in t],
            )
        )
    return verses


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tei", nargs="+")
    cli.add_argument("word", nargs="?", default="commentus")
    cli.add_argument("context", nargs="?", default="")
    args = cli.parse_args()
    result = (
        {path: parse_tei(path) for path in args.tei}
        if args.tei
        else analyze(args.word, args.context)
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
