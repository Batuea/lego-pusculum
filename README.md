# Lego Pusculum

Ubertino Posculo, *Constantinopoleos* II.1–24. Edited by Batu Atlamaz.

[Open the edition](https://batuea.github.io/lego-pusculum/) or [compare the four witnesses](https://batuea.github.io/lego-pusculum/it-facsimile-bergamo.html).

At [II.22](https://batuea.github.io/lego-pusculum/it-facsimile-bergamo.html#v=22), Bergamo and both printed editions read *Crimina commentus*. The Berlin manuscript reads *Crimina commentans*. Click *commentus* in the Bergamo transcription, then *commentans* in the list of variants. The reader opens Berlin at f. 10v and highlights the verse. When several witnesses share a reading, click a witness name to see its page.

## The witnesses

| Transcription | Source |
| --- | --- |
| [Bergamo](sources/tei/bergamo.xml) | Biblioteca Civica Angelo Mai, MA 516 (Γ V 21), f. 10r |
| [Berlin](sources/tei/berlin.xml) | Staatsbibliothek zu Berlin, Ms. lat. qu. 542, ff. 10r–10v |
| [Bergantini](sources/tei/bergantini_1740.xml) | 1740 edition, pp. 269–271 |
| [Ellissen](sources/tei/ellissen_1857.xml) | 1857 edition, p. 27 |

On **Project** (Italian **Progetto**), use **TEI XML ↓** beside a witness in the sources list to download its complete transcription. Select the witness name to open the comparison. Each download preserves the original bytes, including the header and line endings.

## What the comparison shows

The builder groups the transcribed words for each verse and records where the witnesses differ. The reader can change how these groups appear under **Fonti e criteri di confronto**. By default the comparison disregards punctuation, capitalisation, spacing, *u/v* and *&/et*. Abbreviation expansions appear in plain type because they have been marked up inconsistently.

A group of readings is a computational proposal. The editor decides its significance. A witness without a transcription of a verse contributes no reading to that comparison. The [English glossary](references/posculo-edition/glossary.tsv) offers passage-specific suggestions using cues in the same verse. Logeion opens separately.

## Run locally

Use Node.js 22 or later with npm, Python 3.10 or later, Bash and `xmllint` from libxml2. The TEI schema is included. Once dependencies are installed, the build runs offline without eScriptorium or Kraken.

From the repository root, install the locked dependencies once, and again after a lockfile change.

```sh
cd ~/lego-pusculum
npm --prefix frameworks/posculo ci
```

| Command from the repository root | Result |
| --- | --- |
| `npm run update` | Checks source digests and TEI, rebuilds the data, exports HTML and runs the tests. |
| `npm run preview` | Serves the latest export at [127.0.0.1:8000](http://127.0.0.1:8000/). Stop with Ctrl-C. |
| `npm run publish` | Runs the complete update and prepares [docs/](docs) locally for GitHub Pages. It performs no Git or remote operations. |

Run **update** before previewing edits. Use `PORT=8080 npm run preview` if port 8000 is occupied. Opening [docs/index.html](docs/index.html) from a local checkout also works. The last local publication may differ from the latest export.

## Maintain the edition

- Start with the [maintenance guide](MAINTENANCE.md) for a walkthrough of II.22, the scoring rules, source checks, adding folios and witnesses, and the publication process.
- Consult the [verification and handover notes](HANDOVER.md) for the baseline, changes, tests and remaining editorial questions.
- Review `frameworks/posculo/public/data/validation.json` after a build. **REVIEW** identifies evidence to examine. A failed command stops the workflow.

A mismatch in an accepted checksum calls for a comparison against the source. Never refresh a whole manifest to clear a failing test. The build cannot accept source changes on the editor’s behalf.

## Credits

The interface adapts [LeggoLeopardi](https://github.com/LeggoLeopardi/LeggoLeopardi) at commit `09446eb` (ISC licence as declared in its package metadata). Image rights remain with the respective holders. The [TEI P5 schema](frameworks/posculo/pipeline/schema/tei_all.rng) is distributed with the [TEI Consortium licence](frameworks/posculo/pipeline/schema/TEI.LICENSE.TXT).
