# Lego Pusculum

A digital edition of Ubertino Posculo’s *Constantinopoleos*, edited by Batu Atlamaz.

[Read the edition](https://batuea.github.io/lego-pusculum/) · [Download the TEI transcriptions](https://batuea.github.io/lego-pusculum/it-progetto.html)

The edition currently covers the first twenty-four verses of Book II. Each of the four witnesses can be read alongside its facsimile.

## Witnesses

- [Bergamo](sources/tei/bergamo.xml), Biblioteca Civica Angelo Mai, MA 516 (Γ V 21), f. 10r
- [Berlin](sources/tei/berlin.xml), Staatsbibliothek zu Berlin, Ms. lat. qu. 542, ff. 10r–10v
- [Bergantini](sources/tei/bergantini_1740.xml), 1740, pp. 269–271
- [Ellissen](sources/tei/ellissen_1857.xml), 1857, p. 27

## A reading at II.22

[**Bergamo, f. 10r**](https://batuea.github.io/lego-pusculum/it-facsimile-bergamo.html#v=22)<br>
*Crimina commentus fidei, dum perstat, et acri*

[**Berlin, f. 10v**](https://batuea.github.io/lego-pusculum/it-facsimile-berlin.html#v=22)<br>
*Crimina commentans, fidei dum perstat, et acri*

Both printed editions agree here with Bergamo. In *Confronto*, selecting *commentus* in the Bergamo transcription brings up the Berlin reading. To compare the position of the comma as well, enable *Punteggiatura* under *Fonti e criteri di confronto*.

The apparatus is provisional. The [TEI transcriptions](sources/tei), [line coordinates from eScriptorium](sources/pagexml) and [links between text and image](sources/alignment) are available in this repository. For the collation method and instructions on running the edition locally, see the [maintenance guide](MAINTENANCE.md).

---

The interface adapts [LeggoLeopardi](https://github.com/LeggoLeopardi/LeggoLeopardi) (commit `09446eb`, ISC). Image rights remain with the respective holders. The [TEI P5 schema](frameworks/posculo/pipeline/schema/tei_all.rng) is distributed under the [TEI Consortium licence](frameworks/posculo/pipeline/schema/TEI.LICENSE.TXT).
