# Maintaining Lego Pusculum

## Running the edition locally

Install Node.js 22 or later, Python 3.10 or later, Bash and `xmllint` (libxml2). From the root of the repository, install the locked dependencies once and repeat the first command whenever the lockfile changes.

```sh
npm --prefix frameworks/posculo ci
npm run update
npm run preview
```

Open [the preview](http://127.0.0.1:8000/) and stop it with Ctrl-C. Set `PORT=8080` before `npm run preview` to use another port. Run `npm run update` after edits to validate the sources, rebuild the data, export the HTML and run the tests.

Use `npm run publish` to repeat these checks and prepare `docs/` locally. Publishing to GitHub Pages requires a separate Git push. Links to the Project pages, stylesheets and scripts in the published HTML carry a short content digest in `?v=`. This lets a browser request a revised file while keeping the original filenames and bookmarks valid.

## Comparing the witnesses at II.22

Open **Confronto** at [II.22](https://batuea.github.io/lego-pusculum/it-facsimile-bergamo.html#v=22) or use the same filename in your local preview. Select *commentus*, then the Berlin reading *commentans*. The selected verse stays the same and the viewer moves to Berlin f. 10v. Open **Project** or **Progetto** and select **TEI XML ↓** on the Berlin row to inspect that transcription. Three different operations make this possible.

1. **Transcription** answers “what does this witness record?” The TEI gives the verse, its text, notes and physical breaks.
2. **Image alignment** answers “where can I inspect it?” A reviewed CSV connects TEI identifiers to regions in the PAGE export. The viewer draws the corresponding polygons over the image.
3. **Collation** answers “which tokens might correspond?” The program compares the transcribed sequences in that verse. A person must evaluate the resulting differences.

To show why the distinction matters, enable punctuation. The witnesses place a comma on opposite sides of *fidei*. The program can line up that word and show the punctuation separately. It supplies no judgement about the origin of either reading.

## Where to work

Paths below start in the repository root. In this guide, **app directory** means `frameworks/posculo/`.

| Path | Role |
| --- | --- |
| `sources/tei/` | Authoritative witness transcriptions. Never reconstruct these files from the website. |
| `sources/images/`, `sources/pagexml/` | Image files and original eScriptorium exports. |
| `sources/alignment/` | Reviewed links and any hand-adjusted highlights. |
| `frameworks/posculo/editorial/` | Active book, witness registry, review decisions and auxiliary checksums. |
| `references/posculo-edition/` | Shared TEI reading rules, glossary data and analysis code. |
| `frameworks/posculo/pipeline/` | Validation, compilation, alignment, proposal tool, export and Python tests. |
| `frameworks/posculo/app/` | Express routes, EJS templates, translations and JavaScript tests. |
| `frameworks/posculo/public/css/`, `public/js/` in the same app directory | Styles and browser behaviour. Edit these copies. |
| `frameworks/posculo/public/data/`, `frameworks/posculo/offline/` | Generated data and HTML. Git ignores these directories. |
| `publish.py`, `docs/` | Local packaging program and generated GitHub Pages tree. Regenerate the tree after making changes upstream. |

## Source checks and safe corrections

The first step in `npm run update` checks the SHA-256 digest of every recorded source and detects unrecorded non-hidden files. A digest is a compact check on the exact bytes. Matching digests establish that a file has stayed the same since acceptance. They cannot establish that a reading is correct.

The existing [TEI manifest](frameworks/posculo/app/tests/original.sha256) uses paths relative to the app directory. The [auxiliary manifest](frameworks/posculo/editorial/auxiliary.sha256) uses paths relative to the repository root. The following commands **verify** the recorded values.

```sh
shasum -a 256 -c frameworks/posculo/editorial/auxiliary.sha256
(cd frameworks/posculo && shasum -a 256 -c app/tests/original.sha256)
```

If a mismatch is unexpected, stop and inspect `git status --short -- sources` and `git diff -- sources`. Check the file against the original evidence. For an intentional correction, the editor first verifies the change and its consequences for line IDs, highlights and readings. Then calculate a digest for **only the reviewed file**. For example, from the repository root these commands print individual lines without changing any manifest.

```sh
(cd frameworks/posculo && shasum -a 256 ../../sources/tei/bergamo.xml)
shasum -a 256 sources/alignment/bergamo/links.csv
```

Replace just the corresponding line by hand, or append a new line for an approved new file. Review the manifest diff alongside the source diff. Preserve existing line endings. A spelling correction that keeps the same physical identifiers may leave the image links valid. A change to a break or identifier requires checking the CSV again.

## How a book becomes data

[edition.json](frameworks/posculo/editorial/edition.json) selects one numeric book, its display label, a registry and a review file. [sources.json](frameworks/posculo/editorial/sources.json) lists the witnesses in display order. The builder never derives the TEI identifier prefix from the registry ID. For example, `berlin` is the route key while the verse ID in the XML begins with `berlin542`.

1. [validation.py](frameworks/posculo/pipeline/validation.py) runs `xmllint --nonet --relaxng` with the bundled TEI P5 4.11.0 grammar. Its header records revision `358d2e48e`. This checks RELAX NG structure. It does not execute embedded Schematron rules.
2. [transcription.py](frameworks/posculo/pipeline/transcription.py) selects the single `div` with `type="book"` and the configured `n`. The app needs distinct XML identifiers, numbered verses with `xml:id`, a preceding numbered `pb` and registered pages. The original TEI remains on disk. The XML fragment in the generated JSON is a parser serialisation for inspection.
3. [reading.py](references/posculo-edition/reading.py) walks each verse once for its reading. It preserves text following a child element, including text after a suppressed note. It excludes headings, notes, running matter, deletions and footnote references from the compared words. Notes and headings have separate display records. For `choice` or `app`, it takes the first available alternative in this order — `expan`, `orig`, `sic`, `lem`, `abbr`, `reg`, `corr`, `rdg`. This documents the program’s selection rule. Only the TEI retains all alternatives.
4. A token is a run of letters, an ampersand, a gap marker or an individual punctuation or other non-space character. The reader records spacing, character styles and abbreviation offsets. Ordinary `lb` and `pb` can start a displayed line. A break marked `break="no"` can join a word across a boundary. A gap appears as □. IDs such as `bergamo-b2-v022-t02` identify tokens within this build.
5. [build.py](frameworks/posculo/pipeline/build.py) computes the union of available verse numbers. Absent verses, empty or gap-only token sequences and verse numbers in a witness’s optional `untranscribed` array contribute no support. Use that array for partially transcribed verses pending completion, for example `"untranscribed": [31, 32]`. A local gap in an otherwise transcribed verse remains distinct from an absent verse.

## Linking physical lines to PAGE

[pages.py](frameworks/posculo/pipeline/pages.py) reads XML files or XML members of ZIPs without unpacking them. A page is identified by its image filename and a label in `sequence`. A bounded label avoids confusing 1 with 10. For irregular filenames, set an explicit map such as `"pageImages": {"10v": "scan_002.jpg"}`. Keep one active export per page. The underlying coordinate system comes from PAGE image dimensions, `Coords` and optional `Baseline`.

A metrical verse can span several physical lines. Bergamo II.1 links two lines and an initial. Bergantini II.10 continues onto the next page. A verse with no `lb` gives the software limited information about internal line division. The reviewed CSV can give several PAGE rows the same verse target.

The three existing CSV layouts remain valid. For new work, the extended header below accommodates lines, notes and overridden polygons.

```csv
tei_key,page_id,folio,pb_id,verse_id,role,part,page_xml,highlight_source,highlight_points
```

- `tei_key` is the physical `lb` ID where available, otherwise the verse, heading or note ID. Fallback keys include `head:1`, `verse-id/note:1` and `verse-id/initial:1`. `page_id` identifies a PAGE line or region on that folio.
- `folio` matches the TEI page label. The verse-map format calls it `page`. In a compact table a missing label can be resolved only if the PAGE ID is unique. If present, `pb_id`, `verse_id` and `page_xml` must agree with the selected records.
- Use `heading`, `verse`, `note`, `footnote` or `initial` for `role`. Repeat the target and number the parts when multiple polygons belong together. Quote coordinate strings containing commas. `highlight_points` takes precedence over `points`, then PAGE coordinates. Keep the existing `highlight_source` and coordinates together.

### Add a folio

1. Place the original image and the PAGE XML directory or ZIP in the registered folders. Check the image basename and dimensions. In the editor’s TEI, check the page break, line identifiers and any verse continuing across the boundary. Add the page label to `sequence` in reading order.
2. Generate **proposals** before accepting the new files. This command reads the working sources, reserves existing CSV links and writes only to standard output. Save the result outside the source tree. Substitute the relevant registry ID.

   ```sh
   python3 -B frameworks/posculo/pipeline/propose.py berlin > /tmp/berlin-proposals.csv
   ```

3. Compare each proposal with the image. A unique text match ignores case and repeated whitespace. Repeated words or unmatched segments leave the selected ID empty and list candidates. If all PAGE text is empty and the counts agree, XML order is only a weak suggestion. It can be wrong for margins or columns. Every row has `status=review`. A header alone means no unlinked TEI segments were found.
4. Transfer only verified links to the registered CSV using its own column names. A proposal row with a status is rejected by the build. Retain all earlier overrides. Check headings, marginalia and initials separately. The tool cannot infer an initial’s polygon from the word alone.
5. Review the changed sources, record only accepted digests and run `npm run update`. Inspect the highlighted shapes in `npm run preview`, especially both sides of a page transition.

### Add a witness or prepare another book

Copy the structure of one entry in the registry. Give it a new stable URL-safe `id`, a distinct siglum, verified label, category and credits. Set `tei`, `images`, `pagexml`, `alignment` relative to `sources/`, and supply the ordered string labels in `sequence`. Keep shelfmark and date as supported by the evidence. Reuse an existing category or supply matching Italian and English labels. A new witness such as Berlin 534 requires its own verified materials. None are inferred from Berlin 542.

Start a new CSV with its header, or run the proposal tool before creating the CSV. Follow the folio steps. Review the home collage, which uses the first two registered witnesses, and check the new tabs and the witness’s download on the Project page. A fifth witness need only cover the verses actually transcribed.

To build a different book, select its `book` and `label` in `edition.json` and supply the appropriate registry and review file. The same TEI may contain several book divisions. Use separate CSVs or a `book` column. The original Project paragraph’s first sentence applies only to `methodScope`. Other passages can supply editor-approved `method.it` and `method.en` strings. The builder supports **one active book per export**. A simultaneous multi-book site needs a separate navigation and URL design. Keep the current Pages snapshot separate when experimenting.

## How collation works

[collate.py](frameworks/posculo/pipeline/collate.py) compares each verse separately. Think of one column as an invitation to compare the tokens placed in it. The program adds one witness sequence at a time to the growing table. For each new sequence it fills a grid. Cell `(i, j)` records the best score for the first *i* existing columns and the first *j* incoming tokens. It remembers which earlier cell led there. Tracing back from the last cell reconstructs the columns. This reuse of smaller results is dynamic programming.

| Move | Score |
| --- | ---: |
| Same token kind and equal folded strings | +6 |
| Same kind and same first three folded characters | +1 |
| Other pair of the same kind | −1 |
| Different kinds | −6 |
| Leave a gap on either side | −2 |
| Exact alphabetic split or join of one against two or three | +7 |

The one-to-one move uses the best score against a token already in the column. A join must be supported across the relevant columns by a single witness. Folding uses case folding and maps `v→u`, `j→i`, `æ→ae`, `œ→oe`, `&→et` and `ſ→s`. Original spellings are kept for display. Browser filters regroup the recorded readings without rerunning alignment.

**Why II.22 mattered.** In the original code a comma and *fidei* each earned six points for an exact match. Matching either one with two gaps cost the same. Six orders, all starting with Berlin, matched the commas and separated *fidei*. Eighteen orders kept the word together. The revised grid breaks a score tie by counting exact folded word matches. A complete tie retains the first move offered, in order — one-to-one, 1:2, 2:1, 1:3, 3:1, then a gap in the new or existing sequence. The computational order is sorted by token kind, folded text and surface text, with IDs resolving identical sequences. The registry still determines display order. This assigns no manuscript authority.

The algorithm is progressive. It can retain a poor earlier match, particularly with repeated words or transpositions. Adding a witness can change the columns. A gap within a compared verse is displayed as a **possible** omission. `text` is the residual filter after checks for punctuation, abbreviations, spacing, case and graphic or spelling correspondences. None of these filters establishes an error, a substantive variant or authorial intent.

### Protecting editorial decisions

[review.json](frameworks/posculo/editorial/review.json) currently contains no manual collation plans, locus decisions, links or custom equivalences. The reviewed image CSVs are independent of this file.

- The validation report gives an `anchors` map. A verse anchor binds the book and verse to the participating witnesses, serialized verse XML, token identities, positions, forms and marks. A locus anchor also binds the column and the exact supporting token IDs. Changes to the glossary alone do not invalidate these anchors.
- After checking the evidence, copy just the applicable key and digest into an `anchors` object in the review file. For a locus decision under `loci`, use the locus ID and record `forms` as the sorted distinct original strings, including an empty string when appropriate. A decision may supply `status` and `category`. Every endpoint of a link in `links` needs its own anchor.
- A manual alignment under `alignments` uses a verse key such as `b2-v022` and its verse anchor. The plan is an array of columns. Each column maps witness IDs to counts of consecutive tokens to consume. A missing witness in a column consumes zero. Every participating token must be consumed exactly once. Custom `equivalences` are global spelling rules applied only when enabled in the reader.
- If the build rejects an old decision, preserve it for comparison. Inspect the new unreviewed output in a working copy with that decision and dependent links set aside. Reapply only after checking the new evidence. Column numbers alone cannot safely identify a reading.

## Latin aid and publication

[latin.py](references/posculo-edition/latin.py) is a passage-specific, rule-based lookup. Each row in [glossary.tsv](references/posculo-edition/glossary.tsv) contains forms, lemma, morphology and senses. Spaces separate forms, `|` separates senses and `@` introduces comma-separated cue words. The optional `latin.lexicon.tsv` extension uses the same columns.

Lookup first tries the complete normalised form and spelling aliases, then a possible `-que` stem. Exact cues elsewhere in the verse rank candidates. Ties keep glossary order. [review.txt](references/posculo-edition/review.txt) flags uncertain forms across spelling aliases, so *uexi* and *vexi* retain candidates without a preferred gloss. Unknown words also require review. The program makes no lookup request to Logeion.

```sh
python3 references/posculo-edition/latin.py commentus "Crimina commentus fidei"
python3 references/posculo-edition/latin.py --tei sources/tei/*.xml > /tmp/analyses.json
```

The generated `edition.json` is the data model. `edition.js` serves the same data once across pages and languages, even from a file URL. EJS renders the views into `offline/`. The publication step stages the exported pages, scripts, styles, registered images and original TEI, checks the links and download bytes, then copies the snapshot to `docs/`. Direct file browsing uses a base64 copy of the original bytes because browsers may restrict file-to-file downloads. HTTP uses relative XML links.

**Failures** include changed or unrecorded sources, invalid TEI, ambiguous or missing page files, duplicate IDs, contradictory CSV links, stale decisions, missing assets and corrupt downloads. If publication finds obsolete files in `docs/`, inspect them before removing any that are no longer part of the site.

**Review warnings** include incomplete coverage, unlinked segments, unused PAGE exports, unsupported TEI elements and uncertain lexical forms. Inspect `validation.json` before using the output. The report’s `unknown` field includes known words flagged for review. Unreviewed loci are listed separately. A failed build may leave the previous successful output on disk.

### Tests and compatibility

The commands above run from the repository root. To run individual stages from the app directory, use the following commands.

```sh
cd frameworks/posculo
npm run build:data
npm run export
npm test
npm run dev
```

`npm start` also starts Express. For the optional browser checks, leave Express running on port 8000 and use a second terminal from the repository root.

```sh
cd frameworks/posculo
npx playwright install chromium
npm run test:browser
```

An installed Chromium executable may instead be supplied via `CHROMIUM_PATH`. The interaction scenario uses the original Book II example. The main test suite includes synthetic Book III data, all witness permutations, negative validation cases, DOM navigation and two independently staged publication directories. The lower-level `python3 publish.py` command from the root packages an existing export. Prefer `npm run publish` to rebuild and test first. Set `PYTHON` to a specific interpreter if needed.
