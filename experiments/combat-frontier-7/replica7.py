"""Prespecified sensitivity to internal sampling. Repetition never creates new donors."""
from scores7 import *
def pool(plan,aux):
    methods=['P','T']+plan['replicate']
    combined=[];costs=[];byEntrance={}
    pairs=plan['otherPairs']
    for m in methods:
        for r in read('FIGHT_'+m):
            if r['cell']not in HARD:continue
            for k in ['hp','win','firstNs','secondNs']:r[k]=int(r[k])
            byEntrance[r['id'],m]=r
            combined.append(dict(r,stream=0))
    ids={r['id']:r['cell']for r in combined}
    assert len(ids)==len(load(H/'safety.gz'))
    raw={(r['id'],r['arm']):r for r in aux}
    assert len(raw)==len(aux)
    for j in plan['streams']:
        for key in ids:
            for m in methods:
                if m in ('P','T'):
                    z=raw[key,m]
                    assert all(str(byEntrance[key,m][f])==str(z[f])for f in ('hp','win','donor','backend','drink','actions','discard','paid'))
                else:z=raw[key,m+str(j)]
                combined.append(dict(z,arm=m,stream=j))
    pooled=score(combined,methods,pairs,**plan['bootstrap'])
    results=[]
    for stream in [0]+plan['streams']:
        rows=[r for r in combined if r['stream']==stream]
        assert len(rows)==len(ids)*len(methods)
        for x in score(rows,methods,pairs,**plan['bootstrap']):
            results.append(dict(stream=stream,**x))
    vari=[]
    for m in methods:
        groups=defaultdict(list)
        for r in combined:
            if r['arm']==m:groups[r['id']].append(r['hp'])
        for group in ['hard',*HARD]:
            xs=[t for k,t in groups.items()if group=='hard'or ids[k]==group]
            diffs=[abs(a-b)for t in xs for j,a in enumerate(t)for b in t[:j]]
            vari.append(dict(arm=m,cell=group,n=len(xs),changed=sum(max(t)!=min(t)for t in xs),
                winFlip=sum(min(t)==0<max(t)for t in xs),meanAbsoluteDifference=fmean(diffs),
                biggest=max(max(t)-min(t)for t in xs)))
    return pooled,results,vari
def main():
    plan=load(D/'FROZEN.json')['plan']
    arms=plan['otherArms']
    aux=rows_at(plan['moreRuns'],'safety',arms,plan['reviewExtra'])
    pooled,results,vari=pool(plan,aux)
    data={(r['id'],r['arm']):r for r in aux}
    roster={r['id']:r['cell']for r in aux}
    # All entries are hard. No timings are inferred from duplicated references.
    timers=[]
    for order in ['firstNs','secondNs','both']:
        clocks=['firstNs','secondNs']if order=='both'else[order]
        def sec(m):return [data[k,m][s]*1.e-9 for k in roster for s in clocks]
        p=sec('P');t=sec('T')
        for m in arms:
            a=sec(m);scores=distribution(a);w=max(range(len(a)),key=lambda j:a[j]/p[j])
            timers.append(dict(order=order,arm=m,**scores,T=sum(a)/sum(t),P=sum(a)/sum(p),
              maxP=a[w]/p[w],id=list(roster)[w//len(clocks)],which=clocks[w%len(clocks)]))
    for m in arms:table('REPEAT_'+m,[x for x in aux if x['arm']==m])
    table('REPEAT_SCORES',pooled);table('REPEAT_VARIATION',vari)
    table('REPEAT_CLOCKS',timers);table('BY_SEED',results)
    for x in pooled:print(x['arm'],x['base'],*(round(x[t],4)for t in ('gain','low','high','won','noTop')))
    print('worst tested timing',max(t['maxP']for t in timers))
if __name__=='__main__':main()
