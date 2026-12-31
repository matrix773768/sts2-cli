"""Read the frozen inputs and both raw passes. No imports from cohort4 or score4."""
from pathlib import Path
import json,gzip,hashlib,csv,statistics,random,math
from collections import Counter,defaultdict
root=Path(__file__).resolve().parents[2]
d=root/'docs/combat-frontier-4';w=root.parent/'combat-frontier-4'
h=root.parent/'sts2-assets/experiment-logs/combat-frontier-4/run01'
def load(f):return json.loads(gzip.decompress(f.read_bytes())if f.suffix=='.gz'else f.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def pct(x,f):
    z=sorted(x);a=(len(x)-1)*f;b=int(a)
    return z[b]+(a-b)*(z[b+1]-z[b])
def inspect():
    lock=load(d/'MIGRATION.json')
    for path,digest in lock['sha'].items():assert sha(root.parent/path)==digest
    p=lock['plan'];rows=p['rows']
    assert len(rows)==88 and len({(v['cell'],v['donor'])for v in rows})==88
    observed=[];costs=[];win=[]
    for i,r in enumerate(rows):
        score={};times={};wins={}
        for m in p['arms']:
            proof=load(h/f'proof/trial/{i}-{m}.gz')
            t=proof['result']
            times[m]=[]
            for k in [0,1]:
                path=w/f'trial/{k}-{i}-{m}.gz'
                assert proof['same'][k]==sha(path)
                a=load(path);z=a['result'];assert a['r']==r and a['rep']==k
                assert z['tape']==t['tape']and z['settled']==t['settled']and z['won']==t['won']==(t['settled']>0)
                if m=='F':
                    assert 'error'not in a and not any('forced'in q for q in z['log'])
                    for j,v in enumerate(z['log']):
                        cmd=v['state'][1];ok=[u for u in range(len(cmd))if u!=v['state'][2]]
                        choices=[u for u in ok if not cmd[u].startswith('DiscardPotion')]or ok
                        assert choices==[u[0]for u in v['rank']]
                        def rnd(x):return math.copysign(math.floor(1e7*abs(x)+.5),x)
                        assert min(v['rank'],key=lambda u:(rnd(u[2]),rnd(u[1]),u[0]))[0]==z['tape'][j]
                        assert v['ledger']['decision']==j
                        assert j==0 or v['ledger']['pre_edges']==0
                times[m].append(a['whole']/1e9)
            score[m]=t['settled'];wins[m]=int(t['won'])
        observed.append(score);costs.append(times);win.append(wins)
    raw={x['m']:x for x in csv.DictReader((d/'WEIGHTED.csv').open(encoding='utf-8-sig'))}
    strata=sorted(set(t['cell']for t in rows));donors=sorted(set(t['donor']for t in rows))
    def value(m,remove=None):
        delta=defaultdict(list)
        for a,b in zip(rows,observed):
            if a['donor']!=remove:delta[a['cell']].append(b['F']-b[m])
        return statistics.mean(statistics.mean(v)for v in delta.values())
    ref={}
    for m in raw:
        f=value(m);omit=min(value(m,r)for r in donors)
        assert abs(f-float(raw[m]['delta']))<1e-10 and abs(omit-float(raw[m]['after']))<1e-10
        diff=[q['F']-q[m]for q in observed];worst=diff.index(min(diff));best=diff.index(max(diff))
        ref[m]=dict(point=f,omit=omit,win=sum(q['F']-q[m]for q in win),worst=[worst,min(diff)],best=[best,max(diff)],
               ratio=sum(sum(a[m])for a in costs)/sum(sum(a['F'])for a in costs))
    gen=random.Random(417005)
    va=defaultdict(list)
    for a,b in zip(rows,observed):va[a['donor']].append((strata.index(a['cell']),b['F']-b['R']))
    sample=[];skipped=0
    while len(sample)<19999:
        cnt=[0]*4;s=[0]*4
        for r in gen.choices(donors,k=len(donors)):
            for i,v in va[r]:
                cnt[i]+=1;s[i]+=v
        if min(cnt)==0:skipped+=1;continue
        sample.append(sum(x/y for x,y in zip(s,cnt))/4)
    out=dict(cells=strata,donors=len(donors),outcomes=ref,independent_interval=[pct(sample,t)for t in [.025,.975]],
        omitted_empty=skipped,max_ratio=max((sum(u['F'])/sum(u['P']),i)for i,u in enumerate(costs)),
        max_single=max((u['F'][k]/u['P'][k],i,k)for i,u in enumerate(costs)for k in (0,1)))
    dest=d/'INDEPENDENT.json'
    if dest.exists():assert load(dest)==json.loads(json.dumps(out))
    else:dest.write_bytes((json.dumps(out,indent=2)+'\n').encode())
    print(out)
if __name__=='__main__':inspect()
