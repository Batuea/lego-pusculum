"""Prepare, check or preview GitHub Pages locally. No Git operations."""

import argparse
import base64
import functools
import http.server
import json
import os
import re
import shutil
import signal
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from frameworks.posculo.pipeline.validation import APP, OUT, ROOT, SRC, sha256, verify_sources

SITE = ROOT / "docs"
OFFLINE = APP / "offline"
PROJECT_PAGES = {"it-progetto.html", "en-progetto.html"}
LOCAL_LINK = re.compile(r'((?:href|src)=")(?:\.\./public/|\.\./\.\./\.\./sources/)?([^"]+)"')


class PageLinks(HTMLParser):
    """Check links in actual HTML attributes, without interpreting script contents."""

    def __init__(self) -> None:
        super().__init__()
        self.links = []
        self.downloads = []
        self.ids = set()

    def handle_starttag(self, tag: str, attrs: list) -> None:
        attributes = dict(attrs)
        if "id" in attributes:
            if attributes["id"] in self.ids:
                raise ValueError(f"Duplicate HTML identifier {attributes['id']}")
            self.ids.add(attributes["id"])
        for name in ("src", "href"):
            if name in attributes:
                self.links.append(attributes[name])
        if "download" in attributes:
            self.downloads.append(attributes)


def check_site(site: Path, edition: dict) -> None:
    witnesses = edition["witnesses"]
    projects = PROJECT_PAGES.copy()
    for page in sorted(site.glob("*.html")):
        parser = PageLinks()
        parser.feed(page.read_text(encoding="utf-8"))
        for link in parser.links:
            url = urlsplit(link)
            if url.scheme in {"https", "data"}:
                continue
            if not url.path and url.fragment in parser.ids:
                continue
            asset = (site / unquote(url.path)).resolve()
            if (
                url.netloc
                or url.scheme
                or url.path.startswith("/")
                or not asset.is_relative_to(site.resolve())
                or not asset.is_file()
            ):
                raise ValueError(f"{page.name}: broken or non-relative link {link!r}")
        if page.name not in projects:
            if parser.downloads:
                raise ValueError(f"{page.name}: TEI downloads belong on the Project page only")
            continue
        projects.remove(page.name)
        seen = set()
        for link in parser.downloads:
            key = link.get("data-witness")
            if key not in witnesses or key in seen:
                raise ValueError(f"{page.name}: unknown or repeated TEI download for {key}")
            seen.add(key)
            tei = witnesses[key]["tei"]
            original = (SRC / tei).read_bytes()
            if (
                link["href"] != tei
                or link["download"] != Path(tei).name
                or witnesses[key]["label"] not in link.get("aria-label", "")
                or (site / tei).read_bytes() != original
                or base64.b64decode(link["data-xml"], validate=True) != original
            ):
                raise ValueError(f"{page.name}: TEI download differs from {tei}")
        if seen != witnesses.keys():
            raise ValueError(f"{page.name}: missing TEI downloads for {sorted(witnesses.keys() - seen)}")
    if projects:
        raise ValueError(f"Missing Project pages: {sorted(projects)}. Run npm run update.")


def versioned_links(site: Path, offline: Path) -> dict[str, str]:
    """Refresh cached Project pages and assets without renaming public files."""
    # Hash the export before rewriting links. The two language versions link to
    # one another, so hashing the final HTML would make their versions circular.
    versions = {name: sha256(offline / name)[:12] for name in PROJECT_PAGES}
    for pattern in ("css/*.css", "js/*.js", "data/*.js"):
        for asset in site.glob(pattern):
            versions[asset.relative_to(site).as_posix()] = sha256(asset)[:12]
    return {name: f"{name}?v={digest}" for name, digest in versions.items()}


def prepare(site: Path) -> None:
    """Stage a self-contained snapshot using only the current export manifest."""
    verify_sources()
    edition = json.loads((OUT / "edition.json").read_text(encoding="utf-8"))
    pages = json.loads((OFFLINE / "pages.json").read_text(encoding="utf-8"))
    if "index.html" not in pages or len(set(pages)) != len(pages):
        raise ValueError("Invalid offline page list. Run npm run export.")
    site.mkdir(exist_ok=True)
    (site / ".nojekyll").write_bytes(b"\n")
    for folder in ("css", "js"):
        shutil.copytree(APP / "public" / folder, site / folder, ignore=shutil.ignore_patterns(".*"))
    (site / "data").mkdir()
    shutil.copyfile(OUT / "edition.js", site / "data/edition.js")
    for witness in edition["witnesses"].values():
        for name in [witness["tei"], *(p["image"] for p in witness["pages"].values())]:
            destination = site / name
            destination.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(SRC / name, destination)
    links = versioned_links(site, OFFLINE)

    def local_link(match: re.Match) -> str:
        prefix, name = match.groups()
        return prefix + links.get(name, name) + '"'

    for name in pages:
        if Path(name).name != name or not name.endswith(".html"):
            raise ValueError(f"Invalid offline page name: {name}")
        html = (OFFLINE / name).read_text(encoding="utf-8")
        html = LOCAL_LINK.sub(local_link, html)
        (site / name).write_text(html, encoding="utf-8")
    check_site(site, edition)


def preview(site: Path) -> None:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
    with http.server.ThreadingHTTPServer(
        ("127.0.0.1", int(os.getenv("PORT", "8000"))), handler
    ) as server:
        print(f"Preview http://127.0.0.1:{server.server_port}/ (Ctrl-C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            # npm can forward the terminal interrupt again during temporary cleanup.
            signal.signal(signal.SIGINT, signal.SIG_IGN)


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--preview", action="store_true", help="serve a temporary snapshot")
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        stage = Path(directory)
        prepare(stage)
        if args.preview:
            preview(stage)
        else:
            # Leave unrelated files alone. Report obsolete files before changing docs.
            extras = [
                str(p.relative_to(SITE))
                for p in SITE.rglob("*")
                if p.is_file()
                and not p.name.startswith(".")
                and not (stage / p.relative_to(SITE)).exists()
            ]
            if extras:
                raise ValueError(
                    f"Review obsolete files in docs/ before publishing: {sorted(extras)}"
                )
            shutil.copytree(stage, SITE, dirs_exist_ok=True)
            print(f"Prepared {SITE} locally.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Publication failed: {error}")
