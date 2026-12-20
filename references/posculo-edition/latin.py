"""LegoPosculum • Latin reading aid for Constantinopoleos II.1–24.
Python 3.10+, standard library. Original project glosses, not Logeion definitions.
python3 latin.py commentus "Crimina commentus fidei"
python3 latin.py --tei sources/tei/*.xml > analyses.json
Import analyze(form, context="") for one token. Context should be its verse.
Extend via latin.lexicon.tsv beside this file (same four fields, tab separated).
Context cues use exact tokens, not probability estimates. Analyses are selective.
"""
import argparse,json,re,unicodedata as ud
from pathlib import Path
from urllib.parse import quote
import xml.etree.ElementTree as ET

# forms | lemma | grammar | gloss; optional @cue,cue marks contextual preference
LEX = """
maximus|magnus|superlative nom m sg|greatest
interea|interea|adv|meanwhile
mundi mondi|mundus|gen m sg|of the world
pater|pater|nom m sg|father
omnia|omnis|nom/acc n pl|all things
parent|pareo|pres ind active 3pl|they obey@omnia,cui
parent|paro|pres subj active 3pl|they may prepare
cui|qui|dat sg|to whom
caelum celum coelum|caelum|nom/acc n sg|heaven
terras|terra|acc f pl|lands
terram|terra|acc f sg|land
obeuntia|obeo|pres participle nom/acc n pl|surrounding
magna|magnus|adj nom/acc n pl|vast
aequora|aequor|nom/acc n pl|seas|level surfaces
qui|qui|nom m sg/pl|who
fecit|facio|perf ind active 3sg|made
certo|certus|adj abl n sg|unfailing@numine
certo|certo|adv|certainly
et &|et|conjunction|and
numine|numen|abl n sg|divine will
torquet|torqueo|pres ind active 3sg|sets in motion|twists
haud|haud|adv|by no means
ultra|ultra|adv|further
est|sum|pres ind 3sg|is|auxiliary@passus
rabiem|rabies|acc f sg|fury
passus|patior|perfect participle deponent nom m sg|having allowed@est,procedere|having suffered
passus|passus|noun nom m sg|step
procedere|procedo|pres active infinitive|to advance
tantam|tantus|adj acc f sg|so great
impune|impune|adv|with impunity
ad|ad|prep + acc|towards|for the sake of@quaestum,questum
quaestum questum|quaestus|acc m sg|gain
nam|nam|conjunction|for
dum|dum|conjunction|while
rex|rex|nom m sg|king
improbus|improbus|adj nom m sg|wicked
omni|omnis|dat/abl sg|every
fraude|fraus|abl f sg|by deceit
refert|refero|pres ind active 3sg|recounts|brings back
fidei|fides|gen/dat f sg|of the faith|to faith
mysteria misteria|mysterium|nom/acc n pl|mysteries
timeri|timeo|pres passive infinitive|to be feared
a|ab|prep + abl|by|from
teucro|Teucer|abl m sg|by the Trojan
simulans|simulo|pres participle nom m sg|pretending
simulas|simulo|pres ind active 2sg|you pretend
quaerit querit|quaero|pres ind active 3sg|seeks|asks
ridet|rideo|pres ind active 3sg|mocks@pontificem|laughs
benignum|benignus|adj acc m sg|kind
pontificem|pontifex|acc m sg|pontiff
cruda|crudus|adj abl f sg|cruel@morte|raw
rapitur|rapio|pres ind passive 3sg|is snatched away
sub|sub|prep + acc/abl|beneath
tartara|Tartarus|acc n pl|the underworld
morte|mors|abl f sg|by death
haeresis aeresis|haeresis|gen f sg|of heresy
princeps|princeps|nom m sg|leader
marcus|Marcus|nom m sg|Marcus
manifesta|manifestus|adj nom/acc n pl|evident
rependit|rependo|pres/perf ind active 3sg|pays back
supplicia supplitia|supplicium|acc n pl|penalties
exemplum|exemplum|nom/acc n sg|example|warning
cunctis|cunctus|dat/abl pl|to all
putrida|putridus|adj nom/acc n pl|rotten
vivus|vivus|adj nom m sg|alive
pectore|pectus|abl n sg|in the heart
concepta|concipio|perfect passive participle nom/acc n pl|conceived
ut|ut|conjunction|as|so that
mendacia mendatia|mendacium|nom/acc n pl|lies
fuderat|fundo|pluperfect ind active 3sg|had poured forth
olim|olim|adv|once
foeda|foedus|adj nom/acc n pl|foul
nefas nephas|nefas|indeclinable neuter|wickedness
omne|omnis|adj nom/acc n sg|every
tetro|taeter|adj abl m/n sg|foul
eructaverat|eructo|pluperfect ind active 3sg|had spewed out
ore|os|abl n sg|from the mouth
sic|sic|adv|thus
moriens|morior|pres participle nom m sg|dying
quibus|qui|dat/abl pl|to which|by which
ora|os|nom/acc n pl|mouths@defluxus|faces
ora|ora|nom f sg|shore
suus|suus|adj nom m sg|his own
defluxus|defluxus|nom m sg|discharge
una|unus|adj nom/abl f sg|one
una|una|adv|together
ventris|venter|gen m sg|of the belly
erat|sum|imperfect ind 3sg|was
corrupta corupta|corrumpo|perfect passive participle nom/acc n pl or nom/abl f sg|corrupted
vomit|vomo|pres ind active 3sg|vomits
per|per|prep + acc|through
pectus|pectus|acc n sg|chest
anhelum|anhelus|adj acc n sg|heaving
mansa|mando|perfect passive participle nom/acc n pl|chewed things
stomachi stomaci|stomachus|gen m sg|of the stomach
internectus|interneco|perfect passive participle nom m sg (check form)|killed
odore|odor|abl m sg|by the smell
o|o|interjection|O
vere|vere|adv|truly
veri|verus|gen n sg|of the truth@immemores
vexi|veho|perf ind active 1sg|I carried
immemores|immemor|adj voc pl|forgetful
graii graji|Graius|voc m pl|Greeks
virtutis|virtus|gen f sg|of courage|of virtue
inanes inannes|inanis|adj voc pl|devoid
pectora|pectus|voc/nom/acc n pl|hearts
non|non|adv|not
igitur|igitur|adv|therefore
clarum|clarus|adj nom/acc n sg|clear
vobis|vos|dat/abl pl|to you
pro|pro|prep + abl|for
crimine|crimen|abl n sg|offence@poenam|accusation
crine|crinis|abl m sg|hair
poenam|poena|acc f sg|penalty
infando|infandus|adj dat/abl m/n sg|unspeakable
hanc|hic|acc f sg|this
hunc|hic|acc m sg|this man
habuisse|habeo|perfect active infinitive|to have had|to have suffered@poenam
fuit|sum|perf ind 3sg|was
terruit|terreo|perf ind active 3sg|frightened
te|tu|acc/abl sg|you
hoc|hic|nom/acc n sg or abl m/n sg|this
constantinapolis constantinopolis|Constantinopolis|proper noun|Constantinople
constantina|Constantinus|adj nom/voc f sg|Constantinian
polis|polis|nom/voc f sg|city
genus|genus|nom/acc n sg|kind|lineage
videras|video|pluperfect ind active 2sg|you had seen
videris|video|perf subj or future perfect active 2sg|you have seen@genus
videris|video|pres ind passive 2sg|you seem
horrens|horreo|pres participle nom/voc sg|shuddering
mortis|mors|gen f sg|of death
inauditae inaudite|inauditus|adj gen f sg|unheard-of
christi|Christus|gen m sg|of Christ
infensissimus|infensus|superlative nom m sg|most hostile
hostis|hostis|nom m sg|enemy
impius|impius|adj nom m sg|impious
arius arrius|Arius|nom m sg|Arius
pestis|pestis|nom f sg|scourge@mundi,mondi|plague
contra|contra|prep + acc or adv|against
crimina|crimen|acc n pl|charges|offences
commentus|comminiscor|perfect participle deponent nom m sg|having fabricated@crimina|having devised
commentus|commentus|adj nom m sg|invented
commentans|commentor|pres participle nom m sg|devising@crimina|reflecting on
perstat|persto|pres ind active 3sg|persists
acri|acer|adj dat/abl sg|sharp|vehement
audaci|audax|adj dat/abl sg|bold
nimis|nimis|adv|excessively
verbo|verbum|dat/abl n sg|by a word
convellere|convello|pres active infinitive|to overthrow|to tear loose
certat|certo|pres ind active 3sg|strives@convellere|contends
fundata|fundo|perfect passive participle nom/acc n pl|things established@incommota|founded
dei|deus|gen m sg|of God
incommota|incommotus|adj nom/acc n pl|unshaken
potenti|potens|adj dat/abl sg|mighty
"""
def norm(s):
    s=ud.normalize("NFD",s.casefold()).replace("æ","ae").replace("œ","oe")
    return "".join(c for c in s if c.isalpha() or c=="&")

