# Lego Pusculum

[Open the edition](https://batuea.github.io/lego-pusculum/) · [Confronto](https://batuea.github.io/lego-pusculum/it-facsimile-bergamo.html)

Ubertino Posculo, *Constantinopoleos* II.1–24. Digital scholarly edition research prototype edited by Batu Atlamaz.

Compare the Bergamo and Berlin manuscripts with the printed editions of Bergantini (1740) and Ellissen (1857). Select a verse to see its facsimile or a word to inspect readings and glossary suggestions. The automatic collation and linguistic suggestions await editorial review.

## Rebuild

Use Node 22+ and Python 3.10+ from the repository root.

    cd frameworks/posculo
    npm ci
    npm run build:data
    npm run export
    npm test
    cd ../..
    python3 publish.py

GitHub Pages serves the docs directory on main. The TEI files in sources/tei are authoritative. The alignment tables link verses to PAGE polygons. The local glossary is in references/posculo-edition/latin.py. Editorial decisions are stored separately in frameworks/posculo/editorial.

## Credits

The interface adapts [LeggoLeopardi](https://github.com/LeggoLeopardi/LeggoLeopardi) at 09446eb (ISC as declared in its package metadata). Manuscripts and images from Biblioteca Civica Angelo Mai, MA 516 / Γ V 21, f. 10r and Staatsbibliothek zu Berlin, Ms. lat. qu. 542, ff. 10r–10v. Printed pages from Bergantini (1740), pp. 269–271 and Ellissen (1857), p. 27. Image rights remain with their respective holders.
