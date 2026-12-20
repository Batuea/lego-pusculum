"""The TEI reading shared by the standalone glossary and the edition builder."""

import re
from collections.abc import Iterator
from xml.etree.ElementTree import Element

ID = "{http://www.w3.org/XML/1998/namespace}id"
PREFERENCE = ("expan", "orig", "sic", "lem", "abbr", "reg", "corr", "rdg")
STYLED = {"hi", "add", "unclear", "abbr", "ex", "expan"}
WORD = re.compile(r"[^\W\d_]+(?:[-‐¬]?\u0000[^\W\d_]+)*|[^\s\u0000]")


def tag(element: Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def events(element: Element, style: str = "") -> Iterator[tuple[str | Element, str]]:
    """Yield text with its inherited styles, and actual physical break elements.

    The caller owns a child's tail. This preserves the text after a suppressed
    note or alternative without counting that alternative a second time.
    """
    name = tag(element)
    if name in {"note", "fw", "del", "head"} or (
        name == "ref" and element.get("type") == "footnote"
    ):
        return
    if name in {"choice", "app"}:
        for preferred in PREFERENCE:
            child = element.find("{*}" + preferred)
            if child is not None:
                yield from events(child, style)
                return
        raise ValueError(f"No supported alternative in <{name}>")
    if name in {"pb", "lb"}:
        yield element, style
    if name == "gap":
        yield "□", style
    if name in STYLED:
        style = f"{style} {name} {element.get('rend', '')}".strip()
    if element.text:
        yield element.text, style
    for child in element:
        yield from events(child, style)
        if child.tail:
            yield child.tail, style


def tokens(line: Element) -> list[dict]:
    """Retain punctuation, spacing and style offsets in the displayed spelling."""
    chars = []
    for value, style in events(line):
        if isinstance(value, str):
            text = re.sub(r"\s*\n\s*", " ", value)
        else:
            # NUL cannot occur in XML. A non-breaking boundary is not a glyph.
            text = "\0" if value.get("break") == "no" else "\n"
        chars.extend((char, style) for char in text)
    raw = "".join(char for char, _ in chars)
    result = []
    end = 0
    for match in WORD.finditer(raw):
        prefix = raw[end : match.start()].replace("\0", "")
        end = match.end()
        text = match[0].replace("\0", "")
        kind = "word" if text[0].isalpha() or text == "&" else "punct"
        styles = [style for char, style in chars[match.start() : end] if char != "\0"]
        abbr = [
            i
            for i, style in enumerate(styles)
            if {"ex", "abbr", "expan"}.intersection(style.split())
        ]
        result.append(
            dict(
                text=text,
                kind="gap" if text == "□" else kind,
                abbr=abbr,
                styles=styles,
                br="\n" in prefix and bool(result),
                space=(" " if "\n" in prefix else prefix) if result else "",
            )
        )
    return result
