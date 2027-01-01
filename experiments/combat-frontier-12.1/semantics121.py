"""Evidence from UTC-independent native chronology. No synthetic entry in any denominator."""
from reader121 import *
from time121 import power,datebook
from collections import Counter
def semantics():
    guard()
    examples={};roots=defaultdict(set);delta=Counter();facts=defaultdict(list);conflicts=[];ledger=[]
    for line in (W/'exports2/timeline.jsonl').read_bytes().splitlines():
        u=orjson.loads(line);s=[v['answer']for v in u['frames'].values()]
        typ=u['family'];delta[typ+(' changed'if len(set(s))>1 else ' stable')]+=1
    with closing(Probe('pr4'))as pr:
        for p in sorted((V/'panel/dev').glob('*')):
            v=read(p);k=v['id'];a=read(V/'events/dev'/p.name)
            real=pr(k,a['tape'],trace=True);assert real==a['full']
            for ix,tab in v['local'].items():
                for name in ('Strength','DemonForm','Vigor'):
                    separately=[z for z in tab['live']if dict(z[-1]).get(name,0)>0 and z[2]>=1]
                    other=[z for z in tab['live']if z[1]>=5 and z[2]>=1]
                    if separately and other and not any(t in other for t in separately)and not tab['trunc']:
                        conflicts.append([k,ix,name,separately[0],other[0]])
            for bucket in ('rows','extra'):
                for z in v[bucket]:
                    i=z['i'];key=z['key'];raw=z.get('trace',real)
                    if bucket=='extra':
                        assert pr(k,[r['a']for r in raw['trail']],trace=True)==raw
                    line=datebook(raw,i)
                    start=raw['trail'][i];state=start['b']
                    if z['phase']=='C':state=raw['trail'][i-1]['cuts'][-1][0]
                    assert key==sig(state)
                    for q,y in z['labels']:
                        op=q['op'];h=q['window'];name=q.get('subject')
                        status='hit'if y['hit']else 'miss'
                        if not y['hit']:continue
                        roots[op].add(key)
                        if op=='stock'and name!='Vigor':continue
                        if len(facts[op])<2 and key not in [f[0]for f in facts[op]]:
                            facts[op].append([key,k,i,bucket,q,y])
                    if z['phase']=='C':continue
                    for name in ('Strength','Vigor','Weak','Frail'):
                        seq=[power(line,h,name)for h in (1,2,4)]
                        if any(u['status']!='observed'for u in seq):continue
                        values=[x['stock']for x in seq]
                        if not any(values)and not seq[0]['start']:continue
                        causes=[u['reason']for u in seq]
                        for j,h in enumerate((1,2,4)):
                            cut=lookup(raw,i,h,'D')[0]
                            assert dict(cut['b']['powers']).get(name,0)==values[j]
                        tag='growth'if name=='Strength'and seq[-1]['trigger']and len(set(values))>1 else 'expiry'if 'expired'in causes else 'consume'if 'consumed'in causes else 'retained'if values==[8]*3 and name=='Vigor'else None
                        if tag and len(facts['sequence '+tag])<4:
                            facts['sequence '+tag].append([key,k,i,bucket,name,values,seq])
                        if len(ledger)<500:ledger.append([key,name,seq])
    missing=[power({'origin':{'b':{'powers':[['Vigor',7]]}}},h,'Vigor')for h in (1,2,4)]
    assert all(m['status']=='missing'for m in missing)
    # Format-level boundary check. Never a native sample or injected game state.
    dummy={'powers':[['Vigor',7]]}
    record=dict(clock=121,origin=dict(b=dummy),events=[],marks=[dict(h=h,D=dummy,Dpos=0)for h in (1,2,4)])
    import time121
    # C needs no hand. For D provide observed zero legal powered attacks.
    record['path']=[dict(b=dummy,m=[],masked=None)]
    for cut in record['marks']:cut['step']=0
    keep=[power(record,h,'Vigor')['stock']for h in (1,2,4)]
    assert keep==[7]*3
    print('sequences',delta,{op:len(k)for op,k in roots.items()},'conflicts',len(conflicts),flush=True)
    for op,v in facts.items():
        if op.startswith('sequence'):print(op,[x[1:6]for x in v[:2]])
    assert all(len(roots[k])>=2 for k in ['growth','trigger','expiry','used','returning','entry','joint','available','launch'])
    assert len(conflicts)>=2
    assert all(delta[task+' changed']>=4 and delta[task+' stable']>=2 for task in ('Q5','Q6'))
    save(V/'audit/semantics.gz',dict(facts=facts,cohorts={k:len(v)for k,v in roots.items()},
                                         delta=delta,conflicts=conflicts,levels=ledger,synthetic=[missing,keep]))
def parts():
    data=defaultdict(Counter);witness=defaultdict(list);screen=[];cases=Counter()
    for p in sorted((W/'paid').glob('*/*.gz')):
        x=read(p);kind=p.parent.name;d=data[kind]
        d['tested']+=1;d[x['status']]+=1
        if x['status']=='complete':
            a,b=[s['d']['b']for s in x['sides']]
            inv=('bag','hand','top','bottom','play','discard','exhaust')
            changed=[k for k in a if a[k]!=b[k]]
            pure=bool(changed) and set(changed)<=set(inv)
            d['pure']+=pure
            screen.append([p.stem,kind,changed,pure,x['d'],x['parts']])
            if x['d'][0]!=x['d'][1]:
                d.update(distinct=1,nonzero=any(x['parts']),sameRef=x['parts'][0]==x['parts'][2],pureDistinct=pure)
                for i,y in enumerate(x['parts']):d['part'+str(i)]+=y!=0
        for i,s in enumerate(x['sides']):
            if 'supply'not in s:continue
            u=s['supply']
            d.update(nodes=u['n'],trunc=u['trunc'],open=len(u['unknown']),allFeasible=len(u['leaves']))
            d.update(u['exclude'])
            for row in u['leaves']:
                e=row['events'];signals=[]
                if row['selfpay']:signals.append('self')
                if row['attack']:signals.append('attack')
                if row['absorbed']:signals.append('block')
                if row['heal']:signals.append('heal')
                if row['end']:signals.append('victory')
                if any(t[0]=='player'and t[6]-t[7]>t[1]-t[2]and t[2]>0 for t in e):signals.append('reduction')
                if row['end']and not row['attack']and any(a['attack']for a in u['leaves']):signals.append('cancel')
                for tag in signals:
                    cases[tag]+=1
                    if len(witness[tag])<2 and p.stem not in [x[0]for x in witness[tag]]:witness[tag].append([p.stem,i,row])
    print(data,cases,flush=True)
    save(V/'audit/parts.gz',dict(sources=data,examples=witness,cases=cases,screen=screen))
if __name__=='__main__':semantics();parts()
