"""Progressive global alignment. No witness is a privileged reading."""
from collections import defaultdict
import re

def fold(s):
    return s.casefold().translate(str.maketrans({'v':'u','j':'i','æ':'ae','œ':'oe','&':'et','ſ':'s'}))

def score(a,b):
    if a['kind']!=b['kind']: return -6
    x,y=map(fold,(a['text'],b['text']))
    if x==y:return 6
    return 1 if x[:3]==y[:3] else -1

def align(columns,source,tokens):
    # A gap costs two. Splits and joins get an exact-match bonus.
    dp={(0,0):(0,None)}
    for i in range(len(columns)+1):
        for j in range(len(tokens)+1):
            if not (i or j):continue
            choices=[]
            def offer(rows,words,weight):
                choices.append((dp[i-rows,j-words][0]+weight,(rows,words)))
            if i and j:
                offer(1,1,max(score(t,tokens[j-1]) for group in columns[i-1].values() for t in group))
                for r,w in ((1,2),(2,1),(1,3),(3,1)):
                    if i<r or j<w:continue
                    new=''.join(t['text'] for t in tokens[j-w:j])
                    for s in columns[i-1]:
                        old=''.join(t['text'] for col in columns[i-r:i] for t in col.get(s,[]))
                        if all(s in c for c in columns[i-r:i]) and old.isalpha() and fold(old)==fold(new):
                            offer(r,w,7)
                            break
            if i:offer(1,0,-2)
            if j:offer(0,1,-2)
            dp[i,j]=max(choices,key=lambda p:p[0])
    result=[]
    while i or j:
        r,w=dp[i,j][1]
        col=defaultdict(list)
        for previous in columns[i-r:i]:
            for s,group in previous.items():col[s].extend(group)
        if w:col[source]=tokens[j-w:j]
        result.append(dict(col))
        i-=r
        j-=w
    return result[::-1]

def collate(n,lines,review):
    cols=[]
    manual=review['alignments'].get(str(n))
    if manual:
        offsets=defaultdict(int)
        for counts in manual:
            col={}
            for s,k in counts.items():
                if not isinstance(k,int) or k<0:raise ValueError(counts)
                if k:col[s]=lines[s][offsets[s]:offsets[s]+k]
                offsets[s]+=k
            if not col:raise ValueError(counts)
            cols.append(col)
        if any(offsets[s]!=len(ts) for s,ts in lines.items()):raise ValueError(n)
    else:
        for s,ts in lines.items():cols=align(cols,s,ts)
    for i,col in enumerate(cols,1):
        readings={}
        for s in lines:
            group=col.get(s,[])
            text=''.join((t['space'] if k else '')+t['text'] for k,t in enumerate(group))
            marks=[t['abbr'] for t in group if t['abbr']]
            state='omission' if not group else 'illegible' if any(t['kind']=='gap' for t in group) else 'present'
            space=group[0]['space'] if group and group[0]['kind']=='word' else ''
            key=(text,str(marks),state,space)
            rd=readings.setdefault(key,dict(text=text,abbr=marks,state=state,space=space,support={}))
            rd['support'][s]=[t['id'] for t in group]
        if len(readings)<2:continue
        pid=f'b2-v{n:03}-c{i:02}'
        forms={k[0] for k in readings}
        category='text'
        if all(t['kind']=='punct' for ts in col.values() for t in ts):category='punct'
        elif len(forms)==1:category='abbr' if len({k[1] for k in readings})>1 else 'space'
        elif len({s.lower() for s in forms})==1:category='case'
        elif len({fold(s) for s in forms})==1:category='graphic'
        elif len({re.sub('ae|oe','e',fold(s)) for s in forms})==1:category='orth'
        edit=review['loci'].get(pid,{})
        if edit and edit['forms']!=sorted(forms):raise ValueError('Stale editorial review '+pid)
        for ts in col.values():
            for t in ts:t['locus']=pid
        yield dict(id=pid,verse=n,category=edit.get('category',category),status=edit.get('status','unreviewed'),readings=list(readings.values()))
