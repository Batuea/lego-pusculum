"""Build the edition from read-only TEI, PAGE, link tables and editorial decisions."""
import csv, json, re, sys, zipfile, hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
from collate import collate

APP=Path(__file__).resolve().parents[1]
ROOT=APP.parents[1]
SRC=ROOT/'sources'
OUT=APP/'public/data'
sys.path.insert(0,str(ROOT/'references/posculo-edition'))
import latin

ID='{http://www.w3.org/XML/1998/namespace}id'
def tag(e):return e.tag.split('}')[-1]
def read(name):return json.loads((APP/'editorial'/name).read_text())
def save(name,d):(OUT/name).write_text(json.dumps(d,ensure_ascii=False,indent=2))
def plain(e):
    return ('\n' if tag(e)=='lb' else e.text or '')+''.join(plain(c)+(c.tail or '') for c in e)

def tokenize(line,source,n):
    # Keep offsets for inline typography, including illuminated letters within words.
    chars=[]
    def add(s,style):
        if s:
            chars.extend((c,style) for c in re.sub(r'\s*\n\s*',' ',s))
    def visit(e,style=''):
        name=tag(e)
        if name in ('note','fw','del','head') or (name=='ref' and e.get('type')=='footnote'):return
        if name in ('choice','app'):
            for t in ('expan','orig','sic','lem','abbr','reg','corr','rdg'):
                child=e.find('{*}'+t)
                if child is not None:
                    visit(child,style)
                    return
            return
        if name=='gap':add('□',style)
        if name in ('pb','lb'):chars.append(('§' if e.get('break')=='no' else '\n',style))
        if name in ('hi','add','unclear','abbr','ex','expan'):style+=' '+name+' '+e.get('rend','')
        add(e.text,style)
        for c in e:
            visit(c,style)
            add(c.tail,style)
    visit(line)
    raw=''.join(c for c,_ in chars)
    tokens=[]
    end=0
    for m in re.finditer(r'[^\W\d_]+(?:[-‐¬]?§[^\W\d_]+)*|[^\s§]',raw):
        prefix=raw[end:m.start()]
        end=m.end()
        word=m[0]
        kind='gap' if word=='□' else 'word' if word[0].isalpha() or word=='&' else 'punct'
        marks=[s.strip() for c,s in chars[m.start():end]]
        abbr=[i for i,s in enumerate(marks) if {'ex','abbr','expan'}.intersection(s.split())]
        tokens.append(dict(id=f'{source}-b2-v{n:03}-t{len(tokens)+1:02}',tei=line.get(ID),text=word.replace('§',''),
            kind=kind,abbr=abbr,styles=marks,br='\n' in prefix and bool(tokens),space=(' ' if '\n' in prefix else prefix) if tokens else ''))
    context=''.join(t['space']+t['text'] for t in tokens)
    for t in tokens:
        if t['kind']=='word':
            analysis=latin.analyze(t['text'],context)
            if not analysis['candidates'] and 'ſ' in t['text']:
                alternate=latin.analyze(t['text'].replace('ſ','s'),context)
                if alternate['candidates']:analysis=dict(alternate,surface=t['text'])
            t['analysis']=analysis
    return tokens

def page_files(folder):
    for path in sorted(folder.rglob('*')):
        if path.suffix.lower()=='.zip':
            with zipfile.ZipFile(path) as z:
                for f in z.namelist():
                    if f.endswith('.xml'):yield str(path.relative_to(SRC))+'!'+f,ET.fromstring(z.read(f))
        elif path.suffix.lower()=='.xml':yield str(path.relative_to(SRC)),ET.parse(path).getroot()

