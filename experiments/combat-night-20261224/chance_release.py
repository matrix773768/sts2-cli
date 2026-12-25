"""Assemble public summaries for early PLAN interventions. Check unique conditional
keys across all studies, and recheck the locked probabilities/paired outcomes."""
from nbase import *
import math,csv,statistics as st
def run():
    seen=set();result={};out={}
    for tag in ['smoke','reveal1','roads1','side1','survey']:
        p=T/'chance'/tag
        v=read(p/'verified.json');s=read(p/'spec.gz');b=read(p/'done.gz')
        assert v['records']==fh(p/'records.gz')and v['manifest']==fh(p/'done.gz')and fh(p/'spec.gz')==b['inputs']
        assert v['phys']==sum(t[2]for t in b['files'])==sum(t[3]for t in b['files'])
        items=read(p/'records.gz');queries={}
        for r in s['roots']:
            ref=r['root']+'/'+str(r['i'])
            for j in range(s['n']):
                key=int(sig(['COMBAT-PLAN-1','conditional',s['domain'],r['root'],r['i'],j])[:15],16)
                assert key not in seen
                seen.add(key)
                for name in r['paths']:
                    q=items[ref+'/'+name][j];assert q['k']==j
                    if q['observed']:
                        loc=(ref,name,q['observed'])
                        assert queries.setdefault(loc,q['action'])==q['action']
        if tag not in ['smoke','survey','side1']:
            rows=list(csv.DictReader((p/'effects.csv').open()))
            for x in rows:
                if x['arm'].startswith('crossfit'):continue
                start=items[x['group']+'/P'];end=items[x['group']+'/'+x['arm']]
                for k,value in [('saved',st.mean(q['loss']-r['loss']for q,r in zip(start,end))),
                              ('wins',sum(q['win'] for q in end)),('lost',sum(q['win']>r['win']for q,r in zip(start,end)))]:
                    assert abs(float(x[k])-value)<1e-10
        if tag=='reveal1':
            freq=defaultdict(list);d=defaultdict(list)
            for x in csv.DictReader((p/'faces.csv').open()):freq[x['group'],x['arm']].append(x)
            for x in csv.DictReader((p/'draw.csv').open()):
                k=x['group'],x['arm']
                vals=freq[k]
                assert sum(int(q['n'])for q in vals)==int(x['n'])
                denom=math.perm(int(x['cards']),int(x['draws']))
                assert sum(int(q['multiplicity'])for q in vals)==denom
                assert math.isclose(float(x['mass']),sum(int(q['multiplicity'])for q in vals if int(q['n']))/denom)
        if tag=='survey':
            runs=list(csv.DictReader((p/'opportunities.csv').open()))
            for x in runs:
                base=x['study']+'/'+x['id'];a=items[base+'/P'];z=items[base+'/draw']
                delta=[j['loss']-q['loss']for j,q in zip(a,z,strict=True)]
                v1=[hp if sum(delta[1-i%2::2])>0 else 0 for i,hp in enumerate(delta)]
                assert st.mean(delta)==float(x['save'])and st.mean(v1)==float(x['oof_save'])
        result[tag]=dict(checked=fh(p/'verified.json'),roots=len(s['roots']),distinct=len({r['row']['master']for r in s['roots']}),
                     key_count=v['keys'],count=v['phys'],reuse=v['obs'],interventions=len(items)*s['n'],price=b['bill'],verifier=s['verifier'])
    assert len(seen)==sum(x['key_count'] for x in result.values())
    for file,name in {'reveal1/effects.csv':'REVEAL','reveal1/draw.csv':'SUPPORT','reveal1/faces.csv':'DRAWS',
           'roads1/effects.csv':'FIRST-WIN','side1/items.csv':'SIDE','side1/slices.csv':'SIDE-GROUPS',
           'survey/opportunities.csv':'SURVEY','survey/paired.json':'SURVEY'}.items():
        x=T/'chance'/file
        out[file]=put(D/(name+x.suffix),x.read_bytes())
    p=T/'explain/d8'
    v=read(p/'cold.json')
    for i,s,h in v['rows']:assert fh(p/'raw'/f'{i}-{s}.gz')==h
    for name in ['paths','matches']:
        out[name]=put(D/('DETAIL-'+name+'.csv'),(p/(name+'.csv')).read_bytes())
    print(put(D/'PLAN-REPLAYS.json',dict(jobs=result,unique=len(seen),cold=fh(p/'cold.json'),published=out,reader=fh(Path(__file__)))))
if __name__=='__main__':run()
