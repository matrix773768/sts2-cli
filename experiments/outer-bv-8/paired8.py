"""Independent paired differences from settled native events, then compare with the supplied CSV reader."""
from bv import *
from evidence8 import filecheck,ratio,group,native
from collections import Counter
import numpy as np
PAIR=['P-L','P-F','F-L','T-P','T-L']
FIELDS=['clear1','reach1','clear2','reach2']
def recount(a):
    w=a['world']
    outcome={}
    for j in (1,2):
        boss=[f for f,b in zip(w['settled'],w['ov_fights']) if b['entry']['act']==j and f['room']=='Boss']
        entry=[b for b in w['od_entries'] if b['act']==j]
        assert len(boss)<=len(entry)<=1
        uncertain=a['status']=='ActionLimit' and j>=w['ov_end']['act']
        outcome['reach'+str(j)]=1 if entry else '?' if uncertain else 0
        outcome['clear'+str(j)]=int(bool(boss[0]['win'])) if boss else '?' if uncertain else 0
    assert (a['status']=='Boss2Clear')==(outcome['clear2']==1)
    return outcome
def delta(pairs):
    observed=Counter(a-b for a,b in pairs if '?' not in (a,b))
    n=sum(observed.values())
    low=sum((-1 if b=='?' else -b)+(0 if a=='?' else a) for a,b in pairs)
    high=sum((0 if b=='?' else -b)+(1 if a=='?' else a) for a,b in pairs)
    m=len(pairs)
    r=dict(assigned=m,complete=n,rescues=observed[1],losses=observed[-1],roster_pp=[low*100/m,high*100/m])
    if n:
        values=sorted(observed)
        draw=np.random.default_rng(20261220).multinomial(n,[observed[v]/n for v in values],size=20000)
        sims=sum(k*draw[:,j] for j,k in enumerate(values))
        r.update(diff_pp=100*(observed[1]-observed[-1])/n,bootstrap95_pp=np.quantile(sims*100/n,[.025,.975]).tolist(),
            constant=len(observed)==1,pct=[100*sum(p[j] for p in pairs if '?' not in p)/n for j in [0,1]])
    return r
def checked_csv(f,rows):
    if f.exists():
        assert readcsv(f)==[{k:str(v) for k,v in row.items()} for row in rows]
    else:writecsv(f,rows)
def binary(roster,items,folder):
    assert len(roster)==len(set(roster)) and set(items)<=set((s,k) for s in roster for k in ARMS)
    roster_path=folder/'roster.csv'
    checked_csv(roster_path,[dict(world=s) for s in roster])
    reports={};review={}
    for field in FIELDS:
        rows=[dict(world=s,**{k:items.get((s,k),{}).get(field,'?') for k in ARMS}) for s in roster]
        f=folder/(field+'.csv')
        checked_csv(f,rows)
        valid=[x for x in rows if '?' not in x.values()]
        def calc(b):
            return {p:delta([(x[p[0]],x[p[2]]) for x in b]) for p in PAIR}
        rep=dict(assigned=len(rows),complete4=len(valid),pairs=calc(rows),complete4_pairs=calc(valid) if valid else {})
        check=orjson.loads(subprocess.check_output([sys.executable,'-B',H/'bv8_check.py',roster_path,f]))
        assert rep['complete4']==check['complete4'] and rep['assigned']==check['assigned']
        for cat in ['pairs','complete4_pairs']:
            assert set(rep[cat])==set(check[cat])
            for p,z in rep[cat].items():
                b=check[cat][p]
                assert z.keys()==b.keys()
                for key in z:np.testing.assert_allclose(z[key],b[key],atol=1e-10,rtol=0)
        review[field]=dict(hash=digest(f),receipt=check)
        arms={}
        for k in ARMS:
            c=Counter(x[k] for x in rows);n=len(rows)
            arms[k]=dict(n=n,known=n-c['?'],unknown=c['?'],yes=c[1],pct=ratio(100*c[1],n-c['?']),
                bounds_pp=[100*c[1]/n,100*(c[1]+c['?'])/n])
        reports[field]=dict(rep,arms=arms)
    filecheck(folder/'reference.json',dict(csv=review,script=digest(H/'bv8_check.py'),roster=digest(roster_path)))
    filecheck(folder/'paired.json',reports)
    return reports
def main(phase):
    assert phase in ['takeover','confirm']
    pilot=phase=='takeover'
    ids=roles()['engineering'][72:96] if pilot else load(OUT/'confirmation-lock.json')['seeds']
    observed={}
    for p in sorted((U/'blocks'/phase).glob('*.gz')):
        d=load(p)
        i=d['index']
        miss=U/'partial-confirm'/f'{i:05d}.json'
        gaps=[] if pilot or not miss.exists() else [(r[1],r[2]) for r in load(miss)['broken']]
        expected=[(s,k) for s in ids[i:i+(8 if pilot else 64)] for k in ARMS]
        assert set(gaps)<=set(expected)
        assert [(r['seed'],r['arm']) for r in d['receipts']]==[j for j in expected if j not in gaps]
        for row in d['receipts']:
            path=U/row['path'];assert digest(path)==row['hash']
            a=load(path)
            key=(a['seed'],a['arm'])
            assert key not in observed and key==(row['seed'],row['arm'])
            assert a['signature']==row['signature'] and a['verified']
            observed[key]=recount(a)
            assert observed[key]==row['metrics']
    folder=U/'validation/paired' if pilot else OUT
    rep=binary(ids,observed,folder)
    print('checked',len(observed),'records',rep['clear2']['pairs']['P-L'])
if __name__=='__main__':main(*sys.argv[1:])
