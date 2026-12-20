# Lego Pusculum

[Open the edition](https://batuea.github.io/lego-pusculum/) or go directly to [Confronto](https://batuea.github.io/lego-pusculum/it-facsimile-bergamo.html)

Ubertino Posculo, *Constantinopoleos* II.1–24. A digital edition in progress, edited by Batu Atlamaz.

Compare the Bergamo and Berlin manuscripts with the printed editions of Bergantini (1740) and Ellissen (1857). Select a verse to see its facsimile or a word to inspect readings and glossary suggestions. The automatic collation and linguistic suggestions await editorial review.

## Reading the comparison

At [II.22](https://batuea.github.io/lego-pusculum/it-facsimile-bergamo.html#v=22), select *commentus* to see which sources share the reading and where Berlin reads *commentans*. Select the verse number to see the corresponding lines on the page. Switching sources keeps the verse selected.

The default comparison ignores punctuation, case, spacing, u/v, and &/et. Expanded letters are shown without special styling because expansion markup is incomplete. Change these settings under **Fonti e criteri di confronto**. The settings affect the comparison and display only.

## Source files

- [TEI transcriptions](sources/tei) contain the Latin text.
- [PAGE XML](sources/pagexml) records the image regions. [CSV tables](sources/alignment) connect them to the verses.
- [Editorial settings](frameworks/posculo/editorial) keep source descriptions and review decisions separate from generated files.
- [The local glossary](references/posculo-edition/latin.py) supplies reading suggestions.

## Rebuild

Use Node 22+ and Python 3.10+ from the repository root.

    cd frameworks/posculo
    npm ci
    npm run build:data
    npm run export
    npm test
    cd ../..
    python3 publish.py

GitHub Pages serves the generated files in `docs` on `main`.

## Credits

The interface adapts [LeggoLeopardi](https://github.com/LeggoLeopardi/LeggoLeopardi) at 09446eb (ISC as declared in its package metadata). Manuscripts and images from Biblioteca Civica Angelo Mai, MA 516 / Γ V 21, f. 10r and Staatsbibliothek zu Berlin, Ms. lat. qu. 542, ff. 10r–10v. Printed pages from Bergantini (1740), pp. 269–271 and Ellissen (1857), p. 27. Image rights remain with their respective holders.
