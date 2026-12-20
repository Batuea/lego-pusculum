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

The comparison starts from the [TEI transcriptions](sources/tei). By default it disregards punctuation, capitalisation, spacing and the differences between *u* and *v* and between *&* and *et*. These settings can be changed under **Fonti e criteri di confronto** without altering the transcriptions. Abbreviation expansions appear in plain type because they have been marked up inconsistently.

The apparatus is provisional. The software groups readings by verse and flags differences for review. The English glosses come from a [local Latin glossary](references/posculo-edition/latin.py). Where a word has several senses, the program looks for context words in the same verse or falls back on the order of the entries.

## Correcting a transcription

For a spelling correction within a verse, the only source to edit is the corresponding XML file. The [PAGE XML](sources/pagexml) records the regions drawn in eScriptorium, and the [alignment tables](sources/alignment) link those regions to verses. A change of letters leaves those links intact.

### First setup on macOS

Use Node.js 22 or later and Python 3.10 or later. Run these commands once in Terminal from the directory where you want to keep the repository. If you already have a clone, open it and skip the first two commands.

```sh
git clone https://github.com/Batuea/lego-pusculum.git
cd lego-pusculum
cd frameworks/posculo
npm ci
mkdir -p public/data
cd ../..
```

### Edit and check the text

Start in the root of the clone, the folder containing `publish.py`. Run `git pull --ff-only` before editing. Open the relevant file in `sources/tei/` in oXygen, correct the text and save. Leave the verse numbers, XML identifiers and line breaks in place.

Review the changes against the facsimile before continuing.

```sh
git diff -- sources/tei
```

The tests compare each XML file with a saved checksum. Once you have checked **all** the changes shown above, update the checksums and rebuild the collation, glosses and reading pages.

```sh
cd frameworks/posculo
shasum -a 256 ../../sources/tei/*.xml > app/tests/original.sha256
npm run build:data
npm run export
npm test
```

Stop if a command fails. Some tests check specific readings, including *commentus* and *commentans* in II.22. If a correction changes one of those readings, check the evidence and the corresponding test in [test_build.py](frameworks/posculo/pipeline/test_build.py) before publishing.

### Preview and publish

After the tests pass, return to the repository root and prepare the copy served by GitHub Pages.

```sh
cd ../..
python3 publish.py
open docs/index.html
```

Check the corrected word and its variants in **Confronto**. GitHub Pages serves `docs/` from `main`, so the updated pages and the XML need to go into the same commit. Adapt the example commit message to the correction.

```sh
git add sources/tei frameworks/posculo/app/tests/original.sha256 docs
git diff --cached --stat
git commit -m "Correct the Bergamo transcription at II.12"
git push origin main
```

Follow the [Pages deployment](https://github.com/Batuea/lego-pusculum/actions) and check the verse on the public site once it finishes.

## Credits

The interface adapts [LeggoLeopardi](https://github.com/LeggoLeopardi/LeggoLeopardi) at commit `09446eb` (ISC licence as declared in its package metadata). Image rights remain with the respective holders.
