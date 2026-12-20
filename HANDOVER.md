# Verification and handover

This handover covers the local branch `codex/edition-maintenance`, based on `174ca405ccdf8305a879fe07b5eb69be4adfcad2`. The branch started from a clean checkout. The changes are uncommitted. No remote publication was attempted.

## What to show at a presentation

> The TEI records the transcription. PAGE records the position of each line on an image. The CSV tells the reader which parts belong together. When I select a verse the browser highlights the polygons already linked to it. When I select a variant I see a different kind of connection. The software has compared sequences of words and punctuation across witnesses and proposed a correspondence. I can check that proposal against the transcription and the facsimile before deciding what it means.

Try II.22 first. Switch from Bergamo’s *commentus* to Berlin’s *commentans*. Enable punctuation and point out the commas around *fidei*. On Bergantini II.10, show how one metrical verse can highlight parts of two pages. For a third example, open the analysis of *uexi* in Bergamo II.16. The glossary supplies a candidate and the reader asks for review.

## Verification record

| Check | Observation |
| --- | --- |
| Starting version | Five Python and four Node tests passed. The original DOM scenarios also passed at 390 and 1100 pixels. A fresh data build reproduced the previous edition JSON. |
| Source integrity | All 27 baseline SHA-256 checks matched after the work. These cover four TEI files, seven images, seven PAGE exports, four CSVs, both locale files, the registry, the review file and the original TEI checksum list. |
| Structure | All four TEI files passed the local P5 4.11.0 RELAX NG schema. An invalid synthetic header failed as expected. |
| Edition comparison | All 720 tokens retained their IDs and readings. The 58 loci, categories, support, notes, image geometry, 142 CSV links including 139 line links, and five Berlin overrides matched the original data. |
| II.22 investigation | The original code produced two alignments across 24 orders. The six Berlin-first runs split *fidei*. The revised code produced the same correspondences in all 576 verse/order combinations. The current apparatus remains unchanged. |
| Glossary | All 154 original rows matched field by field, including senses and cues in order. Only the suggestion and review basis for *uexi* changed in existing witness data. |
| Main suite | 19 Python tests, seven Node tests and DOM scenarios at 390 and 1100 pixels. Synthetic cases include Book III, five witnesses, discontinuous coverage, a gap-only verse, XML and ZIP input, conflicting links and stale reviews. |
| Browser | Chromium passed the existing comparison, navigation, zoom, popup and highlight scenarios at 390 and 1280 pixels in light and dark modes. All eight links on the English and Italian Project pages downloaded the original bytes from disk and under a locally served `/lego-pusculum/` prefix. The other 20 pages had no downloads. Keyboard activation worked. |
| Screenshots | Six representative pages or verse positions × two widths × two colour schemes. All 24 comparisons matched the original home, translation, reading and comparison views, including II.10 and II.22. Both Project pages were checked separately at the same widths in light and dark mode. |
| Publication | The preview served all 39 snapshot files byte for byte. A separate copy without the generated folders, installed from the lockfile, reproduced the data and the entire Pages tree using Python 3.11 alongside the main Python 3.14 build. All 22 HTML pages loaded under the simulated Pages prefix. |
| Size | The original HTML pages totalled 8,757,460 bytes. The new pages plus the shared edition script total 1,457,353 bytes. These counts exclude images, styles, other scripts and the downloadable XML files. |

The tests used Node.js 24.11.1, npm 11.6.2 and `xmllint` with libxml2 2.9.13. The browser comparison used the installed Chromium headless shell. Remote GitHub Pages, other browser engines and assistive technologies were not directly tested.

### Source evidence

The four accepted TEI digests remain in [original.sha256](frameworks/posculo/app/tests/original.sha256). The other 18 digests from the original source tree are recorded in [auxiliary.sha256](frameworks/posculo/editorial/auxiliary.sha256). These additional baseline values document the five supporting files checked during the refactor.

```text
64a4497e5f87b6e051766e0a7e78544395d51967a55d173611ff78b0ae6eaf26  frameworks/posculo/app/locales/en.json
b20ff907abfdf2c48941821508359cc4d88140f8eec2dc9d1ba4479754e8c3a9  frameworks/posculo/app/locales/it.json
47994802cfc72e9018893f1cbcfbfecd558bcb1750d2de7dcd6a5540c7a39efc  frameworks/posculo/app/tests/original.sha256
0b799fd55d112fb037aaae67cb1621e7d26e272709cf4a476a363c77f6ddbf84  frameworks/posculo/editorial/review.json
3ac6476880dabef9fd02299e79a737fe67d59972a27e1796143fffbfec7b13d1  frameworks/posculo/editorial/sources.json
```

The schema and accompanying TEI Consortium licence were copied from the local oXygen TEI distribution. The schema digest is `ecc49f00c37f490b5df716b672e3dba635eb1e49ccd88fb969859498df42c084`. The installation was left untouched.

