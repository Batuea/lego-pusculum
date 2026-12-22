# Lego Pusculum

A digital edition of Ubertino Posculo’s *Constantinopoleos*.

[Read the edition](https://batuea.github.io/lego-pusculum/) or [Download the TEI transcriptions](https://batuea.github.io/lego-pusculum/it-progetto.html)

The edition currently covers the first 24 verses of Book II. Each of the four witnesses can be read alongside its facsimile.

## Witnesses

- [Bergamo](sources/tei/bergamo.xml), Biblioteca Civica Angelo Mai, MA 516 (Γ V 21), f. 10r
- [Berlin](sources/tei/berlin.xml), Staatsbibliothek zu Berlin, Ms. lat. qu. 542, ff. 10r–10v
- [Bergantini](sources/tei/bergantini_1740.xml), 1740, pp. 269–271
- [Ellissen](sources/tei/ellissen_1857.xml), 1857, p. 27

## Example: A reading at II.22

[**Bergamo, f. 10r**](https://batuea.github.io/lego-pusculum/it-facsimile-bergamo.html#v=22)<br>
*Crimina **commentus** fidei, dum perstat, et acri*

[**Berlin, f. 10v**](https://batuea.github.io/lego-pusculum/it-facsimile-berlin.html#v=22)<br>
*Crimina **commentans**, fidei dum perstat, et acri*

For example, both printed editions agree here with Bergamo. In *Confronto*, selecting *commentus* in the Bergamo transcription brings up the Berlin reading. To compare the position of the comma as well, enable *Punteggiatura* under *Fonti e criteri di confronto*.

The apparatus is provisional. The [TEI transcriptions](sources/tei), [line coordinates from eScriptorium](sources/pagexml) and [links between text and image](sources/alignment) are available in this repository. For the collation method and instructions on running the edition locally, see the [maintenance guide](MAINTENANCE.md).

## Proposed architecture

The current reader builds *Confronto* directly from the four witness transcriptions. The two files in [references/quarantana/](references/quarantana/) are a separate editorial experiment. Editing them has no effect on the published reader.

### The Quarantana

The [Quarantana](references/quarantana/quarantana.xml) takes its name from the date of Bergantini’s edition, 1740, in a nod to [Leggo Manzoni](https://github.com/LeggoManzoni/leggomanzoni). It begins with Bergantini’s text and will evolve as the editor weighs the readings of the manuscripts and early editions. The [transcription of the 1740 print](sources/tei/bergantini_1740.xml) remains an independent record of that witness.

Each word and punctuation mark in the Quarantana has its own TEI identifier. For example, `q-b02-v0017-w006` identifies *crimine* at II.17. The aim is to retain these identifiers through corrections so that a commentary, translation or apparatus entry can refer to the same passage across revisions.

### Aligning the witnesses

The [provisional alignment](references/quarantana/alignment.json) pairs Quarantana word IDs with word positions counted within each witness verse. The witness transcriptions can therefore retain their existing verse and physical line markup. The JSON is a snapshot and needs checking after changes to the texts.

| Passage | Quarantana | Bergamo and Berlin | Editorial question |
| --- | --- | --- | --- |
| II.17 | *Non igitur* | *Pectora non* | Should the opening phrase be treated as a single variant despite the shared *non*? |
| II.19 | *Constantina polis* | *Constantinapolis* | How should two reference words be linked to a single manuscript word? |

The proposed *Confronto* would use the Quarantana as a common point of reference for all witnesses. A reader could select *Constantinapolis* in Bergamo and see both words highlighted in the printed editions. The alignment would also need to accommodate passages absent from the Quarantana. Splitting or merging a token would flag affected links for editorial review.

A future editing view would bring the facsimile, transcription and proposed alignments together. The editor could correct a transcription, adjust the boundaries of a variant and record a critical reading separately. The existing [image links](sources/alignment/) would continue to locate the evidence on the page.

---

The interface adapts [LeggoLeopardi](https://github.com/LeggoLeopardi/LeggoLeopardi) (commit `09446eb`, ISC). Image rights remain with the respective holders. The [TEI P5 schema](frameworks/posculo/pipeline/schema/tei_all.rng) is distributed under the [TEI Consortium licence](frameworks/posculo/pipeline/schema/TEI.LICENSE.TXT).