def build(w,r):
    path=SRC/w['tei']
    root=ET.parse(path)
    body=root.find('.//{*}body')
    ids=set()
    for e in root.iter():
        if e.get(ID):
            if e.get(ID) in ids:r['duplicates'].append(e.get(ID))
            ids.add(e.get(ID))
    r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    r['unsupported']=sorted({tag(e) for e in body.iter()}-set('body div head pb lg l lb hi note ex abbr expan choice orig reg sic corr add del unclear gap fw app lem rdg ref'.split()))
    w['head']=[dict(text=plain(h).strip(),rend=h.get('rend','')) for h in body.iterfind('.//{*}head')]
    verses=w['verses']={}
    refs={}
    page=None
    for e in body.iter():
        if tag(e)=='pb':page=e.get('n')
        if tag(e)!='l':continue
        n=int(e.get('n'))
        if not 1<=n<=24:continue
        if n in verses:raise ValueError('Duplicate verse '+str(n))
        for child in e.iter():
            if child.get(ID):refs[child.get(ID)]=n
        notes=[dict(id=c.get(ID) or e.get(ID)+'/note:'+str(i),text=plain(c),rend=c.get('rend',''),place=c.get('place'),marker=c.get('n')) for i,c in enumerate(e.iterfind('.//{*}note'),1)]
        verses[n]=dict(n=n,id=e.get(ID),rend=e.get('rend',''),notes=notes,xml=ET.tostring(e,encoding='unicode'),
            pages=[page]+[c.get('n') for c in e.iterfind('.//{*}pb')],tokens=tokenize(e,w['id'],n))
    r['verses']=len(verses)
    r['missingVerses']=sorted(set(range(1,25))-verses.keys())
    shapes={}
    pages=w['pages']={}
    for file,xml in page_files(SRC/w['pagexml']):
        p=xml.find('{*}Page')
        if p is None:continue
        img=Path(p.get('imageFilename')).name
        fol=next((x for x in w['sequence'] if x in img),None)
        if not fol:continue
        r['files'].extend([file,w['images']+'/'+img])
        if not (SRC/w['images']/img).exists():r['missing'].append(img)
        pages[fol]=dict(image=w['images']+'/'+img,width=int(p.get('imageWidth')),height=int(p.get('imageHeight')),zones=[])
        for e in p.iter():
            if tag(e) not in ('TextRegion','TextLine'):continue
            key=(fol,e.get('id'))
            if key in shapes:r['duplicates'].append(str(key))
            def points(name):
                c=e.find('{*}'+name)
                return c.get('points') if c is not None else ''
            shapes[key]=dict(type=tag(e),custom=e.get('custom'),baseline=points('Baseline'),original=points('Coords'))
    r['regions']=sum(s['type']=='TextRegion' for s in shapes.values())
    r['alignedLines']=0
    r['overrides']=[]
    linked=set()
    with (SRC/w['alignment']).open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            fol=row.get('folio') or row.get('page') or w['sequence'][0]
            key=row.get('tei_key','')
            n=int(row.get('verse') or refs.get(row.get('verse_id') or key.split('/')[0],0))
            role=row.get('role') or ('heading' if key.startswith('head:') else 'note' if '/note:' in key else 'initial' if '/initial:' in key else 'verse')
            pid=row['page_id']
            shape=shapes.get((fol,pid))
            if not shape or (role!='heading' and n not in verses):
                r['unresolved'].append(row)
                continue
            if row.get('pb_id') and row['pb_id'] not in ids:r['unresolved'].append(row['pb_id'])
            pts=row.get('highlight_points') or row.get('points') or shape['original']
            if not pts:
                r['unresolved'].append(pid)
                continue
            if role in ('note','footnote'):
                note=next((a for a in verses[n]['notes'] if a['id']==key or not key),None)
                if not note:
                    r['unresolved'].append(pid)
                    continue
                target=note['id']
            elif role=='heading':target='head'
            else:
                target=str(n)
                linked.add((n,fol))
            origin=row.get('highlight_source') or 'PAGE'
            if origin!='PAGE':r['overrides'].append([pid,origin])
            r['alignedLines']+=shape['type']=='TextLine'
            pages[fol]['zones'].append(dict(**shape,id=pid,target=target,verse=n,points=pts,role=role,origin=origin,tei=key or (verses[n]['id'] if n else 'head')))
    for e in body.iter():
        for ref in e.get('facs','').split():
            if ref.lstrip('#') not in ids and not any(k==ref.lstrip('#') for _,k in shapes):r['unresolved'].append(ref)
    r['missingMappings']=[[n,p] for n,v in verses.items() for p in v['pages'] if (n,p) not in linked]
    r['mismatches']=[[n,p] for n,p in sorted(linked) if p not in verses[n]['pages']]
    r['unknown']=sorted({t['text'] for v in verses.values() for t in v['tokens'] if t.get('analysis',{}).get('basis')=='review'})
    return w

def main():
    report={}
    witnesses={}
    review=read('review.json')
    for w in read('sources.json'):
        r=report[w['id']]=dict(files=[w['tei'],w['alignment']],duplicates=[],unresolved=[],missing=[])
        try:witnesses[w['id']]=build(w,r)
        except (OSError,ValueError,ET.ParseError,KeyError) as exc:
            r['missing'].append(str(exc))
        print(w['id'],{k:v for k,v in r.items() if v and k not in ('files','sha256','unknown','overrides')})
    places={}
    for n in range(1,25):
        lines={s:w['verses'][n]['tokens'] for s,w in witnesses.items() if n in w['verses']}
        for p in collate(n,lines,review):places[p['id']]=p
    report['unreviewed']=[k for k,p in places.items() if p['status']=='unreviewed']
    report['conflicts']={k:[r['text'] for r in p['readings']] for k,p in places.items()}
    report['stale']=sorted(set(review['loci'])-places.keys())
    save('validation.json',report)
    save('edition.json',dict(witnesses=witnesses,places=places,links=review['links'],equivalences=review['equivalences']))
    print(len(places),'loci', {k:v for k,v in report['conflicts'].items() if k.startswith(('b2-v021','b2-v022','b2-v024'))})

if __name__=='__main__':main()