## What changed and where to look

- **Compilation** separates file integrity, TEI reading, PAGE indexing, CSV application, collation and report generation. The original links and registry remain authoritative. New identifiers, pages and partial coverage come from the inputs.
- **Review** distinguishes hard failures from matters requiring examination. A changed form, context, token or witness assignment can invalidate a stored review. The [maintenance guide](MAINTENANCE.md) explains how to inspect a stale decision.
- **Lexical data** lives in a tab-separated glossary and an uncertainty list. The standalone command and the site share tokenisation.
- **Reader** uses a shared data script. Page names, navigation and existing token and locus IDs remain the same. A heading’s SVG fallback now targets the heading instead of a nonexistent verse zero. Only Project and Progetto offer TEI downloads, one link on each witness row. Leggo and Confronto retain their original controls.
- **Local publication** validates an isolated snapshot before copying it into `docs/`. Both the app directory and repository root support the three workflow commands. Preview serves the last export. Use `npm run update`, then `npm run preview`, stop with Ctrl-C, and use `npm run publish` to prepare Pages locally.

## Open decisions and limits

All 58 loci remain unreviewed. The program supplies no judgement on the relationship between *commentus* and *commentans*, the status of the readings in II.21 and II.24, or the interpretation of uncertain words. The current lexical review list in the build report includes *Audaciique*, *crine*, *ima*, *internectus*, *simulas*, *uexi* and *una*. The editor decides how to handle these forms and the inconsistent marking of abbreviations.

Only one book is exported at a time. Adding a real witness requires verified source files, credits and reviewed image links. Partial verses must be marked in the registry when the XML alone cannot identify them. PAGE line order is weak evidence, especially with marginalia. The comparison remains progressive and can change when a witness is added. No Berlin 534 transcription, new translation, editorial classification or multi-book navigation has been supplied.

## Changed files

The following list includes generated publication files that differ from the starting checkout. Unchanged pages and images are omitted. The ignored build products under `offline/` and `public/data/` can be recreated with `npm run update`.

```text
.gitattributes
HANDOVER.md
MAINTENANCE.md
README.md
docs/css/edition.css
docs/data/edition.js
docs/en-facsimile-bergamo.html
docs/en-facsimile-bergantini_1740.html
docs/en-facsimile-berlin.html
docs/en-facsimile-ellissen_1857.html
docs/en-leggo-bergamo.html
docs/en-leggo-bergantini_1740.html
docs/en-leggo-berlin.html
docs/en-leggo-ellissen_1857.html
docs/en-progetto.html
docs/it-facsimile-bergamo.html
docs/it-facsimile-bergantini_1740.html
docs/it-facsimile-berlin.html
docs/it-facsimile-ellissen_1857.html
docs/it-leggo-bergamo.html
docs/it-leggo-bergantini_1740.html
docs/it-leggo-berlin.html
docs/it-leggo-ellissen_1857.html
docs/it-progetto.html
docs/js/facsimile.js
docs/js/site.js
docs/tei/bergamo.xml
docs/tei/bergantini_1740.xml
docs/tei/berlin.xml
docs/tei/ellissen_1857.xml
frameworks/posculo/app/app.js
frameworks/posculo/app/data.js
frameworks/posculo/app/server.js
frameworks/posculo/app/tests/browser.mjs
frameworks/posculo/app/tests/dom.mjs
frameworks/posculo/app/tests/edition.test.js
frameworks/posculo/app/views/facsimile.ejs
frameworks/posculo/app/views/home.ejs
frameworks/posculo/app/views/partials/poem-header.ejs
frameworks/posculo/app/views/progetto.ejs
frameworks/posculo/editorial/auxiliary.sha256
frameworks/posculo/editorial/edition.json
frameworks/posculo/package-lock.json
frameworks/posculo/package.json
frameworks/posculo/pipeline/build.py
frameworks/posculo/pipeline/build.sh
frameworks/posculo/pipeline/collate.py
frameworks/posculo/pipeline/export.js
frameworks/posculo/pipeline/pages.py
frameworks/posculo/pipeline/propose.py
frameworks/posculo/pipeline/schema/TEI.LICENSE.TXT
frameworks/posculo/pipeline/schema/tei_all.rng
frameworks/posculo/pipeline/test_build.py
frameworks/posculo/pipeline/test_collation.py
frameworks/posculo/pipeline/test_publication.py
frameworks/posculo/pipeline/test_sources.py
frameworks/posculo/pipeline/transcription.py
frameworks/posculo/pipeline/validation.py
frameworks/posculo/public/css/edition.css
frameworks/posculo/public/js/facsimile.js
frameworks/posculo/public/js/site.js
package.json
publish.py
references/posculo-edition/glossary.tsv
references/posculo-edition/latin.py
references/posculo-edition/reading.py
references/posculo-edition/review.txt
```