def url(lemma):
    return "https://logeion.uchicago.edu/"+quote(lemma,safe="")

index={}
def register(forms,lemma,grammar,senses):
    for form in forms.split():
        index.setdefault(norm(form),[]).append((lemma,grammar,senses))
for row in LEX.strip().splitlines():
    forms,lemma,grammar,*senses=row.split("|")
    register(forms,lemma,grammar,senses)
extra=Path(__file__).with_name("latin.lexicon.tsv")
if extra.exists():
    for row in extra.read_text(encoding="utf8").splitlines():
        if row.strip() and not row.startswith("#"):
            forms,lemma,grammar,senses=row.split("\t")
            register(forms,lemma,grammar,senses.split("|"))

def fold(s):
    return s.replace("v","u").replace("j","i")
aliases={fold(k):k for k in index}
review={"adima","audaciique","eructavat","internectus","vexi","crine","una","uominis","simulas"}
def analyze(form,context=""):
    """Return JSON-compatible, ranked gloss suggestions. No network calls."""
    word=norm(form)
    cues={norm(x) for x in re.findall(r"[^\W\d_]+|&",context)}
    key=None
    for stem in [word]+([word[:-3]] if word.endswith("que") else []):
        key=stem if stem in index else aliases.get(fold(stem))
        if key:break
    enclitic="que" if key and fold(key)!=fold(word) else None
    options=[]
    for lemma,grammar,senses in index.get(key,[]):
        for sense in senses:
            meaning,_,trigger=sense.partition("@")
            evidence=sorted(cues.intersection(trigger.split(",")))
            options.append(dict(lemma=lemma,morphology=grammar,meaning=meaning,
                                matched_cues=evidence,logeion=url(lemma)))
    options.sort(key=lambda x:-len(x["matched_cues"]))
    best=options[0] if options else None
    uncertain=word in review or not best
    return dict(surface=form,lookup=key,enclitic=enclitic,
                enclitic_meaning="and" if enclitic else None,
                suggested_meaning=best["meaning"] if best and not uncertain else None,
                lemma=best["lemma"] if best else None,
                logeion=best["logeion"] if best else url(word),
                basis="review" if uncertain else "context cue" if best["matched_cues"] else "glossary order",
                candidates=options)

def reading(e):
    name=e.tag.split("}")[-1]
    if name in {"note","fw","del","gap","pb"}:return " "
    if name=="lb":return "§" if e.get("break")=="no" else " "
    if name in {"choice","app"}:
        for tag in ("expan","orig","sic","lem"):
            child=e.find("{*}"+tag)
            if child is not None:return reading(child)
        return " "
    return (e.text or "")+"".join(reading(c)+(c.tail or "") for c in e)

def parse_tei(path):
    out=[]
    for line in ET.parse(path).findall(".//{*}l"):
        text=re.sub(r"[-‐¬]?\s*§\s*","",reading(line))
        tokens=re.findall(r"[^\W\d_]+|&",text)
        out.append(dict(id=line.get("{http://www.w3.org/XML/1998/namespace}id"),
                        verse=line.get("n"),tokens=[analyze(w,text) for w in tokens]))
    return out

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tei",nargs="+")
    cli.add_argument("word",nargs="?",default="commentus")
    cli.add_argument("context",nargs="?",default="")
    args=cli.parse_args()
    result=({f:parse_tei(f) for f in args.tei} if args.tei else analyze(args.word,args.context))
    print(json.dumps(result,ensure_ascii=False,indent=2))
